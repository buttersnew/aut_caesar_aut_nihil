"""Build a new AI mesh for a scene from its terrain and the collision bodies of its props.

    python sco_aibuild.py <module folder> <scene> [--dry-run] [--force] [--png out.png]
                          [--zoom x0,x1,y0,y1 ...]

<scene> is a scene id (berenike_castle_ex or scn_berenike_castle_ex) or a path to a .sco file. Terrain
code, flags and the indoor body come from the module's scenes.txt. Nothing is written if a quality
check fails (unless --force); the old file is backed up to <module>/sco_backups/<scene>/ first.

How it works (a small Recast-style navmesh):
1. Terrain: generated from the terrain code (terraingen.py, a port of the game's generator) plus the
   painted ground elevation of the .sco. Ground is walkable 8 m inside the terrain border and where
   water (level 0) is less than 1 m deep. Indoor scenes use the scene body instead.
2. Every polygon of every prop collision body (scene_props.txt; AI limiters and barriers block, player
   limiters and siege ladders do not) is sampled into 0.5 m columns. Upward faces are floors; a floor
   or the terrain is walkable where nothing solid is between 0.45 m and 1.8 m above it.
3. Neighbouring columns connect if their heights differ by at most 0.6 m. Only what is reachable from
   the largest area or a siege ladder is kept. At drops higher than 0.6 m a gap of 1 m is left on the
   lower side (restored where it would cut an area off). Floors on top of each other get layers; a
   floor with another floor less than 1.8 m above it is dropped (no headroom).
4. Prop floors are split into flat patches (stair slope, landing, walkway), the terrain is one patch;
   tiny pieces join the neighbour they fit. Each patch's outline is traced, its cell staircases
   replaced by the midpoints of their runs, and straightened (coarsely where there is room, finely in
   narrow places; small obstacles become a rectangle). Straightening may cut into the area, but
   passes outside it by at most 0.15 m at drops and 0.3 m into walls, so no edge hangs in the air.
   Borders between patches are shared exactly. Terrain and wide flat patches are cut by a 6 m grid;
   walkways and other narrow patches are not. Pieces are joined into convex polygons and split into
   strips of quads across their length.
   Prop floors from geometry: every upward face of a prop's collision body is given to the patch
   whose columns it lies on; their union, cut to the straightened column outline grown by 0.3 m,
   is the patch's floor when it explains the columns (else the column outline is used). Borders
   between neighbouring patches are then made to meet exactly (geometry first, terrain last; gaps
   under 0.9 m closed; only where the heights are within a step). Walkways are cut straight across
   at every side point (quads across the walkway, at most 15 m long); wide prop floors get a 6 m
   grid turned to the prop; stairs are usually one quad. Grid points next to an outline move onto
   it (the ground grid bends to the walls).
5. Siege ladders get a ramp from their prop (mesh length and width); their ends next to a floor
   outline become points of that outline first, and the ramp attaches there.
6. Cleanup: close vertices are merged; a vertex is merged into a neighbour along a short edge or a
   nearly straight border where every changed face stays convex, flat and on walkable columns; points
   on straight borders removed, triangles paired into quads. Checks: one connected mesh, every face
   on a surface and convex with 3 or 4 vertices, no unconnected neighbours (T-junctions are repaired
   after meshing), no tiny faces; the length of open borders not over a floor is reported.
AI vertices lie 0.25 m above the surface, as in meshes made in the game's editor.
Set the environment variable AIDEBUG=1 to print every patch outline and the T-junctions per step,
AINOGEO=1 to build prop floors from the columns only (for comparison).
"""
import collections
import math
import os
import sys

import numpy as np
import shapely
import shapely.affinity
import shapely.validation
from scipy.ndimage import distance_transform_edt
from scipy.spatial import ConvexHull, cKDTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import aimesh_geom as G  # noqa: E402
import brfany  # noqa: E402
import terraingen  # noqa: E402
from sco_aimesh import body_polys, read_ai, write_ai  # noqa: E402
from sco_replace import backup, read_sco, write_sco  # noqa: E402

CELL = 0.5                       # column size (metres)
GRID = 6.0                       # terrain grid (metres)
OFFSET = 0.25                    # AI vertices above the surface (as the game's editor places them)
CLEAR_LO, CLEAR_HI = 0.45, 1.8   # free space needed above a floor
STEP = 0.6                       # max height difference between neighbouring columns
MERGE = 0.35                     # floors closer than this in one column are one floor
TOP_NZ = 0.6                     # upward faces steeper than ~53 degrees are not floors
BORDER = 8.0                     # no ground this close to the terrain edge
WATER, WADE = 0.0, 1.0           # water level and the depth agents still walk through
MAX_SLOPE = 1.0                  # terrain steeper than 45 degrees is not walkable
GAP = 2                          # columns left out below drops
PLANE_TOL = 0.2                  # a flat patch deviates at most this much from its plane
MIN_PATCH = 8                    # smaller flat patches join a neighbour (columns)
SMALL_FLOOR, ON_GROUND = 60, 0.35  # prop floors under 60 columns within 0.35 m of the ground join it
SIMPLIFY = 0.35                  # tolerance for borders shared by two patches
TOL_ROOM, TOL_MIN, TOL_MAX = 0.4, 0.25, 1.2  # outline tolerance: 40 % of the room, 0.25 .. 1.2 m
NARROW = 2.0                     # places narrower than twice this (gateways, corridors) get TOL_MIN
OUT_TOL = 0.15                   # an outline at a drop passes at most this far outside the walkable area
WALL_OUT = 0.3                   # ... and along a wall or obstacle at most this far into it
SHARP = 2                        # outline corners kept where both sides run straight this long (cells)
CORNER_SPAN, CORNER_TURN = 3, 50.0   # ... and where the outline turns this much over this many cells
MIN_ISLAND, MIN_HOLE, SMALL_HOLE = 4.0, 2.0, 80.0
BIG_PATCH = 150.0                # flat patches larger than this (m2) are also cut by the grid
WELD = 0.3                       # vertices closer than this are merged in the cleanup
COLLAPSE = 0.75                  # shorter edges are collapsed where the result still fits the floor
BORDER_TOL = 0.3                 # border points this close to the line through their neighbours go
COVER_SLACK, COVER_DZ = 0.2, 0.4  # a changed face must lie on walkable columns (this slack, height)
GEO_DZ = 0.35                    # an upward prop face is the floor of a patch whose columns lie this close
GEO_VOTES = 0.3                  # ... at this share of its points
GEO_CLIP = 0.3                   # prop floors are cut to the walkable columns grown by this much
GEO_SIMPLIFY = 0.25              # tolerance for prop floor outlines (joints between wall pieces)
GEO_UNEXPLAINED = 0.15           # more walkable area than this share outside the faces: use the columns
GEO_GAP = 0.45                   # gaps narrower than twice this between neighbouring floors are closed
CLUTTER_LOW = 0.55               # props lower than this are minor clutter (ignored) ...
CLUTTER_SIZE = 1.2               # ... and so are props smaller and lower than this
CLUTTER_FLOOR = 2.0              # ... unless they have this much standing surface (m2)
WALL_CLEAR = 0.3                 # the ground ends this far from walls (exact, from their bodies)
WALL_REACH = 0.8                 # ... where the columns end within this distance of the wall
NOTCH = 0.4                      # beside walls, ground narrower than twice this is left out
MAX_EDGE = 15.0                  # longest walkway quad
LADDER_SNAP = 1.5                # siege ladder ends this close to a floor outline attach to it
CUT_ANGLE = 35.0                 # walkways are cut across at every side point turning less than this
CUT_REACH = 6.0                  # ... if the other side is this close
CUT_SNAP = 1.0                   # ... ending at a point of the other side this close (else a new point)
BEND = 2.5                       # grid points this close to an outline move onto it (grid bends to walls)
MIN_FACE = 0.05                  # smallest allowed face (m2)
MIN_PART = 20                    # separate pieces with fewer faces are removed
LADDER = 0xB
SKIP_TYPES = {0xD}               # player limiters do not stop the AI
EXTRA = b"\x01\x00\x00\x00\x00\x00\x00\x00"
SF_INDOORS, SF_GENERATE = 0x1, 0x100


# ---- scene and props --------------------------------------------------------------------------

def scene_info(module, scene):
    if scene.lower().endswith(".sco"):
        sco = scene
        sid = os.path.splitext(os.path.basename(scene))[0]
    else:
        sid = scene if scene.startswith("scn_") else "scn_" + scene
        sco = os.path.join(module, "SceneObj", sid + ".sco")
    info = {"id": sid, "sco": sco, "code": None, "flags": 0, "body": None}
    path = os.path.join(module, "scenes.txt")
    if os.path.exists(path):
        for line in open(path, encoding="latin-1"):
            p = line.split()
            if p and p[0] == sid and len(p) >= 11:
                info["flags"] = int(p[2])
                info["body"] = p[4] if p[4] != "none" else None
                info["code"] = p[10] if p[10] not in ("0", "0x0") else None
                break
    return info


def prop_table(module):
    res = {}
    for line in open(os.path.join(module, "scene_props.txt"), encoding="latin-1"):
        p = line.split()
        if len(p) >= 5 and p[0].startswith("spr_"):
            res[p[0]] = (int(p[1]), p[3], p[4])
    return res


def world(ob, pts):
    ax = np.array([ob["rot"][0:3], ob["rot"][3:6], ob["rot"][6:9]])
    return np.asarray(ob["pos"]) + (np.asarray(pts) * np.asarray(ob["scale"])) @ ax


_bary = {}


def sample_triangle(a, b, c, step):
    n = max(1, int(math.ceil(max(np.linalg.norm(b - a), np.linalg.norm(c - a), np.linalg.norm(c - b)) / step)))
    if n not in _bary:
        _bary[n] = np.array([(i, j) for i in range(n + 1) for j in range(n + 1 - i)], float) / n
    ij = _bary[n]
    return a + ij[:, :1] * (b - a) + ij[:, 1:] * (c - a)


def mesh_boxes(module, names):
    """Bounding boxes of meshes (all submeshes) from the module's BRFs and CommonRes."""
    folders = [os.path.join(module, "Resource"),
               os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(module))), "CommonRes")]
    pts = {n: [] for n in names}
    seen = set()
    for d in folders:
        if not os.path.isdir(d):
            continue
        for f in sorted(os.listdir(d)):
            if not f.lower().endswith(".brf"):
                continue
            try:
                ms = brfany.read_meshes(os.path.join(d, f))
            except Exception:
                continue
            for m in ms:
                base = m["name"].split(".")[0]
                if base in pts and m["name"] not in seen:
                    seen.add(m["name"])
                    pts[base] += [m["pos"][v[0]] for v in m["verts"]]
    return {n: (np.min(p, 0), np.max(p, 0)) for n, p in pts.items() if p}


