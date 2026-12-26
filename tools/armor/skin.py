"""Skinned Warband meshes in numpy: build, read, weight, cut, shade and pose them.

A mesh is a Skin: pos (n,3), nrm (n,3), uv (n,2), col (n,3) 0..1, w (n,20) weights per bone of skel_human, tris (m,3),
one entry per vertex. to_brf() merges equal positions and writes the dict format of tools/map_icons/brfmesh.py.
Axes: +x = right hand, +y = front, +z = up, metres, T-pose. Triangles are wound so that their cross product is the normal.
"""
import os
import struct
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools", "scene_props"))
import brfany  # noqa: E402
import brf_tool  # noqa: E402
import brfmesh  # noqa: E402

BONES = 20
ABDOMEN, THIGH_L, THIGH_R, SPINE, THORAX = 0, 1, 4, 7, 8
SHOULDER_L, ARM_L, SHOULDER_R, ARM_R = 10, 11, 15, 16


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


class Skin:
    def __init__(s, pos, nrm, uv, col, w, tris):
        s.pos, s.nrm, s.uv, s.col, s.w = (np.asarray(a, float) for a in (pos, nrm, uv, col, w))
        s.tris = np.asarray(tris, int).reshape(-1, 3)

    @staticmethod
    def from_brf(m):
        V = m["verts"]
        i = np.array([v[0] for v in V])
        raw = [v[1] for v in V]
        w = np.zeros((len(m["pos"]), BONES))
        for b, r, k in m["bones"]:
            a = np.frombuffer(r, dtype=[("v", "<u4"), ("w", "<f4")], count=k)
            np.add.at(w[:, b], a["v"], a["w"])
        return Skin(np.array(m["pos"])[i], [struct.unpack_from("<3f", r, 4) for r in raw], [struct.unpack_from("<2f", r, len(r) - 8) for r in raw],
                    [(r[2] / 255, r[1] / 255, r[0] / 255) for r in raw], w[i], m["tris"])

    def copy(s):
        return Skin(s.pos.copy(), s.nrm.copy(), s.uv.copy(), s.col.copy(), s.w.copy(), s.tris.copy())

    def keep(s, mask):
        """Keeps the triangles of the mask and drops unused vertices."""
        t = s.tris[mask]
        used, inv = np.unique(t, return_inverse=True)
        return Skin(s.pos[used], s.nrm[used], s.uv[used], s.col[used], s.w[used], inv.reshape(-1, 3))

    def rim(s):
        """Vertices on open edges (by position)."""
        _, inv = np.unique(np.round(s.pos, 5), axis=0, return_inverse=True)
        t = inv.ravel()[s.tris]
        e = np.sort(np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]), axis=1)
        u, n = np.unique(e, axis=0, return_counts=True)
        return np.isin(inv.ravel(), u[n == 1])

    def centre(s):
        return s.pos[s.tris].mean(1)

    def to_brf(s, name, material, flags=0x20000):
        key = np.round(np.c_[s.pos, s.w], 5)
        _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
        inv = inv.ravel()
        w = limit(s.w[first])
        bones = []
        for b in range(BONES):
            v = np.nonzero(w[:, b] > 0)[0]
            if len(v):
                bones.append((b, b"".join(struct.pack("<If", i, w[i, b]) for i in v), len(v)))
        c = np.round(np.clip(s.col, 0, 1) * 255).astype(int)
        n = unit(s.nrm)
        verts = [[int(inv[i]), struct.pack("<4B3f2f", c[i, 2], c[i, 1], c[i, 0], 255, *n[i], *s.uv[i])] for i in range(len(s.pos))]
        return dict(name=name, flags=flags, material=material, pos=[tuple(map(float, p)) for p in s.pos[first]], bones=bones, frames=[],
                    verts=verts, tris=[tuple(map(int, t)) for t in s.tris])


def limit(w, n=4):
    """At most n bones per vertex (the shader has four), sum 1."""
    w = np.where(w < .01, 0, w)
    order = np.argsort(-w, axis=1)
    out = np.zeros_like(w)
    r = np.arange(len(w))[:, None]
    out[r, order[:, :n]] = w[r, order[:, :n]]
    return out / out.sum(1, keepdims=True)


