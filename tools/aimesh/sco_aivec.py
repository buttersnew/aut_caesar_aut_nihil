"""Build a new AI mesh for a scene with the vector method: exact prop outlines, a 6 m grid that bends
to them, and a graph of the walkable surfaces.

    python sco_aivec.py <module folder> <scene> [--dry-run] [--force] [--png out.png] [--zoom x0,x1,y0,y1 ...]

Options, backup (<module>/sco_backups/<scene>/<date_time>_before_aivec.sco) and writing are the
shared ones of aimesh_common.py, as for sco_aibuild.py.
How it works:
1. Props with collision (aimesh_common.load_props: minor clutter ignored, AI limiters and barriers
   block, player limiters do not); siege ladders get a ramp from their mesh.
2. Surfaces. Ground: the terrain area (8 m from the edge, water under 1 m deep, slopes up to 45
   degrees). Prop floors: upward collision faces grouped into surfaces (same plane and touching, also
   across props, so wall pieces make one walkway); small step tops that rise together become one
   stair. Small floors lying on the ground (thresholds, plates) are left to the ground.
3. Obstacles per surface: the collision bodies cut exactly 0.45-1.8 m above it (gates, arches and
   rooms stay open), joined over gaps under 0.8 m, simplified, grown by 0.3 m and subtracted.
   Outlines get no edge shorter than 0.75 m.
4. Borders: flat prop floors first, then sloped ones, the ground last; a later surface gives way
   where an earlier one lies within a step (0.6 m) of it and fills gaps under 0.9 m up to it, so
   neighbours share their border. Floor parts under the terrain are cut off.
5. Graph: surfaces are joined where they share a border at the same height, or by a siege ladder.
   Only what is reachable from the largest ground area is kept; slopes that lead nowhere (tents,
   heaps), tiny dead ends and unreachable roofs are dropped (the larger ones are listed).
6. Meshing: the ground and wide prop floors get a 6 m grid (turned to the prop on prop floors)
   whose points within 1.4 m of an outline move onto it before the grid cuts the surface; walkways
   and stairs are cut straight across at their side points; pieces become convex quads, triangles
   only where needed. Siege ladders are attached at outline points.
7. Cleanup (weld, merge short edges, T-junctions, triangle pairs, long quads split) and checks:
   one connected mesh, convex faces with 3 or 4 vertices, no tiny faces, no T-junctions; face
   quality (angles, close vertices) is reported.
AI vertices lie 0.25 m above the surface. AIDEBUG=1 prints the time of each phase.
"""
import collections
import math
import os
import sys
import time

import numpy as np
import shapely
import shapely.affinity
from scipy.spatial import cKDTree
from shapely.strtree import STRtree

import aimesh_common as C
import aimesh_geom as G
import terraingen
from aimesh_common import CELL, CLEAR_HI, CLEAR_LO, GRID, OFFSET, STEP, TOP_NZ
from sco_aimesh import read_ai
from sco_replace import read_sco

SNAP_R = 1.4             # grid points this close to an outline move onto it
MIN_EDGE = 0.75          # shortest outline edge
SIMPLIFY = 0.2           # outline tolerance
FOOT_GAP = 0.4           # obstacles closer than twice this are one obstacle
WALL_CLEAR = 0.3         # walkable area ends this far from obstacles
TINY_AREA, TINY_LEN = 0.4, 2.0   # obstacles smaller than this (m2) and shorter (m) are ignored (poles)
OPEN = 0.15              # walkable strips narrower than twice this are left out
NOTCH = 0.2              # notches in the walkable area narrower than twice this are closed
GAP = 0.45               # gaps narrower than twice this between neighbouring surfaces are closed
HAIR = 0.1               # ... and gaps narrower than twice this inside one surface
FOOT = 0.05              # a floor starts where it is this far above the terrain (below: the ground)
TILE = 3.0               # heights against the terrain are compared per tile of this size (plane fit)
PLANE_JOIN = 0.15        # upward faces whose planes are this close (height) and that touch are one surface
STAIR_STEP, STAIR_AREA, STAIR_FIT = 0.4, 4.0, 0.3   # small step tops rising together become one stair
ON_GROUND, SMALL_FLOOR = 0.35, 15.0   # floors under this area lying on the ground are left to it
DEAD_SLOPE, DEAD_FLAT = 0.1, 8.0      # slopes without a flat floor of this size beyond them lead nowhere
MIN_KEEP = 4.0           # dead-end pieces smaller than this (m2) are dropped
WELD, MAX_EDGE, MIN_FACE, MIN_PART = 0.3, 15.0, 0.05, 20
QUAD_MIN_ANGLE = 25.0    # two triangles become a quad only if its angles are between this and 180 - this
STRAIGHT, STRAIGHT_SHORT, STRAIGHT_LONG = 160.0, 2.5, 2.5   # quad corner this straight: merged if its two
                                 # sides are shorter together than the second value, split across if longer than the third
QUAD_FLAT = 0.5          # ... and its fourth corner is at most this far off the plane of the other three
                         # (6 m grid quads on hilly terrain)
SLIVER, SLIVER_ERR = 0.25, 0.1   # thinner faces are removed (their corner goes into the neighbour); thinner than
                                 # SLIVER_ERR after the cleanup is an error
LADDER_SNAP, LADDER_DZ = 1.5, 2.5   # a ladder end joins a surface this close (m) and this far below it
BIG_FLOOR = 150.0        # prop floors larger than this (and wide) get the grid
CUT_ANGLE, CUT_REACH, CUT_SNAP = 35.0, 6.0, 1.0


# ---- geometry helpers -----------------------------------------------------------------------------

def polys(g):
    return C.polygons_in(g) if g is not None and not g.is_empty else []


def union(gs):
    gs = [g for g in gs if g is not None and not g.is_empty]
    return shapely.union_all(gs) if gs else shapely.Polygon()


def clip_poly(w, s, keep_below):
    """Sutherland-Hodgman: the part of 3D polygon w where s <= 0 (keep_below) or s >= 0."""
    out = []
    n = len(w)
    for k in range(n):
        a, b, sa, sb = w[k], w[(k + 1) % n], s[k], s[(k + 1) % n]
        ia, ib = (sa <= 0) == keep_below, (sb <= 0) == keep_below
        if ia:
            out.append(a)
        if ia != ib:
            out.append(a + sa / (sa - sb) * (b - a))
    return np.array(out) if len(out) >= 3 else None


