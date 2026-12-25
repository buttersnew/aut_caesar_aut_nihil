"""Removes triangles from a skinned mesh: simplify(skin, share) keeps that share of them.

Vertices are pulled along an edge onto their neighbour (half-edge collapse), the cheapest first, so all vertices that stay keep
their position, UV, normal and weights. Seams of the UV layout and open edges only shrink along themselves. Differences of the
bone weights cost extra, which keeps the rings of vertices at elbows, knees and shoulders.
"""
import heapq

import numpy as np

import skin as S


def simplify(skin, share, joints=.012, limit=.012, fixed=None):
    """joints: metres of error that a full change of the weights counts, limit: largest error in metres of one step.
    fixed: mask of vertices that stay."""
    _, g = np.unique(np.round(skin.pos, 5), axis=0, return_inverse=True); g = g.ravel()
    ng = g.max() + 1
    stay = np.zeros(ng, bool)
    if fixed is not None:
        stay[g[fixed]] = True
    P = np.zeros((ng, 3)); P[g] = skin.pos
    W = np.zeros((ng, skin.w.shape[1])); W[g] = skin.w
    tris = {i: list(t) for i, t in enumerate(skin.tris) if len({g[v] for v in t}) == 3}
    of = [set() for _ in range(ng)]
    for i, t in tris.items():
        for v in t:
            of[g[v]].add(i)

    def normal(a, b, c):
        n = np.cross(P[b] - P[a], P[c] - P[a]); k = np.linalg.norm(n)
        return n / max(k, 1e-15), k / 2

    def edge_kind(a, b):
        """Triangles at an edge and whether it is a seam or an open edge."""
        both = of[a] & of[b]
        if len(both) != 2:
            return both, True
        p, q = ({g[v]: v for v in tris[i]} for i in both)
        return both, p[a] != q[a] or p[b] != q[b]

    def around(a):
        return {g[v] for i in of[a] for v in tris[i]} - {a}
    Q, area = np.zeros((ng, 4, 4)), np.zeros(ng)
    for t in tris.values():
        a, b, c = (g[v] for v in t); n, k = normal(a, b, c)
        q = np.r_[n, -n @ P[a]]
        for v in (a, b, c):
            Q[v] += k * np.outer(q, q); area[v] += k
        for x, y in ((a, b), (b, c), (c, a)):                       # upright planes hold seams and open edges in place
            if edge_kind(x, y)[1]:
                e = P[y] - P[x]; m = S.unit(np.cross(e, n)); q = np.r_[m, -m @ P[x]]
                for v in (x, y):
                    Q[v] += (e @ e) * np.outer(q, q)

    def cost(a, b):
        p = np.r_[P[b], 1]
        return max(p @ Q[a] @ p, 0) / max(area[a], 1e-9) + (joints * np.abs(W[a] - W[b]).sum() / 2) ** 2 + 1e-3 * ((P[a] - P[b]) ** 2).sum()

    def plan(a, b):
        """Replacement for every vertex at a, or None if the step is not allowed."""
        both, hard = edge_kind(a, b)
        if stay[a] or not both or len(both) > 2:
            return None
        rim = [x for x in around(a) if edge_kind(a, x)[1]]
        if rim and (not hard or len(rim) != 2):
            return None
        if len(around(a) & around(b)) != len(both):
            return None
        to = {}
        for i in both:
            q = {g[v]: v for v in tris[i]}
            if to.setdefault(q[a], q[b]) != q[b]:
                return None
        for i in of[a]:
            va = next(v for v in tris[i] if g[v] == a)
            if va not in to:
                return None
            if i not in both:
                c = [g[v] for v in tris[i]]; n0, k0 = normal(*c)
                n1, k1 = normal(*[b if v == a else v for v in c])
                if k1 < 1e-7 or n0 @ n1 < .75:
                    return None
        return to
    age = np.zeros(ng, int); heap = []

    def push(a):
        for b in around(a):
            c = cost(a, b)
            if c < limit ** 2:
                heapq.heappush(heap, (c, a, b, age[a], age[b]))
    for a in range(ng):
        push(a)
    goal = share * len(skin.tris)
    while heap and len(tris) > goal:
        _, a, b, x, y = heapq.heappop(heap)
        if age[a] != x or age[b] != y or not of[a]:
            continue
        to = plan(a, b)
        if to is None:
            continue
        near = around(a)
        for i in list(of[a]):
            t = tris[i]
            if b in [g[v] for v in t]:
                for v in t:
                    of[g[v]].discard(i)
                del tris[i]
            else:
                tris[i] = [to.get(v, v) for v in t]; of[b].add(i)
        of[a] = set(); Q[b] += Q[a]; area[b] += area[a]
        for v in near:
            age[v] += 1
        for v in near:
            push(v)
    out = skin.copy(); out.tris = np.array(list(tris.values()))
    return out.keep(np.ones(len(out.tris), bool))