def join(parts):
    off, T = 0, []
    for p in parts:
        T.append(p.tris + off); off += len(p.pos)
    return Skin(*(np.concatenate([getattr(p, a) for p in parts]) for a in ("pos", "nrm", "uv", "col", "w")), np.concatenate(T))


class Later:
    """Weights that are looked up on another mesh when the Builder is finished (all points at once)."""

    def __init__(s, src):
        s.src = src

    def __call__(s, p):
        return s


class Builder:
    def __init__(s):
        s.v, s.t = [], []

    def vert(s, p, n, uv, col, w):
        s.v.append((p, n, uv, (col,) * 3 if np.isscalar(col) else col, w))
        return len(s.v) - 1

    def tri(s, a, b, c):
        p = [np.asarray(s.v[i][0]) for i in (a, b, c)]
        x = np.cross(p[1] - p[0], p[2] - p[0])
        if np.linalg.norm(x) < 1e-9:
            return
        s.t.append((a, b, c) if x @ sum(np.asarray(s.v[i][1]) for i in (a, b, c)) > 0 else (a, c, b))

    def quad(s, a, b, c, d):
        """Corners in order around; split along the shorter diagonal."""
        p = [np.asarray(s.v[i][0]) for i in (a, b, c, d)]
        if np.linalg.norm(p[0] - p[2]) <= np.linalg.norm(p[1] - p[3]):
            s.tri(a, b, c); s.tri(a, c, d)
        else:
            s.tri(a, b, d); s.tri(b, c, d)

    def grid(s, rows):
        for r, q in zip(rows, rows[1:]):
            for i in range(len(r) - 1):
                s.quad(r[i], r[i + 1], q[i + 1], q[i])

    def skin(s):
        P = np.array([v[0] for v in s.v], float)
        w = np.zeros((len(P), BONES))
        kinds = {id(v[4]): v[4] for v in s.v if isinstance(v[4], Later)}
        for i, v in enumerate(s.v):
            if not isinstance(v[4], Later):
                w[i] = v[4]
        for k, src in kinds.items():
            i = np.array([j for j, v in enumerate(s.v) if id(v[4]) == k])
            u, inv = np.unique(np.round(P[i], 5), axis=0, return_inverse=True)
            w[i] = sample_weights(u, src.src)[inv.ravel()]
        return Skin(P, *(np.array([v[k] for v in s.v], float) for k in (1, 2, 3)), w, s.t)


# ---------------------------------------------------------------- geometry queries

def closest(points, skin):
    """Closest point on the triangles of skin: (point, triangle, barycentric weights)."""
    P = np.asarray(points, float)
    A, B, C = (skin.pos[skin.tris[:, k]] for k in range(3))
    ab, ac = B - A, C - A
    out_p, out_t, out_b = np.zeros_like(P), np.zeros(len(P), int), np.zeros((len(P), 3))
    d00, d01, d11 = (ab * ab).sum(1), (ab * ac).sum(1), (ac * ac).sum(1)
    den = np.maximum(d00 * d11 - d01 * d01, 1e-18)
    for i, p in enumerate(P):
        ap = p - A
        d20, d21 = (ap * ab).sum(1), (ap * ac).sum(1)
        v, w = (d11 * d20 - d01 * d21) / den, (d00 * d21 - d01 * d20) / den
        cand = [np.stack([1 - v - w, v, w], 1)]
        inside = (v >= 0) & (w >= 0) & (v + w <= 1)
        t = np.clip(d20 / np.maximum(d00, 1e-18), 0, 1); cand.append(np.stack([1 - t, t, 0 * t], 1))
        t = np.clip(d21 / np.maximum(d11, 1e-18), 0, 1); cand.append(np.stack([1 - t, 0 * t, t], 1))
        bc = C - B
        t = np.clip(((p - B) * bc).sum(1) / np.maximum((bc * bc).sum(1), 1e-18), 0, 1); cand.append(np.stack([0 * t, 1 - t, t], 1))
        best = None
        for k, b in enumerate(cand):
            q = b[:, :1] * A + b[:, 1:2] * B + b[:, 2:] * C
            d = ((q - p) ** 2).sum(1)
            if k == 0:
                d = np.where(inside, d, np.inf)
            j = d.argmin()
            if best is None or d[j] < best[0]:
                best = (d[j], j, b[j], q[j])
        out_t[i], out_b[i], out_p[i] = best[1], best[2], best[3]
    return out_p, out_t, out_b


