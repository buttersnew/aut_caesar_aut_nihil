"""Build scene prop meshes from existing meshes, one submesh per material.

A scene prop mesh "x" is drawn together with all meshes named "x.<n>" (e.g. suspension_bridge_a,
suspension_bridge_a.1, suspension_bridge_a.2). Every submesh has its own material, so parts with
different materials can be combined: pieces with the same material are merged into one submesh.

Piece keys (see map_icons/compose.py): src, parts, at [x,y], dx/dy/dz, rot (deg about z), scale,
plus base (place so min z == base) and top (place so max z == top).
"""
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import brfany  # noqa: E402  (also puts map_icons and brf_tool on the path)
import brf_tool  # noqa: E402
import brfmesh  # noqa: E402
from brfmesh import bbox  # noqa: E402
from compose import compose, sorted_parts, save  # noqa: E402
from render import project, png, mesh_tris, mesh_uvs, text  # noqa: E402,F401  (png, text used by design.py)
from dds import decode  # noqa: E402

EMBED = 0.006  # a filled heap ends this far inside the wall of its bowl


def _resolve(meshes, item):
    """compose() takes dz; turn base/top into dz from the scaled bounding box of the chosen parts."""
    item = dict(item)
    m = meshes[item["src"]]
    if "base" in item or "top" in item:
        tris = list(range(len(m["tris"]))) if item.get("parts", "all") == "all" else \
            [t for i in item["parts"] for t in sorted_parts(m)[i]]
        lo, hi = bbox(m, tris)
        sc = item.get("scale", 1.0)
        sz = sc[2] if isinstance(sc, (list, tuple)) else sc
        if "base" in item:
            item["dz"] = item.pop("base") - lo[2] * sz
        else:
            item["dz"] = item.pop("top") - hi[2] * sz
    return item


def item_meshes(meshes, name, lod=0):
    """All submeshes of an item or prop mesh: name, name.<n> (not the LODs). With lod, the main mesh
    is replaced by name.lod<lod> where that exists."""
    main = meshes.get(f"{name}.lod{lod}") if lod else None
    main = main or meshes.get(name)
    subs = [m for k, m in sorted(meshes.items()) if re.fullmatch(re.escape(name) + r"\.\d+", k)]
    res = ([main] if main else []) + subs
    if not res:
        raise KeyError(f"no mesh {name}")
    return res


def _rot(rx, rz):
    ax, az = np.radians(rx), np.radians(rz)
    Rx = np.array([[1, 0, 0], [0, np.cos(ax), -np.sin(ax)], [0, np.sin(ax), np.cos(ax)]])
    Rz = np.array([[np.cos(az), -np.sin(az), 0], [np.sin(az), np.cos(az), 0], [0, 0, 1]])
    return Rz @ Rx


def place_item(meshes, piece, key):
    """Transformed copies of all submeshes of piece["item"], moved together as one object.
    Keys: item, lod, scale (uniform), rz0 (deg about z, first: 90 turns a shield's long axis x to y),
    rx (deg about x: 90 stands a weapon up / a shield on its edge), rz (deg about z, last),
    at [x, y] (centre of the item's bounding box), base / top / dz."""
    import struct
    srcs = item_meshes(meshes, piece["item"], piece.get("lod", 0))
    R = _rot(piece.get("rx", 0), piece.get("rz", 0)) @ _rot(0, piece.get("rz0", 0))
    s = piece.get("scale", 1.0)
    P = [np.array(m["pos"], np.float64) @ R.T * s for m in srcs]
    used = np.concatenate([p[[v[0] for v in m["verts"]]] for p, m in zip(P, srcs)])
    lo, hi = used.min(0), used.max(0)
    d = np.zeros(3)
    if "at" in piece:
        d[0] = piece["at"][0] - (lo[0] + hi[0]) / 2
        d[1] = piece["at"][1] - (lo[1] + hi[1]) / 2
    if "base" in piece:
        d[2] = piece["base"] - lo[2]
    elif "top" in piece:
        d[2] = piece["top"] - hi[2]
    d[2] += piece.get("dz", 0)
    out = []
    for i, (m, p) in enumerate(zip(srcs, P)):
        verts = []
        for idx, rest in m["verts"]:
            rest = bytearray(rest)
            n = np.array(struct.unpack_from("<3f", rest, 4)) @ R.T
            struct.pack_into("<3f", rest, 4, *(n / (np.linalg.norm(n) or 1)))
            if m["flags"] & 0x10000:
                t = np.array(struct.unpack_from("<3f", rest, 16)) @ R.T
                struct.pack_into("<3f", rest, 16, *(t / (np.linalg.norm(t) or 1)))
            verts.append([idx, bytes(rest)])
        k = f"{key}#{i}"
        meshes[k] = dict(m, name=k, pos=[tuple(v) for v in p + d], verts=verts, frames=[], bones=[])
        out.append(k)
    if "fill" in piece:
        fill_cavity(meshes, out, piece)
    return out