def band_cut(faces, plane, lo, hi):
    """2D outline of a solid (its polygons) between lo and hi above the plane z = a x + b y + c:
    horizontal cuts at three heights (closed cuts filled, open ones thin strips) plus its sloped and
    flat faces clipped to the band."""
    a, b, c = plane

    def above(w):
        return w[:, 2] - (a * w[:, 0] + b * w[:, 1] + c)
    hs = [above(w) for w in faces]
    if max(h.max() for h in hs) < lo or min(h.min() for h in hs) > hi:
        return None
    parts = []
    for z in (lo + 0.05, (lo + hi) / 2, hi - 0.05):
        segs = []
        for w, h in zip(faces, hs):
            d = h - z
            cross = []
            for k in range(len(w)):
                da, db = d[k], d[(k + 1) % len(w)]
                if (da < 0) != (db < 0):
                    cross.append((w[k] + da / (da - db) * (w[(k + 1) % len(w)] - w[k]))[:2])
            if len(cross) >= 2:
                cc = np.array(cross)
                cc = cc[np.argsort(cc @ (cc[-1] - cc[0]))]
                for k in range(0, len(cc) - 1, 2):
                    if np.hypot(*(cc[k + 1] - cc[k])) > 1e-4:
                        segs.append((cc[k], cc[k + 1]))
        if not segs:
            continue
        S = np.array(segs)
        lines = shapely.union_all([shapely.LineString(s) for s in segs])
        for poly in shapely.get_parts(shapely.polygonize(shapely.get_parts(lines))):
            q = poly.representative_point()
            y1, y2 = S[:, 0, 1], S[:, 1, 1]
            hit = (y1 > q.y) != (y2 > q.y)
            xs = S[hit, 0, 0] + (q.y - y1[hit]) / (y2[hit] - y1[hit]) * (S[hit, 1, 0] - S[hit, 0, 0])
            if int((xs > q.x).sum()) % 2 == 1:
                parts.append(poly)
        parts.append(lines.buffer(0.05))
    for w, h in zip(faces, hs):
        nrm = np.cross(w[1] - w[0], w[2] - w[0])
        ln = np.linalg.norm(nrm)
        if ln < 1e-9 or abs(nrm[2]) / ln < 0.2 or h.max() < lo or h.min() > hi:
            continue
        p = clip_poly(w, h - hi, True)
        if p is not None:
            p = clip_poly(p, above(p) - lo, False)
        if p is not None:
            g = shapely.Polygon(p[:, :2])
            if g.is_valid and g.area > 0.01:
                parts.append(g)
    return union(parts) if parts else None


def half_plane(geom, d, lo):
    """The part of geom where d0 x + d1 y + d2 >= lo."""
    ln = math.hypot(d[0], d[1])
    if ln < 1e-6:
        return geom if d[2] >= lo else shapely.Polygon()
    nrm = np.array([d[0], d[1]]) / ln
    tng = np.array([-nrm[1], nrm[0]])
    bx = geom.bounds
    big = 2 * math.dist(bx[:2], bx[2:]) + 10
    c = np.array([(bx[0] + bx[2]) / 2, (bx[1] + bx[3]) / 2])
    t0 = (lo - d[2]) / ln            # n . p >= t0
    base = c - nrm * np.dot(nrm, c) + nrm * t0
    quad = [base - tng * big, base + tng * big, base + tng * big + nrm * big, base - tng * big + nrm * big]
    return C.overlay("intersection", geom, shapely.Polygon(quad))


def tile_pieces(geom):
    """geom cut into TILE x TILE pieces (heights against the terrain are compared per piece)."""
    out = []
    for g in polys(geom):
        bx0, by0, bx1, by1 = g.bounds
        if max(bx1 - bx0, by1 - by0) <= TILE:
            out.append(g)
            continue
        boxes = [shapely.box(x, y, x + TILE, y + TILE)
                 for x in np.arange(math.floor(bx0 / TILE) * TILE, bx1, TILE)
                 for y in np.arange(math.floor(by0 / TILE) * TILE, by1, TILE)]
        for p in shapely.intersection(np.array(boxes, dtype=object), g):
            out += [q for q in polys(p) if q.area > 1e-4]
    return out


def sparsify_ring(pts):
    """Ring without edges shorter than MIN_EDGE: the end point whose removal changes least goes."""
    pts = [tuple(p) for p in pts]
    while len(pts) > 4:
        P = np.array(pts)
        L = np.hypot(*(np.roll(P, -1, 0) - P).T)
        k = int(np.argmin(L))
        if L[k] >= MIN_EDGE:
            break
        n = len(pts)

        def cost(i):
            a, v, b = P[i - 1], P[i], P[(i + 1) % n]
            return abs((v[0] - a[0]) * (b[1] - a[1]) - (v[1] - a[1]) * (b[0] - a[0]))
        i = k if cost(k) <= cost((k + 1) % n) else (k + 1) % n
        pts.pop(i)
    return pts


def sparsify(geom):
    out = []
    for g in polys(geom):
        g = g.simplify(SIMPLIFY / 2, preserve_topology=True)
        ext = sparsify_ring(list(g.exterior.coords)[:-1])
        holes = [sparsify_ring(list(h.coords)[:-1]) for h in g.interiors]
        p = shapely.Polygon(ext, [h for h in holes if len(h) >= 3]) if len(ext) >= 3 else shapely.Polygon()
        if not p.is_valid:
            p = shapely.make_valid(p)
        out += [q for q in polys(p) if q.area > 0.05]
    return union(out)


def with_points(P, pts, eps=0.01):
    """P with the given points that lie on its outline inserted as outline points."""
    if not len(pts):
        return P
    pts = np.asarray(pts, float)
    tree = cKDTree(pts)

    def ring(coords):
        c = list(coords)[:-1]
        out = []
        for k in range(len(c)):
            a, b = np.array(c[k]), np.array(c[(k + 1) % len(c)])
            out.append(tuple(a))
            ab = b - a
            ln = np.hypot(*ab)
            if ln < 1e-9:
                continue
            ins = []
            for i in tree.query_ball_point((a + b) / 2, ln / 2 + eps):
                q = pts[i]
                t = np.dot(q - a, ab) / (ln * ln)
                if 1e-4 < t < 1 - 1e-4 and abs(ab[0] * (q[1] - a[1]) - ab[1] * (q[0] - a[0])) / ln < eps:
                    ins.append((t, tuple(q)))
            out += [q for _, q in sorted(set(ins))]
        return out
    return shapely.Polygon(ring(P.exterior.coords), [ring(h.coords) for h in P.interiors])