def sample_weights(points, skin):
    _, t, b = closest(points, skin)
    return (skin.w[skin.tris[t]] * b[..., None]).sum(1)


def push_out(points, skin, gap, rounds=3):
    """Moves points that are inside skin or closer than gap to its surface outwards."""
    P = np.array(points, float)
    n = unit(np.cross(skin.pos[skin.tris[:, 1]] - skin.pos[skin.tris[:, 0]], skin.pos[skin.tris[:, 2]] - skin.pos[skin.tris[:, 0]]))
    for _ in range(rounds):
        q, t, _ = closest(P, skin)
        d = ((P - q) * n[t]).sum(1)
        m = d < gap
        P[m] += n[t[m]] * (gap - d[m])[:, None]
    return P


def rays(o, d, skin, far=1e9, cull=True, chunk=2500):
    """Nearest hit distance of rays o + t*d (inf = none). cull: a triangle only blocks rays that leave through its front."""
    if far < 1 and len(o) > 300:                                    # short rays: neighbours together, each group only with the triangles near it
        q = skin.pos[skin.tris]; lo, hi = q.min(1), q.max(1); res = np.full(len(o), np.inf)
        order = np.lexsort((o[:, 0], np.floor(o[:, 1] / .08), np.floor(o[:, 2] / .08)))
        for i in np.array_split(order, len(o) // 150):
            a, b = np.minimum(o[i], o[i] + d[i] * far).min(0) - 1e-3, np.maximum(o[i], o[i] + d[i] * far).max(0) + 1e-3
            near = ((hi > a) & (lo < b)).all(1)
            if near.any():
                res[i] = rays(o[i], d[i], Skin(skin.pos, skin.nrm, skin.uv, skin.col, skin.w, skin.tris[near]), far, cull)
        return res
    A = skin.pos[skin.tris[:, 0]]
    e1, e2 = skin.pos[skin.tris[:, 1]] - A, skin.pos[skin.tris[:, 2]] - A
    n = np.cross(e1, e2)
    res = np.full(len(o), np.inf)
    for k in range(0, len(o), chunk):
        O, D = o[k:k + chunk].astype(np.float32), d[k:k + chunk].astype(np.float32)
        nd = D @ n.T.astype(np.float32)
        with np.errstate(divide="ignore", invalid="ignore"):
            t = ((A * n).sum(1).astype(np.float32) - O @ n.T.astype(np.float32)) / nd
        ok = (t > 2e-4) & (t < far) & ((nd > 0) if cull else True)
        i, j = np.nonzero(ok)
        p = O[i] + t[i, j][:, None] * D[i] - A[j]
        c1, c2 = np.cross(p, e2[j]), np.cross(e1[j], p)
        nn = (n[j] ** 2).sum(1)
        v, w = (c1 * n[j]).sum(1) / nn, (c2 * n[j]).sum(1) / nn
        hit = (v >= -1e-4) & (w >= -1e-4) & (v + w <= 1 + 1e-4)
        np.minimum.at(res, k + i[hit], t[i[hit], j[hit]])
    return res


def sphere(n):
    i = np.arange(n) + .5
    z, a = 1 - 2 * i / n, np.pi * (1 + 5 ** .5) * i
    r = np.sqrt(1 - z * z)
    return np.c_[r * np.cos(a), r * np.sin(a), z]


def occlusion(skin, world, far=.09, n=48, lift=.002):
    """Share of the hemisphere above every vertex that is blocked within `far` metres, near blockers count more."""
    from scipy.spatial import cKDTree
    dirs = sphere(n * 2)
    N, out = unit(skin.nrm), np.zeros(len(skin.pos))
    A, B, C = (world.pos[world.tris[:, k]] for k in range(3))
    mid = (A + B + C) / 3
    size = np.sqrt(np.max([((q - mid) ** 2).sum(1) for q in (A, B, C)], axis=0))
    small = size < .05                                  # few big triangles are always tested, small ones by distance
    idx, big = np.nonzero(small)[0], np.nonzero(~small)[0]
    near = cKDTree(mid[small]).query_ball_point(skin.pos, far + .05)
    e1, e2 = B - A, C - A
    cr = np.cross(e1, e2); nn = np.maximum((cr ** 2).sum(1), 1e-20)
    for i, (p, m) in enumerate(zip(skin.pos + N * lift, N)):
        k = np.r_[idx[near[i]], big]
        dot = dirs @ m; use = dot > .08
        D, dot = dirs[use], dot[use]
        nd = D @ cr[k].T
        with np.errstate(divide="ignore", invalid="ignore"):
            t = ((A[k] - p) * cr[k]).sum(1) / nd
        r, c = np.nonzero((t > 2e-4) & (t < far))
        q = p + t[r, c][:, None] * D[r] - A[k[c]]
        v = (np.cross(q, e2[k[c]]) * cr[k[c]]).sum(1) / nn[k[c]]
        w = (np.cross(e1[k[c]], q) * cr[k[c]]).sum(1) / nn[k[c]]
        h = (v >= -1e-4) & (w >= -1e-4) & (v + w <= 1.0001)
        best = np.full(len(D), far)
        np.minimum.at(best, r[h], t[r[h], c[h]])
        out[i] = ((1 - best / far) ** .6 * dot).sum() / dot.sum()
    return out


def visible(skin, world, n=160):
    """Triangles of skin that can be seen from outside through the front faces of world."""
    dirs = sphere(n)
    T = skin.pos[skin.tris]
    N = unit(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]))
    seen = np.zeros(len(T), bool)
    for b in ((1 / 3,) * 3, (.8, .1, .1), (.1, .8, .1), (.1, .1, .8)):
        p = np.einsum("k,nkj->nj", np.array(b), T) + N * 5e-4
        i, j = np.nonzero((N @ dirs.T > .03) & ~seen[:, None])
        t = rays(p[i], dirs[j], world)
        seen |= np.bincount(i, ~np.isfinite(t), len(T)) > 0
    return seen


