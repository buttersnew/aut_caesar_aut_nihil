"""Compose new meshes from parts of existing meshes.
Item keys: src, parts ([idx] or "all"), at [x,y] (group center), dx/dy/dz, rot (deg about z),
scale (number or [sx,sy,sz], in the source frame, z from 0), top (place so max z == top),
box [x0,x1,y0,y1,z0,z1] (stretch the group's bounding box onto this box; no rotation)."""
import sys, math, struct
sys.path.insert(0, __file__.rsplit("\\", 1)[0])
from brfmesh import read_brf, write_brf, components, bbox

_parts_cache = {}
def sorted_parts(m):
    k = id(m)
    if k not in _parts_cache:
        _parts_cache[k] = sorted(components(m), key=lambda c: -len(c))  # same order as render.py
    return _parts_cache[k]

def compose(meshes, name, spec, color=None):
    out = None
    for item in spec:
        m = meshes[item["src"]]
        if out is None:
            out = dict(name=name, flags=m["flags"], material=m["material"], pos=[], bones=[], frames=[], verts=[], tris=[])
        assert m["material"] == out["material"], f"{name}: material mismatch {m['material']} vs {out['material']}"
        assert m["flags"] == out["flags"], f"{name}: vertex format mismatch"
        parts = sorted_parts(m)
        tris = list(range(len(m["tris"]))) if item.get("parts", "all") == "all" else [t for i in item["parts"] for t in parts[i]]
        lo, hi = bbox(m, tris)
        cx, cy = (lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2
        if "box" in item:
            x0, x1, y0, y1, z0, z1 = item["box"]
            S = [(x1 - x0) / (hi[0] - lo[0]), (y1 - y0) / (hi[1] - lo[1]), (z1 - z0) / (hi[2] - lo[2])]
            a = 0.0
            def tf(p):
                return (x0 + (p[0] - lo[0]) * S[0], y0 + (p[1] - lo[1]) * S[1], z0 + (p[2] - lo[2]) * S[2])
        else:
            sc = item.get("scale", 1.0)
            S = list(sc) if isinstance(sc, (list, tuple)) else [sc, sc, sc]
            a = math.radians(item.get("rot", 0))
            c, s = math.cos(a), math.sin(a)
            dx, dy, dz = item.get("dx", 0), item.get("dy", 0), item.get("dz", 0)
            if "at" in item:
                dx, dy = item["at"][0] - cx, item["at"][1] - cy
            if "top" in item:
                dz = item["top"] - hi[2] * S[2]
            def tf(p, c=c, s=s, S=S, cx=cx, cy=cy, dx=dx, dy=dy, dz=dz):
                x, y, z = (p[0] - cx) * S[0], (p[1] - cy) * S[1], p[2] * S[2]
                return (x * c - y * s + cx + dx, x * s + y * c + cy + dy, z + dz)
        ca, sa = math.cos(a), math.sin(a)
        def tn(n):
            x, y, z = n[0] / S[0], n[1] / S[1], n[2] / S[2]
            x, y = x * ca - y * sa, x * sa + y * ca
            l = math.sqrt(x * x + y * y + z * z) or 1.0
            return (x / l, y / l, z / l)
        pmap, vmap = {}, {}
        uvmap = item.get("uv")  # {"top": [u0,v0,u1,v1], "side": [...]}: planar texture per box face
        for t in tris:
            new = []
            if uvmap:
                P = [tf(m["pos"][m["verts"][vi][0]]) for vi in m["tris"][t]]
                ux = [P[1][k] - P[0][k] for k in range(3)]; uy = [P[2][k] - P[0][k] for k in range(3)]
                fn = [ux[1] * uy[2] - ux[2] * uy[1], ux[2] * uy[0] - ux[0] * uy[2], ux[0] * uy[1] - ux[1] * uy[0]]
                axis = max(range(3), key=lambda k: abs(fn[k]))
                x0, x1, y0, y1, z0, z1 = item["box"]
                ext = {0: (x0, x1), 1: (y0, y1), 2: (z0, z1)}
                if axis == 2:
                    ra, rb, rect = 0, 1, uvmap["top"]
                else:
                    ra, rb, rect = (1 if axis == 0 else 0), 2, uvmap["side"]
            for vi in m["tris"][t]:
                if uvmap:  # unshared corner with its own texture coordinates
                    p3 = tf(m["pos"][m["verts"][vi][0]])
                    out["pos"].append(p3)
                    rest = bytearray(m["verts"][vi][1])
                    struct.pack_into("<3f", rest, 4, *tn(struct.unpack_from("<3f", rest, 4)))
                    if color is not None:
                        rest[0:4] = color
                    a = (p3[ra] - ext[ra][0]) / ((ext[ra][1] - ext[ra][0]) or 1)
                    b = (p3[rb] - ext[rb][0]) / ((ext[rb][1] - ext[rb][0]) or 1)
                    u = rect[0] + a * (rect[2] - rect[0])
                    v = rect[3] - b * (rect[3] - rect[1])  # image row: grows downwards, z grows upwards
                    struct.pack_into("<2f", rest, len(rest) - 8, u, 1.0 - v)  # BRF v counts from the image bottom
                    out["verts"].append([len(out["pos"]) - 1, bytes(rest)])
                    new.append(len(out["verts"]) - 1)
                    continue
                if vi not in vmap:
                    pi = m["verts"][vi][0]
                    if pi not in pmap:
                        out["pos"].append(tf(m["pos"][pi]))
                        pmap[pi] = len(out["pos"]) - 1
                    rest = bytearray(m["verts"][vi][1])
                    struct.pack_into("<3f", rest, 4, *tn(struct.unpack_from("<3f", rest, 4)))
                    if out["flags"] & 0x10000:
                        struct.pack_into("<3f", rest, 16, *tn(struct.unpack_from("<3f", rest, 16)))
                    if color is not None:
                        rest[0:4] = color
                    out["verts"].append([pmap[pi], bytes(rest)])
                    vmap[vi] = len(out["verts"]) - 1
                new.append(vmap[vi])
            # mirrored scale (negative determinant) would flip winding; keep positive scales only
            out["tris"].append(tuple(new))
    return out

def save(path, meshes):
    data = write_brf([("rfver ", struct.pack("<I", 1)), ("mesh", meshes), ("end", b"")])
    open(path, "wb").write(data)
    assert write_brf(read_brf(path)) == data