def cross_cuts(P):
    """A narrow floor (walkway, stair) cut straight across at each of its side points."""
    rings = [list(P.exterior.coords)[:-1]] + [list(h.coords)[:-1] for h in P.interiors]
    bnd = P.boundary
    all_pts = np.array([p for r in rings for p in r])
    cuts = []
    for r in rings:
        n = len(r)
        for k in range(n):
            a, v, b = np.array(r[k - 1]), np.array(r[k]), np.array(r[(k + 1) % n])
            d1, d2 = v - a, b - v
            l1, l2 = np.hypot(*d1), np.hypot(*d2)
            if l1 < 1e-6 or l2 < 1e-6:
                continue
            d1, d2 = d1 / l1, d2 / l2
            if math.degrees(math.atan2(d1[0] * d2[1] - d1[1] * d2[0], np.dot(d1, d2))) > CUT_ANGLE:
                continue
            t = d1 + d2
            if np.hypot(*t) < 1e-6:
                continue
            t = t / np.hypot(*t)
            nrm = np.array([-t[1], t[0]])
            hit = shapely.LineString([v + nrm * 0.01, v + nrm * CUT_REACH]).intersection(bnd)
            pts = [np.array(q.coords[0]) for q in shapely.get_parts(hit) if q.geom_type == "Point"] \
                if not hit.is_empty else []
            if not pts:
                continue
            w = min(pts, key=lambda q: np.hypot(*(q - v)))
            dd = np.hypot(*(all_pts - w).T)
            j = int(np.argmin(dd))
            u = all_pts[j] if dd[j] <= CUT_SNAP and np.hypot(*(all_pts[j] - v)) > 0.3 else w
            seg = shapely.LineString([v, u])
            if seg.length > 0.3 and P.buffer(1e-6).covers(seg):
                cuts.append(seg)
    if not cuts:
        return [P]
    cuts.sort(key=lambda s: s.length)
    kept = []
    for s in cuts:
        if all(not s.crosses(o) and s.distance(o) > 0.2 or s.touches(o) for o in kept):
            kept.append(s)
    pieces = shapely.get_parts(shapely.polygonize(shapely.get_parts(shapely.union_all([bnd] + kept))))
    res = [g for g in pieces if g.area > 1e-4 and P.buffer(1e-3).contains(g.representative_point())]
    if abs(sum(g.area for g in res) - P.area) < 0.01 * P.area + 0.01:
        return res
    return [P]


def grid_pieces(P, origin, angle):
    """P cut by a 6 m grid (turned by angle around origin) whose points within SNAP_R of P's outline
    are moved onto it first (onto an outline point if one is that close)."""
    ox, oy = origin
    Q = shapely.affinity.translate(shapely.affinity.rotate(P, -angle, origin=origin, use_radians=True), -ox, -oy)
    bx0, by0, bx1, by1 = Q.bounds
    i0, i1 = int(math.floor(bx0 / GRID)), int(math.ceil(bx1 / GRID))
    j0, j1 = int(math.floor(by0 / GRID)), int(math.ceil(by1 / GRID))
    ii, jj = np.meshgrid(np.arange(i0, i1 + 1), np.arange(j0, j1 + 1), indexing="ij")
    N = np.stack([ii * GRID, jj * GRID], -1).astype(float)
    bnd = Q.boundary
    BV = np.array([c for g in polys(Q) for r in [g.exterior] + list(g.interiors) for c in r.coords])
    tree = cKDTree(BV)
    flat = N.reshape(-1, 2)
    dist = shapely.distance(shapely.points(flat), bnd)
    for k in np.nonzero(dist < SNAP_R)[0]:
        dv, iv = tree.query(flat[k])
        if dv <= SNAP_R:
            flat[k] = BV[iv]
        else:
            q = bnd.interpolate(bnd.project(shapely.Point(flat[k])))
            flat[k] = (q.x, q.y)
    N = flat.reshape(N.shape)
    cells = []
    for a in range(N.shape[0] - 1):
        for b in range(N.shape[1] - 1):
            ring = [tuple(N[a, b]), tuple(N[a + 1, b]), tuple(N[a + 1, b + 1]), tuple(N[a, b + 1])]
            ring = [p for k, p in enumerate(ring) if p != ring[k - 1]]
            if len(ring) >= 3:
                c = shapely.Polygon(ring)
                if not c.is_valid:
                    c = shapely.make_valid(c)
                if c.area > 1e-6:
                    cells.append(c)
    shapely.prepare(Q)
    cells = [c for c in cells if Q.intersects(c)]
    out = []
    for piece in shapely.intersection(np.array(cells, dtype=object), Q):
        for g in polys(piece):
            if g.area > 1e-4:
                g = shapely.affinity.rotate(shapely.affinity.translate(g, ox, oy), angle, origin=origin, use_radians=True)
                out.append(g)
    return out


def strip_collinear_2d(pts, ang_tol=5.0, dist_tol=0.02):
    out = list(pts)
    changed = True
    while changed and len(out) > 3:
        changed = False
        for k in range(len(out)):
            a, b, c = np.array(out[k - 1]), np.array(out[k]), np.array(out[(k + 1) % len(out)])
            ac = c - a
            ln = np.hypot(*ac)
            if ln > 1e-9 and abs(ac[0] * (b[1] - a[1]) - ac[1] * (b[0] - a[0])) / ln < dist_tol \
                    and G.turn_angle(a, b, c) < ang_tol:
                out.pop(k)
                changed = True
                break
    return out


def add_piece(mesh, part, zf):
    """A polygon as convex faces of 3 or 4 vertices (quads preferred)."""
    if not part.interiors:
        ext = strip_collinear_2d(list(shapely.geometry.polygon.orient(part, 1.0).exterior.coords)[:-1])
        if len(ext) <= 4 and G.is_convex(ext):
            mesh.add_face([mesh.vertex(p[0], p[1], zf(p[0], p[1]) + OFFSET) for p in ext])
            return 0
    try:
        tri = shapely.constrained_delaunay_triangles(part)
    except shapely.errors.GEOSException:
        part = shapely.set_precision(part.buffer(0), 1e-3)
        try:
            tri = shapely.constrained_delaunay_triangles(part)
        except shapely.errors.GEOSException:
            return 1
    tris = [list(t.exterior.coords)[:-1] for t in tri.geoms if t.area > 1e-6]
    ids = [[mesh.vertex(p[0], p[1], zf(p[0], p[1]) + OFFSET) for p in t] for t in tris]
    for f in G.quad_faces(mesh, ids):
        mesh.add_face(f)
    return 0


# ---- build ----------------------------------------------------------------------------------------