# ---------------------------------------------------------------- skeleton and animation

def _chunks(path, want):
    """Reads the skeleton or skeleton_anim chunks of a BRF."""
    d = open(path, "rb").read(); r = brfany._R(d); r.path = path
    skip = {"texture": brf_tool.read_texture, "shader": brf_tool.read_shader, "material": brf_tool.read_material, "body": brf_tool.skip_body,
            "skeleton": brf_tool.skip_skeleton, "skeleton_anim": brf_tool.skip_skeleton_anim}
    out = {}
    while True:
        t = r.tag()
        if t == "end":
            return out
        if t == "rfver ":
            r.u32()
        elif t == "mesh":
            for _ in range(r.u32()):
                brfmesh.read_mesh(r)
        elif t == want == "skeleton":
            for _ in range(r.u32()):
                name = r.tag(); out[name] = bones = []
                for _ in range(r.u32()):
                    parent = r.i32(); bone = r.tag(); r.i32()
                    bones.append((parent, bone, np.array(struct.unpack("<12f", r.raw(48)))))
        elif t == want == "skeleton_anim":
            for _ in range(r.u32()):
                name = r.tag(); rot = []
                for _ in range(r.u32()):
                    rot.append([(struct.unpack("<i", r.raw(4))[0], np.array(struct.unpack("<4f", r.raw(16)))) for _ in range(r.u32())])
                pos = [(struct.unpack("<i", r.raw(4))[0], np.array(struct.unpack("<3f", r.raw(12)))) for _ in range(r.u32())]
                out[name] = (rot, pos)
        else:
            skip[t](r)


def skeleton(path, name="skel_human"):
    return _chunks(path, "skeleton")[name]


def animations(path):
    return _chunks(path, "skeleton_anim")


def _local(v):
    M = np.eye(4)
    M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = v[:3], v[3:6], v[6:9], v[9:]
    return M


def rest_pose(skel):
    G = []
    for parent, _, v in skel:
        G.append(_local(v) if parent < 0 else G[parent] @ _local(v))
    return np.array(G)


def pose(skel, local_rot, root=None):
    """Global bone matrices from one 3x3 rotation per bone (columns = axes in the parent)."""
    G = []
    for i, (parent, _, v) in enumerate(skel):
        M = _local(v); M[:3, :3] = local_rot[i]
        if parent < 0 and root is not None:
            M[:3, 3] = root
        G.append(M if parent < 0 else G[parent] @ M)
    return np.array(G)


