"""Read/write Warband BRF mesh chunks (round-trip capable) and split meshes into connected parts."""
import struct, sys, io

class R:
    def __init__(s, d): s.d, s.p = d, 0
    def u32(s):
        v = struct.unpack_from("<I", s.d, s.p)[0]; s.p += 4; return v
    def i32(s):
        v = struct.unpack_from("<i", s.d, s.p)[0]; s.p += 4; return v
    def raw(s, n):
        v = s.d[s.p:s.p + n]; s.p += n; return v
    def tag(s):
        return s.raw(s.u32()).decode("latin-1")

def vsize(flags):
    if not flags & 0x20000: return 4 + 4 + 12 + 16
    if flags & 0x10000: return 4 + 4 + 12 + 13 + 8
    return 4 + 4 + 12 + 8

def read_mesh(r):
    m = dict(name=r.tag(), flags=r.u32(), material=r.tag())
    n = r.u32(); m["pos"] = [struct.unpack_from("<3f", r.raw(12)) for _ in range(n)]
    m["bones"] = []
    for _ in range(r.u32()):
        a = r.u32(); k = r.u32(); m["bones"].append((a, r.raw(8 * k), k))
    m["frames"] = []
    for _ in range(r.u32()):
        t = r.u32(); a = r.u32(); pa = r.raw(12 * a); b = r.u32(); pb = r.raw(12 * b)
        m["frames"].append((t, a, pa, b, pb))
    n = r.u32(); vs = vsize(m["flags"])
    m["verts"] = []
    for _ in range(n):
        raw = r.raw(vs); idx = struct.unpack_from("<I", raw)[0]
        m["verts"].append([idx, raw[4:]])
    n = r.i32(); m["tris"] = [struct.unpack_from("<3i", r.raw(12)) for _ in range(n)]
    return m

def w_tag(s): b = s.encode("latin-1"); return struct.pack("<I", len(b)) + b

def write_mesh(m):
    o = io.BytesIO()
    o.write(w_tag(m["name"])); o.write(struct.pack("<I", m["flags"])); o.write(w_tag(m["material"]))
    o.write(struct.pack("<I", len(m["pos"])))
    for p in m["pos"]: o.write(struct.pack("<3f", *p))
    o.write(struct.pack("<I", len(m["bones"])))
    for a, raw, k in m["bones"]: o.write(struct.pack("<II", a, k)); o.write(raw)
    o.write(struct.pack("<I", len(m["frames"])))
    for t, a, pa, b, pb in m["frames"]:
        o.write(struct.pack("<II", t, a)); o.write(pa); o.write(struct.pack("<I", b)); o.write(pb)
    o.write(struct.pack("<I", len(m["verts"])))
    for idx, rest in m["verts"]: o.write(struct.pack("<I", idx)); o.write(rest)
    o.write(struct.pack("<i", len(m["tris"])))
    for t in m["tris"]: o.write(struct.pack("<3i", *t))
    return o.getvalue()

def read_brf(path):
    """Returns list of (tag, payload) where payload is list of meshes for 'mesh' or raw bytes otherwise."""
    d = open(path, "rb").read(); r = R(d); out = []
    while True:
        t = r.tag()
        if t == "end": out.append(("end", b"")); break
        if t == "rfver ": out.append((t, r.raw(4))); continue
        if t != "mesh": raise ValueError("only rfver/mesh supported here: " + t)
        out.append((t, [read_mesh(r) for _ in range(r.u32())]))
    assert r.p == len(d)
    return out

def write_brf(chunks):
    o = io.BytesIO()
    for t, p in chunks:
        o.write(w_tag(t))
        if t == "mesh":
            o.write(struct.pack("<I", len(p)))
            for m in p: o.write(write_mesh(m))
        else: o.write(p)
    return o.getvalue()

def components(m):
    """Connected parts by shared positions. Returns list of triangle index lists."""
    par = list(range(len(m["pos"])))
    def f(x):
        while par[x] != x: par[x] = par[par[x]]; x = par[x]
        return x
    for t in m["tris"]:
        a, b, c = (m["verts"][i][0] for i in t)
        par[f(a)] = f(b); par[f(c)] = f(b)
    groups = {}
    for ti, t in enumerate(m["tris"]):
        groups.setdefault(f(m["verts"][t[0]][0]), []).append(ti)
    return list(groups.values())

def bbox(m, tris=None):
    ps = [m["pos"][m["verts"][i][0]] for t in (tris if tris is not None else range(len(m["tris"]))) for i in m["tris"][t]]
    return [min(p[k] for p in ps) for k in range(3)], [max(p[k] for p in ps) for k in range(3)]

if __name__ == "__main__":
    path = sys.argv[1]
    ch = read_brf(path)
    assert write_brf(ch) == open(path, "rb").read(), "round trip failed"
    print("round trip OK")
    for t, p in ch:
        if t != "mesh": continue
        for m in p:
            comps = components(m)
            lo, hi = bbox(m)
            print(f"{m['name']:34s} {m['material']:28s} fl={m['flags']:#x} v={len(m['verts'])} t={len(m['tris'])} fr={len(m['frames'])} parts={len(comps)} "
                  f"bb=({lo[0]:.2f},{lo[1]:.2f},{lo[2]:.2f})..({hi[0]:.2f},{hi[1]:.2f},{hi[2]:.2f})")