def build(module, info, opts):
    t0 = [time.time()]

    def tick(name):
        if os.environ.get("AIDEBUG"):
            print(f"   [{time.time() - t0[0]:6.1f} s] {name}")
    sco = info["sco"]
    start, objs, tail = read_sco(open(sco, "rb").read())
    old_faces = len(read_ai(tail)[2]) if tail else 0
    table = C.prop_table(module)

    props, ladders, _, body_parts = C.load_props(module, info, objs, table)

    # solid pieces in world coordinates
    solids = []   # (faces, bbox x0, y0, x1, y1, z0, z1)
    up_faces = []
    for ob, body in props:
        for kind, pts, pl in body_parts.get(body, []):
            fs = [C.world(ob, p) for p in pl]
            if kind == "face":
                n = np.cross(fs[0][1] - fs[0][0], fs[0][2] - fs[0][0])
                if np.linalg.norm(n) > 1e-9 and n[2] / np.linalg.norm(n) > TOP_NZ:
                    up_faces.append(fs[0])
                    continue
            Wp = np.concatenate(fs)
            solids.append((fs, *Wp[:, :2].min(0), *Wp[:, :2].max(0), Wp[:, 2].min(), Wp[:, 2].max()))
            for w in fs:
                n = np.cross(w[1] - w[0], w[2] - w[0])
                ln = np.linalg.norm(n)
                if ln > 1e-9 and n[2] / ln > TOP_NZ:
                    up_faces.append(w)
    sol_tree = STRtree([shapely.box(s[1], s[2], s[3], s[4]) for s in solids])

    tick("terrain ----")
    # ---- terrain ----------------------------------------------------------------------------------
    terr = None
    if info["code"] and info["flags"] & C.SF_GENERATE:
        terr = terraingen.Terrain(info["code"])
        terr.apply_sco(sco)

    def tz(x, y):
        return terr.height(np.asarray(x, float), np.asarray(y, float)) if terr else np.zeros(np.shape(x))

    def terr_plane(g):
        if terr is None:
            return np.array([0.0, 0.0, -1e9])
        bx0, by0, bx1, by1 = g.bounds
        gx, gy = np.meshgrid(np.linspace(bx0, bx1, 5), np.linspace(by0, by1, 5))
        A = np.c_[gx.ravel(), gy.ravel(), np.ones(gx.size)]
        return np.linalg.lstsq(A, tz(gx.ravel(), gy.ravel()), rcond=None)[0]

    ground_poly = shapely.Polygon()
    if terr:
        sx, sy = float(terr.size[0]), float(terr.size[1])
        xs = np.arange(C.BORDER, sx - C.BORDER, CELL) + CELL / 2
        ys = np.arange(C.BORDER, sy - C.BORDER, CELL) + CELL / 2
        gx, gy = np.meshgrid(xs, ys, indexing="ij")
        hz = tz(gx, gy)
        ok = hz >= info.get("water", C.WATER) - C.WADE
        dzx = np.abs(np.diff(hz, axis=0, append=hz[-1:, :]))
        dzy = np.abs(np.diff(hz, axis=1, append=hz[:, -1:]))
        ok &= np.maximum(dzx, dzy) / CELL <= C.MAX_SLOPE
        boxes = []
        for j in range(ok.shape[1]):
            col = ok[:, j]
            edges = np.flatnonzero(np.diff(np.r_[0, col.astype(int), 0]))
            for s, e in zip(edges[::2], edges[1::2]):
                boxes.append(shapely.box(xs[s] - CELL / 2, ys[j] - CELL / 2, xs[e - 1] + CELL / 2, ys[j] + CELL / 2))
        ground_poly = union(boxes).simplify(CELL, preserve_topology=True)
        print(f"terrain {sx:.0f} x {sy:.0f} m, walkable ground {ground_poly.area:.0f} m2")

    tick("prop floors")
    # ---- prop floors: upward faces grouped into surfaces ------------------------------------------
    F = []   # (2D polygon, plane)
    for w in up_faces:
        g = shapely.Polygon(w[:, :2])
        if not g.is_valid:
            g = shapely.make_valid(g)
        if g.area < 0.05:
            continue
        n = np.cross(w[1] - w[0], w[2] - w[0])
        n = n / np.linalg.norm(n)
        a, b = -n[0] / n[2], -n[1] / n[2]
        F.append((g, np.array([a, b, w[0, 2] - a * w[0, 0] - b * w[0, 1]]), w))
    parent = list(range(len(F)))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    ftree = STRtree([f[0] for f in F])
    for i, (g, pl, _) in enumerate(F):
        for j in ftree.query(g.buffer(0.1)):
            j = int(j)
            if j <= i or find(i) == find(j):
                continue
            g2, pl2, _ = F[j]
            if np.abs(pl[:2] - pl2[:2]).max() > 0.05 or g.distance(g2) > 0.1:
                continue
            c = np.array(shapely.shortest_line(g, g2).centroid.coords[0])
            if abs((pl - pl2) @ [c[0], c[1], 1.0]) <= PLANE_JOIN:
                parent[find(j)] = find(i)
    groups = collections.defaultdict(list)
    for i in range(len(F)):
        groups[find(i)].append(i)

    def fit_plane(ws):
        P = np.concatenate(ws)
        A = np.c_[P[:, 0], P[:, 1], np.ones(len(P))]
        pl = np.linalg.lstsq(A, P[:, 2], rcond=None)[0]
        return pl, float(np.abs(A @ pl - P[:, 2]).max())
    floors = []   # dicts: poly, plane, faces
    for ids in groups.values():
        poly = union([F[i][0] for i in ids]).buffer(0.05, join_style="mitre").buffer(-0.05, join_style="mitre")
        pl, _ = fit_plane([F[i][2] for i in ids])
        floors.append({"poly": poly, "plane": pl, "faces": [F[i][2] for i in ids]})
    # small step tops that rise together: one stair
    parent = list(range(len(floors)))
    smalls = [k for k, f in enumerate(floors) if f["poly"].area < STAIR_AREA]
    if smalls:
        stree = STRtree([floors[k]["poly"] for k in smalls])
        for a_, k in enumerate(smalls):
            for b_ in stree.query(floors[k]["poly"].buffer(0.1)):
                m = smalls[int(b_)]
                if m <= k or find(k) == find(m) or floors[k]["poly"].distance(floors[m]["poly"]) > 0.1:
                    continue
                c = np.array(shapely.shortest_line(floors[k]["poly"], floors[m]["poly"]).centroid.coords[0])
                dz = abs((floors[k]["plane"] - floors[m]["plane"]) @ [c[0], c[1], 1.0])
                if 0.05 < dz <= STAIR_STEP:
                    ws = [w for x in (k, m) for r in range(len(floors)) if find(r) == find(x) for w in floors[r]["faces"]]
                    if fit_plane(ws)[1] <= STAIR_FIT:
                        parent[find(m)] = find(k)
        sg = collections.defaultdict(list)
        for k in range(len(floors)):
            sg[find(k)].append(k)
        merged = []
        for ks in sg.values():
            if len(ks) == 1:
                merged.append(floors[ks[0]])
                continue
            ws = [w for k in ks for w in floors[k]["faces"]]
            poly = union([floors[k]["poly"] for k in ks]).buffer(0.2, join_style="mitre").buffer(-0.2, join_style="mitre")
            merged.append({"poly": poly, "plane": fit_plane(ws)[0], "faces": ws})
        floors = merged
    # floors on the ground are left to the ground; floor parts under the terrain are cut off
    out = []
    for f in floors:
        if terr is not None:
            P = np.concatenate(f["faces"])
            above = P[:, 2] - tz(P[:, 0], P[:, 1])
            if f["poly"].area < SMALL_FLOOR and np.abs(above).max() < ON_GROUND:
                continue
            if above.max() < -0.1:
                continue
            if above.min() < FOOT:
                # where a floor (a stair going far below) is not above the terrain, the ground takes
                # over (the ground is the lowest height): the floor starts where it rises above the
                # terrain (fitted per tile), along a straightened line
                part = union([half_plane(g, f["plane"] - terr_plane(g), FOOT) for g in tile_pieces(f["poly"])])
                f["poly"] = union([g for g in polys(part.simplify(0.1, preserve_topology=True)) if g.area > 0.05])
        if f["poly"].area >= 0.2:
            f["slope"] = math.hypot(*f["plane"][:2])
            out.append(f)
    floors = out
    print(f"{len(up_faces)} upward faces -> {len(floors)} prop floors")

    # ---- obstacles per surface --------------------------------------------------------------------
    def obstacles(region, plane_of):
        """Merged obstacle outline over region; plane_of(bbox polygon) gives the plane to cut above."""
        rb = region.bounds
        pieces = []
        for k in sol_tree.query(shapely.box(*rb).buffer(1.0)):
            fs, bx0, by0, bx1, by1, z0, z1 = solids[int(k)]
            pl = plane_of(shapely.box(bx0, by0, bx1, by1))
            g = band_cut(fs, pl, CLEAR_LO, CLEAR_HI)
            if g is not None and not g.is_empty:
                pieces.append(g)
        O = union(pieces)
        if O.is_empty:
            return O
        O = O.buffer(FOOT_GAP, join_style="mitre", mitre_limit=2.0).buffer(-FOOT_GAP, join_style="mitre", mitre_limit=2.0)
        # tiny obstacles (poles, posts, slanted braces) are ignored: agents push past them
        def tiny(g):
            if g.area >= TINY_AREA:
                return False
            c = list(g.minimum_rotated_rectangle.exterior.coords)
            return max(math.dist(c[0], c[1]), math.dist(c[1], c[2])) < TINY_LEN
        O = union([g for g in polys(O) if not tiny(g)])
        if O.is_empty:
            return O
        O = O.simplify(SIMPLIFY, preserve_topology=True)
        return O.buffer(WALL_CLEAR, join_style="mitre", mitre_limit=2.0)

    def walkable(region, O):
        R = C.overlay("difference", region, O) if not O.is_empty else region
        # narrow notches (sharp obstacle corners) closed, narrow strips opened
        R = R.buffer(NOTCH, join_style="mitre").buffer(-NOTCH, join_style="mitre")
        R = R.buffer(-OPEN, join_style="mitre").buffer(OPEN, join_style="mitre")
        R = C.overlay("intersection", R, region)
        return sparsify(R)

    tick("surfs = []   # dicts")
    surfs = []   # dicts: kind, poly, plane (None: terrain), slope
    for f in floors:
        O = obstacles(f["poly"], lambda box, pl=f["plane"]: pl)
        R = walkable(f["poly"], O)
        if not R.is_empty:
            surfs.append({"kind": "floor", "poly": R, "plane": f["plane"], "slope": f["slope"]})
    if not ground_poly.is_empty:
        O = obstacles(ground_poly, terr_plane)
        print(f"ground obstacles: {O.area:.0f} m2")
        R = walkable(ground_poly, O)
        surfs.append({"kind": "ground", "poly": R, "plane": None, "slope": 0.0})

    def zfun(s):
        if s["plane"] is None:
            return lambda x, y: float(tz(np.array([x]), np.array([y]))[0])
        a, b, c = s["plane"]
        return lambda x, y: float(a * x + b * y + c)

    def local_plane(s, g):
        return np.asarray(s["plane"], float) if s["plane"] is not None else terr_plane(g)

    def close_heights(sa, sb, geom):
        """The part of geom where surfaces sa and sb lie within a step of each other (the terrain
        is fitted by a plane per 3 m tile)."""
        pieces = polys(geom)
        if sa["plane"] is None or sb["plane"] is None:
            pieces = tile_pieces(geom)
        keep = []
        for g in pieces:
            if g.area < 1e-4:
                continue
            d = local_plane(sa, g) - local_plane(sb, g)
            part = half_plane(g, d, -STEP)
            if not part.is_empty:
                part = half_plane(part, -d, -STEP)
            if not part.is_empty:
                keep.append(part)
        return union(keep)

    tick("borders")
    # ---- borders: earlier surfaces win where a later one lies within a step ---------------------
    order = sorted(range(len(surfs)), key=lambda k: (surfs[k]["kind"] == "ground", surfs[k]["slope"] > DEAD_SLOPE,
                                                     -surfs[k]["poly"].area))
    done = []
    for k in order:
        S = surfs[k]["poly"]
        if S.is_empty:
            continue
        cand = [q for q in done if not surfs[q]["poly"].is_empty]
        if cand:
            ctree = STRtree([surfs[q]["poly"] for q in cand])
            cand = [cand[int(i)] for i in ctree.query(S, predicate="dwithin", distance=2 * GAP)]
        adds, cuts = [], []
        for q in cand:
            A = surfs[q]["poly"]
            # work in a window around A (S may be the whole ground)
            win = shapely.box(*A.buffer(2 * GAP + 1.0).bounds)
            Sl = C.overlay("intersection", S, win)
            if Sl.is_empty:
                continue
            both = C.overlay("union", Sl, A)
            gap = C.overlay("difference", both.buffer(GAP, join_style="mitre").buffer(-GAP, join_style="mitre"), both)
            gap = union([g for g in polys(gap) if g.intersects(Sl.buffer(1e-3)) and g.intersects(A.buffer(1e-3))
                         and win.buffer(-0.01).contains(g)])
            if not gap.is_empty:
                adds.append(close_heights(surfs[k], surfs[q], gap))
            if Sl.intersects(A):
                cuts.append(close_heights(surfs[k], surfs[q], C.overlay("intersection", Sl, A)))
        if adds:
            S = C.overlay("union", S, union(adds))
        if cuts:
            S = C.overlay("difference", S, union(cuts))
        surfs[k]["poly"] = union([g for g in polys(S) if g.area > 0.2])
        done.append(k)
    # hairline gaps inside a surface (left between two borders) are closed; obstacles are wider
    allp = STRtree([s["poly"] for s in surfs])
    for k, s in enumerate(surfs):
        S = s["poly"]
        if S.is_empty:
            continue
        fill = C.overlay("difference", S.buffer(HAIR, join_style="mitre").buffer(-HAIR, join_style="mitre"), S)
        if fill.is_empty:
            continue
        others = union([surfs[int(j)]["poly"] for j in allp.query(fill) if int(j) != k])
        if not others.is_empty:
            fill = C.overlay("difference", fill, others)
        s["poly"] = union([g for g in polys(C.overlay("union", S, fill)) if g.area > 0.2])

    tick("graph of surface pieces")
    # ---- graph of surface pieces --------------------------------------------------------------------
    nodes = []   # (surface index, polygon)
    for k, s in enumerate(surfs):
        for g in polys(s["poly"]):
            nodes.append((k, g))
    ntree = STRtree([g for _, g in nodes])
    edges = collections.defaultdict(set)
    contact = collections.defaultdict(list)   # floor node: heights where it meets the ground
    shared_len = {}
    bnds = [g.boundary for _, g in nodes]
    for i, (ka, ga) in enumerate(nodes):
        for j in ntree.query(ga, predicate="dwithin", distance=0.05):
            j = int(j)
            if j <= i:
                continue
            kb, gb = nodes[j]
            small, big = (i, j) if ga.area <= gb.area else (j, i)
            sp = nodes[small][1].buffer(0.05)
            sh = shapely.clip_by_rect(bnds[big], *sp.bounds).intersection(sp)
            if sh.is_empty or sh.length < 0.3:
                continue
            # the border counts where the two surfaces are within a step: sampled along every piece
            # (a stair meets the ground at its foot, while its sides rise above the ground)
            good, zs_a, zs_b = 0.0, [], []
            for part in shapely.get_parts(sh):
                if part.length < 0.1 or part.geom_type not in ("LineString", "LinearRing"):
                    continue
                n_ = max(2, int(math.ceil(part.length / 0.25)))
                for t in (np.arange(n_) + 0.5) / n_:
                    q = shapely.line_interpolate_point(part, t, normalized=True)
                    za_, zb_ = zfun(surfs[ka])(q.x, q.y), zfun(surfs[kb])(q.x, q.y)
                    if abs(za_ - zb_) <= STEP:
                        good += part.length / n_
                        zs_a.append(za_)
                        zs_b.append(zb_)
            if good < 0.3:
                continue
            za, zb = float(np.mean(zs_a)), float(np.mean(zs_b))
            edges[i].add(j)
            edges[j].add(i)
            shared_len[(i, j)] = sh.length
            if surfs[ka]["kind"] == "ground":
                contact[j].append(zb)
            if surfs[kb]["kind"] == "ground":
                contact[i].append(za)

    # siege ladders: a ramp from the prop's mesh; its ends join the nearest surface pieces
    boxes_ = C.mesh_boxes(module, {m for _, m in ladders})
    ramps = []
    for ob, mesh_name in ladders:
        if mesh_name not in boxes_:
            print(f"warning: no mesh {mesh_name} for a siege ladder")
            continue
        lo_, hi_ = boxes_[mesh_name]
        ext = hi_ - lo_
        ax = int(np.argmax(ext))
        wd = max([a for a in range(3) if a != ax], key=lambda a: ext[a])
        c = (lo_ + hi_) / 2
        ends = []
        for t in (lo_[ax], hi_[ax]):
            pair = []
            for s_ in (-0.4, 0.4):
                p = c.copy()
                p[ax] = t
                p[wd] = c[wd] + s_ * ext[wd]
                pair.append(C.world(ob, [p])[0])
            ends.append(pair)
        ends.sort(key=lambda e: e[0][2] + e[1][2])
        ramps.append(ends)
    ladder_ends = []
    for ends in ramps:
        att = []
        for pair in ends:
            m_ = (pair[0] + pair[1]) / 2
            best = None
            for i in ntree.query(shapely.Point(m_[:2]).buffer(LADDER_SNAP)):
                i = int(i)
                k, g = nodes[i]
                if abs(zfun(surfs[k])(m_[0], m_[1]) - m_[2]) > LADDER_DZ:
                    continue
                d = g.boundary.distance(shapely.Point(m_[:2]))
                if d <= LADDER_SNAP and (best is None or d < best[0]):
                    best = (d, i)
            att.append(best[1] if best else None)
        ladder_ends.append((ends, att))
        if None not in att:
            edges[att[0]].add(att[1])
            edges[att[1]].add(att[0])

    ground_nodes = [i for i, (k, g) in enumerate(nodes) if surfs[k]["kind"] == "ground"]
    if not ground_nodes:
        ground_nodes = list(range(len(nodes)))
    main = max(ground_nodes, key=lambda i: nodes[i][1].area)
    reach = {main}
    q = [main]
    while q:
        i = q.pop()
        for j in edges[i]:
            if j not in reach:
                reach.add(j)
                q.append(j)
    # slopes that lead nowhere and tiny dead ends
    floor_nodes = [i for i in reach if surfs[nodes[i][0]]["kind"] == "floor"]
    seen, dead = set(), set()
    for i in floor_nodes:
        if i in seen:
            continue
        grp, qq = [], [i]
        seen.add(i)
        while qq:
            a = qq.pop()
            grp.append(a)
            for b in edges[a]:
                if b in reach and b not in seen and surfs[nodes[b][0]]["kind"] == "floor":
                    seen.add(b)
                    qq.append(b)
        flat = any(surfs[nodes[a][0]]["slope"] < DEAD_SLOPE and nodes[a][1].area >= DEAD_FLAT for a in grp)
        hs = [h for a in grp for h in contact[a]]
        ladder_grp = any(a in att for _, att in ladder_ends for a in grp)
        if not flat and not ladder_grp and hs and max(hs) - min(hs) <= 2 * STEP:
            dead |= set(grp)
    changed = True
    while changed:
        changed = False
        for i in list(reach - dead):
            if i != main and nodes[i][1].area < MIN_KEEP and len([j for j in edges[i] if j in reach and j not in dead]) <= 1:
                dead.add(i)
                changed = True
    keep = sorted(reach - dead)
    dropped = [i for i in range(len(nodes)) if i not in keep and nodes[i][1].area >= 10.0]
    print(f"{len(nodes)} surface pieces, {len(keep)} reachable and kept; {len(dead)} dead ends "
          f"(tents, heaps, tiny pieces) left out")
    for i in sorted(dropped, key=lambda i: -nodes[i][1].area)[:12]:
        k, g = nodes[i]
        c = g.representative_point()
        why = "leads nowhere" if i in dead else "not reachable"
        print(f"   left out: {surfs[k]['kind']} of {g.area:.0f} m2 at ({c.x:.1f}, {c.y:.1f}, "
              f"{zfun(surfs[k])(c.x, c.y):.1f}), {why}")

    tick("meshing ---")
    # pieces of one surface joined in the graph (along a hairline) become one polygon: the smaller
    # one is snapped onto the larger, so the mesh shares their border
    kept_set = set(keep)
    root = {i: i for i in keep}

    def rfind(i):
        while root[i] != i:
            root[i] = root[root[i]]
            i = root[i]
        return i
    for i in keep:
        for j in edges[i]:
            if j in kept_set and nodes[j][0] == nodes[i][0]:
                a, b = rfind(i), rfind(j)
                if a != b:
                    root[max(a, b, key=lambda x: -nodes[x][1].area)] = min(a, b, key=lambda x: -nodes[x][1].area)
    joined = collections.defaultdict(list)
    for i in keep:
        joined[rfind(i)].append(i)
    for r, ms in joined.items():
        if len(ms) == 1:
            continue
        g = nodes[r][1]
        for i in ms:
            if i != r:
                g = C.overlay("union", g, shapely.snap(nodes[i][1], g, 2 * HAIR))
                nodes[i] = (nodes[i][0], shapely.Polygon())
        g = union([p for p in polys(g) if p.area > 0.05])
        nodes[r] = (nodes[r][0], g)
        for i in ms:
            if i != r:
                edges[r] |= edges[i] - {r}
                for j in edges[i]:
                    edges[j].add(r)
    for ends_att in ladder_ends:
        ends_att[1][:] = [rfind(a) if a in kept_set else a for a in ends_att[1]]

    # ---- meshing ------------------------------------------------------------------------------------
    mesh = G.Mesh()
    # ladder ends become outline points of the pieces they join
    lad_pts = collections.defaultdict(list)
    ladder_pairs = []
    for ends, att in ladder_ends:
        if None in att or att[0] not in kept_set or att[1] not in kept_set:
            m_ = np.mean(ends[1], axis=0)
            print(f"WARNING: ladder at ({m_[0]:.1f}, {m_[1]:.1f}): an end has no walkable surface; ladder left out")
            continue
        snapped = []
        for pair, i in zip(ends, att):
            k, g = nodes[i]
            bnd = g.boundary
            pts = [bnd.interpolate(bnd.project(shapely.Point(p[:2]))) for p in pair]
            if pts[0].distance(pts[1]) < 0.3:
                snapped.append(pair)
                continue
            lad_pts[i] += [(p.x, p.y) for p in pts]
            snapped.append([np.array([p.x, p.y, zfun(surfs[k])(p.x, p.y) + OFFSET]) for p in pts])
        ladder_pairs.append(snapped)
    meshed = sorted(keep, key=lambda i: (surfs[nodes[i][0]]["kind"] == "ground", order.index(nodes[i][0])))
    failed = 0
    for i in meshed:
        k, g = nodes[i]
        s = surfs[k]
        zf = zfun(s)
        if g.is_empty:
            continue
        nb = [c for j in edges[i] if j in kept_set for p in polys(nodes[j][1])
              for r in [p.exterior] + list(p.interiors) for c in r.coords] + lad_pts[i]
        nb = np.array(nb) if nb else np.zeros((0, 2))
        gs = []
        for p in polys(g):
            p = with_points(p, nb)
            gs += polys(p if p.is_valid else shapely.make_valid(p))
        for gg in gs:
            if s["kind"] == "ground":
                for p in grid_pieces(gg, (0.0, 0.0), 0.0):
                    failed += add_piece(mesh, p, zf)
                continue
            wide = gg.buffer(-GRID / 2, join_style="mitre").buffer(GRID / 2, join_style="mitre") \
                if gg.area > BIG_FLOOR and s["slope"] < DEAD_SLOPE else shapely.Polygon()
            narrow = C.overlay("difference", gg, wide.buffer(0.05, join_style="mitre")) if not wide.is_empty else gg
            for npoly in polys(narrow):
                for p in cross_cuts(shapely.geometry.polygon.orient(npoly, 1.0)):
                    failed += add_piece(mesh, p, zf)
            if not wide.is_empty:
                wpoly = C.overlay("intersection", gg, wide.buffer(0.05, join_style="mitre"))
                mrr = list(gg.minimum_rotated_rectangle.exterior.coords)
                e = max(range(4), key=lambda q_: math.dist(mrr[q_], mrr[q_ + 1]))
                ang = math.atan2(mrr[e + 1][1] - mrr[e][1], mrr[e + 1][0] - mrr[e][0])
                c = gg.centroid
                for wp in polys(wpoly):
                    for p in grid_pieces(wp, (c.x, c.y), ang):
                        failed += add_piece(mesh, p, zf)
    tfix = mesh.fix_t_junctions()
    print(f"meshed: {len(mesh.verts)} vertices, {len(mesh.faces)} faces ({tfix} edges split at a vertex of the "
          f"neighbouring piece{f', {failed} pieces not meshed' if failed else ''})")

    # ---- siege ladders ------------------------------------------------------------------------------
    ladder_faces = []
    for bottom, top in ladder_pairs:
        top_ids = mesh.border_pair(top[0], top[1]) or mesh.attach_edge(top[0], top[1])
        bot_ids = (mesh.border_pair(bottom[0], bottom[1]) or mesh.attach_edge(bottom[0], bottom[1])) if top_ids else None
        if top_ids is None or bot_ids is None:
            m_ = np.mean(top, axis=0)
            print(f"WARNING: ladder at ({m_[0]:.1f}, {m_[1]:.1f}) could not be attached; ladder left out")
            continue
        (b0_, b1_), (t0_, t1_) = bot_ids, top_ids
        if not G.is_convex(mesh.P([b0_, b1_, t1_, t0_])[:, :2], 1e-6):
            t0_, t1_ = t1_, t0_
        mesh.add_face([b0_, b1_, t1_, t0_])
        ladder_faces.append(frozenset(tuple(np.round(mesh.verts[v], 2)) for v in (b0_, b1_, t0_, t1_)))
    if ramps:
        print(f"{len(ladder_faces)} of {len(ramps)} ladders attached")

    tick("cleanup ---")
    # ---- cleanup ------------------------------------------------------------------------------------
    mesh.compact()

    def is_ladder(f):
        return frozenset(tuple(np.round(mesh.verts[v], 2)) for v in f) in ladder_faces
    lad_v = {v for f in mesh.faces if is_ladder(f) for v in f}
    # changed faces must stay on a kept surface piece at its height
    kpolys = [nodes[i][1].buffer(0.3) for i in keep]
    kz = [zfun(surfs[nodes[i][0]]) for i in keep]
    ktree = STRtree(kpolys)

    def on_surface(pts):
        for p in pts:
            pt = shapely.Point(p[0], p[1])
            if not any(kpolys[int(j)].contains(pt) and abs(kz[int(j)](p[0], p[1]) + OFFSET - p[2]) <= 0.4
                       for j in ktree.query(pt)):
                return False
        return True

    def faces_ok(Ps):
        for P in Ps:
            c = P.mean(0)
            if not on_surface([c] + [(P[e] + P[e - 1]) / 2 for e in range(len(P))]):
                return False
        return True
    w = mesh.weld_close(WELD, keep=lad_v)
    c = mesh.drop_collinear()
    cv = mesh.collapse(faces_ok, keep=lad_v, max_len=MIN_EDGE, border_tol=0.15)
    while True:
        dc = mesh.drop_collinear()
        c += dc
        if not dc:
            break
    cj = mesh.cleanup_collinear_junctions(faces_ok, keep=lad_v)
    fl = mesh.improve_angles(faces_ok, keep=lad_v)
    mp = mesh.merge_pairs()

    def height_at(x, y, z):
        pt = shapely.Point(x, y)
        best = None
        for j in ktree.query(pt):
            j = int(j)
            if nodes[keep[j]][1].contains(pt):
                h = kz[j](x, y) + OFFSET
                if abs(h - z) <= STEP and (best is None or abs(h - z) < abs(best - z)):
                    best = h
        return best
    sm = mesh.smooth(height_at, faces_ok, keep=lad_v)
    mesh.split_long(MAX_EDGE, keep=lad_v)
    mesh.fix_t_junctions(keep=lad_v)
    # good angles and sizes come before quads: everything as triangles, diagonals flipped and
    # points moved for better angles, slivers removed, then triangles joined into quads only where
    # the quad is well shaped
    mesh.triangulate(keep=lad_v)
    fl += mesh.improve_angles(faces_ok, keep=lad_v, rounds=6)
    sm += mesh.smooth(height_at, faces_ok, keep=lad_v)
    fl += mesh.improve_angles(faces_ok, keep=lad_v, rounds=3)
    sl = mesh.remove_slivers(SLIVER, keep=lad_v)
    cp = mesh.split_caps(keep=lad_v)
    mesh.fix_t_junctions(keep=lad_v)   # a new point can lie on the open edge of a neighbouring piece
    mesh.triangulate(keep=lad_v)
    fl += mesh.improve_angles(faces_ok, keep=lad_v, rounds=3)
    mp = mesh.merge_pairs(flat=QUAD_FLAT, min_ang=QUAD_MIN_ANGLE, max_corner=178.0)
    # quads with a corner of nearly 180 degrees: short sides become one side, long ones get the
    # opposite side split straight across (user rules of 12.12.2026)
    st = mesh.straighten(faces_ok, keep=lad_v, angle=STRAIGHT, short=STRAIGHT_SHORT, long=STRAIGHT_LONG)
    w += mesh.weld_close(WELD, keep=lad_v)   # points the steps above put next to each other
    mesh.fix_t_junctions(keep=lad_v)
    sl += mesh.remove_slivers(SLIVER, keep=lad_v)   # slivers made by the steps above
    mp += mesh.merge_pairs(flat=QUAD_FLAT, min_ang=QUAD_MIN_ANGLE, max_corner=STRAIGHT)
    mesh.compact()
    print(f"cleanup: {w} faces changed by welding, {cv} vertices merged into a neighbour, {c} points on "
          f"straight lines removed, {cj} mid-border points removed, {fl} diagonals flipped, {mp} triangle pairs joined, "
          f"{sm} inner points moved for better angles, {sl} slivers removed, {cp} flat triangles split, "
          f"{st[0]} straight corners merged and {st[1]} split across")

    tick("checks ---")
    # ---- checks -------------------------------------------------------------------------------------
    errors, marks = [], []
    V = np.array(mesh.verts)
    for _ in range(3):
        use_ = mesh.edge_use()
        sliver = {k for k, f in enumerate(mesh.faces) if not is_ladder(f)
                  and abs(G.signed_area(V[f][:, :2])) < MIN_FACE
                  and any(use_[(min(f[e], f[e - 1]), max(f[e], f[e - 1]))] == 1 for e in range(len(f)))}
        if not sliver:
            break
        mesh.faces = [f for k, f in enumerate(mesh.faces) if k not in sliver]
    # duplicate faces and faces lying on top of another one (an edge with more than two faces
    # crashes the game)
    ov, _ = G.remove_overlaps(mesh, [k for k, f in enumerate(mesh.faces) if is_ladder(f)])
    if ov:
        print(f"{ov} duplicate or overlapping faces removed")
    faces, parts = mesh.parts()
    V = np.array(mesh.verts)
    small = [g for g in parts[1:] if len(g) < MIN_PART]
    if small:
        print(f"{sum(len(g) for g in small)} faces in {len(small)} tiny separate pieces removed")
    for g in parts[1:]:
        if len(g) >= MIN_PART:
            P = V[[v for k in g for v in faces[k]]]
            errors.append(f"separate area of {len(g)} faces around ({P[:, 0].mean():.1f}, {P[:, 1].mean():.1f}, "
                          f"{P[:, 2].mean():.1f}): reachable in the surface graph, but cut off in the mesh (removed)")
            marks.append(P.mean(0))
    drop = {k for g in parts[1:] for k in g}
    mesh.faces = [f for k, f in enumerate(faces) if k not in drop]
    mesh.compact()
    V = np.array(mesh.verts)
    for f in mesh.faces:
        P = V[f]
        if len(f) > 4:
            errors.append(f"face with {len(f)} vertices at ({P[:, 0].mean():.1f}, {P[:, 1].mean():.1f})")
            marks.append(P.mean(0))
        elif not G.is_convex(P[:, :2], 1e-6):
            errors.append(f"concave face at ({P[:, 0].mean():.1f}, {P[:, 1].mean():.1f})")
            marks.append(P.mean(0))
    tiny = [V[f].mean(0) for f in mesh.faces if abs(G.signed_area(V[f][:, :2])) < MIN_FACE]
    if tiny:
        errors.append(f"{len(tiny)} faces smaller than {MIN_FACE} m2, at "
                      + ", ".join(f"({p[0]:.1f}, {p[1]:.1f})" for p in tiny[:5]))
        marks += tiny[:3]
    tj = mesh.t_junctions()
    if tj:
        errors.append(f"{len(tj)} places where neighbouring faces do not share an edge, at "
                      + ", ".join(f"({p[0]:.1f}, {p[1]:.1f})" for p in tj[:5]))
        marks += tj[:5]
    thin = [V[f].mean(0) for f in mesh.faces if not is_ladder(f) and mesh.thinness(f) < SLIVER_ERR]
    if thin:
        errors.append(f"{len(thin)} faces thinner than {SLIVER_ERR} m, at "
                      + ", ".join(f"({p[0]:.1f}, {p[1]:.1f})" for p in thin[:5]))
        marks += thin[:5]
    over = G.overused_edges(mesh.faces, [k for k, f in enumerate(mesh.faces) if is_ladder(f)])
    if over:
        P = [V[list(e)].mean(0) for e, _ in over]
        errors.append(f"{len(over)} edges with more than two faces (crashes the game), at "
                      + ", ".join(f"({p[0]:.1f}, {p[1]:.1f})" for p in P[:5]))
        marks += P[:5]
    lad_ids = {k for k, f in enumerate(mesh.faces) if is_ladder(f)}
    steep = {k for k, f in enumerate(mesh.faces) if V[f][:, 2].max() - V[f][:, 2].min() > 2.0}
    ang = {k: G.min_angle(V[f]) for k, f in enumerate(mesh.faces) if k not in lad_ids and k not in steep}
    thin15 = [V[mesh.faces[k]].mean(0) for k, a in ang.items() if a < 15]
    thin25 = sum(a < G.MIN_ANGLE for a in ang.values())
    tr = cKDTree(V[:, :2])
    close = [(a, b) for a, b in tr.query_pairs(MIN_EDGE) if abs(V[a, 2] - V[b, 2]) < STEP]
    areas = [abs(G.signed_area(V[f][:, :2])) for f in mesh.faces]
    nq = sum(len(f) == 4 for f in mesh.faces)
    print(f"face quality: {len(thin15)} faces with an angle under 15 degrees, {thin25} under 25"
          f"{' (e.g. at ' + ', '.join(f'({p[0]:.1f}, {p[1]:.1f})' for p in thin15[:4]) + ')' if thin15 else ''}; "
          f"{len(close)} vertex pairs closer than {MIN_EDGE} m; "
          f"{sum(len(f) == 4 and max(G.corner_angles(V[f])) > STRAIGHT for f in mesh.faces)} quads with a corner over {STRAIGHT:.0f} degrees")
    print(f"faces: {nq} quads, {len(mesh.faces) - nq} triangles; under 0.5 m2: {sum(a < 0.5 for a in areas)}, "
          f"under 2 m2: {sum(a < 2 for a in areas)}")
    marks += thin15[:4]
    return {"mesh": mesh, "errors": errors, "marks": marks, "old_faces": old_faces,
            "ladder_faces": sorted(lad_ids)}


if __name__ == "__main__":
    sys.exit(C.main(build, "before_aivec"))
