"""Mesh part of both AI mesh builders (sco_aibuild.py, sco_aivec.py): vertices with welding, convex
faces of 3 or 4 vertices, inserting edges for ladders, cleanup, quality checks and a top-down preview."""
import collections
import math
import os
import sys

import numpy as np
from scipy.spatial import cKDTree

MAP_ICONS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "map_icons")
if MAP_ICONS not in sys.path:
    sys.path.insert(1, MAP_ICONS)   # render.png for the previews

STEP = 0.6  # vertices closer in height than this can be one vertex (the builders' step height)


def signed_area(P):
    P = np.asarray(P, float)
    return float(np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1]) / 2)


def is_convex(P, eps=1e-9):
    P = np.asarray(P, float)
    n = len(P)
    sgn = 0
    for k in range(n):
        a, b, c = P[k], P[(k + 1) % n], P[(k + 2) % n]
        cr = (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0])
        if abs(cr) < eps:
            continue
        s = 1 if cr > 0 else -1
        if sgn and s != sgn:
            return False
        sgn = s
    return True


def corner_angles(P):
    """Interior angles (degrees, 2D) of a polygon given in counter-clockwise order."""
    P = np.asarray(P, float)[:, :2]
    n = len(P)
    res = []
    for k in range(n):
        u, w = P[k - 1] - P[k], P[(k + 1) % n] - P[k]
        lu, lw = np.hypot(*u), np.hypot(*w)
        if lu < 1e-9 or lw < 1e-9:
            res.append(0.0)
            continue
        res.append(math.degrees(math.acos(float(np.clip(np.dot(u, w) / (lu * lw), -1, 1)))))
    return res


def min_angle(P):
    return min(corner_angles(P))


def turn_angle(A, v, B):
    """How much the path A -> v -> B turns at v (degrees, 0 = straight)."""
    d1, d2 = np.asarray(v, float)[:2] - np.asarray(A, float)[:2], np.asarray(B, float)[:2] - np.asarray(v, float)[:2]
    l1, l2 = np.hypot(*d1), np.hypot(*d2)
    if l1 < 1e-9 or l2 < 1e-9:
        return 180.0
    return math.degrees(math.acos(float(np.clip(np.dot(d1, d2) / (l1 * l2), -1, 1))))


MIN_ANGLE = 25.0   # smallest wanted angle in a face
NEEDLE = 12.0      # faces with a smaller angle may shrink away in the cleanup