def cavity_radius(C, z, n=72, step=0.002):
    """Radius of the open cavity of a container (triangles C, centred on the origin) at height z, for
    n directions: how far out from the middle its surface stays below z."""
    ang = np.arange(n) * 2 * np.pi / n
    r = np.arange(0, np.abs(C[:, :, :2]).max() * 1.5, step)
    pts = np.stack([np.outer(np.cos(ang), r).ravel(), np.outer(np.sin(ang), r).ravel()], 1)
    H = surface_height(C, pts).reshape(n, -1)
    wall = np.isnan(H) | (H >= z)
    if wall[:, 0].any() or not wall.any(1).all():
        raise ValueError(f"no closed cavity at height {z}")
    return ang, r[wall.argmax(1)]


def fill_cavity(meshes, keys, piece):
    """Shape a placed heap to its container: its uneven outline is stretched to the inner wall in every
    direction and levelled at one height, the fruits in the middle keep their relief on a low dome.
    piece["fill"] = dict(container, base, rz, depth (edge below the rim), dome). The edge ends a little
    inside the wall (EMBED), so no gap is left."""
    f = piece["fill"]
    C = local_tris(meshes, f["container"], f.get("rz", 0))
    level = C[:, :, 2].max() - f["depth"]
    ang, wall = cavity_radius(C, level)
    c = np.array(piece["at"], np.float64)
    T = np.concatenate([mesh_tris(meshes[k]) for k in keys]).astype(np.float64)
    T[:, :, :2] -= c
    # outline of the heap: farthest point of its edges in every direction, and the height there
    w = np.linspace(0, 1, 9)[:, None, None]
    S = np.concatenate([(T[:, i] * (1 - w) + T[:, (i + 1) % 3] * w).reshape(-1, 3) for i in range(3)])
    n = len(ang)
    b = np.round(np.arctan2(S[:, 1], S[:, 0]) / (2 * np.pi / n)).astype(int) % n
    r = np.hypot(S[:, 0], S[:, 1])
    rim, edge = np.zeros(n), np.zeros(n)
    for i in range(n):
        q = np.flatnonzero(b == i)
        j = q[r[q].argmax()]
        rim[i], edge[i] = r[j], S[j, 2]
    mid = np.median(S[r < 0.25 * rim.mean(), 2])
    per = 2 * np.pi
    for k in keys:
        P = np.array(meshes[k]["pos"], np.float64)
        d = P[:, :2] - c
        a, rr = np.arctan2(d[:, 1], d[:, 0]) % per, np.hypot(d[:, 0], d[:, 1])
        t = np.minimum(rr / np.interp(a, ang, rim, period=per), 1)
        relief = P[:, 2] - (mid * (1 - t) + np.interp(a, ang, edge, period=per) * t)
        R = np.interp(a, ang, wall, period=per) + EMBED
        z = f["base"] + level + f["dome"] * (1 - t ** 2) + relief * (1 - t ** 4)
        meshes[k]["pos"] = [tuple(v) for v in np.stack([c[0] + np.cos(a) * R * t, c[1] + np.sin(a) * R * t, z], 1)]


def surface_height(T, pts, chunk=256):
    """Highest z at which the vertical line through each point (x, y) crosses one of the triangles T
    (n, 3, 3); nan where it crosses none (outside the mesh seen from above)."""
    a, b, c = T[:, 0], T[:, 1], T[:, 2]
    d = (b[:, 1] - c[:, 1]) * (a[:, 0] - c[:, 0]) + (c[:, 0] - b[:, 0]) * (a[:, 1] - c[:, 1])
    ok = np.abs(d) > 1e-12
    d = np.where(ok, d, 1.0)
    out = np.empty(len(pts))
    for s in range(0, len(pts), chunk):
        x, y = pts[s:s + chunk, 0][:, None], pts[s:s + chunk, 1][:, None]
        w0 = ((b[:, 1] - c[:, 1]) * (x - c[:, 0]) + (c[:, 0] - b[:, 0]) * (y - c[:, 1])) / d
        w1 = ((c[:, 1] - a[:, 1]) * (x - c[:, 0]) + (a[:, 0] - c[:, 0]) * (y - c[:, 1])) / d
        w2 = 1 - w0 - w1
        e = -1e-9
        ins = ok & (w0 >= e) & (w1 >= e) & (w2 >= e)
        z = np.where(ins, w0 * a[:, 2] + w1 * b[:, 2] + w2 * c[:, 2], -np.inf).max(1)
        out[s:s + chunk] = np.where(np.isinf(z), np.nan, z)
    return out