def quat(q):
    """Quaternion of the BRF (x, y, z, w) as matrix."""
    x, y, z, w = q / np.linalg.norm(q)
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def deform(skin, rest, G):
    """Linear blend skinning like the vertex shader."""
    M = G @ np.linalg.inv(rest)
    X = np.einsum("nb,bij->nij", limit(skin.w), M)
    out = skin.copy()
    out.pos = np.einsum("nij,nj->ni", X[:, :3, :3], skin.pos) + X[:, :3, 3]
    out.nrm = unit(np.einsum("nij,nj->ni", X[:, :3, :3], skin.nrm))
    return out


def weld(k, turn=.5):
    """Merges vertices with the same place and UV whose normals do not differ much. Weights, normals and colours are averaged."""
    _, inv = np.unique(np.c_[k.pos.round(5), k.uv.round(4)], axis=0, return_inverse=True); inv = inv.ravel(); n = unit(k.nrm)
    to = np.arange(len(k.pos)); seen = {}
    for i in range(len(to)):
        for j in seen.setdefault(inv[i], []):
            if n[i] @ n[j] > turn:
                to[i] = j
                break
        else:
            seen[inv[i]].append(i)
    first, to = np.unique(to, return_inverse=True); count = np.bincount(to)[:, None]
    mean = lambda v: np.stack([np.bincount(to, v[:, c]) for c in range(v.shape[1])], 1) / count
    r = Skin(k.pos[first], unit(mean(n)), k.uv[first], mean(k.col), mean(k.w), to[k.tris])
    return r.keep((np.diff(np.sort(r.tris, axis=1), axis=1) > 0).all(1))


def lining(k, top, thick=.004, shade=.45):
    """Inner side of a skirt with a ceiling between the legs, cut from its outer side k: the same points and weights, so nothing opens
    in any pose, and the points of the hem are shared, so there is no slit between the two. top: height of the ceiling."""
    from lamellar import split
    s, _ = split(k, k.pos[:, 2].copy(), top)
    s = s.keep(s.pos[s.tris][..., 2].max(1) < top + 1e-4)
    _, first, inv = np.unique(np.round(s.pos, 4), axis=0, return_index=True, return_inverse=True); inv = inv.ravel()
    n = np.zeros((len(first), 3)); np.add.at(n, inv, s.nrm); n = unit(n * [1, 1, 0] + [0, 0, 1e-9])
    pos, w, t = s.pos[first].copy(), s.w[first], inv[s.tris]
    e = np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]); key = np.sort(e, axis=1)
    _, back, count = np.unique(key, axis=0, return_inverse=True, return_counts=True); e = e[count[back.ravel()] == 1]
    hem = pos[e][..., 2].mean(1) < pos[:, 2].min() + .3 * (top - pos[:, 2].min())
    free = np.ones(len(pos), bool); free[e[hem].ravel()] = False
    pos -= n * thick * free[:, None]
    s.pos, s.w, s.nrm, s.tris = pos[inv], w[inv], -s.nrm, s.tris[:, ::-1].copy()
    s.col = s.col * shade
    e = e[~hem]                                                     # (from, to) of every edge at the top
    rim = np.unique(e); mid = len(rim); at = np.searchsorted(rim, e)
    c = pos[rim].mean(0); cw = w[rim].mean(0)
    p = np.r_[pos[rim], [c]]; cw = np.where(np.argsort(np.argsort(-cw)) < 4, cw, 0); ww = np.r_[w[rim], [cw / cw.sum()]]
    uv = s.uv[first[rim]].mean(0)
    fan = Skin(p, np.repeat([[0, 0, -1.0]], mid + 1, 0), np.repeat([uv], mid + 1, 0), np.full((mid + 1, 3), shade * .55), ww, np.c_[at, np.full(len(at), mid)])
    f = np.cross(p[fan.tris[:, 1]] - p[fan.tris[:, 0]], p[fan.tris[:, 2]] - p[fan.tris[:, 0]])[:, 2]
    if f.sum() > 0:
        fan.tris = fan.tris[:, ::-1].copy()
    r = join([s, fan]); q = r.pos[r.tris]
    return r.keep(np.linalg.norm(np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]), axis=1) > 1e-7)