class Mesh:
    def __init__(self):
        self.verts = []          # [x, y, z]
        self.faces = []          # counter-clockwise lists of vertex ids; None = deleted
        self._hash = collections.defaultdict(list)

    def copy(self):
        m = Mesh()
        m.verts = [list(v) for v in self.verts]
        m.faces = [None if f is None else list(f) for f in self.faces]
        for k, v in self._hash.items():
            m._hash[k] = list(v)
        return m

    # ---- vertices -----------------------------------------------------------------------------
    def vertex(self, x, y, z, weld=1e-3):
        """Existing vertex at (x, y) within weld and STEP in height, else a new one."""
        hx, hy = int(math.floor(x / 0.01)), int(math.floor(y / 0.01))
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for v in self._hash.get((hx + dx, hy + dy), ()):
                    p = self.verts[v]
                    if abs(p[0] - x) <= weld and abs(p[1] - y) <= weld and abs(p[2] - z) <= STEP:
                        return v
        self.verts.append([float(x), float(y), float(z)])
        self._hash[(hx, hy)].append(len(self.verts) - 1)
        return len(self.verts) - 1

    def new_vertex(self, p):
        self.verts.append([float(p[0]), float(p[1]), float(p[2])])
        hx, hy = int(math.floor(p[0] / 0.01)), int(math.floor(p[1] / 0.01))
        self._hash[(hx, hy)].append(len(self.verts) - 1)
        return len(self.verts) - 1

    def P(self, ring):
        return np.array([self.verts[v] for v in ring])

    def add_face(self, ring):
        ring = [v for k, v in enumerate(ring) if v != ring[k - 1]]
        if len(ring) < 3:
            return
        a = signed_area(self.P(ring)[:, :2])
        if abs(a) < 1e-6:
            return
        self.faces.append(ring if a > 0 else ring[::-1])

    def live(self):
        return [f for f in self.faces if f is not None]

    # ---- triangulation helpers ----------------------------------------------------------------
    def fan(self, ring):
        """Triangles of a convex polygon that may have collinear vertices; keeps every outline edge."""
        ring = list(ring)
        n = len(ring)
        if n <= 3:
            return [ring] if n == 3 and signed_area(self.P(ring)[:, :2]) > 1e-6 else []
        best = None
        for c in range(n):
            tris = [[ring[c], ring[(c + k) % n], ring[(c + k + 1) % n]] for k in range(1, n - 1)]
            if all(signed_area(self.P(t)[:, :2]) > 1e-6 for t in tris):
                q = min(min_angle(self.P(t)) for t in tris)
                if best is None or q > best[0]:
                    best = (q, tris)
        if best is not None:
            return best[1]
        # Multiple sides have collinear vertices: split along a valid chord with non-zero area on both sides
        for i in range(n):
            for j in range(i + 2, n):
                if i == 0 and j == n - 1:
                    continue
                A_ = ring[i:j + 1]
                B_ = ring[j:] + ring[:i + 1]
                if signed_area(self.P(A_)[:, :2]) > 1e-6 and signed_area(self.P(B_)[:, :2]) > 1e-6:
                    return self.fan(A_) + self.fan(B_)
        return []

    def to_quads(self, ring):
        """A convex polygon as quads and triangles (pairs of fan triangles merged where convex)."""
        tris = self.fan(ring)
        return pair_triangles(self, tris)

    # ---- edge insertion (ladders) -------------------------------------------------------------
    def faces_with_edge(self, a, b):
        res = []
        for k, f in enumerate(self.faces):
            if f is None or a not in f or b not in f:
                continue
            i, j = f.index(a), f.index(b)
            if abs(i - j) in (1, len(f) - 1):
                res.append(k)
        return res

    def face_z(self, f, p):
        P = self.P(f)
        w = 1 / (np.hypot(*(P[:, :2] - p[:2]).T) + 1e-3)
        return float(np.sum(w * P[:, 2]) / w.sum())

    def point_in(self, f, p):
        n = len(f)
        for k in range(n):
            a, b = self.verts[f[k]], self.verts[f[(k + 1) % n]]
            if (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0]) < -1e-6:
                return False
        return True

    def _insert(self, k, a, b, ids):
        """Put vertices ids (ordered from a to b) into edge a-b of face k and split it into pieces."""
        f = self.faces[k]
        i, j = f.index(a), f.index(b)
        seq = ids
        if (i + 1) % len(f) != j:
            i, j = j, i
            seq = ids[::-1]
        ring = f[:i + 1] + seq + f[i + 1:] if j != 0 else f + seq
        self.faces[k] = None
        for t in self.to_quads(ring):
            self.add_face(t)

    def split_edge(self, a, b, ids, skip=None):
        for k in self.faces_with_edge(a, b):
            if k != skip:
                self._insert(k, a, b, ids)

    def border_pair(self, p, q, reach=0.3, max_dz=2.0):
        """Two vertices joined by an open edge lying at p and q (within reach), or None."""
        p, q = np.asarray(p, float), np.asarray(q, float)
        best = None
        for (a, b), c in self.edge_use().items():
            if c != 1:
                continue
            A, B = np.array(self.verts[a]), np.array(self.verts[b])
            for x, y, X, Y in ((a, b, A, B), (b, a, B, A)):
                dp_, dq_ = np.hypot(*(X - p)[:2]), np.hypot(*(Y - q)[:2])
                if dp_ <= reach and dq_ <= reach and abs(X[2] - p[2]) <= max_dz and abs(Y[2] - q[2]) <= max_dz:
                    if best is None or dp_ + dq_ < best[0]:
                        best = (dp_ + dq_, x, y)
        return None if best is None else best[1:]

    def attach_edge(self, p, q, max_dz=2.0, reach=3.0):
        """Vertices (vp, vq) joined by an edge, at the places of p and q (3D points)."""
        p, q = np.asarray(p, float), np.asarray(q, float)
        m = (p + q) / 2
        cand = [k for k, f in enumerate(self.faces) if f is not None and self.point_in(f, m)
                and abs(self.face_z(f, m) - m[2]) < max_dz]
        if cand:
            k = min(cand, key=lambda k: abs(self.face_z(self.faces[k], m) - m[2]))
            f = self.faces[k]
            d = (q - p)[:2]
            d = d / max(np.hypot(*d), 1e-9)
            hits = []
            n = len(f)
            for e in range(n):
                A, B = np.array(self.verts[f[e]]), np.array(self.verts[f[(e + 1) % n]])
                ab = (B - A)[:2]
                den = d[0] * ab[1] - d[1] * ab[0]
                if abs(den) < 1e-9:
                    continue
                w = (A - p)[:2]
                t = (w[0] * ab[1] - w[1] * ab[0]) / den
                s = (w[0] * d[1] - w[1] * d[0]) / den
                if -1e-9 <= s <= 1 + 1e-9:
                    hits.append((t, e, s))
            if len(hits) >= 2:
                hits.sort()
                (t1, e1, s1), (t2, e2, s2) = hits[0], hits[-1]
                L = np.hypot(*(q - p)[:2])
                tp, tq = min(max(0.0, t1 + 0.05), t2 - 0.1), min(max(L, t1 + 0.1), t2 - 0.05)
                if tq - tp > 0.05 and e1 != e2:
                    ins = {}

                    def on_edge(e, s):
                        a, b = f[e], f[(e + 1) % n]
                        if s < 0.02:
                            return a
                        if s > 0.98:
                            return b
                        v = self.new_vertex(np.array(self.verts[a]) + s * (np.array(self.verts[b]) - np.array(self.verts[a])))
                        self.split_edge(a, b, [v], skip=k)
                        ins[e] = v
                        return v
                    c1, c2 = on_edge(e1, s1), on_edge(e2, s2)
                    ring = []
                    for e in range(n):
                        ring.append(f[e])
                        if e in ins:
                            ring.append(ins[e])
                    if c1 != c2:
                        pp = np.array([*(p[:2] + d * tp), 0.0]); pp[2] = self.face_z(ring, pp)
                        qq = np.array([*(p[:2] + d * tq), 0.0]); qq[2] = self.face_z(ring, qq)
                        vp, vq = self.new_vertex(pp), self.new_vertex(qq)
                        i1, i2 = ring.index(c1), ring.index(c2)
                        A_ = (ring[i1:i2 + 1] if i1 < i2 else ring[i1:] + ring[:i2 + 1]) + [vq, vp]
                        B_ = (ring[i2:i1 + 1] if i2 < i1 else ring[i2:] + ring[:i1 + 1]) + [vp, vq]
                        self.faces[k] = None
                        for t in self.to_quads(A_) + self.to_quads(B_):
                            self.add_face(t)
                        return vp, vq
        # no face under it: nearest open edge
        best = None
        for (a, b), c in self.edge_use().items():
            if c != 1:
                continue
            A, B = np.array(self.verts[a]), np.array(self.verts[b])
            if abs((A[2] + B[2]) / 2 - m[2]) > max_dz:
                continue
            ab = (B - A)[:2]
            ll = float(np.dot(ab, ab))
            if ll < 0.04:
                continue
            t = np.clip(np.dot((m - A)[:2], ab) / ll, 0, 1)
            dist = np.hypot(*(A[:2] + t * ab - m[:2]))
            if dist < reach and (best is None or dist < best[0]):
                best = (dist, a, b)
        if best is None:
            return None
        _, a, b = best
        A, B = np.array(self.verts[a]), np.array(self.verts[b])
        ab = B - A
        ll = float(np.dot(ab[:2], ab[:2]))
        tp = float(np.clip(np.dot((p - A)[:2], ab[:2]) / ll, 0.05, 0.95))
        tq = float(np.clip(np.dot((q - A)[:2], ab[:2]) / ll, 0.05, 0.95))
        if abs(tq - tp) < 0.05:
            tp, tq = (max(tp - 0.05, 0.02), min(tq + 0.05, 0.98)) if tp <= tq else (min(tp + 0.05, 0.98), max(tq - 0.05, 0.02))
        order = sorted([(tp, "p"), (tq, "q")])
        ids = [self.new_vertex(A + t * ab) for t, _ in order]
        self.split_edge(a, b, ids)
        got = {name: v for (t, name), v in zip(order, ids)}
        return got["p"], got["q"]

    # ---- analysis -----------------------------------------------------------------------------
    def edge_use(self):
        c = collections.Counter()
        for f in self.faces:
            if f is None:
                continue
            for k in range(len(f)):
                c[(min(f[k], f[k - 1]), max(f[k], f[k - 1]))] += 1
        return c

    def parts(self):
        faces = self.live()
        owner = collections.defaultdict(list)
        for k, f in enumerate(faces):
            for e in range(len(f)):
                owner[(min(f[e], f[e - 1]), max(f[e], f[e - 1]))].append(k)
        parent = list(range(len(faces)))

        def find(x):
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x
        for ks in owner.values():
            for k in ks[1:]:
                parent[find(k)] = find(ks[0])
        groups = collections.defaultdict(list)
        for k in range(len(faces)):
            groups[find(k)].append(k)
        return faces, sorted(groups.values(), key=len, reverse=True)

    def _on_open_edges(self):
        """{open edge (a, b): [vertices lying on it, ordered from a to b]} (used vertices only)."""
        V = np.array(self.verts)
        used = sorted({v for f in self.faces if f is not None for v in f})
        tree = cKDTree(V[used, :2])
        res = {}
        for (a, b), c in self.edge_use().items():
            if c != 1:
                continue
            pa, pb = V[a], V[b]
            ln = np.hypot(*(pb - pa)[:2])
            on = []
            for i in tree.query_ball_point(((pa + pb) / 2)[:2], ln / 2 + 1e-3):
                v = used[i]
                if v in (a, b):
                    continue
                t = np.dot(V[v, :2] - pa[:2], (pb - pa)[:2]) / max(ln * ln, 1e-12)
                if abs(V[v, 2] - (pa[2] + t * (pb[2] - pa[2]))) > STEP:
                    continue
                dist = abs((pb[0] - pa[0]) * (V[v, 1] - pa[1]) - (pb[1] - pa[1]) * (V[v, 0] - pa[0])) / max(ln, 1e-12)
                if 0.001 < t < 0.999 and dist < 0.01:
                    on.append((t, v))
            if on:
                res[(a, b)] = [v for _, v in sorted(on)]
        return res

    def t_junctions(self):
        V = np.array(self.verts)
        return [(V[a] + V[b]) / 2 for a, b in self._on_open_edges()]

    def fix_t_junctions(self, rounds=3, keep=()):
        """Insert vertices that lie on an open edge into that edge (the face is split again).
        Edges between two vertices in keep (ladders) stay."""
        fixed = 0
        for _ in range(rounds):
            found = self._on_open_edges()
            if not found:
                break
            for (a, b), ids in found.items():
                if a in keep and b in keep:
                    continue
                if self.faces_with_edge(a, b):
                    self.split_edge(a, b, ids)
                    fixed += 1
            self.faces = self.live()
        return fixed

    # ---- cleanup -----------------------------------------------------------------------------
    def compact(self):
        faces = self.live()
        used = sorted({v for f in faces for v in f})
        vmap = {v: n for n, v in enumerate(used)}
        self.verts = [self.verts[v] for v in used]
        self.faces = [[vmap[v] for v in f] for f in faces]
        self._hash = collections.defaultdict(list)
        for n, p in enumerate(self.verts):
            self._hash[(int(math.floor(p[0] / 0.01)), int(math.floor(p[1] / 0.01)))].append(n)

    def weld_close(self, dist, keep=(), apart=()):
        """Merge vertices closer than dist (and within STEP in height); vertices in keep stay put.
        Two vertices in apart (ends of narrow links) are merged only within 5 cm."""
        V = np.array(self.verts)
        tree = cKDTree(V[:, :2])
        parent = list(range(len(V)))

        def find(x):
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x
        for a, b in sorted(tree.query_pairs(dist)):
            if abs(V[a, 2] - V[b, 2]) > STEP:
                continue
            ra, rb = find(a), find(b)
            if ra == rb or (ra in apart and rb in apart and math.dist(V[ra, :2], V[rb, :2]) > 0.05):
                continue
            if rb in keep and ra not in keep:
                ra, rb = rb, ra
            parent[rb] = ra
        changed = 0
        for k, f in enumerate(self.faces):
            if f is None:
                continue
            g = [find(v) for v in f]
            g = [v for i, v in enumerate(g) if v != g[i - 1]]
            if g != f:
                changed += 1
                self.faces[k] = None
                if len(g) >= 3:
                    P = self.P(g)[:, :2]
                    if len(set(g)) == len(g) and is_convex(P) and abs(signed_area(P)) > 1e-4:
                        self.add_face(g)
                    elif len(set(g)) == len(g) and abs(signed_area(P)) > 1e-4:
                        for t in self.fan_any(g):
                            self.add_face(t)
        return changed

    def fan_any(self, ring):
        """Triangles of any simple polygon (ear clipping)."""
        ring = list(ring)
        if signed_area(self.P(ring)[:, :2]) < 0:
            ring = ring[::-1]
        out = []
        guard = 0
        while len(ring) > 3 and guard < 200:
            guard += 1
            for k in range(len(ring)):
                a, b, c = ring[k - 1], ring[k], ring[(k + 1) % len(ring)]
                t = self.P([a, b, c])[:, :2]
                if signed_area(t) <= 1e-6:
                    continue
                inside = False
                for v in ring:
                    if v in (a, b, c):
                        continue
                    if self.point_in([a, b, c], self.verts[v]):
                        inside = True
                        break
                if not inside:
                    out.append([a, b, c])
                    ring.pop(k)
                    break
            else:
                break
        if len(ring) == 3:
            out.append(ring)
        return out

    def drop_collinear(self, tol=0.08):
        """Remove vertices that lie on a straight line between the same two neighbours in every face
        that uses them (points on straight borders, crossings that nothing else uses)."""
        uses = collections.defaultdict(list)
        for k, f in enumerate(self.faces):
            if f is None:
                continue
            for i, v in enumerate(f):
                uses[v].append((k, i))
        removed = 0
        for v, us in uses.items():
            pairs = set()
            for k, i in us:
                f = self.faces[k]
                if f is None or v not in f:
                    pairs = None
                    break
                i = f.index(v)
                pairs.add(frozenset((f[i - 1], f[(i + 1) % len(f)])))
            if not pairs or len(pairs) != 1:
                continue
            a, b = tuple(next(iter(pairs))) if len(next(iter(pairs))) == 2 else (None, None)
            if a is None:
                continue
            A, B, C = (np.array(self.verts[x]) for x in (a, b, v))
            ab = B - A
            ln = np.linalg.norm(ab[:2])
            if ln < 1e-6:
                continue
            dist = abs(ab[0] * (C[1] - A[1]) - ab[1] * (C[0] - A[0])) / ln
            t = np.dot((C - A)[:2], ab[:2]) / (ln * ln)
            zline = A[2] + t * ab[2]
            if dist > tol or not (0 < t < 1) or abs(C[2] - zline) > 0.15:
                continue
            for k, _ in us:
                f = self.faces[k]
                g = [x for x in f if x != v]
                self.faces[k] = None
                if len(g) >= 3 and abs(signed_area(self.P(g)[:, :2])) > 1e-4:
                    self.add_face(g)
            removed += 1
        return removed

    def collapse(self, ok_faces, keep=(), max_len=0.75, border_tol=0.3, max_dz=0.3, min_area=0.05, rounds=4,
                 on_line=(), line_reach=1.5, bend_from=(), bend_len=0.0, max_loss=None):
        """Fewer vertices: merge a vertex into a neighbour when the edge between them is short, or
        when it lies on a nearly straight open border (within border_tol of the line through its
        two border neighbours). A merge is done only if every changed face stays convex with 3 or 4
        vertices, flat, at least min_area, and ok_faces(list of (n, 3) arrays) accepts them (the
        caller checks that they lie on walkable surfaces). Vertices in keep never move; a border
        vertex moves only along the border; vertices in on_line (grid points) move along a
        straight border only to a neighbour within line_reach. Inner vertices in bend_from (grid
        crossings) move onto a border vertex up to bend_len away. A merge may not cut off more than
        max_loss (m2) of the mesh. Returns the number of merged vertices."""
        faces = self.faces
        vf = collections.defaultdict(set)
        ef = collections.defaultdict(set)

        def ekey(a, b):
            return (a, b) if a < b else (b, a)

        def link(k):
            f = faces[k]
            for i, v in enumerate(f):
                vf[v].add(k)
                ef[ekey(v, f[i - 1])].add(k)

        def unlink(k):
            f = faces[k]
            for i, v in enumerate(f):
                vf[v].discard(k)
                ef[ekey(v, f[i - 1])].discard(k)
        for k, f in enumerate(faces):
            if f is not None:
                link(k)
        V = self.verts
        Va = np.array(V)
        tree = cKDTree(Va[:, :2])

        def border_nb(v):
            """The vertices joined to v by open edges."""
            res = set()
            for k in vf[v]:
                f = faces[k]
                i = f.index(v)
                for w in (f[i - 1], f[(i + 1) % len(f)]):
                    if len(ef[ekey(v, w)]) == 1:
                        res.add(w)
            return res

        def try_merge(u, v, strict=False):
            if u in keep or u == v or abs(V[u][2] - V[v][2]) > max_dz:
                return False
            bu = border_nb(u)
            if bu and not border_nb(v):
                return False
            if bu and v not in bu:
                return False
            new, gone = [], []
            for k in vf[u]:
                f = faces[k]
                g = [v if x == u else x for x in f]
                g = [x for i, x in enumerate(g) if x != g[i - 1]]
                if len(g) < 3:
                    if len(f) != 3 or v not in f:
                        return False
                    gone.append(k)
                    continue
                if len(set(g)) != len(g):
                    return False
                P = np.array([V[x] for x in g])
                a = signed_area(P[:, :2])
                if a <= 1e-6 or (a < min_area and k not in tiny) or not is_convex(P[:, :2], 1e-6):
                    return False
                if k not in tiny:
                    ang = corner_angles(P)
                    # no new slivers (a face that already had one may not get worse)
                    if min(ang) < MIN_ANGLE and min(ang) < min_angle(np.array([V[x] for x in f])) - 1e-6:
                        return False
                    if strict and (min(ang) < MIN_ANGLE or max(ang) > 180 - MIN_ANGLE):
                        return False
                if len(g) == 4:
                    n = np.cross(P[1] - P[0], P[3] - P[0])
                    nn = np.linalg.norm(n)
                    if nn < 1e-9 or abs(np.dot(P[2] - P[0], n) / nn) > 0.15:
                        return False
                new.append((k, g, P))
            if max_loss is not None and sum(signed_area(np.array([V[x][:2] for x in faces[k]])) for k in vf[u]) \
                    - sum(signed_area(P[:, :2]) for _, _, P in new) > max_loss:
                return False
            # every edge keeps at most two faces
            changed = set(vf[u])
            use = collections.Counter()
            for k, g, _ in new:
                for i in range(len(g)):
                    use[ekey(g[i], g[i - 1])] += 1
            for e, c in use.items():
                if c + len(ef.get(e, set()) - changed) > 2:
                    return False
                # no other vertex may lie on a new edge (a T-junction)
                if v in e and not ef.get(e):
                    pa, pb = Va[e[0]], Va[e[1]]
                    ln = np.hypot(*(pb - pa)[:2])
                    for w in tree.query_ball_point(((pa + pb) / 2)[:2], ln / 2 + 1e-3):
                        if w in e or not vf[w] or w == u or abs(Va[w, 2] - (pa[2] + pb[2]) / 2) > STEP:
                            continue
                        q = Va[w] - pa
                        tt = np.dot(q[:2], (pb - pa)[:2]) / max(ln * ln, 1e-12)
                        dist = abs((pb[0] - pa[0]) * q[1] - (pb[1] - pa[1]) * q[0]) / max(ln, 1e-12)
                        if 0.001 < tt < 0.999 and dist < 0.02:
                            return False
            if not ok_faces([P for _, _, P in new]):
                return False
            for k in changed:
                unlink(k)
            for k in gone:
                faces[k] = None
            for k, g, _ in new:
                faces[k] = g
                link(k)
            return True

        merged = 0
        for _ in range(rounds):
            cands = []
            # faces below min_area first: any of their edges may collapse (they shrink away)
            tiny = {k for k, f in enumerate(faces) if f is not None
                    and (signed_area(np.array([V[x][:2] for x in f])) < min_area
                         or (not all(x in keep for x in f) and min_angle(np.array([V[x] for x in f])) < NEEDLE))}
            for k in tiny:
                f = faces[k]
                for i in range(len(f)):
                    a, b = f[i], f[(i + 1) % len(f)]
                    cands += [(-1.0, a, b, False), (-1.0, b, a, False)]

            def border_turn(v):
                nb = border_nb(v)
                if len(nb) != 2:
                    return None
                a, b = nb
                return turn_angle(V[a], V[v], V[b])
            for (a, b), ks in list(ef.items()):
                if not ks:
                    continue
                ln = math.hypot(V[a][0] - V[b][0], V[a][1] - V[b][1])
                if ln < max_len:
                    cands.append((ln, a, b, False))
                    cands.append((ln, b, a, False))
                elif ln < bend_len:
                    # an inner grid point next to an outline moves onto it: the grid bends to the
                    # wall; onto a real corner freely, elsewhere only if all angles stay good
                    for u, v in ((a, b), (b, a)):
                        if u in bend_from and v not in bend_from and not border_nb(u) and border_nb(v):
                            tv = border_turn(v)
                            cands.append((500 + ln, u, v, not (tv is not None and tv >= MIN_ANGLE)))
            for v in list(vf):
                if not vf[v] or v in keep:
                    continue
                nb = border_nb(v)
                if len(nb) != 2:
                    continue
                a, b = nb
                A, B, C = np.array(V[a][:2]), np.array(V[b][:2]), np.array(V[v][:2])
                ab = B - A
                ln = np.hypot(*ab)
                if ln < 1e-9:
                    continue
                d = abs(ab[0] * (C[1] - A[1]) - ab[1] * (C[0] - A[0])) / ln
                tt = np.dot(C - A, ab) / (ln * ln)
                # only points lying between their neighbours on a nearly straight border; corners
                # (turning 25 degrees or more) stay even when one side is short
                if d <= border_tol and 0 < tt < 1 and turn_angle(A, C, B) < MIN_ANGLE:
                    for da, t in sorted(((np.hypot(*(C - A)), a), (np.hypot(*(C - B)), b))):
                        if v not in on_line or da <= line_reach:
                            cands.append((1000 + d, v, t, False))
            cands.sort()
            n0 = merged
            dead = set()
            for _, u, v, strict in cands:
                if u in dead or v in dead or not vf[u] or not vf[v]:
                    continue
                if try_merge(u, v, strict):
                    dead.add(u)
                    merged += 1
            if merged == n0:
                break
        self.faces = [f for f in faces if f is not None]
        return merged

    def thinness(self, f):
        """Smallest width of a face: twice the area over its longest side (triangles), the area over
        its longest side (quads)."""
        P = self.P(f)[:, :2]
        L = max(np.hypot(*(P[(k + 1) % len(P)] - P[k])) for k in range(len(P)))
        a = abs(signed_area(P))
        return (2 * a if len(P) == 3 else a) / max(L, 1e-9)

    @staticmethod
    def _parts_of(faces):
        """Groups of faces connected by shared edges (None entries skipped)."""
        owner = collections.defaultdict(list)
        live = [k for k, f in enumerate(faces) if f is not None]
        for k in live:
            f = faces[k]
            for e in range(len(f)):
                owner[(min(f[e], f[e - 1]), max(f[e], f[e - 1]))].append(k)
        parent = {k: k for k in live}

        def find(x):
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x
        for ks in owner.values():
            for k in ks[1:]:
                parent[find(k)] = find(ks[0])
        return {find(k) for k in live}

    def remove_slivers(self, tol=0.25, keep=(), rounds=6):
        """Faces thinner than tol: a thin quad is split into triangles; a thin triangle goes, and its
        corner lying almost on its longest side is put into the neighbouring face across that side
        (which is split into quads/triangles again). Faces using only vertices in keep stay.
        Returns the number of removed faces."""
        removed = 0
        for _ in range(rounds):
            self.faces = self.live()
            out = []
            for f in self.faces:
                if len(f) == 4 and not all(v in keep for v in f) and self.thinness(f) < tol:
                    out += self.fan(f)
                else:
                    out.append(f)
            self.faces = out
            ef = edge_faces(self.faces)
            busy, n0 = set(), removed
            for k in range(len(self.faces)):
                f = self.faces[k]
                if f is None or len(f) != 3 or k in busy or all(v in keep for v in f) or self.thinness(f) >= tol:
                    continue
                P = self.P(f)[:, :2]
                lens = [np.hypot(*(P[(i + 1) % 3] - P[i])) for i in range(3)]
                i = int(np.argmax(lens))
                a, b, c = f[i], f[(i + 1) % 3], f[(i + 2) % 3]
                nb = [j for j in ef[(min(a, b), max(a, b))] if j != k]
                if not nb:
                    # on the border: it goes only if it is not the link between two parts
                    others = [j for e in ((a, c), (c, b)) for j in ef[(min(e), max(e))] if j != k]
                    if others and any(j in busy for j in others):
                        continue
                    before = len(self._parts_of(self.faces))
                    trial = [g if i != k else None for i, g in enumerate(self.faces)]
                    if len(self._parts_of(trial)) > before:
                        continue
                    busy.add(k)
                    busy.update(others)
                    self.faces[k] = None
                    removed += 1
                    continue
                if any(j in busy or self.faces[j] is None or all(v in keep for v in self.faces[j]) for j in nb):
                    continue
                busy.add(k)
                self.faces[k] = None
                if any(c in self.faces[j] for j in nb):
                    # the neighbour already has c: the sliver lies on top of it (stacked faces)
                    busy.update(nb)
                    removed += 1
                    continue
                # c moves exactly onto a-b if its other faces stay convex and not thin (then the
                # sliver has no area left)
                if c not in keep:
                    A2, B2, C2 = (np.array(self.verts[x]) for x in (a, b, c))
                    ab2 = B2 - A2
                    t2 = float(np.clip(np.dot((C2 - A2)[:2], ab2[:2]) / max(np.dot(ab2[:2], ab2[:2]), 1e-12), 0.0, 1.0))
                    old_c = list(self.verts[c])
                    self.verts[c] = list(A2 + t2 * ab2)
                    others = [g for j, g in enumerate(self.faces) if g is not None and j != k and c in g]
                    if all(signed_area(self.P(g)[:, :2]) > 1e-3 and is_convex(self.P(g)[:, :2], 1e-6) for g in others):
                        pass
                    else:
                        self.verts[c] = old_c
                for j in nb:
                    busy.add(j)
                    # the neighbour gets c between a and b and is split into triangles from c
                    # (any other split could make the same sliver again)
                    g = self.faces[j]
                    ia, ib = g.index(a), g.index(b)
                    if (ia + 1) % len(g) != ib:
                        ia, ib = ib, ia
                    ring = g[ib:] + g[:ib]          # starts after the edge, ends before it
                    self.faces[j] = None
                    for x, y in zip(ring[:-1], ring[1:]):
                        if signed_area(self.P([c, x, y])[:, :2]) > 1e-6:
                            self.faces.append([c, x, y])
                removed += 1
            self.faces = self.live()
            if removed == n0:
                break
        return removed

    def smooth(self, height, ok_faces=None, keep=(), rounds=6, max_move=1.5, flat=0.15, min_area=0.05):
        """Move inner vertices towards the mean of their neighbours where that makes the worst angle
        of their faces larger (grid points next to a slanted wall). Border vertices and vertices in
        keep stay. height(x, y, z) gives the surface height at a new place (None: no surface).
        Faces must stay convex, flat, at least min_area and accepted by ok_faces. Returns moves."""
        faces = self.live()
        self.faces = faces
        vf = collections.defaultdict(list)
        use = collections.Counter()
        for k, f in enumerate(faces):
            for i, v in enumerate(f):
                vf[v].append(k)
                use[(min(v, f[i - 1]), max(v, f[i - 1]))] += 1
        border = {v for (a, b), c in use.items() if c == 1 for v in (a, b)}
        start = {v: np.array(self.verts[v]) for v in vf}
        moves = 0

        def worst(ks):
            return min(min_angle(self.P(faces[k])) for k in ks)
        for _ in range(rounds):
            n0 = moves
            for v, ks in vf.items():
                if v in border or v in keep:
                    continue
                nb = {w for k in ks for i, w in enumerate(faces[k])
                      if w != v and v in (faces[k][i - 1], faces[k][(i + 1) % len(faces[k])])}
                if len(nb) < 3:
                    continue
                old = list(self.verts[v])
                before = worst(ks)
                if before >= 40.0:
                    continue
                tgt = np.mean([self.verts[w][:2] for w in nb], axis=0)
                for t in (1.0, 0.5, 0.25):
                    p = np.array(old[:2]) + t * (tgt - np.array(old[:2]))
                    if np.hypot(*(p - start[v][:2])) > max_move:
                        continue
                    z = height(p[0], p[1], old[2])
                    if z is None or abs(z - old[2]) > 0.6:
                        continue
                    self.verts[v] = [float(p[0]), float(p[1]), float(z)]
                    good = True
                    for k in ks:
                        P = self.P(faces[k])
                        if signed_area(P[:, :2]) < min_area or not is_convex(P[:, :2], 1e-6):
                            good = False
                            break
                        if len(P) == 4:
                            nrm = np.cross(P[1] - P[0], P[3] - P[0])
                            nn = np.linalg.norm(nrm)
                            if nn < 1e-9 or abs(np.dot(P[2] - P[0], nrm) / nn) > flat:
                                good = False
                                break
                    if good and worst(ks) > before + 1.0 and (ok_faces is None or ok_faces([self.P(faces[k]) for k in ks])):
                        moves += 1
                        break
                    self.verts[v] = old
            if moves == n0:
                break
        return moves

    def improve_angles(self, ok_faces=None, flat=0.15, keep=(), rounds=3):
        """Flip the shared diagonal of two triangles (a convex, nearly flat quad) where that makes
        the smallest angle larger. Returns the number of flips."""
        flips = 0
        for _ in range(rounds):
            faces = self.live()
            edge_of = collections.defaultdict(list)
            for k, f in enumerate(faces):
                if len(f) == 3:
                    for e in range(3):
                        edge_of[frozenset((f[e], f[(e + 1) % 3]))].append(k)
            used, n0 = set(), flips
            for key, ks in edge_of.items():
                if len(ks) != 2 or ks[0] in used or ks[1] in used:
                    continue
                a, b = tuple(key)
                if a in keep and b in keep:
                    continue
                f1, f2 = faces[ks[0]], faces[ks[1]]
                c = next(v for v in f1 if v not in key)
                d = next(v for v in f2 if v not in key)
                i = f1.index(c)
                quad = [c, f1[(i + 1) % 3], d, f1[(i + 2) % 3]]
                P = self.P(quad)
                if not is_convex(P[:, :2], 1e-6) or min(corner_angles(P)) < 1.0:
                    continue
                nrm = np.cross(P[1] - P[0], P[3] - P[0])
                if np.linalg.norm(nrm) < 1e-9 or abs(np.dot(P[2] - P[0], nrm) / np.linalg.norm(nrm)) > flat:
                    continue
                old = min(min_angle(self.P(f1)), min_angle(self.P(f2)))
                t1, t2 = [c, quad[1], d], [d, quad[3], c]
                new = min(min_angle(self.P(t1)), min_angle(self.P(t2)))
                if new <= old + 1.0 or signed_area(self.P(t1)[:, :2]) <= 1e-6 or signed_area(self.P(t2)[:, :2]) <= 1e-6:
                    continue
                if ok_faces is not None and not ok_faces([self.P(t1), self.P(t2)]):
                    continue
                faces[ks[0]], faces[ks[1]] = t1, t2
                used |= set(ks)
                flips += 1
            self.faces = faces
            if flips == n0:
                break
        return flips

    def cleanup_collinear_junctions(self, ok_faces=None, max_turn=20.0, max_dist=0.15, keep=(), grid=()):
        """Remove border points in the middle of a straight border where an inner edge ends: the two
        faces beside that edge become one face without the point, if that is convex with at most
        4 points; points not on the grid may also be split again into at most two good faces
        (angles of at least MIN_ANGLE). Returns the number of removed points."""
        removed = 0
        for _ in range(3):
            faces = self.live()
            vf = collections.defaultdict(list)
            use = collections.Counter()
            for k, f in enumerate(faces):
                for i, v in enumerate(f):
                    vf[v].append(k)
                    use[(min(v, f[i - 1]), max(v, f[i - 1]))] += 1
            dead, n0 = set(), removed
            for v, ks in list(vf.items()):
                if v in keep or len(ks) != 2 or any(k in dead for k in ks):
                    continue
                f1, f2 = faces[ks[0]], faces[ks[1]]
                shared = [w for w in f1 if w != v and w in f2
                          and use[(min(v, w), max(v, w))] == 2]
                if len(shared) != 1:
                    continue
                w = shared[0]
                bn = [x for f in (f1, f2) for x in (f[f.index(v) - 1], f[(f.index(v) + 1) % len(f)])
                      if x != w and use[(min(v, x), max(v, x))] == 1]
                if len(bn) != 2:
                    continue
                A, B, C = (np.array(self.verts[x]) for x in (bn[0], bn[1], v))
                ab = (B - A)[:2]
                ln = np.hypot(*ab)
                if ln < 1e-9 or abs(ab[0] * (C[1] - A[1]) - ab[1] * (C[0] - A[0])) / ln > max_dist \
                        or turn_angle(A, C, B) > max_turn:
                    continue
                # the two faces joined across v-w, then v dropped
                def rot(f, s):
                    i = f.index(s)
                    return f[i:] + f[:i]
                fa, fb = (f1, f2) if f1[(f1.index(w) + 1) % len(f1)] == v else (f2, f1)   # fa runs w -> v
                ra, rb = rot(fa, v), rot(fb, w)     # [v .. w] and [w .. v]
                if ra[-1] != w or rb[-1] != v:
                    continue
                ring = ra[1:] + rb[1:-1]            # both faces around the edge v-w, without v
                if len(set(ring)) != len(ring) or len(ring) < 3:
                    continue
                P = self.P(ring)
                if signed_area(P[:, :2]) <= 1e-6:
                    continue
                if len(ring) <= 4 and is_convex(P[:, :2], 1e-6) and min(corner_angles(P)) >= 1.0:
                    new = [ring]
                elif v not in grid and is_convex(P[:, :2], 1e-6):
                    new = pair_triangles(self, self.fan(ring))
                    if len(new) > 2 or any(min_angle(self.P(f)) < MIN_ANGLE for f in new):
                        continue
                else:
                    continue
                if any(len(f) == 4 and abs(np.dot(self.P(f)[2] - self.P(f)[0], np.cross(
                        self.P(f)[1] - self.P(f)[0], self.P(f)[3] - self.P(f)[0])) /
                        max(np.linalg.norm(np.cross(self.P(f)[1] - self.P(f)[0], self.P(f)[3] - self.P(f)[0])), 1e-9)) > 0.15
                       for f in new):
                    continue
                if ok_faces is not None and not ok_faces([self.P(f) for f in new]):
                    continue
                faces[ks[0]] = new[0]
                faces[ks[1]] = new[1] if len(new) > 1 else None
                dead |= set(ks)
                removed += 1
            self.faces = [f for f in faces if f is not None]
            if removed == n0:
                break
        return removed

    def split_long(self, max_len, keep=(), aspect=0.0):
        """Quads whose two opposite sides are longer than max_len are cut across into equal quads
        (neighbours get the new vertices from fix_t_junctions). Faces using only vertices in keep
        (ladders) stay, and so do big faces less than aspect times as long as wide."""
        out, split = [], 0
        for f in self.live():
            if len(f) != 4 or any(f[k] in keep and f[k - 1] in keep for k in range(4)):
                out.append(f)
                continue
            P = self.P(f)
            lens = [np.linalg.norm((P[(k + 1) % 4] - P[k])[:2]) for k in range(4)]
            k0 = 0 if max(lens[0], lens[2]) >= max(lens[1], lens[3]) else 1
            n = int(math.ceil(max(lens[k0], lens[k0 + 2]) / max_len))
            if n < 2 or max(lens[k0], lens[k0 + 2]) < aspect * max(lens[(k0 + 1) % 4], lens[(k0 + 3) % 4]):
                out.append(f)
                continue
            a, b, c, d = f[k0], f[k0 + 1], f[(k0 + 2) % 4], f[(k0 + 3) % 4]   # sides a-b and c-d
            A, B, C, D = (np.array(self.verts[x]) for x in (a, b, c, d))
            side1 = [a] + [self.vertex(*(A + (B - A) * t / n)) for t in range(1, n)] + [b]
            side2 = [d] + [self.vertex(*(D + (C - D) * t / n)) for t in range(1, n)] + [c]
            for t in range(n):
                out.append([side1[t], side1[t + 1], side2[t + 1], side2[t]])
            split += 1
        self.faces = out
        return split

    def split_caps(self, max_angle=140.0, keep=(), min_part=0.75, rounds=4):
        """Flat triangles (one angle over max_angle, the corner lying close to the opposite side,
        e.g. on walkways whose two sides have points at different places): the opposite side is
        split at the foot of that corner, giving two well-shaped triangles; the neighbour across
        that side gets the new point too. Returns the number of split triangles."""
        done = 0
        for _ in range(rounds):
            self.faces = self.live()
            ef = edge_faces(self.faces)
            busy, n0 = set(), done
            for k in range(len(self.faces)):
                f = self.faces[k]
                if f is None or len(f) != 3 or k in busy or all(v in keep for v in f):
                    continue
                ang = corner_angles(self.P(f))
                i = int(np.argmax(ang))
                if ang[i] < max_angle:
                    continue
                c, a, b = f[i], f[(i + 1) % 3], f[(i + 2) % 3]
                A, Bv, C = (np.array(self.verts[x]) for x in (a, b, c))
                ab = (Bv - A)[:2]
                L = float(np.hypot(*ab))
                t = float(np.dot((C - A)[:2], ab) / (L * L))
                if t * L < min_part or (1 - t) * L < min_part:
                    continue
                if np.hypot(*(A[:2] + t * ab - C[:2])) < min_part:   # the new point would lie next to c
                    continue
                if a in keep and b in keep:
                    continue
                nb = [j for j in ef[(min(a, b), max(a, b))] if j != k]
                if any(j in busy or self.faces[j] is None for j in nb):
                    continue
                v = self.new_vertex(A + t * (Bv - A))
                busy.add(k)
                self.faces[k] = None
                self.faces.append([c, a, v])
                self.faces.append([c, v, b])
                for j in nb:
                    busy.add(j)
                    self._insert(j, a, b, [v])
                done += 1
            if done == n0:
                break
        self.faces = self.live()
        return done

    def _merge_vertex(self, v, t, ok_faces=None, min_area=0.05, thin=0.25, max_loss=None):
        """Replace v by t in every face if all changed faces stay convex, big, not thin and not
        worse in their smallest angle, no edge gets more than two faces and at most max_loss (m2)
        of the mesh is cut off. True if done."""
        new = {}
        for k, f in enumerate(self.faces):
            if f is None or v not in f:
                continue
            g = [t if x == v else x for x in f]
            g = [x for i, x in enumerate(g) if x != g[i - 1]]
            if len(g) < 3:
                new[k] = None
                continue
            if len(set(g)) != len(g):
                return False
            P = self.P(g)
            if signed_area(P[:, :2]) < min_area or not is_convex(P[:, :2], 1e-6):
                return False
            if self.thinness(g) < thin or min_angle(P) < min(min_angle(self.P(f)), MIN_ANGLE) - 1e-6:
                return False
            new[k] = g
        if not new:
            return False
        if max_loss is not None and sum(signed_area(self.P(self.faces[k])[:, :2]) for k in new) \
                - sum(signed_area(self.P(g)[:, :2]) for g in new.values() if g is not None) > max_loss:
            return False
        trial = [new.get(k, f) for k, f in enumerate(self.faces)]
        ef = edge_faces([f for f in trial if f is not None])
        if any(len(ks) > 2 for ks in ef.values()):
            return False
        if ok_faces is not None and not ok_faces([self.P(g) for g in new.values() if g is not None]):
            return False
        for k, g in new.items():
            self.faces[k] = g
        return True

    def straighten(self, ok_faces=None, keep=(), angle=160.0, short=2.0, long=4.0, min_part=0.75, min_side=1.0,
                   rounds=3, max_loss=None):
        """Quads with a corner of nearly 180 degrees (its two sides almost in line): if the two sides
        are short together (or one of them is shorter than min_side), the corner point is merged into
        the nearer neighbour point (the sides become one); if they are long, the opposite side is
        split straight across from the corner (the neighbour across it gets the new point too), or
        the quad along the diagonal from that corner where the point across would lie next to a
        corner. Returns (merged, split)."""
        merged = split = 0
        for _ in range(rounds):
            self.faces = self.live()
            ef = edge_faces(self.faces)
            busy, n0 = set(), merged + split
            for k in range(len(self.faces)):
                f = self.faces[k]
                if f is None or len(f) != 4 or k in busy or all(x in keep for x in f):
                    continue
                ang = corner_angles(self.P(f))
                i = int(np.argmax(ang))
                if ang[i] < angle:
                    continue
                v, b, d, a = f[i], f[(i + 1) % 4], f[(i + 2) % 4], f[(i + 3) % 4]
                if v in keep:
                    continue
                V_, A, B_, D = (np.array(self.verts[x]) for x in (v, a, b, d))
                la, lb = np.hypot(*(V_ - A)[:2]), np.hypot(*(V_ - B_)[:2])
                if la + lb < short or min(la, lb) < min_side:
                    around = {j for j, g in enumerate(self.faces) if g is not None and v in g}
                    if around & busy:
                        continue
                    done_ = False
                    for t in sorted((a, b), key=lambda x: np.hypot(*(np.array(self.verts[x]) - V_)[:2])):
                        if self._merge_vertex(v, t, ok_faces, max_loss=max_loss):
                            busy |= around
                            merged += 1
                            done_ = True
                            break
                    if done_ or la + lb < short:
                        continue
                if la + lb < long:
                    continue
                # split the opposite side straight across from v (perpendicular to a-b, towards d)
                ab = (B_ - A)[:2]
                nrm = np.array([-ab[1], ab[0]]) / max(np.hypot(*ab), 1e-9)
                if np.dot(nrm, (D - V_)[:2]) < 0:
                    nrm = -nrm
                hit = None
                for p, q in ((b, d), (d, a)):
                    P0, Q0 = np.array(self.verts[p]), np.array(self.verts[q])
                    e = (Q0 - P0)[:2]
                    den = nrm[0] * e[1] - nrm[1] * e[0]
                    if abs(den) < 1e-9:
                        continue
                    w = (P0 - V_)[:2]
                    s = (w[0] * nrm[1] - w[1] * nrm[0]) / den      # along p->q
                    r = (w[0] * e[1] - w[1] * e[0]) / den          # along the ray from v
                    L = np.hypot(*e)
                    if 0 < s < 1 and r > 0 and s * L >= min_part and (1 - s) * L >= min_part and r >= min_part:
                        hit = (p, q, P0 + s * (Q0 - P0))
                        break
                if hit is None:
                    # the point across would lie next to a corner: split along the diagonal v-d
                    t1, t2 = [v, b, d], [v, d, a]
                    if all(signed_area(self.P(t)[:, :2]) > 1e-6 and min_angle(self.P(t)) >= min(min_angle(self.P(f)), MIN_ANGLE)
                           for t in (t1, t2)):
                        busy.add(k)
                        self.faces[k] = None
                        self.faces += [t1, t2]
                        split += 1
                    continue
                p, q, X = hit
                nb = [j for j in ef[(min(p, q), max(p, q))] if j != k]
                if any(j in busy or self.faces[j] is None for j in nb):
                    continue
                x = self.new_vertex(X)
                busy.add(k)
                self.faces[k] = None
                if (p, q) == (b, d):
                    self.faces += [[v, b, x], [a, v, x, d]]
                else:
                    self.faces += [[v, b, d, x], [a, v, x]]
                for j in nb:
                    busy.add(j)
                    self._insert(j, p, q, [x])
                split += 1
            self.faces = self.live()
            if merged + split == n0:
                break
        return merged, split

    def best_triangles(self, ring):
        """The triangulation of a simple polygon (vertex ids, counter-clockwise, up to ~14) with the
        largest smallest angle, or None."""
        n = len(ring)
        P = self.P(ring)[:, :2]
        best = {(i, i + 1): (180.0, None) for i in range(n - 1)}
        for w in range(2, n):
            for i in range(n - w):
                j = i + w
                top = (-1.0, None)
                for k in range(i + 1, j):
                    a, b = best[(i, k)][0], best[(k, j)][0]
                    if min(a, b) <= top[0]:
                        continue
                    T = P[[i, k, j]]
                    if signed_area(T) <= 1e-4:
                        continue
                    q = min(a, b, min_angle(T))
                    if q > top[0]:
                        top = (q, k)
                best[(i, j)] = top
        if best[(0, n - 1)][0] <= 0:
            return None
        out, todo = [], [(0, n - 1)]
        while todo:
            i, j = todo.pop()
            if j - i < 2:
                continue
            k = best[(i, j)][1]
            if k is None:
                return None
            out.append([ring[i], ring[k], ring[j]])
            todo += [(i, k), (k, j)]
        # the pieces must fill the polygon exactly (a concave one can be covered twice)
        if abs(sum(signed_area(self.P(t)[:, :2]) for t in out) - signed_area(P)) > 1e-3:
            return None
        return out

    def thin_out(self, ok_faces=None, keep=(), near=1.1, border_tol=0.15, max_loss=0.5, max_dz=0.3, bad=20.0,
                 min_area=0.05, rounds=4):
        """Fewer points where they crowd: a point closer than near to a neighbour, or with a face
        angle under bad, is removed and the hole is triangulated again in the best way, if the
        smallest angle there does not get worse (much worse for points very close to another one); the corner of a single small triangle at the
        outline goes with it. Inner points and points on nearly straight borders
        (within border_tol) go; a border corner only if at most max_loss (m2) is cut off. The outline
        of the surroundings stays, so nothing is disconnected. Returns the number of points."""
        removed = 0
        for _ in range(rounds):
            faces = self.live()
            self.faces = faces
            vf = collections.defaultdict(set)
            for k, f in enumerate(faces):
                for v in f:
                    vf[v].add(k)
            edges_ = {e for f in faces if f is not None for e in (frozenset((f[i], f[i - 1])) for i in range(len(f)))}

            def shortest(v):
                P = self.verts[v]
                return min(math.dist(P[:2], self.verts[w][:2]) for k in vf[v] for f in [faces[k]] for i, w in enumerate(f)
                           if w != v and v in (f[i - 1], f[(i + 1) % len(f)]))

            def urgency(v):
                return min(shortest(v) / near, min(min_angle(self.P(faces[k])) for k in vf[v]) / bad)
            order = sorted((u, v) for v in vf if v not in keep for u in [urgency(v)] if u < 1.0)
            n0 = removed
            for _, v in order:
                ks = vf[v]
                if not ks or len(ks) > 12 or any(all(x in keep for x in faces[k]) for k in ks):
                    continue
                # the faces round v as one chain (a closed one: inner point)
                nxt = {}
                for k in ks:
                    f = faces[k]
                    i = f.index(v)
                    r = f[i + 1:] + f[:i]           # from the neighbour after v to the one before it
                    if r[0] in nxt:
                        nxt = None
                        break
                    nxt[r[0]] = r
                if nxt is None:
                    continue
                ends = {r[-1] for r in nxt.values()}
                firsts = [a for a in nxt if a not in ends]
                if len(firsts) > 1:
                    continue                        # two separate fans meet here
                a = firsts[0] if firsts else next(iter(nxt))
                ring, used = [a], 0
                while ring[-1] in nxt and used < len(nxt):
                    ring += nxt[ring[-1]][1:]
                    used += 1
                if used != len(nxt):
                    continue
                if not firsts:
                    if ring[0] != ring[-1]:
                        continue
                    ring.pop()
                old_area = sum(signed_area(self.P(faces[k])[:, :2]) for k in ks)
                if len(ring) == 2 and old_area <= 0.6 * max_loss:
                    k = next(iter(ks))              # an ear: both its sides are open, nothing hangs on it
                    for x in faces[k]:
                        vf[x].discard(k)
                    edges_ -= {frozenset((v, x)) for x in ring}
                    if not vf[ring[0]] or not vf[ring[1]] or not any(ring[1] in faces[q] for q in vf[ring[0]]):
                        edges_.discard(frozenset(ring))
                    faces[k] = None
                    removed += 1
                    continue
                if len(ring) < 3 or len(ring) > 14 or len(set(ring)) != len(ring):
                    continue
                V = np.array(self.verts[v])
                R = self.P(ring)
                if firsts:
                    A, B = R[0], R[-1]
                    ab = (B - A)[:2]
                    ln = np.hypot(*ab)
                    if ln < 1e-6 or frozenset((ring[0], ring[-1])) in edges_:
                        continue
                    off = (ab[0] * (V[1] - A[1]) - ab[1] * (V[0] - A[0])) / ln
                    tt = np.dot((V - A)[:2], ab) / (ln * ln)
                    loss = old_area - signed_area(R[:, :2])
                    if not 0 < tt < 1 or loss < -border_tol * ln / 2 or (abs(off) > border_tol and not 0 < loss <= max_loss):
                        continue
                    if abs(A[2] + tt * (B[2] - A[2]) - V[2]) > max_dz:
                        continue
                    if any(self._on_edge(x, ring[0], ring[-1]) for x in ring[1:-1]):
                        continue
                new = self.best_triangles(ring)
                if new is None:
                    continue
                before = min(min_angle(self.P(faces[k])) for k in ks)
                after = min(min_angle(self.P(t)) for t in new)
                loose = 0.65 if shortest(v) < 0.7 * near else 1.0
                if after < max(loose * min(before, MIN_ANGLE), min(before, 3.0)) - 1e-6 or min(signed_area(self.P(t)[:, :2]) for t in new) < min_area:
                    continue
                inner = {frozenset((t[i], t[i - 1])) for t in new for i in range(3)} \
                    - {frozenset((ring[i], ring[i - 1])) for i in range(len(ring))}
                gone = {frozenset((f[i], f[i - 1])) for k in ks for f in [faces[k]] for i in range(len(f))}
                if any(e in edges_ and e not in gone for e in inner):
                    continue                        # this edge exists elsewhere already
                if not firsts:
                    # the ground must not bend much at the removed point
                    hit = [t for t in new if self.point_in(t, V)]
                    if hit:
                        T = self.P(hit[0])
                        nrm = np.cross(T[1] - T[0], T[2] - T[0])
                        z = T[0, 2] - (nrm[0] * (V[0] - T[0, 0]) + nrm[1] * (V[1] - T[0, 1])) / nrm[2]
                        if abs(z - V[2]) > max_dz:
                            continue
                if ok_faces is not None and not ok_faces([self.P(t) for t in new]):
                    continue
                for k in list(ks):
                    for x in faces[k]:
                        if x != v:
                            vf[x].discard(k)
                    faces[k] = None
                vf[v] = set()
                edges_ -= {e for e in gone if v in e or e not in {frozenset((ring[i], ring[i - 1])) for i in range(len(ring))}}
                for t in new:
                    faces.append(t)
                    for x in t:
                        vf[x].add(len(faces) - 1)
                    edges_ |= {frozenset((t[i], t[i - 1])) for i in range(3)}
                removed += 1
            self.faces = [f for f in faces if f is not None]
            if removed == n0:
                break
        return removed

    def _on_edge(self, v, a, b, tol=0.02):
        """True if vertex v lies on the straight edge a-b (between its ends)."""
        A, B, V = (np.array(self.verts[x][:2]) for x in (a, b, v))
        ab = B - A
        ln = max(float(np.hypot(*ab)), 1e-9)
        t = float(np.dot(V - A, ab)) / (ln * ln)
        return 0.001 < t < 0.999 and abs(ab[0] * (V[1] - A[1]) - ab[1] * (V[0] - A[0])) / ln < tol

    def triangulate(self, keep=(), good=90.1, flat=0.5):
        """Every face with 4 or more vertices (not only of vertices in keep) as triangles, split
        along the diagonal that gives the larger smallest angle. Quads whose angles all lie between
        good and 180 - good and that are flat (fourth corner within flat of the plane) stay."""
        out = []
        for f in self.live():
            if len(f) <= 3 or all(v in keep for v in f):
                out.append(f)
            elif len(f) == 4 and min(corner_angles(self.P(f))) >= good and max(corner_angles(self.P(f))) <= 180 - good \
                    and self.warp(f) <= flat:
                out.append(f)
            else:
                out += self.fan(f)
        self.faces = out

    def warp(self, f):
        """Distance of the third corner of a quad from the plane of the other three."""
        P = self.P(f)
        n = np.cross(P[1] - P[0], P[3] - P[0])
        return abs(float(np.dot(P[2] - P[0], n))) / max(float(np.linalg.norm(n)), 1e-9)

    def merge_pairs(self, flat=0.15, min_ang=0.0, max_corner=178.0):
        """Merge neighbouring triangles into convex quads where they lie (nearly) in one plane and
        every angle of the quad is between min_ang and 180 - min_ang."""
        faces = self.live()
        self.faces = faces
        tris = [k for k, f in enumerate(faces) if len(f) == 3]
        edge_of = collections.defaultdict(list)
        for k in tris:
            f = faces[k]
            for e in range(3):
                edge_of[frozenset((f[e], f[(e + 1) % 3]))].append(k)
        cands = []
        for key, ks in edge_of.items():
            if len(ks) != 2:
                continue
            k1, k2 = ks
            a, b = tuple(key)
            f1, f2 = faces[k1], faces[k2]
            c = next(v for v in f1 if v not in key)
            d = next(v for v in f2 if v not in key)
            i = f1.index(c)
            quad = [c, f1[(i + 1) % 3], d, f1[(i + 2) % 3]]
            P = self.P(quad)
            if not is_convex(P[:, :2], 1e-6) or abs(signed_area(P[:, :2])) < 1e-4:
                continue
            # flatness: distance of d from the plane of triangle 1
            n = np.cross(P[1] - P[0], P[3] - P[0])
            nn = np.linalg.norm(n)
            if nn < 1e-9 or abs(np.dot(P[2] - P[0], n) / nn) > flat:
                continue
            if min_ang > 0:
                ca = corner_angles(P)
                if min(ca) < min_ang or max(ca) > 180 - min_ang:
                    # a quad no worse than its two triangles is still better than two faces
                    tri = min(min_angle(self.P(f1)), min_angle(self.P(f2)))
                    if min(ca) < tri - 1e-6 or max(ca) > max_corner:
                        continue
            # prefer well-shaped quads: smallest max angle deviation from 90 degrees
            ang = 0.0
            for q in range(4):
                u, w = P[q - 1, :2] - P[q, :2], P[(q + 1) % 4, :2] - P[q, :2]
                cosv = np.dot(u, w) / max(np.linalg.norm(u) * np.linalg.norm(w), 1e-9)
                ang = max(ang, abs(math.degrees(math.acos(np.clip(cosv, -1, 1))) - 90))
            cands.append((ang, k1, k2, quad))
        cands.sort()
        used = set()
        merged = 0
        for ang, k1, k2, quad in cands:
            if k1 in used or k2 in used:
                continue
            used |= {k1, k2}
            faces[k1] = None
            faces[k2] = None
            self.faces.append(quad)
            merged += 1
        self.faces = [f for f in self.faces if f is not None]
        return merged