def overlay(op, a, b):
    """a.op(b) for shapely geometries; on a GEOS robustness error retried on a 0.1 mm grid."""
    try:
        return getattr(a, op)(b)
    except shapely.errors.GEOSException:
        pass
    for grid in (1e-4, 1e-3):
        try:
            a2 = shapely.set_precision(shapely.make_valid(a), grid)
            b2 = shapely.set_precision(shapely.make_valid(b), grid)
            return getattr(a2, op)(b2)
        except shapely.errors.GEOSException:
            continue
    a2 = shapely.set_precision(a.buffer(0), 1e-3).buffer(0)
    b2 = shapely.set_precision(b.buffer(0), 1e-3).buffer(0)
    return getattr(a2, op)(b2)


def polygons_in(geom):
    """All polygons in a geometry (also inside multi-polygons and collections)."""
    if geom.geom_type == "Polygon":
        return [geom]
    if hasattr(geom, "geoms"):
        return [p for g in geom.geoms for p in polygons_in(g)]
    return []


# ---- main -------------------------------------------------------------------------------------

def main():
    args = sys.argv[1:]
    flags = {a for a in args if a in ("--dry-run", "--force")}
    args = [a for a in args if a not in flags]
    opts = collections.defaultdict(list)
    rest = []
    i = 0
    while i < len(args):
        if args[i] in ("--png", "--zoom", "--dump"):
            opts[args[i]].append(args[i + 1])
            i += 2
        else:
            rest.append(args[i])
            i += 1
    module, scene = rest[0], rest[1]
    info = scene_info(module, scene)
    sco = info["sco"]
    report = build(module, info, opts)
    mesh, errors = report["mesh"], report["errors"]

    print(f"new AI mesh: {len(mesh.verts)} vertices, {len(mesh.faces)} faces "
          f"(old: {report['old_faces']} faces)")
    if errors:
        print("CHECKS FAILED:")
        for e in errors:
            print("   " + e)
    else:
        print("checks: OK")

    edges, eidx, efaces, out_faces = [], {}, [], []
    for fi, f in enumerate(mesh.faces):
        es = []
        for k in range(len(f)):
            a, b = f[k], f[(k + 1) % len(f)]
            key = (min(a, b), max(a, b))
            if key not in eidx:
                eidx[key] = len(edges)
                edges.append([0, a, b, -10000, -10000])
                efaces.append([])
            ei = eidx[key]
            efaces[ei].append(fi)
            es.append(ei)
        out_faces.append([f, es, EXTRA])
    for ei, fs in enumerate(efaces):
        edges[ei][0] = len(fs)
        edges[ei][3] = fs[0] if len(fs) >= 1 else -10000
        edges[ei][4] = fs[1] if len(fs) >= 2 else -10000

    if opts["--png"]:
        png = opts["--png"][0]
        G.draw(png, mesh.verts, mesh.faces, highlight=report["ladder_faces"], marks=report["marks"])
        for n, zs in enumerate(opts["--zoom"]):
            G.draw(png.replace(".png", f"_zoom{n + 1}.png"), mesh.verts, mesh.faces, scale=16,
                   highlight=report["ladder_faces"], marks=report["marks"], box=[float(a) for a in zs.split(",")])
        for n, p in enumerate(report["marks"][:8]):
            G.draw(png.replace(".png", f"_problem{n + 1}.png"), mesh.verts, mesh.faces, scale=16,
                   highlight=report["ladder_faces"], marks=report["marks"], box=[p[0] - 12, p[0] + 12, p[1] - 12, p[1] + 12])
        print(f"preview {png}")
    if "--dry-run" in flags:
        return 1 if errors else 0
    if errors and "--force" not in flags:
        print("not written (fix the problems or use --force)")
        return 1
    start, objs, tail = read_sco(open(sco, "rb").read())
    rest_tail = read_ai(tail)[3] if tail else b""
    edges, eidx, out_faces = [], {}, []
    for f in mesh.faces:
        es = []
        for k in range(len(f)):
            a, b = f[k], f[(k + 1) % len(f)]
            key = (min(a, b), max(a, b))
            if key not in eidx:
                eidx[key] = len(edges)
                edges.append([-1, a, b, -1, -1])
            es.append(eidx[key])
        out_faces.append([f, es, EXTRA])
    data = write_sco(start, objs, write_ai(mesh.verts, edges, out_faces, rest_tail))
    bak = backup(sco, "before_aibuild")
    open(sco, "wb").write(data)
    print(f"written {sco} (backup {bak})")
    return 0