def clipping(container_tris, heap_pts, tol=0.005):
    """Points of a heap that are not in the open cavity of its container: outside the container seen
    from above, or with a part of the container above them (in its floor, walls or under its rim)."""
    H = surface_height(container_tris, heap_pts)
    return np.isnan(H) | (H > heap_pts[:, 2] + tol)


def local_tris(meshes, name, rz=0.0, scale=1.0, lod=0):
    """Triangles of an item as place_item puts it with at [0, 0] and base 0."""
    T = np.concatenate([mesh_tris(m) for m in item_meshes(meshes, name, lod)]) @ _rot(0, rz).T * scale
    P = T.reshape(-1, 3)
    lo, hi = P.min(0), P.max(0)
    return T - np.array([(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2]])


def fit_heap(meshes, container, heap, rz=0.0, above=0.03, scales=None):
    """Largest scale and lowest lift (above the container's base) at which the heap lies completely in
    the cavity of the container and rises at most `above` over its rim. Returns (scale, lift)."""
    C = local_tris(meshes, container, rz)
    rim = C[:, :, 2].max()
    H0 = local_tris(meshes, heap, rz).reshape(-1, 3)
    for s in (scales if scales is not None else np.arange(3.0, 0.29, -0.02)):
        P = H0 * s
        Hs = surface_height(C, P)
        if np.isnan(Hs).any():
            continue
        lift = float(np.max(Hs - P[:, 2])) + 0.006
        if lift + P[:, 2].max() <= rim + above:
            return round(float(s), 3), round(lift, 4)
    raise ValueError(f"{heap} does not fit into {container}")


def overlaps(meshes, pieces, min_z=0.02, margin=0.005):
    """Pairs of placed items (pieces with "at") whose bounding boxes intersect: items stuck in each
    other. Pieces with the same "group" (food on its plate, a heap in its bowl, a spear in its rack)
    may touch. A piece marked "inside" (a heap) is checked against the real surface of the container
    of its group instead (see clipping()). Uses the copies place_item stored under "<key>#<n>"."""
    boxes = []
    for n, it in enumerate(pieces):
        if "item" not in it or "at" not in it:
            continue
        ks = [k for k in meshes if isinstance(k, str) and k.startswith(f"{it['_key']}#")]
        P = np.concatenate([np.array(meshes[k]["pos"])[[v[0] for v in meshes[k]["verts"]]] for k in ks])
        T = np.concatenate([mesh_tris(meshes[k]) for k in ks])
        boxes.append((n, it["item"], it.get("group"), P.min(0), P.max(0), it.get("inside"), P, T))
    res = []
    # a heap marked "inside" must lie in the open cavity of its container (same group)
    for a in boxes:
        if not a[5]:
            continue
        for b in boxes:
            if b is not a and b[2] == a[2] and not b[5]:
                bad = clipping(b[7], a[6])
                if bad.any():
                    res.append(f"{a[1]} (piece {a[0]}) clips through {b[1]} (piece {b[0]}): "
                               f"{bad.sum()} of {len(bad)} vertices")
    for i in range(len(boxes)):
        for j in range(i + 1, len(boxes)):
            a, b = boxes[i], boxes[j]
            if a[2] is not None and a[2] == b[2]:
                continue
            lo, hi = np.maximum(a[3], b[3]), np.minimum(a[4], b[4])
            if hi[0] - lo[0] > margin and hi[1] - lo[1] > margin and hi[2] - lo[2] > min_z:
                res.append(f"{a[1]} (piece {a[0]}) and {b[1]} (piece {b[0]})")
    return res