def edge_faces(faces):
    """{edge (a, b) with a < b: [face indices]}."""
    res = collections.defaultdict(list)
    for k, f in enumerate(faces):
        for i in range(len(f)):
            res[(min(f[i], f[i - 1]), max(f[i], f[i - 1]))].append(k)
    return res


def overused_edges(faces, ladder=()):
    """Edges with more than two faces (the game keeps two per edge); a ladder face may be a third
    face on the edge where it starts. Returns [(edge, face indices)]."""
    ladder = set(ladder)
    return [(e, ks) for e, ks in edge_faces(faces).items()
            if len([k for k in ks if k not in ladder]) > 2 or len(ks) > 3]


def remove_overlaps(mesh, ladder=()):
    """Remove duplicate faces and faces lying on top of another face (they make edges with more
    than two faces). Returns the number of removed faces."""
    import shapely
    ladder = set(ladder)
    faces = mesh.faces
    seen, drop = {}, set()
    for k, f in enumerate(faces):
        key = frozenset(f)
        if key in seen and k not in ladder:
            drop.add(k)
        else:
            seen.setdefault(key, k)
    V = np.array(mesh.verts)
    for _ in range(5):
        live = [f if k not in drop else [] for k, f in enumerate(faces)]
        bad = overused_edges([f for f in live], ladder)
        if not bad:
            break
        for e, ks in bad:
            ks = [k for k in ks if k not in ladder and k not in drop]
            poly = {k: shapely.Polygon(V[faces[k]][:, :2]) for k in ks}
            before = len(Mesh._parts_of([f if k not in drop else None for k, f in enumerate(faces)]))
            for k in sorted(ks, key=lambda k: poly[k].area):
                others = [j for j in ks if j != k and j not in drop]
                if any(poly[k].intersection(poly[j]).area > 1e-3
                       and abs(V[faces[k]][:, 2].mean() - V[faces[j]][:, 2].mean()) < STEP for j in others):
                    # not the face that links two parts of the mesh
                    trial = [f if j not in drop and j != k else None for j, f in enumerate(faces)]
                    if len(Mesh._parts_of(trial)) > before:
                        continue
                    drop.add(k)
                    break
    keep_map = [k for k in range(len(faces)) if k not in drop]
    mesh.faces = [faces[k] for k in keep_map]
    return len(drop), keep_map