def build(module, info, opts):
    sco = info["sco"]
    start, objs, tail = read_sco(open(sco, "rb").read())
    old_faces = len(read_ai(tail)[2]) if tail else 0
    table = prop_table(module)

    # ---- props ----------------------------------------------------------------------------------
    use, ladders = [], []
    for ob in objs:
        if ob["type"] != 0 or ob["name"] not in table:
            continue
        pflags, mesh_name, body = table[ob["name"]]
        if (pflags & 0xFF) in SKIP_TYPES or body in ("0", "none"):
            continue
        use.append((ob, body, mesh_name))
    if info["body"]:  # indoor scenes: the scene body is the floor and walls
        ident = {"rot": [1, 0, 0, 0, 1, 0, 0, 0, 1], "pos": [0, 0, 0], "scale": [1, 1, 1], "name": "scene"}
        use.append((ident, info["body"], None))
    body_parts = {}
    bodies = body_polys(module, {b for _, b, _ in use}, body_parts)

    # minor clutter (low or small props: stones, debris, jugs, statues) does not block the AI mesh;
    # barriers, AI limiters, ladders and stairs, the scene body and props one can stand on stay
    kept_, clutter = [], collections.Counter()
    for ob, body, mesh_name in use:
        kind = (table[ob["name"]][0] & 0xFF) if ob.get("name") in table else None
        polys_ = bodies.get(body, [])
        if kind in (8, 9, LADDER) or ob.get("name") == "scene" or not polys_:
            kept_.append((ob, body, mesh_name))
            continue
        W = np.concatenate([world(ob, p) for p in polys_])
        dx, dy, dz = W.max(0) - W.min(0)
        floor_area = 0.0
        for p in polys_:
            w = world(ob, p)
            nrm = np.cross(w[1] - w[0], w[2] - w[0])
            if np.linalg.norm(nrm) > 1e-9 and nrm[2] / np.linalg.norm(nrm) > TOP_NZ:
                floor_area += abs(G.signed_area(w[:, :2]))
        small = dz < CLUTTER_LOW or (max(dx, dy) < CLUTTER_SIZE and dz < CLUTTER_SIZE)
        if small and floor_area < CLUTTER_FLOOR:
            clutter[ob["name"]] += 1
            continue
        kept_.append((ob, body, mesh_name))
    use = kept_
    if clutter:
        print(f"{sum(clutter.values())} minor props ignored: "
              + ", ".join(f"{n[4:]} x{c}" for n, c in clutter.most_common()))

    def has_floor(body):
        for poly in bodies.get(body, []):
            n = np.cross(np.subtract(poly[1], poly[0]), np.subtract(poly[2], poly[0]))
            if np.linalg.norm(n) > 1e-9 and n[2] / np.linalg.norm(n) > TOP_NZ:
                return True
        return False
    keep_use = []
    for ob, body, mesh_name in use:
        if ob.get("name") in table and (table[ob["name"]][0] & 0xFF) == LADDER and not has_floor(body):
            ladders.append((ob, mesh_name))
        else:
            keep_use.append((ob, body))
    use_parts = list(keep_use)   # for the wall footprints
    use = keep_use
    print(f"{len(use)} props with collision, {len(ladders)} siege ladders")

    tops, solids = [], []
    top_faces = []   # upward faces of the props in world coordinates: (prop number, (n, 3) array)
    step = CELL * 0.4
    for pn, (ob, body) in enumerate(use):
        for poly in bodies.get(body, []):
            w = world(ob, poly)
            nrm = np.cross(w[1] - w[0], w[2] - w[0])
            ln = np.linalg.norm(nrm)
            if ln < 1e-9:
                continue
            is_top = nrm[2] / ln > TOP_NZ
            if is_top:
                top_faces.append((pn, w))
            for k in range(1, len(w) - 1):
                (tops if is_top else solids).append(sample_triangle(w[0], w[k], w[k + 1], step))
    tops = np.concatenate(tops) if tops else np.zeros((0, 3))
    solids = np.concatenate(solids + [tops]) if solids else tops

    # ---- terrain --------------------------------------------------------------------------------
    terr = None
    if info["code"] and info["flags"] & SF_GENERATE:
        terr = terraingen.Terrain(info["code"])
        terr.apply_sco(sco)
        print(f"terrain {float(terr.size[0]):.0f} x {float(terr.size[1]):.0f} m from the terrain code"
              f"{' + painted elevation' if hasattr(terr, 'elevation') else ''}")
    xs = [0.0] + ([float(terr.size[0])] if terr else []) + (list(tops[:, 0]) if len(tops) else [])
    ys = [0.0] + ([float(terr.size[1])] if terr else []) + (list(tops[:, 1]) if len(tops) else [])
    per = int(round(GRID / CELL))
    x0 = GRID * math.floor((min(xs) - 1) / GRID)
    y0 = GRID * math.floor((min(ys) - 1) / GRID)
    nx = per * int(math.ceil((max(xs) + 1 - x0) / GRID))
    ny = per * int(math.ceil((max(ys) + 1 - y0) / GRID))
    xc = x0 + (np.arange(nx) + 0.5) * CELL
    yc = y0 + (np.arange(ny) + 0.5) * CELL
    gx, gy = np.meshgrid(xc, yc, indexing="ij")
    if terr:
        tz = terr.height(gx, gy)
        sx, sy = float(terr.size[0]), float(terr.size[1])
        ground = (gx >= BORDER) & (gy >= BORDER) & (gx <= sx - BORDER) & (gy <= sy - BORDER) & (tz >= WATER - WADE)
        # slope from neighbouring cells
        dzx = np.abs(np.diff(tz, axis=0, append=tz[-1:, :]))
        dzy = np.abs(np.diff(tz, axis=1, append=tz[:, -1:]))
        ground &= np.maximum(dzx, dzy) / CELL <= MAX_SLOPE
    else:
        tz = np.full(gx.shape, -1e9)
        ground = np.zeros(gx.shape, bool)

    def cidx(p):
        i = np.floor((p[:, 0] - x0) / CELL).astype(int)
        j = np.floor((p[:, 1] - y0) / CELL).astype(int)
        return i, j, (i >= 0) & (i < nx) & (j >= 0) & (j < ny)

    # ---- columns --------------------------------------------------------------------------------
    ti, tj, tok = cidx(tops)
    tkey = (ti * ny + tj)[tok]
    tzz = tops[tok, 2]
    o = np.lexsort((tzz, tkey))
    tkey, tzz = tkey[o], tzz[o]
    brk = np.r_[True, (tkey[1:] != tkey[:-1]) | (tzz[1:] - tzz[:-1] > MERGE)]
    last = np.r_[brk[1:], True]
    fkey, fz = tkey[last], tzz[last]
    allk = (np.arange(nx)[:, None] * ny + np.arange(ny)[None, :])
    ck = np.r_[fkey, allk[ground]].astype(np.int64)
    cz = np.r_[fz, tz[ground]]
    ct = np.r_[np.zeros(len(fkey), bool), np.ones(int(ground.sum()), bool)]
    ci_, cj_ = ck // ny, ck % ny
    sunk = ground[ci_, cj_] & (cz < tz[ci_, cj_] - 0.3)
    ck, cz, ct = ck[~sunk], cz[~sunk], ct[~sunk]
    o = np.lexsort((cz, ck))
    ck, cz, ct = ck[o], cz[o], ct[o]
    keep = np.r_[(ck[1:] != ck[:-1]) | (cz[1:] - cz[:-1] > MERGE), True]
    ck, cz, ct = ck[keep], cz[keep], ct[keep]
    # a floor with another floor less than a person's height above it is covered (no headroom)
    keep = np.r_[(ck[1:] != ck[:-1]) | (cz[1:] - cz[:-1] >= CLEAR_HI), True]
    ck, cz, ct = ck[keep], cz[keep], ct[keep]
    si, sj, sok = cidx(solids)
    skey = (si * ny + sj)[sok].astype(np.float64)
    span = 4000.0
    sk = np.sort(skey * span + (solids[sok, 2] + 1000.0))
    lo = np.searchsorted(sk, ck * span + (cz + CLEAR_LO + 1000.0))
    hi = np.searchsorted(sk, ck * span + (cz + CLEAR_HI + 1000.0))
    free = hi == lo
    ck, cz, ct = ck[free], cz[free], ct[free]
    print(f"{len(ck)} walkable columns of {CELL} m")

    bycell = collections.defaultdict(list)
    for n, k in enumerate(ck.tolist()):
        bycell[k].append(n)
    N4 = ((1, 0), (-1, 0), (0, 1), (0, -1))

    def neighbours(n, alive=None):
        i, j = divmod(int(ck[n]), ny)
        for di, dj in N4:
            ii, jj = i + di, j + dj
            if 0 <= ii < nx and 0 <= jj < ny:
                for m in bycell.get(ii * ny + jj, ()):
                    if abs(cz[m] - cz[n]) <= STEP and (alive is None or alive[m]):
                        yield m

    def components(alive):
        comp = np.full(len(ck), -1)
        sizes = []
        for s in np.nonzero(alive)[0]:
            if comp[s] >= 0:
                continue
            c = len(sizes)
            comp[s] = c
            q, cnt = [s], 0
            while q:
                n = q.pop()
                cnt += 1
                for m in neighbours(n, alive):
                    if comp[m] < 0:
                        comp[m] = c
                        q.append(m)
            sizes.append(cnt)
        return comp, sizes

    # ---- siege ladder ramps from the props ------------------------------------------------------
    boxes = mesh_boxes(module, {m for _, m in ladders})
    ramps = []
    for ob, mesh_name in ladders:
        if mesh_name not in boxes:
            print(f"warning: no mesh {mesh_name} for a siege ladder")
            continue
        lo_, hi_ = boxes[mesh_name]
        ext = hi_ - lo_
        ax = int(np.argmax(ext))           # length of the ladder
        wd = [a for a in range(3) if a != ax]
        wd = max(wd, key=lambda a: ext[a])  # width of the ladder
        c = (lo_ + hi_) / 2
        ends = []
        for t in (lo_[ax], hi_[ax]):
            pair = []
            for s in (-0.4, 0.4):
                p = c.copy()
                p[ax] = t
                p[wd] = c[wd] + s * ext[wd]
                pair.append(world(ob, [p])[0])
            ends.append(pair)
        ends.sort(key=lambda e: e[0][2] + e[1][2])
        ramps.append(ends)  # [bottom pair, top pair]

    alive = np.ones(len(ck), bool)
    comp, sizes = components(alive)
    keep_c = {int(np.argmax(sizes))} if sizes else set()
    for ends in ramps:
        for pair in ends:
            m_ = (pair[0] + pair[1]) / 2
            i, j = int((m_[0] - x0) / CELL), int((m_[1] - y0) / CELL)
            for di in range(-6, 7):
                for dj in range(-6, 7):
                    for m in bycell.get((i + di) * ny + j + dj, ()):
                        if abs(cz[m] - m_[2]) < 2.0 and sizes[comp[m]] >= 40:
                            keep_c.add(int(comp[m]))
    alive = np.isin(comp, list(keep_c))
    print(f"{len(sizes)} separate areas, kept {len(keep_c)} ({alive.sum()} columns)")

    # ---- gaps below drops (restored where they would cut an area off) -----------------------------
    gap = np.zeros(len(ck), bool)
    for n in np.nonzero(alive)[0]:
        i, j = divmod(int(ck[n]), ny)
        for di, dj in N4:
            ms = [m for m in bycell.get((i + di) * ny + j + dj, ()) if alive[m]]
            if ms and any(cz[m] - cz[n] > STEP for m in ms) and not any(abs(cz[m] - cz[n]) <= STEP for m in ms):
                gap[n] = True
    for _ in range(GAP - 1):
        grow = gap.copy()
        for n in np.nonzero(gap)[0]:
            for m in neighbours(n, alive):
                grow[m] = True
        gap = grow
    before_comp, before_sizes = components(alive)
    alive2 = alive & ~gap
    comp2, sizes2 = components(alive2)
    restored = 0
    for _ in range(6):
        # pieces of an area that the gap split off (other than its largest piece) get their gap back
        best = {}
        for n in np.nonzero(alive2)[0]:
            b = before_comp[n]
            if b not in best or sizes2[comp2[n]] > sizes2[best[b]]:
                best[b] = comp2[n]
        cut = {c for n in np.nonzero(alive2)[0] for c in [comp2[n]] if c != best[before_comp[n]] and sizes2[c] >= 8}
        if not cut:
            break
        add = set()
        for n in np.nonzero(gap & alive & ~alive2 | (gap & alive))[0]:
            if alive2[n]:
                continue
            for m in neighbours(n, alive):
                if alive2[m] and comp2[m] in cut:
                    add.add(n)
        if not add:
            break
        for n in add:
            alive2[n] = True
        restored += len(add)
        comp2, sizes2 = components(alive2)
    print(f"{int((alive & ~alive2).sum())} columns left out below drops ({restored} restored to keep areas connected)")
    alive = alive2

    # ---- layers (no two floors of one layer in a column) ----------------------------------------
    layer = np.full(len(ck), -1)
    nl = 0
    for s in np.nonzero(alive)[0]:
        if layer[s] >= 0:
            continue
        taken = {int(ck[s])}
        layer[s] = nl
        q = [s]
        while q:
            n = q.pop()
            for m in neighbours(n, alive):
                if layer[m] < 0 and int(ck[m]) not in taken:
                    layer[m] = nl
                    taken.add(int(ck[m]))
                    q.append(m)
        nl += 1

    # ---- patches: terrain areas and flat prop surfaces -------------------------------------------
    patch = np.full(len(ck), -1)
    planes = []   # per patch: None (terrain) or (a, b, c) with z = a x + b y + c

    def same_layer_nb(n):
        for m in neighbours(n, alive):
            if layer[m] == layer[n]:
                yield m

    def xy(n):
        i, j = divmod(int(ck[n]), ny)
        return x0 + (i + 0.5) * CELL, y0 + (j + 0.5) * CELL

    order = np.nonzero(alive)[0]
    for s in order:
        if patch[s] >= 0 or not ct[s]:
            continue
        pid = len(planes)
        planes.append(None)
        patch[s] = pid
        q = [s]
        while q:
            n = q.pop()
            for m in same_layer_nb(n):
                if patch[m] < 0 and ct[m]:
                    patch[m] = pid
                    q.append(m)
    def slope_at(n):
        """Local gradient (dz/dx, dz/dy) at a column from its neighbours in the same layer."""
        i, j = divmod(int(ck[n]), ny)
        g = []
        for (di, dj) in ((1, 0), (0, 1)):
            vals = []
            for sgn in (1, -1):
                for m in bycell.get((i + sgn * di) * ny + j + sgn * dj, ()):
                    if alive[m] and layer[m] == layer[n] and not ct[m] and abs(cz[m] - cz[n]) <= STEP:
                        vals.append((sgn, cz[m]))
            if len(vals) == 2:
                g.append((vals[0][1] - vals[1][1]) / (2 * CELL) * vals[0][0])
            elif len(vals) == 1:
                g.append((vals[0][1] - cz[n]) / CELL * vals[0][0])
            else:
                g.append(0.0)
        return g

    def fit(A, Z):
        """Plane through points (local coordinates); None if they do not span an area."""
        A = np.asarray(A)
        if len(A) < 3 or np.linalg.matrix_rank(A[:, :2] - A[:, :2].mean(0), tol=0.1) < 2:
            return None
        return np.linalg.lstsq(A, np.asarray(Z), rcond=None)[0]

    for s in order:
        if patch[s] >= 0:
            continue
        pid = len(planes)
        patch[s] = pid
        sx_, sy_ = xy(s)
        gxs, gys = slope_at(s)
        coef = np.array([gxs, gys, cz[s]])   # z = a (x - sx) + b (y - sy) + c
        A = [[0.0, 0.0, 1.0]]
        Z = [cz[s]]
        q = [s]
        added = 0
        while q:
            n = q.pop(0)
            for m in same_layer_nb(n):
                if patch[m] >= 0 or ct[m]:
                    continue
                mx, my = xy(m)
                if abs(coef @ [mx - sx_, my - sy_, 1.0] - cz[m]) > PLANE_TOL:
                    continue
                patch[m] = pid
                A.append([mx - sx_, my - sy_, 1.0])
                Z.append(cz[m])
                q.append(m)
                added += 1
                if added in (4, 10, 25) or added % 50 == 0:
                    c2 = fit(A, Z)
                    if c2 is not None:
                        coef = c2
        c2 = fit(A, Z)
        if c2 is not None:
            coef = c2
        else:
            coef = np.array([coef[0], coef[1], float(np.mean(np.asarray(Z) - np.asarray(A)[:, :2] @ coef[:2]))])
        planes.append(np.array([coef[0], coef[1], coef[2] - coef[0] * sx_ - coef[1] * sy_]))
    # tiny flat patches join the neighbouring patch that fits them best
    psize = collections.Counter(patch[alive].tolist())
    # small prop floors lying on the ground (thresholds, low plates) become ground
    if terr is not None:
        for pid, cnt in list(psize.items()):
            if planes[pid] is None or cnt >= SMALL_FLOOR or not cnt:
                continue
            members = np.nonzero(patch == pid)[0]
            mi, mj = ck[members] // ny, ck[members] % ny
            if np.abs(cz[members] - tz[mi, mj]).max() > ON_GROUND:
                continue
            cand = collections.Counter(int(patch[m]) for n in members for m in same_layer_nb(n)
                                       if patch[m] != pid and planes[patch[m]] is None)
            if cand:
                target = cand.most_common(1)[0][0]
                patch[members] = target
                psize[target] += cnt
                psize[pid] = 0
    for pid, cnt in list(psize.items()):
        if cnt >= MIN_PATCH or not cnt:
            continue
        members = np.nonzero(patch == pid)[0]
        cand = collections.Counter()
        for n in members:
            for m in same_layer_nb(n):
                if patch[m] != pid:
                    cand[patch[m]] += 1
        if planes[pid] is None:
            # tiny terrain pieces (beside a prop floor) only join a plane they lie on
            def fits(p):
                if planes[p] is None:
                    return True
                return all(abs(planes[p] @ [*xy(n), 1.0] - cz[n]) <= PLANE_TOL for n in members)
            cand = collections.Counter({p: c for p, c in cand.items() if fits(p)})
        if cand:
            target = max(cand, key=lambda p: (psize[p] >= MIN_PATCH, cand[p]))
            patch[members] = target
            psize[target] += cnt
            psize[pid] = 0
    pids = sorted({int(p) for p in patch[alive]})
    print(f"{nl} layers, {len(pids)} patches ({sum(planes[p] is None for p in pids)} terrain)")

    cells_of = {p: {} for p in pids}
    for n in np.nonzero(alive)[0]:
        cells_of[int(patch[n])][divmod(int(ck[n]), ny)] = n
    for box in opts.get("--dump", []):  # diagnostics: patch and height of the top floor per column
        bx0, bx1, by0, by1 = [float(a) for a in box.split(",")]
        seen_p = set()
        for jj in range(int((by1 - y0) / CELL), int((by0 - y0) / CELL) - 1, -1):
            row = []
            for ii in range(int((bx0 - x0) / CELL), int((bx1 - x0) / CELL)):
                ms = [m for m in bycell.get(ii * ny + jj, ()) if alive[m]]
                if ms:
                    m = ms[0] if os.environ.get("AIDUMPLOW") else ms[-1]
                    seen_p.add(int(patch[m]))
                    row.append(f"{int(patch[m]):3d}:{cz[m]:4.1f}")
                else:
                    row.append("    .    ")
            print(f"{y0 + (jj + 0.5) * CELL:7.2f} " + " ".join(row))
        for p in sorted(seen_p):
            print(f"   patch {p}: {'terrain' if planes[p] is None else 'plane ' + str(np.round(planes[p], 3))}, "
                  f"{len(cells_of[p])} columns")

    def surface_z(pid, x, y):
        if planes[pid] is None:
            return float(terr.height(np.array([x]), np.array([y]))[0]) if terr else 0.0
        a, b, c = planes[pid]
        return float(a * x + b * y + c)

    # ---- outlines ---------------------------------------------------------------------------------
    def other_patch(i, j, pid, h):
        for m in bycell.get(i * ny + j, ()):
            if alive[m] and patch[m] != pid and abs(cz[m] - h) <= STEP:
                return int(patch[m])
        return None

    room_of = {}
    for pid in pids:
        ks = np.array(list(cells_of[pid]))
        oi, oj = ks[:, 0].min() - 2, ks[:, 1].min() - 2
        mask = np.zeros((ks[:, 0].max() - oi + 3, ks[:, 1].max() - oj + 3), bool)
        mask[ks[:, 0] - oi, ks[:, 1] - oj] = True
        # local room only (no spreading from open areas into doorways)
        room_of[pid] = (distance_transform_edt(mask) * CELL, oi, oj)

    def blocked(i, j, h):
        """Something solid in column (i, j) where a person standing at height h would be."""
        if not (0 <= i < nx and 0 <= j < ny):
            return False
        key = (i * ny + j) * span
        return np.searchsorted(sk, key + h + CLEAR_LO + 1000.0) != np.searchsorted(sk, key + h + CLEAR_HI + 1000.0)

    def gridded(pid):
        """Terrain and large wide flat patches are cut by the 6 m grid; walkways and roofs are not."""
        return planes[pid] is None or (len(cells_of[pid]) * CELL * CELL > BIG_PATCH
                                       and float(room_of[pid][0].max()) >= GRID / 2)

    def tol_at(pid, g):
        """Outline tolerance at raster corner g: from the width of the area within NARROW of it."""
        room, oi, oj = room_of[pid]
        r = int(round(NARROW / CELL))
        a0, b0 = g[0] - oi, g[1] - oj
        win = room[max(a0 - r, 0):a0 + r + 1, max(b0 - r, 0):b0 + r + 1]
        width = 2 * float(win.max()) if win.size else 0.0
        if width < 2 * NARROW:   # gateways and corridors: opposite walls within 4 m
            return TOL_MIN
        return float(np.clip(TOL_ROOM * width / 2, TOL_MIN, TOL_MAX))

    def dp(pts, tol, out_tol=None, side=1, fixed=None):
        """Douglas-Peucker. With out_tol, the line may cut into the area (points on the outer side,
        up to tol) but pass outside it only by out_tol; side=1 if the area is left of the chain.
        Points marked in fixed (corners) always stay."""
        tol = np.broadcast_to(np.asarray(tol, float), (len(pts),))
        if out_tol is not None:
            out_tol = np.broadcast_to(np.asarray(out_tol, float), (len(pts),))
        P = np.array(pts, float)
        keep_ = np.zeros(len(P), bool)
        if fixed is not None:
            keep_[np.asarray(fixed, bool)] = True
        keep_[0] = keep_[-1] = True
        ks = np.nonzero(keep_)[0]
        stack = list(zip(ks[:-1], ks[1:]))
        while stack:
            s, e = stack.pop()
            if e - s < 2:
                continue
            a, b, p = P[s], P[e], P[s + 1:e]
            ab = b - a
            ln = np.hypot(*ab)
            t_ = tol[s:e + 1].min()
            if ln < 1e-9:
                r = np.hypot(*(p - a).T) * CELL / t_
            elif out_tol is None:
                r = np.abs(ab[0] * (p[:, 1] - a[1]) - ab[1] * (p[:, 0] - a[0])) / ln * CELL / t_
            else:
                d = side * (ab[0] * (p[:, 1] - a[1]) - ab[1] * (p[:, 0] - a[0])) / ln * CELL
                r = np.where(d > 0, d / out_tol[s + 1:e], -d / t_)   # d > 0: line passes outside the point
            k = int(np.argmax(r))
            if r[k] > 1:
                k += s + 1
                keep_[k] = True
                stack += [(s, k), (k, e)]
        return [pts[k] for k in np.nonzero(keep_)[0]]

    def representative(chain, closed, flags):
        """Points of an outline in raster units: the cell corners of a staircase replaced by the
        midpoints of its runs (the real edge runs through them), corners kept where both sides are
        straight for at least SHARP cells. Fixed end points stay. flags: one per edge of the chain;
        returns the points and per point whether any edge it stands for is flagged."""
        pts = chain[:-1] if closed else chain
        n = len(pts)
        m = n if closed else n - 1
        dirs = [(pts[(k + 1) % n][0] - pts[k][0], pts[(k + 1) % n][1] - pts[k][1]) for k in range(m)]
        runs = []   # [start index, length]
        for k in range(m):
            if runs and dirs[k] == dirs[runs[-1][0]] and runs[-1][0] + runs[-1][1] == k:
                runs[-1][1] += 1
            else:
                runs.append([k, 1])
        if closed and len(runs) > 1 and dirs[0] == dirs[runs[-1][0]]:
            runs[0] = [runs[-1][0], runs[-1][1] + runs[0][1]]
            runs.pop()
        if closed and len(runs) == 1:
            return list(chain), [any(flags)] * len(chain), [False] * len(chain)

        # real corners: the outline turns a lot over CORNER_SPAN cells on both sides (also where
        # a slightly turned wall steps at its corner); the sharpest point of each bend counts
        def turn_at(k):
            if not closed and (k < CORNER_SPAN or k > n - 1 - CORNER_SPAN):
                return 0.0
            return G.turn_angle(pts[(k - CORNER_SPAN) % n], pts[k % n], pts[(k + CORNER_SPAN) % n])
        turns = [turn_at(k) for k in range(n)]
        corner = [turns[k] >= CORNER_TURN and all(turns[k] >= turns[(k + q) % n] if closed or 0 <= k + q < n else True
                                                    for q in (-2, -1, 1, 2)) for k in range(n)]
        out, fl, co = ([], [], []) if closed else ([tuple(pts[0])], [flags[0]], [False])
        for r, (k, ln) in enumerate(runs):
            a = pts[k % n]
            d = dirs[k % m]
            out.append((a[0] + d[0] * ln / 2, a[1] + d[1] * ln / 2))
            fl.append(any(flags[(k + q) % m] for q in range(ln)))
            co.append(False)
            if r + 1 < len(runs) or closed:
                nxt = runs[(r + 1) % len(runs)]
                c = pts[nxt[0] % n]
                if (ln >= SHARP and nxt[1] >= SHARP) or corner[nxt[0] % n]:
                    out.append(tuple(c))
                    fl.append(flags[(k + ln - 1) % m] or flags[nxt[0] % m])
                    co.append(bool(corner[nxt[0] % n]))
        if closed:
            out.append(out[0])
            fl.append(fl[0])
            co.append(co[0])
        else:
            out.append(tuple(pts[-1]))
            fl.append(flags[m - 1])
            co.append(False)
        return out, fl, co

    def with_grid_points(pts):
        """Insert the crossings with the 6 m grid lines (in raster units; exact, shared by both sides)."""
        out = [pts[0]]
        for a, b in zip(pts[:-1], pts[1:]):
            cuts = []
            for ax in (0, 1):
                lo_, hi_ = sorted((a[ax], b[ax]))
                for g in range(int(math.floor(lo_ / per)) + 1, int(math.ceil(hi_ / per))):
                    t = (g * per - a[ax]) / (b[ax] - a[ax])
                    if 0 < t < 1:
                        cuts.append((t, ax, g * per))
            for t, ax, gv in sorted(cuts):
                q = [a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])]
                q[ax] = gv
                out.append(tuple(q))
            out.append(b)
        return out

    cache = {}

    def simplify(chain, pid=None, grid=True, drops=None):
        """Straightened chain (raster units). pid: an open border of that patch (simplified by the
        room there; outside it by at most OUT_TOL at drops, flagged per edge in drops, and WALL_OUT
        along walls); None: a border shared by two patches."""
        closed = chain[0] == chain[-1]
        rev = (chain[1] > chain[-2]) if closed else (chain[0] > chain[-1])
        canon = tuple(chain[::-1] if rev else chain)
        drops = tuple(drops[::-1] if rev else drops) if drops is not None else (False,) * (len(chain) - 1)
        key = (canon, pid, grid, drops if pid is not None else None)
        if key not in cache:
            pts, fl, co = representative(list(canon), closed, drops)
            if pid is None:
                tol, extra = np.full(len(pts), SIMPLIFY), {}
            else:
                tol = np.array([tol_at(pid, (int(round(q[0])), int(round(q[1])))) for q in pts])
                extra = {"out_tol": np.where(fl, OUT_TOL, WALL_OUT), "side": -1 if rev else 1}
            if closed and any(co[:-1]):
                # a closed outline starts at a corner; all corners stay
                c0 = co.index(True)
                rot = lambda seq: list(seq[:-1][c0:]) + list(seq[:-1][:c0]) + [seq[:-1][c0]]  # noqa: E731
                pts, tol, co = rot(pts), np.array(rot(list(tol))), rot(co)
                if "out_tol" in extra:
                    extra["out_tol"] = np.array(rot(list(extra["out_tol"])))
                fixed = np.array(co, bool)
                if fixed[:-1].sum() == 1:
                    p0 = np.array(pts[0])
                    fixed[int(np.argmax([np.hypot(*(np.array(q) - p0)) for q in pts]))] = True
                res = dp(pts, tol, fixed=fixed, **extra)
            elif closed:
                p0 = np.array(pts[0])
                k = int(np.argmax([np.hypot(*(np.array(q) - p0)) for q in pts]))
                e1 = {a: (v[:k + 1] if a == "out_tol" else v) for a, v in extra.items()}
                e2 = {a: (v[k:] if a == "out_tol" else v) for a, v in extra.items()}
                res = dp(pts[:k + 1], tol[:k + 1], **e1)[:-1] + dp(pts[k:], tol[k:], **e2)
            else:
                res = dp(pts, tol, fixed=co, **extra)
            cache[key] = with_grid_points(res) if grid else res
        res = cache[key]
        return res[::-1] if rev else res

    def snap(p, eps=0.05):
        """Points just beside a grid line onto it (no sliver faces along grid lines)."""
        q = list(p)
        for ax, org in ((0, x0), (1, y0)):
            g = org + round((q[ax] - org) / GRID) * GRID
            if abs(q[ax] - g) < eps:
                q[ax] = g
        return tuple(q)

    def patch_polygons(pid):
        S = cells_of[pid]
        out = collections.defaultdict(list)
        for (i, j), n in S.items():
            h = cz[n]
            for (di, dj), a, b in (((0, -1), (i, j), (i + 1, j)), ((1, 0), (i + 1, j), (i + 1, j + 1)),
                                   ((0, 1), (i + 1, j + 1), (i, j + 1)), ((-1, 0), (i, j + 1), (i, j))):
                nb = S.get((i + di, j + dj))
                if nb is not None and abs(cz[nb] - h) <= STEP:
                    continue
                o_ = other_patch(i + di, j + dj, pid, h)
                if o_ is None:   # "w": a wall or obstacle beside it, "d": a drop or open edge
                    lab = "w" if blocked(i + di, j + dj, h) else "d"
                else:
                    lab = (min(pid, o_), max(pid, o_))
                out[a].append((b, lab))
        rings = []
        while out:
            a = next(iter(out))
            ring, labels = [a], []
            cur, prev = a, None
            while True:
                opts_ = out[cur]
                if len(opts_) > 1 and prev is not None:
                    pd = prev

                    def turn(o_):
                        d = (o_[0][0] - cur[0], o_[0][1] - cur[1])
                        cr = pd[0] * d[1] - pd[1] * d[0]
                        dt = pd[0] * d[0] + pd[1] * d[1]
                        return -10.0 if (cr == 0 and dt < 0) else math.atan2(cr, dt)
                    opts_.sort(key=turn, reverse=True)
                nxt, lab = opts_.pop(0)
                if not opts_:
                    del out[cur]
                labels.append(lab)
                prev = (nxt[0] - cur[0], nxt[1] - cur[1])
                cur = nxt
                if cur == a:
                    break
                ring.append(cur)
            n = len(ring)
            drop = [lab == "d" for lab in labels]   # edge k runs from ring[k] to ring[k + 1]
            kind = ["o" if lab in ("w", "d") else lab for lab in labels]
            cuts = [k for k in range(n) if kind[k] != kind[k - 1]]
            raw_area = sum(ring[k][0] * ring[k - 1][1] - ring[k - 1][0] * ring[k][1] for k in range(n)) / -2 * CELL * CELL
            if not cuts and kind[0] == "o" and -SMALL_HOLE < raw_area < 0:
                rings.append(([(x0 + gi * CELL, y0 + gj * CELL) for gi, gj in ring], True))
                continue
            pts = []

            def chain_pts(chain, s, lab):
                if lab == "o":
                    return simplify(chain, pid, gridded(pid), [drop[(s + q) % n] for q in range(len(chain) - 1)])
                return simplify(chain, None, gridded(lab[0]) or gridded(lab[1]))
            if not cuts:
                k0 = min(range(n), key=lambda k: ring[k])
                chain = ring[k0:] + ring[:k0] + [ring[k0]]
                pts = chain_pts(chain, k0, kind[0])[:-1]
            else:
                for c in range(len(cuts)):
                    s, e = cuts[c], cuts[(c + 1) % len(cuts)]
                    chain = ring[s:e + 1] if e > s else ring[s:] + ring[:e + 1]
                    pts += chain_pts(chain, s, kind[s])[:-1]
            if len(pts) >= 3:
                rings.append(([(x0 + gi * CELL, y0 + gj * CELL) for gi, gj in pts],
                              all(k_ == "o" for k_ in kind)))
        shells, holes = [], []
        for r, all_wall in rings:
            r = [snap(p) for p in r]
            a = G.signed_area(r)
            if 0 < a < MIN_ISLAND:
                continue
            if a < 0 and -a < MIN_HOLE:
                c = list(shapely.Polygon(r).minimum_rotated_rectangle.exterior.coords)
                if max(math.dist(c[0], c[1]), math.dist(c[1], c[2])) < 2.0:
                    continue
            if a < 0 and all_wall and -a < SMALL_HOLE:
                hp = shapely.Polygon(r)
                mrr = hp.minimum_rotated_rectangle
                mc = list(mrr.exterior.coords)
                d1, d2 = math.dist(mc[0], mc[1]), math.dist(mc[1], mc[2])
                if max(d1, d2) > 3 * max(min(d1, d2), 0.1) or mrr.area < 1.6 * hp.area + 2.0:
                    simple = mrr
                elif hp.convex_hull.area < 1.6 * hp.area + 2.0:
                    simple = hp.convex_hull
                else:
                    simple = hp.simplify(TOL_MIN)
                c = list(simple.exterior.coords)[:-1]
                r = c if G.signed_area(c) < 0 else c[::-1]
            (shells if a > 0 else holes).append([snap(p) for p in r])
        shell_holes = [[] for _ in shells]
        sp = [shapely.Polygon(s) for s in shells]
        for hr in holes:
            pt = shapely.Polygon(hr).representative_point()
            best = None
            for k, s in enumerate(sp):
                if s.contains(pt) and (best is None or s.area < sp[best].area):
                    best = k
            if best is not None:
                shell_holes[best].append(hr)
        res, invalid = [], 0
        for s, hs in zip(shells, shell_holes):
            poly = shapely.Polygon(s, hs)
            if not poly.is_valid:
                invalid += 1
                if os.environ.get("AIDEBUG"):
                    print(f"   invalid outline of patch {pid}: {shapely.validation.explain_validity(poly)}")
                poly = shapely.make_valid(poly)
            res += [g for g in polygons_in(poly) if g.area > 1e-6]
        return res, invalid

    # ---- wall footprints from the props' bodies ----------------------------------------------------
    def band_slice(P, lo, hi):
        """2D outline of the part of a convex solid (corner points P) between heights lo and hi."""
        P = np.asarray(P, float)
        if P[:, 2].max() < lo or P[:, 2].min() > hi:
            return None
        pts = [p[:2] for p in P if lo <= p[2] <= hi]
        try:
            hull = ConvexHull(P)
            edges = {tuple(sorted((s[i], s[(i + 1) % 3]))) for s in hull.simplices for i in range(3)}
        except Exception:
            edges = {(i, j) for i in range(len(P)) for j in range(i + 1, len(P))}
        for i, j in edges:
            a, b = P[i], P[j]
            for z in (lo, hi):
                if (a[2] - z) * (b[2] - z) < 0:
                    t = (z - a[2]) / (b[2] - a[2])
                    pts.append((a + t * (b - a))[:2])
        if len(pts) < 2:
            return None
        g = shapely.MultiPoint(pts).convex_hull
        return g if g.area > 0.01 else g.buffer(0.05)

    footprint_cache = {}
    ground_cache = {}

    def is_ground(pid):
        """Terrain, or a flat prop floor at ground level (plates, thresholds)."""
        if pid not in ground_cache:
            if planes[pid] is None:
                ground_cache[pid] = True
            elif terr is None or math.hypot(planes[pid][0], planes[pid][1]) >= 0.1:
                ground_cache[pid] = False
            else:
                n = next(iter(cells_of[pid].values()))
                i, j = divmod(int(ck[n]), ny)
                ground_cache[pid] = abs(cz[n] - tz[i, j]) < STEP
        return ground_cache[pid]

    def wall_footprints():
        """Everything solid where a person stands on the ground (WALL_CLEAR added, corners kept)."""
        if "all" in footprint_cache:
            return footprint_cache["all"]
        # props whose floor joins the ground directly (stairs, ramps, steps) are not walls
        joins_ground = set()
        for pn, w in top_faces:
            if pn in joins_ground:
                continue
            p = face_patch(w)
            if p is not None and (is_ground(p) or any(is_ground(q) for q in adj[p])):
                joins_ground.add(pn)
        shapes_ = []
        for pn, (ob, body) in enumerate(use_parts):
            if pn in joins_ground:
                continue
            for kind, pts in body_parts.get(body, []):
                W = world(ob, pts)
                c = W[:, :2].mean(0)
                h = float(terr.height(np.array([c[0]]), np.array([c[1]]))[0]) if terr else W[:, 2].min()
                if kind == "face":
                    nrm = np.cross(W[1] - W[0], W[2] - W[0])
                    if np.linalg.norm(nrm) > 1e-9 and nrm[2] / np.linalg.norm(nrm) > TOP_NZ:
                        continue
                g = band_slice(W, h + CLEAR_LO, h + CLEAR_HI)
                if g is not None and not g.is_empty:
                    shapes_.append(g)
        F = shapely.union_all(shapes_) if shapes_ else shapely.Polygon()
        F = F.buffer(WALL_CLEAR, join_style="mitre", mitre_limit=2.0)
        footprint_cache["all"] = F
        print(f"wall footprints from {len(shapes_)} solid pieces")
        return F

    def walls_exact(pid, T):
        """Terrain outline T with its edges along walls moved onto the walls' exact footprints."""
        F = wall_footprints()
        if F.is_empty or T.is_empty:
            return T
        near = F.buffer(WALL_REACH, join_style="mitre")
        fill = overlay("intersection", raster_region(pid).buffer(WALL_REACH, join_style="mitre"), near)
        res = overlay("difference", overlay("union", T, fill), F)
        # beside walls, parts narrower than 2 * NOTCH (wedges in gates, gaps behind pillars) go
        opened = res.buffer(-NOTCH, join_style="mitre").buffer(NOTCH, join_style="mitre")
        res = overlay("union", overlay("difference", res, near),
                      overlay("intersection", overlay("intersection", opened, near), res))
        res = shapely.union_all([g for g in polygons_in(res) if g.area > MIN_ISLAND])
        return res.simplify(0.05, preserve_topology=True)

    # ---- prop floors from the props' geometry --------------------------------------------------------
    def raster_region(pid):
        """The columns of a patch as one polygon (rows of cells joined into boxes)."""
        rows = collections.defaultdict(list)
        for (i, j) in cells_of[pid]:
            rows[j].append(i)
        boxes_ = []
        for j, iss in rows.items():
            iss.sort()
            s = p_ = iss[0]
            for i in iss[1:] + [None]:
                if i is not None and i == p_ + 1:
                    p_ = i
                    continue
                boxes_.append(shapely.box(x0 + s * CELL, y0 + j * CELL, x0 + (p_ + 1) * CELL, y0 + (j + 1) * CELL))
                if i is not None:
                    s = p_ = i
        return shapely.union_all(boxes_)

    def face_patch(w):
        """The prop patch an upward face is the floor of (most of its points on that patch's columns)."""
        pts = np.concatenate([sample_triangle(w[0], w[k], w[k + 1], CELL) for k in range(1, len(w) - 1)])
        votes = collections.Counter()
        for p in pts:
            i, j = int((p[0] - x0) // CELL), int((p[1] - y0) // CELL)
            for m in bycell.get(i * ny + j, ()):
                if alive[m] and planes[patch[m]] is not None and abs(cz[m] - p[2]) <= GEO_DZ:
                    votes[int(patch[m])] += 1
        if not votes:
            return None
        p, c = votes.most_common(1)[0]
        return p if c >= GEO_VOTES * len(pts) else None

    geo_faces = collections.defaultdict(list)
    for pn, w in top_faces:
        poly2 = shapely.Polygon(w[:, :2])
        if not poly2.is_valid:
            poly2 = shapely.make_valid(poly2)
        if poly2.area < 0.05:
            continue
        p = face_patch(w)
        if p is not None:
            geo_faces[p].append(poly2)

    def geometric_polygon(pid):
        """Floor of a prop patch from its props' upward faces, cut to where the columns say it is
        walkable (headroom, reachable). None if the faces do not explain the patch."""
        if planes[pid] is None or pid not in geo_faces or os.environ.get("AINOGEO"):
            return None
        polys, _ = patch_polygons(pid)   # the straightened outline of the columns
        R = shapely.union_all(polys) if polys else raster_region(pid)
        Gp = shapely.union_all(geo_faces[pid]).buffer(0.02, join_style="mitre").buffer(-0.02, join_style="mitre")
        P = Gp.intersection(R.buffer(GEO_CLIP, join_style="mitre"))
        P = shapely.union_all([shapely.Polygon(g.exterior, [h for h in g.interiors if shapely.Polygon(h).area >= MIN_HOLE])
                               for g in polygons_in(P) if g.area > MIN_ISLAND])
        if P.is_empty:
            return None
        P = P.simplify(GEO_SIMPLIFY, preserve_topology=True)
        unexplained = R.difference(P.buffer(GEO_CLIP, join_style="mitre")).area
        if unexplained > GEO_UNEXPLAINED * R.area:
            return None
        return P

    def cross_cuts(P):
        """A narrow floor (walkway) cut straight across at each of its side points, so the pieces
        between the cuts are quads: the cut ends at a point of the other side if one is within
        CUT_SNAP, else at a new point there. Corners at the ends of a strip get no cut."""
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
                turn = math.degrees(math.atan2(d1[0] * d2[1] - d1[1] * d2[0], np.dot(d1, d2)))
                if turn > CUT_ANGLE:           # a convex corner (end of the strip): no cut
                    continue
                t = d1 + d2
                if np.hypot(*t) < 1e-6:
                    continue
                t = t / np.hypot(*t)
                nrm = np.array([-t[1], t[0]])   # into the area (it lies left of the outline)
                ray = shapely.LineString([v + nrm * 0.01, v + nrm * CUT_REACH])
                hit = ray.intersection(bnd)
                pts = [np.array(q.coords[0]) for q in shapely.get_parts(hit) if q.geom_type == "Point"] \
                    if not hit.is_empty else []
                if not pts:
                    stats["no hit"] += 1
                    continue
                w = min(pts, key=lambda q: np.hypot(*(q - v)))
                dd = np.hypot(*(all_pts - w).T)
                j = int(np.argmin(dd))
                u = all_pts[j] if dd[j] <= CUT_SNAP and np.hypot(*(all_pts[j] - v)) > 0.3 else w
                seg = shapely.LineString([v, u])
                if seg.length > 0.3 and P.buffer(1e-6).covers(seg):
                    cuts.append(seg)
                else:
                    stats["outside"] += 1
        stats["cuts"] += len(cuts)
        if not cuts:
            return [P]
        # no two cuts may cross: keep the shorter one
        cuts.sort(key=lambda s: s.length)
        kept = []
        for s in cuts:
            if all(not s.crosses(o) and s.distance(o) > 0.2 or s.touches(o) for o in kept):
                kept.append(s)
        stats["kept"] += len(kept)
        pieces = shapely.get_parts(shapely.polygonize(shapely.get_parts(shapely.union_all([bnd] + kept))))
        res = [g for g in pieces if g.area > 1e-4 and P.buffer(1e-3).contains(g.representative_point())]
        if abs(sum(g.area for g in res) - P.area) < 0.01 * P.area + 0.01:
            stats["pieces>4"] += sum(len(g.exterior.coords) - 1 > 4 or bool(g.interiors) for g in res)
            return res
        stats["failed"] += 1
        return [P]

    stats = collections.Counter()

    def with_points(P, pts, eps=0.01):
        """P with the given points that lie on its outline inserted as outline points."""
        if not len(pts):
            return P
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
                out += [q for _, q in sorted(ins)]
            return out
        return shapely.Polygon(ring(P.exterior.coords), [ring(h.coords) for h in P.interiors])

    # ---- meshing ----------------------------------------------------------------------------------
    mesh = G.Mesh()
    repaired = 0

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

    def add_piece(part, pid):
        ext = list(part.exterior.coords)[:-1]
        if not part.interiors:
            ext = strip_collinear_2d(list(part.exterior.coords)[:-1])
        if not part.interiors and len(ext) <= 4 and G.is_convex(ext):
            cands = [ext]
        else:
            try:
                tri = shapely.constrained_delaunay_triangles(part)
            except shapely.errors.GEOSException:   # degenerate outline: cleaned up once more
                part = shapely.set_precision(part.buffer(0), 1e-3)
                try:
                    tri = shapely.constrained_delaunay_triangles(part)
                except shapely.errors.GEOSException:
                    stats["untriangulated"] += 1
                    return
            tris = [list(t.exterior.coords)[:-1] for t in tri.geoms if t.area > 1e-6]
            ids = [[mesh.vertex(p[0], p[1], surface_z(pid, p[0], p[1]) + OFFSET) for p in t] for t in tris]
            for f in G.quad_faces(mesh, ids):
                mesh.add_face(f)
            return
        for f in cands:
            mesh.add_face([mesh.vertex(p[0], p[1], surface_z(pid, p[0], p[1]) + OFFSET) for p in f])

    # neighbouring patches (columns side by side within a step)
    adj = collections.defaultdict(set)
    adj_at = {}
    for n in np.nonzero(alive)[0]:
        for m in neighbours(n, alive):
            if patch[m] != patch[n]:
                adj[int(patch[n])].add(int(patch[m]))
                adj_at.setdefault((int(patch[n]), int(patch[m])), xy(n))
    if os.environ.get("AIDEBUG"):
        print("   patches meet at:", {k: tuple(round(c, 1) for c in v) for k, v in adj_at.items() if k[0] < k[1]})
    shapes, from_geometry = {}, set()
    for pid in pids:
        gp = geometric_polygon(pid)
        if gp is not None:
            shapes[pid] = gp
            from_geometry.add(pid)
            if os.environ.get("AIDEBUG"):
                print(f"   patch {pid}: {len(cells_of[pid])} columns ({len(cells_of[pid]) * CELL * CELL:.0f} m2), "
                      f"from geometry {gp.area:.0f} m2, neighbours {sorted(adj[pid])}")
            continue
        polys, invalid = patch_polygons(pid)
        repaired += invalid
        shapes[pid] = shapely.union_all(polys) if polys else shapely.Polygon()
        if not os.environ.get("AINOWALLS") and not shapes[pid].is_empty and is_ground(pid):
            shapes[pid] = walls_exact(pid, shapes[pid])   # edges along walls from the walls' bodies
        if os.environ.get("AIDEBUG"):
            print(f"   patch {pid}: {len(cells_of[pid])} columns, {len(polys)} polygons, "
                  f"area {sum(p.area for p in polys):.0f}, invalid {invalid}")

    def local_plane(pid, geom):
        """The patch's plane, or for terrain a plane fitted to it over geom."""
        if planes[pid] is not None:
            return np.asarray(planes[pid], float)
        bx0, by0, bx1, by1 = geom.bounds
        gx_, gy_ = np.meshgrid(np.linspace(bx0, bx1, 5), np.linspace(by0, by1, 5))
        zz = np.array([surface_z(pid, a, b) for a, b in zip(gx_.ravel(), gy_.ravel())])
        A_ = np.c_[gx_.ravel(), gy_.ravel(), np.ones(gx_.size)]
        return np.linalg.lstsq(A_, zz, rcond=None)[0]

    def close_heights(pa, pb, geom):
        """The part of geom where patches pa and pb lie within a step of each other (exact for
        planes, terrain fitted by a plane over each piece)."""
        keep_ = []
        for g in polygons_in(geom):
            if g.area < 1e-4:
                continue
            d = local_plane(pa, g) - local_plane(pb, g)    # height difference = d . (x, y, 1)
            ln = math.hypot(d[0], d[1])
            if ln < 1e-6:
                if abs(d[2]) <= STEP:
                    keep_.append(g)
                continue
            nrm = np.array([d[0], d[1]]) / ln
            tng = np.array([-nrm[1], nrm[0]])
            c = np.array(g.centroid.coords[0])
            big = 2 * math.dist(g.bounds[:2], g.bounds[2:]) + 10
            # strip -STEP <= d . (x, y, 1) <= STEP: n . p between (-STEP - d2) / ln and (STEP - d2) / ln
            lo_, hi_ = (-STEP - d[2]) / ln, (STEP - d[2]) / ln
            base = c - nrm * np.dot(nrm, c)
            quad = [base + nrm * lo_ - tng * big, base + nrm * lo_ + tng * big,
                    base + nrm * hi_ + tng * big, base + nrm * hi_ - tng * big]
            part = g.intersection(shapely.Polygon(quad))
            if not part.is_empty:
                keep_.append(part)
        return shapely.union_all(keep_) if keep_ else shapely.Polygon()

    # borders between patches: geometric floors first, then the other prop floors, then terrain;
    # each later patch gives way to the earlier ones and fills small gaps up to them
    order = sorted(pids, key=lambda p: (p not in from_geometry, planes[p] is None, -len(cells_of[p])))
    done = []
    for pid in order:
        S = shapes[pid]
        for q in done:
            if q not in adj[pid] or S.is_empty:
                continue
            A = shapes[q]
            both = overlay("union", S, A)
            gap = overlay("difference", both.buffer(GEO_GAP, join_style="mitre").buffer(-GEO_GAP, join_style="mitre"), both)
            gap = shapely.union_all([g for g in polygons_in(gap) if g.intersects(S.buffer(1e-3)) and g.intersects(A.buffer(1e-3))]) \
                if not gap.is_empty else gap
            if not gap.is_empty:
                S = overlay("union", S, close_heights(pid, q, gap))
            S = overlay("difference", S, close_heights(pid, q, overlay("intersection", S, A)))
        S = shapely.union_all([g for g in polygons_in(S) if g.area > 0.05])
        if os.environ.get("AIDEBUG"):
            print(f"   patch {pid} after the borders: {shapes[pid].area:.0f} -> {S.area:.0f} m2")
        shapes[pid] = S
        done.append(pid)
    print(f"{len(from_geometry)} prop floors taken from their geometry, "
          f"{sum(planes[p] is not None for p in pids) - len(from_geometry)} from the columns")

    # siege ladder ends next to a floor outline become points of that outline (the ladder then
    # attaches to that piece of outline instead of cutting through the floor)
    ladder_ends = []
    for ends in ramps:
        snapped = []
        for pair in ends:
            m_ = (pair[0] + pair[1]) / 2
            best = None
            for pid in pids:
                S = shapes[pid]
                if S.is_empty or abs(surface_z(pid, m_[0], m_[1]) - m_[2]) > 2.0:
                    continue
                d = S.boundary.distance(shapely.Point(m_[:2]))
                if d <= LADDER_SNAP and (best is None or d < best[0]):
                    best = (d, pid)
            if best is None:
                snapped.append(pair)
                continue
            pid = best[1]
            bnd = shapes[pid].boundary
            pts = [bnd.interpolate(bnd.project(shapely.Point(p[:2]))) for p in pair]
            if pts[0].distance(pts[1]) < 0.3:
                snapped.append(pair)
                continue
            arr = np.array([[q.x, q.y] for q in pts])
            shapes[pid] = shapely.MultiPolygon([with_points(g, arr) for g in polygons_in(shapes[pid])])
            snapped.append([np.array([q.x, q.y, surface_z(pid, q.x, q.y) + OFFSET]) for q in pts])
        ladder_ends.append(snapped)

    for pid in pids:
        polys = polygons_in(shapes[pid])
        if pid in from_geometry:
            # prop floors: walkways cut across, wide floors cut by a 6 m grid turned to the prop;
            # the points where neighbouring floors (stairs) meet them are outline points first
            nb_pts = [c for q in adj[pid] for g in polygons_in(shapes[q])
                      for r in [g.exterior] + list(g.interiors) for c in r.coords]
            nb_pts = np.array(nb_pts) if nb_pts else np.zeros((0, 2))

            for poly in polys:
                if planes[pid] is not None and (poly.area <= BIG_PATCH or not gridded(pid)):
                    for part in cross_cuts(shapely.geometry.polygon.orient(poly, 1.0)):
                        add_piece(part, pid)
                    continue
                wide = poly.buffer(-GRID / 2, join_style="mitre").buffer(GRID / 2, join_style="mitre")
                narrow = overlay("difference", poly, wide.buffer(0.05, join_style="mitre")) if not wide.is_empty else poly
                if not wide.is_empty and not narrow.is_empty:
                    for npoly in polygons_in(narrow):
                        if npoly.area > MIN_ISLAND:
                            for part in cross_cuts(shapely.geometry.polygon.orient(npoly, 1.0)):
                                add_piece(part, pid)
                    poly = overlay("intersection", poly, wide.buffer(0.05, join_style="mitre"))
                for g in polygons_in(poly):
                    bx0, by0, bx1, by1 = g.bounds
                    a0, a1 = int(math.floor((bx0 - x0) / GRID)), int(math.ceil((bx1 - x0) / GRID))
                    b0, b1 = int(math.floor((by0 - y0) / GRID)), int(math.ceil((by1 - y0) / GRID))
                    boxes_ = [shapely.box(x0 + a * GRID, y0 + b * GRID, x0 + (a + 1) * GRID, y0 + (b + 1) * GRID)
                            for a in range(a0, a1) for b in range(b0, b1)]
                    for piece in shapely.intersection(g, boxes_):
                        for part in polygons_in(piece):
                            if part.area > 1e-4:
                                add_piece(part, pid)
            continue
        for poly in polys:
            if planes[pid] is not None and (poly.area <= BIG_PATCH or not gridded(pid)):
                add_piece(poly, pid)
                continue
            bx0, by0, bx1, by1 = poly.bounds
            a0, a1 = int(math.floor((bx0 - x0) / GRID)), int(math.ceil((bx1 - x0) / GRID))
            b0, b1 = int(math.floor((by0 - y0) / GRID)), int(math.ceil((by1 - y0) / GRID))
            boxes_ = [shapely.box(x0 + a * GRID, y0 + b * GRID, x0 + (a + 1) * GRID, y0 + (b + 1) * GRID)
                      for a in range(a0, a1) for b in range(b0, b1)]
            for piece in shapely.intersection(poly, boxes_):
                for part in getattr(piece, "geoms", [piece]):
                    if part.geom_type == "Polygon" and part.area > 1e-4:
                        add_piece(part, pid)
    if os.environ.get("AIDEBUG"):
        print(f"   cuts across walkways: {dict(stats)}")
    tfix = mesh.fix_t_junctions()
    print(f"meshed: {len(mesh.verts)} vertices, {len(mesh.faces)} faces ({repaired} outlines repaired, "
          f"{tfix} edges split at a vertex of the neighbouring piece)")

    # ---- siege ladders ----------------------------------------------------------------------------
    ladder_faces = []
    unattached = 0
    for bottom, top in ladder_ends:
        # top first: a ladder whose top leads nowhere is left out (a dead end for the AI)
        top_ids = mesh.border_pair(top[0], top[1]) or mesh.attach_edge(top[0], top[1])
        bot_ids = (mesh.border_pair(bottom[0], bottom[1]) or mesh.attach_edge(bottom[0], bottom[1])) if top_ids else None
        if top_ids is None or bot_ids is None:
            unattached += 1
            m_ = np.mean(top if top_ids is None else bottom, axis=0)
            print(f"WARNING: ladder at ({m_[0]:.1f}, {m_[1]:.1f}): its {'top' if top_ids is None else 'bottom'} "
                  f"end at height {m_[2]:.1f} has no walkable surface; ladder left out")
            continue
        (b0_, b1_), (t0_, t1_) = bot_ids, top_ids
        if not G.is_convex(mesh.P([b0_, b1_, t1_, t0_])[:, :2], 1e-6):   # top ends crossed over
            t0_, t1_ = t1_, t0_
        if os.environ.get("AIDEBUG"):
            print(f"   ladder: bottom {np.round([mesh.verts[b0_], mesh.verts[b1_]], 2).tolist()}, "
                  f"top {np.round([mesh.verts[t0_], mesh.verts[t1_]], 2).tolist()}")
        mesh.add_face([b0_, b1_, t1_, t0_])
        ladder_faces.append(frozenset(tuple(np.round(mesh.verts[v], 2)) for v in (b0_, b1_, t0_, t1_)))
    if ramps:
        print(f"{len(ramps) - unattached} of {len(ramps)} ladders attached")

    # ---- cleanup ----------------------------------------------------------------------------------
    mesh.compact()

    def is_ladder(f):
        return frozenset(tuple(np.round(mesh.verts[v], 2)) for v in f) in ladder_faces
    lad_v = {v for f in mesh.faces if is_ladder(f) for v in f}
    def stage(name):
        if os.environ.get("AIDEBUG"):
            mesh.faces = mesh.live()
            cc = [tuple(np.round(mesh.P(f).mean(0)[:2], 1)) for f in mesh.faces if not G.is_convex(mesh.P(f)[:, :2], 1e-6)]
            print(f"   after {name}: T-junctions at {[tuple(np.round(p[:2], 1)) for p in mesh.t_junctions()]}, "
                  f"concave faces at {cc}")
    stage("meshing")
    w = mesh.weld_close(WELD, keep=lad_v)
    stage("weld")
    c = mesh.drop_collinear()
    stage("collinear")

    # walkable floors per column, to check that changed faces still lie on them
    al = np.nonzero(alive)[0]
    ai, aj = ck[al] // ny, ck[al] % ny
    o = np.lexsort((cz[al], ck[al]))
    al, ai, aj = al[o], ai[o], aj[o]
    idx = np.arange(len(al))
    is_first = np.r_[True, ck[al][1:] != ck[al][:-1]]
    rank = idx - np.maximum.accumulate(np.where(is_first, idx, 0))
    floor_h = np.full((nx, ny, int(rank.max()) + 1), np.inf)
    floor_h[ai, aj, rank] = cz[al]

    def floor_mask(pts, dz=COVER_DZ):
        """Per point: a walkable floor within COVER_SLACK (horizontally) and dz (height)."""
        ok = np.zeros(len(pts), bool)
        for dx, dy in ((0, 0), (COVER_SLACK, COVER_SLACK), (COVER_SLACK, -COVER_SLACK),
                       (-COVER_SLACK, COVER_SLACK), (-COVER_SLACK, -COVER_SLACK)):
            i = np.floor((pts[:, 0] + dx - x0) / CELL).astype(int)
            j = np.floor((pts[:, 1] + dy - y0) / CELL).astype(int)
            v = (i >= 0) & (i < nx) & (j >= 0) & (j < ny) & ~ok
            d = np.abs(floor_h[i[v], j[v]] + OFFSET - pts[v, 2:3]).min(axis=1)
            ok[np.nonzero(v)[0][d <= dz]] = True
            if ok.all():
                break
        return ok

    def on_floor(pts):
        return bool(floor_mask(pts).all())

    def in_air(pts):
        """Per point: no walkable floor within 1 m in height and nothing solid where a person would
        stand (an edge over a drop or over nothing)."""
        res = ~floor_mask(pts, 1.0)
        for k in np.nonzero(res)[0]:
            i = int(np.floor((pts[k, 0] - x0) / CELL))
            j = int(np.floor((pts[k, 1] - y0) / CELL))
            h = pts[k, 2] - OFFSET
            if any(blocked(i + di, j + dj, h - 0.3) for di in (-1, 0, 1) for dj in (-1, 0, 1)):
                res[k] = False
        return res

    def faces_on_floor(Ps):
        for P in Ps:
            pts = np.concatenate([sample_triangle(P[0], P[k], P[k + 1], 0.4) for k in range(1, len(P) - 1)])
            if not on_floor(pts):
                return False
        return True
    Vg = np.array(mesh.verts)
    rx, ry = (Vg[:, 0] - x0) / GRID, (Vg[:, 1] - y0) / GRID
    grid_v = set(np.nonzero((np.abs(rx - np.round(rx)) * GRID < 1e-3) | (np.abs(ry - np.round(ry)) * GRID < 1e-3))[0].tolist())
    crossing = set(np.nonzero((np.abs(rx - np.round(rx)) * GRID < 1e-3) & (np.abs(ry - np.round(ry)) * GRID < 1e-3))[0].tolist())
    cv = mesh.collapse(faces_on_floor, keep=lad_v, max_len=COLLAPSE, border_tol=BORDER_TOL, on_line=grid_v,
                       bend_from=crossing, bend_len=BEND)
    stage("collapse")
    while True:
        dc = mesh.drop_collinear()
        c += dc
        if not dc:
            break
    stage("collinear 2")
    Vg = np.array(mesh.verts)
    rx, ry = (Vg[:, 0] - x0) / GRID, (Vg[:, 1] - y0) / GRID
    grid_v = set(np.nonzero((np.abs(rx - np.round(rx)) * GRID < 1e-3) | (np.abs(ry - np.round(ry)) * GRID < 1e-3))[0].tolist())
    cj = mesh.cleanup_collinear_junctions(faces_on_floor, keep=lad_v, grid=grid_v)
    stage("mid-wall points")
    fl_ = mesh.improve_angles(faces_on_floor, keep=lad_v)
    stage("flips")
    mp = mesh.merge_pairs()
    stage("pairs")
    mesh.split_long(MAX_EDGE, keep=lad_v)
    mesh.fix_t_junctions(keep=lad_v)
    stage("long quads")
    mesh.compact()
    print(f"cleanup: {w} faces changed by merging close vertices, {cv} vertices merged into a neighbour, "
          f"{c} points on straight lines removed, {cj} mid-wall points removed, {fl_} diagonals flipped, "
          f"{mp} triangle pairs joined into quads")

    # ---- checks -----------------------------------------------------------------------------------
    errors, marks = [], []
    V = np.array(mesh.verts)
    # slivers at the edge of the mesh (below MIN_FACE, with an open edge) connect nothing: removed
    for _ in range(3):
        use_ = mesh.edge_use()
        sliver = {k for k, f in enumerate(mesh.faces) if not is_ladder(f)
                  and abs(G.signed_area(V[f][:, :2])) < MIN_FACE
                  and any(use_[(min(f[e], f[e - 1]), max(f[e], f[e - 1]))] == 1 for e in range(len(f)))}
        if not sliver:
            break
        mesh.faces = [f for k, f in enumerate(mesh.faces) if k not in sliver]
    ladder_set = {k for k, f in enumerate(mesh.faces) if is_ladder(f)}
    if os.environ.get("AIDEBUG"):
        print(f"   {len(ladder_set)} ladder faces before the checks")
    off = []
    for k, f in enumerate(mesh.faces):
        if k in ladder_set:
            continue
        P = V[f]
        for pt in [P.mean(0)] + [(P[e] + P.mean(0)) / 2 for e in range(len(P))]:
            i, j = math.floor((pt[0] - x0) / CELL), math.floor((pt[1] - y0) / CELL)
            hs = [cz[m] for di in (-1, 0, 1) for dj in (-1, 0, 1)
                  for m in bycell.get((i + di) * ny + j + dj, ()) if alive[m]]
            if not hs or min(abs(h + OFFSET - pt[2]) for h in hs) > 1.0:
                off.append(k)
                break
    if off:
        drop = set(off)
        print(f"{len(off)} faces not lying on a surface removed")
        mesh.faces = [f for k, f in enumerate(mesh.faces) if k not in drop]
    # pieces not connected to the main mesh are useless to the AI: removed, larger ones reported
    faces, parts = mesh.parts()
    V = np.array(mesh.verts)
    drop = {k for g in parts[1:] for k in g} if not os.environ.get("AIKEEP") else set()
    small = [g for g in parts[1:] if len(g) < MIN_PART]
    if small:
        print(f"{sum(len(g) for g in small)} faces in {len(small)} tiny separate pieces removed"
              + (" at " + ", ".join(f"({V[faces[g[0]]][:, 0].mean():.1f}, {V[faces[g[0]]][:, 1].mean():.1f})" for g in small)
                 if os.environ.get("AIDEBUG") else ""))
    for g in parts[1:]:
        if len(g) >= MIN_PART:
            P = V[[v for k in g for v in faces[k]]]
            print(f"WARNING: separate area of {len(g)} faces around ({P[:, 0].mean():.1f}, {P[:, 1].mean():.1f}, "
                  f"{P[:, 2].mean():.1f}) removed (not reachable from the main area; missing stairs or ladder?)")
            marks.append(P.mean(0))
    mesh.faces = [f for k, f in enumerate(faces) if k not in drop]
    mesh.compact()
    V = np.array(mesh.verts)
    faces, parts = mesh.parts()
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
    # borders in the air: open edges that do not lie over a walkable floor (ladders excepted)
    ladder_e = {(min(f[k], f[k - 1]), max(f[k], f[k - 1])) for f in mesh.faces if is_ladder(f) for k in range(len(f))}
    air, air_marks, total = 0.0, [], 0.0
    for (a, b), cnt in mesh.edge_use().items():
        if cnt != 1 or (a, b) in ladder_e:
            continue
        ln = float(np.hypot(*(V[b] - V[a])[:2]))
        total += ln
        k = max(2, int(math.ceil(ln / 0.25)))
        pts = V[a] + np.linspace(0, 1, k + 1)[:, None] * (V[b] - V[a])
        bad = in_air(pts)
        if bad.any():
            air += ln * sum(bad) / len(bad)
            air_marks.append(pts[int(np.argmax(bad))])
    print(f"open borders: {total:.0f} m, {air:.1f} m of it not over a walkable floor"
          f"{' (e.g. at ' + ', '.join(f'({p[0]:.1f}, {p[1]:.1f})' for p in air_marks[:4]) + ')' if air_marks else ''}")
    # face quality (warnings): slivers and points in the middle of a straight border with an inner
    # edge ending there
    lad_ids = {k for k, f in enumerate(mesh.faces) if is_ladder(f)}
    steep = {k for k, f in enumerate(mesh.faces) if V[f][:, 2].max() - V[f][:, 2].min() > 2.0}   # stairs
    thin = [V[f].mean(0) for k, f in enumerate(mesh.faces)
            if k not in lad_ids and k not in steep and G.min_angle(V[f]) < G.MIN_ANGLE]
    use_ = mesh.edge_use()
    nbs = collections.defaultdict(set)
    for (a, b) in use_:
        nbs[a].add(b)
        nbs[b].add(a)
    def on_grid_line(p):
        return any(abs((p[ax] - org) / GRID - round((p[ax] - org) / GRID)) * GRID < 1e-3 for ax, org in ((0, x0), (1, y0)))
    midwall, gridhits = [], 0
    for v, ns in nbs.items():
        bn = [w for w in ns if use_[(min(v, w), max(v, w))] == 1]
        if len(bn) == 2 and len(ns) > 2 and G.turn_angle(V[bn[0]], V[v], V[bn[1]]) < 180 - 155:
            if on_grid_line(V[v]):
                gridhits += 1     # a 6 m grid line meets the outline here (wanted)
            else:
                midwall.append(V[v])
    print(f"face quality: {len(thin)} faces with an angle under {G.MIN_ANGLE:.0f} degrees"
          f"{' (e.g. at ' + ', '.join(f'({p[0]:.1f}, {p[1]:.1f})' for p in thin[:4]) + ')' if thin else ''}; "
          f"{len(midwall)} points in the middle of a straight border with an inner edge"
          f"{' (e.g. at ' + ', '.join(f'({p[0]:.1f}, {p[1]:.1f})' for p in midwall[:4]) + ')' if midwall else ''}"
          f" (plus {gridhits} where a grid line meets the border)")
    marks += thin[:4] + midwall[:2]
    areas = [abs(G.signed_area(V[f][:, :2])) for f in mesh.faces]
    nq = sum(len(f) == 4 for f in mesh.faces)
    print(f"faces: {nq} quads, {len(mesh.faces) - nq} triangles; under 0.5 m2: {sum(a < 0.5 for a in areas)}, "
          f"under 2 m2: {sum(a < 2 for a in areas)}")
    ladder_idx = [k for k, f in enumerate(mesh.faces) if is_ladder(f)]
    return {"mesh": mesh, "errors": errors, "marks": marks, "old_faces": old_faces, "ladder_faces": ladder_idx,
            "in_air": in_air}


if __name__ == "__main__":
    sys.exit(main())