def build(meshes, name, pieces):
    """Returns the submeshes [name, name.1, ...], one per material (and vertex format), in order of
    first use. A piece is either a mesh part (src, see compose.py) or a whole item (item, see place_item)."""
    groups = {}
    for n, it in enumerate(pieces):
        if "item" in it:
            it["_key"] = f"{name}:{n}"
            for k in place_item(meshes, it, it["_key"]):
                m = meshes[k]
                groups.setdefault((m["material"], m["flags"]), []).append(dict(src=k))
        else:
            m = meshes[it["src"]]
            groups.setdefault((m["material"], m["flags"]), []).append(_resolve(meshes, it))
    out = []
    for i, items in enumerate(groups.values()):
        out.append(compose(meshes, name if i == 0 else f"{name}.{i}", items))
    return out


def base_name(mesh_name):
    """Prop a mesh belongs to: "x.3" -> "x" (submesh), "x.lod1" -> "x" (level of detail)."""
    return re.sub(r"\.(\d+|lod\d+)$", "", mesh_name)


def read_chunks(path):
    """Like brfmesh.read_brf, but for files with any chunks: everything except meshes stays raw bytes."""
    import brfany
    d = open(path, "rb").read()
    r = brfany._R(d)
    r.path = path
    skip = {"rfver ": lambda r: r.u32(), "texture": brf_tool.read_texture, "shader": brf_tool.read_shader,
            "material": brf_tool.read_material, "body": brf_tool.skip_body,
            "skeleton": brf_tool.skip_skeleton, "skeleton_anim": brf_tool.skip_skeleton_anim}
    out = []
    while True:
        t = r.tag()
        if t == "end":
            out.append((t, b""))
            break
        if t == "mesh":
            out.append((t, [brfmesh.read_mesh(r) for _ in range(r.u32())]))
        else:
            start = r.p
            skip[t](r)
            out.append((t, d[start:r.p]))
    if brfmesh.write_brf(out) != d:
        raise ValueError(f"{path}: does not re-encode byte for byte, not touched")
    return out


def append(path, submeshes):
    """Add props to a BRF (created if missing). Meshes of a prop with the same name are replaced, all
    other meshes stay in their order; other chunks (collision bodies...) are kept unchanged."""
    chunks = read_chunks(path) if os.path.exists(path) else []
    old = [m for t, p in chunks if t == "mesh" for m in p]
    by_prop = {}
    for m in submeshes:
        by_prop.setdefault(base_name(m["name"]), []).append(m)
    # a replaced prop keeps its place in the file (OpenBRF lists meshes in file order), new ones go last
    out, done = [], set()
    for m in old:
        b = base_name(m["name"])
        if b in by_prop:
            if b not in done:
                out += by_prop[b]
                done.add(b)
        else:
            out.append(m)
    for b, ms in by_prop.items():
        if b not in done:
            out += ms
    replaced = sorted(done)
    if any(t not in ("rfver ", "mesh", "end") for t, _ in chunks):
        new, placed = [], False
        for t, p in chunks:
            if t == "mesh" or (t == "end" and not placed):  # all meshes go where the first ones were
                if not placed:
                    new.append(("mesh", out))
                    placed = True
                if t == "mesh":
                    continue
            new.append((t, p))
        data = brfmesh.write_brf(new)
        with open(path, "wb") as f:
            f.write(data)
    else:
        save(path, out)
    print(f"{path}: replaced {replaced or 'none'} in place, added {sorted(set(by_prop) - done) or 'none'}, "
          f"now {len(out)} meshes")


def materials(resource_dir):
    """{material: diffuse texture} from every BRF in the folder."""
    res = {}
    for f in sorted(os.listdir(resource_dir)):
        if not f.lower().endswith(".brf"):
            continue
        try:
            secs = brf_tool.read_brf(os.path.join(resource_dir, f))
        except Exception:
            continue
        for t, data in secs:
            if t == "material":
                for m in data:
                    res.setdefault(m["name"], m["diffuse_a"])
    return res


_tex_cache = {}


def texture(name, tex_dirs):
    if name not in _tex_cache:
        _tex_cache[name] = None
        for d in tex_dirs:
            p = os.path.join(d, name + ".dds")
            if os.path.exists(p):
                try:
                    _tex_cache[name] = decode(p)
                except Exception as e:
                    print("cannot decode", p, e)
                break
    return _tex_cache[name]