def convex_pieces(mesh, tris):
    """Join triangles (vertex ids) into convex polygons, removing the longest shared edges first
    (Hertel-Mehlhorn)."""
    V = mesh.verts
    rings = {}
    for k, t in enumerate(tris):
        t = list(t)
        if len(set(t)) < 3 or abs(signed_area([V[v][:2] for v in t])) < 1e-9:
            continue
        if signed_area([V[v][:2] for v in t]) < 0:
            t = t[::-1]
        rings[k] = t
    parent = {k: k for k in rings}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    owner = collections.defaultdict(list)
    for k, t in rings.items():
        for i in range(3):
            owner[frozenset((t[i], t[(i + 1) % 3]))].append(k)
    diags = [(math.dist(V[a][:2], V[b][:2]), tuple(e), ks) for e in owner for ks in [owner[e]] if len(ks) == 2
             for a, b in [tuple(e)]]
    diags.sort(reverse=True)
    for _, (a, b), (k1, k2) in diags:
        r1, r2 = find(k1), find(k2)
        if r1 == r2:
            continue
        A, B = rings[r1], rings[r2]
        if a not in A or b not in A or a not in B or b not in B:
            continue
        i = A.index(a)
        if A[(i + 1) % len(A)] != b:
            a, b = b, a
            i = A.index(a)
            if A[(i + 1) % len(A)] != b:
                continue
        # A has a -> b, B has b -> a: merged = A from b round to a, then B from a round to b (inner part)
        A2 = A[(i + 1) % len(A):] + A[:(i + 1) % len(A)]       # starts at b, ends at a
        j = B.index(a)
        B2 = B[j:] + B[:j]                                      # starts at a, ends at b
        if B2[-1] != b:
            continue
        merged = A2 + B2[1:-1]
        if len(set(merged)) != len(merged) or not is_convex([V[v][:2] for v in merged], 1e-9):
            continue
        rings[r1] = merged
        del rings[r2]
        parent[r2] = r1
    return list(rings.values())


def strip_quads(mesh, ring):
    """A convex polygon as a strip of quads across its length."""
    V = mesh.verts
    n = len(ring)
    if n <= 4:
        return [ring]
    P = np.array([V[v][:2] for v in ring])

    # Identify real corners (ignoring collinear edge points < 15 deg)
    corners = [k for k in range(n) if turn_angle(P[k - 1], P[k], P[(k + 1) % n]) >= 15.0]
    if len(corners) == 4:
        # 4-corner quad with extra collinear edge points: pair opposite sides across the quad
        # Walk along the side pair with more extra points to avoid diagonal cuts
        sides = [(corners[k], corners[(k + 1) % 4]) for k in range(4)]
        counts = [((b - a) % n) for a, b in sides]
        s = 0 if counts[0] + counts[2] >= counts[1] + counts[3] else 1
        a0, a1 = sides[s]
        b0, b1 = sides[(s + 2) % 4]
        L = [ring[(a0 + k) % n] for k in range((a1 - a0) % n + 1)]
        R = [ring[(b1 - k) % n] for k in range((b1 - b0) % n + 1)]  # reversed so both run the same way
        e_dir = P[a1] - P[a0]
        d = e_dir / max(np.hypot(*e_dir), 1e-9)
        orig = P[a0]
    else:
        lens = np.hypot(*(np.roll(P, -1, axis=0) - P).T)
        e = int(np.argmax(lens))
        d = (P[(e + 1) % n] - P[e]) / max(lens[e], 1e-9)
        t_ = P @ d
        # Pick extrema closest to the centroid cross-axis / avoid tying along the same end edge
        t_min, t_max = t_.min(), t_.max()
        cands_i = [k for k in range(n) if abs(t_[k] - t_min) < 0.1]
        cands_j = [k for k in range(n) if abs(t_[k] - t_max) < 0.1]
        perp = np.array([-d[1], d[0]])
        i = min(cands_i, key=lambda k: P[k] @ perp)
        j = min(cands_j, key=lambda k: P[k] @ perp)
        if i == j:
            return [ring]
        L = [ring[(i + k) % n] for k in range((j - i) % n + 1)]
        R = [ring[(i - k) % n] for k in range((i - j) % n + 1)]
        orig = P[i]

    def t(v):
        return float(np.dot(np.array(V[v][:2]) - orig, d))
    out = []
    a = b = 0
    la, lb = len(L) - 1, len(R) - 1
    while a < la or b < lb:
        can_a = a < la and (a + 1 < la or b >= lb - 1)
        can_b = b < lb and (b + 1 < lb or a >= la - 1)
        if can_a and can_b:
            ta, tb = t(L[a + 1]), t(R[b + 1])
            if ta < tb and a + 2 < la and t(L[a + 2]) <= tb:
                can_b = False
            elif tb < ta and b + 2 < lb and t(R[b + 2]) <= ta:
                can_a = False
        if can_a and can_b:
            face = [L[a], L[a + 1], R[b + 1], R[b]]
            a, b = a + 1, b + 1
        elif can_a:
            face = [L[a], L[a + 1], R[b]]
            a += 1
        else:
            face = [L[a], R[b + 1], R[b]]
            b += 1
        face = [v for k, v in enumerate(face) if v != face[k - 1]]
        if len(face) >= 3:
            out.append(face)
    return out