def render(submeshes, mats, tex_dirs, size=600, az=-55, el=30, ground=None):
    """Textured z-buffer render of several submeshes with their own textures."""
    T, UV, TX = [], [], []
    texs = []
    for m in submeshes:
        tr = mesh_tris(m)
        T.append(tr)
        UV.append(mesh_uvs(m))
        texs.append(texture(mats.get(m["material"], m["material"]), tex_dirs))
        TX.append(np.full(len(tr), len(texs) - 1))
    tris, uvs, tix = np.concatenate(T), np.concatenate(UV), np.concatenate(TX)
    n_mesh = len(tris)
    if ground is not None:
        lo, hi = tris.reshape(-1, 3).min(0) - 0.5, tris.reshape(-1, 3).max(0) + 0.5
        a, b, c, d = (lo[0], lo[1], ground), (hi[0], lo[1], ground), (hi[0], hi[1], ground), (lo[0], hi[1], ground)
        tris = np.concatenate([tris, np.array([(a, b, c), (a, c, d)], np.float64)])
    img = np.full((size, size, 3), 40, np.float32)
    zb = np.full((size, size), np.inf)
    Q = project(tris.reshape(-1, 3), az, el).reshape(-1, 3, 3)
    QM = Q[:n_mesh]
    lo2, hi2 = QM[:, :, :2].reshape(-1, 2).min(0), QM[:, :, :2].reshape(-1, 2).max(0)
    c, r = (lo2 + hi2) / 2, max(hi2 - lo2) / 2 * 1.08 + 1e-6
    s = (size / 2 - 4) / r
    n = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
    L = np.array([0.4, -0.5, 0.77])
    L /= np.linalg.norm(L)
    lum = 0.3 + 0.7 * np.abs(n @ L)
    for t in range(len(Q)):
        px = (Q[t, :, 0] - c[0]) * s + size / 2
        py = size / 2 - (Q[t, :, 1] - c[1]) * s
        dz = Q[t, :, 2]
        x0, x1 = max(int(px.min()), 0), min(int(px.max()) + 1, size - 1)
        y0, y1 = max(int(py.min()), 0), min(int(py.max()) + 1, size - 1)
        if x0 > x1 or y0 > y1:
            continue
        X, Y = np.meshgrid(np.arange(x0, x1 + 1) + .5, np.arange(y0, y1 + 1) + .5)
        (ax, bx, cx), (ay, by, cy) = px, py
        d = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        if abs(d) < 1e-9:
            continue
        w0 = ((by - cy) * (X - cx) + (cx - bx) * (Y - cy)) / d
        w1 = ((cy - ay) * (X - cx) + (ax - cx) * (Y - cy)) / d
        w2 = 1 - w0 - w1
        inside = (w0 >= 0) & (w1 >= 0) & (w2 >= 0)
        z = w0 * dz[0] + w1 * dz[1] + w2 * dz[2]
        sub = zb[y0:y1 + 1, x0:x1 + 1]
        upd = inside & (z < sub)
        if t >= n_mesh:
            sub[upd] = z[upd]
            img[y0:y1 + 1, x0:x1 + 1][upd] = (95, 85, 60)
            continue
        tex = texs[tix[t]]
        if tex is not None:
            uu = (w0 * uvs[t, 0, 0] + w1 * uvs[t, 1, 0] + w2 * uvs[t, 2, 0]) % 1.0
            vv = (w0 * uvs[t, 0, 1] + w1 * uvs[t, 1, 1] + w2 * uvs[t, 2, 1]) % 1.0
            th, tw = tex.shape[:2]
            smp = tex[((1.0 - vv[upd]) * (th - 1)).astype(int), (uu[upd] * (tw - 1)).astype(int)]
            if smp.shape[-1] == 4:  # alpha-tested leaves, cloth edges
                keep = smp[:, 3] > 100
                idx = np.argwhere(upd)[keep]
                upd = np.zeros_like(upd)
                upd[idx[:, 0], idx[:, 1]] = True
                smp = smp[keep]
            sub[upd] = z[upd]
            img[y0:y1 + 1, x0:x1 + 1][upd] = smp[:, :3] * (0.45 + 0.65 * lum[t])
        else:
            sub[upd] = z[upd]
            img[y0:y1 + 1, x0:x1 + 1][upd] = np.array([215, 185, 140]) * lum[t]
    return np.clip(img, 0, 255)


def sheet(path, views, labels=None):
    """views: list of images; written side by side."""
    img = np.concatenate(views, 1)
    if labels:
        w = views[0].shape[1]
        for i, l in enumerate(labels):
            text(img, i * w + 6, 6, l)
    png(path, img)