def quad_faces(mesh, tris):
    """Triangles of a polygon as few, well-shaped convex quads and triangles."""
    out = []
    for ring in convex_pieces(mesh, tris):
        out += strip_quads(mesh, ring)
    return pair_triangles(mesh, [f for f in out if len(f) == 3]) + [f for f in out if len(f) == 4]


def pair_triangles(mesh, tris):
    """Merge pairs of the given triangles (sharing an edge) into convex quads, best-shaped first."""
    tmp = Mesh.__new__(Mesh)
    tmp.verts = mesh.verts
    tmp.faces = [list(t) for t in tris]
    tmp._hash = mesh._hash
    tmp.merge_pairs(flat=1e9)
    return tmp.faces


def draw(path, verts, faces, highlight=(), scale=4, box=None, marks=()):
    """Preview PNG of an AI mesh from above (highlight: face indices, marks: problem points)."""
    from render import png
    V = np.array(verts)
    x0, x1, y0, y1 = box if box else (V[:, 0].min() - 2, V[:, 0].max() + 2, V[:, 1].min() - 2, V[:, 1].max() + 2)
    w, h = int((x1 - x0) * scale), int((y1 - y0) * scale)
    img = np.full((h, w, 3), 25, np.uint8)
    zlo, zhi = np.percentile(V[:, 2], 2), V[:, 2].max()
    hl = set(highlight)
    order = sorted(range(len(faces)), key=lambda k: V[faces[k], 2].mean())
    for k in order:
        f = faces[k]
        q = (V[f, :2] - [x0, y1]) * [scale, -scale]
        t = float(np.clip((V[f, 2].mean() - zlo) / max(zhi - zlo, 1e-6), 0, 1))
        col = (255, 0, 255) if k in hl else (60 + 195 * t, 150 - 90 * t, 200 - 160 * t)
        ya, yb = max(int(q[:, 1].min()), 0), min(int(q[:, 1].max()) + 1, h)
        xa, xb = max(int(q[:, 0].min()), 0), min(int(q[:, 0].max()) + 1, w)
        if yb > ya and xb > xa:
            yy, xx = np.mgrid[ya:yb, xa:xb]
            px_, py_ = xx + 0.5, yy + 0.5
            pos_ = np.ones(px_.shape, bool)
            neg_ = np.ones(px_.shape, bool)
            n = len(q)
            for i in range(n):
                ax_, ay_ = q[i]; bx, by = q[(i + 1) % n]
                cr = (bx - ax_) * (py_ - ay_) - (by - ay_) * (px_ - ax_)
                pos_ &= cr >= -0.5
                neg_ &= cr <= 0.5
            img[ya:yb, xa:xb][pos_ | neg_] = col
        for i in range(len(q)):
            (ax_, ay_), (bx, by) = q[i], q[(i + 1) % len(q)]
            m = int(max(abs(bx - ax_), abs(by - ay_), 1))
            for s in range(m + 1):
                xi, yi = int(ax_ + (bx - ax_) * s / m), int(ay_ + (by - ay_) * s / m)
                if 0 <= xi < w and 0 <= yi < h:
                    img[yi, xi] = (15, 15, 15)
    for p in marks:
        xi, yi = int((p[0] - x0) * scale), int((y1 - p[1]) * scale)
        if 3 <= xi < w - 3 and 3 <= yi < h - 3:
            img[yi - 3:yi + 4, xi - 3:xi + 4] = (255, 255, 0)
    png(path, img)
