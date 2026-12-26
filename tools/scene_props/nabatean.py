"""Nabataean castle props: retextured buildings, painted columns and rock-cut tomb facades.

    python nabatean.py <module folder> <props_acan.brf> <preview folder>

Uses existing materials only. The meshes and the collision bodies of the tomb facades are added to
<props_acan.brf>; meshes and bodies of the same name are replaced, everything else in it is kept.
"""
import os
import struct
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import brfany  # noqa: E402
import brf_tool  # noqa: E402
import prop  # noqa: E402

MAX_VERTS = 5000
BYZ = {"stucco_4": "stucco_byz", "stucco_6": "stucco_byz", "prop_wall_mud_2": "stucco_byz",
       "prop_wall_whiteclear": "stucco_byz"}
RETEXTURED = {"nabatean_palace": "seleucid_house_4", "nabatean_gateway": "service_forum07",
              "nabatean_shrine": "Sabean_Sidehall_1_a"}

WHITE, RED, BLUE, OCHRE = (255, 255, 255), (205, 70, 52), (90, 135, 215), (245, 170, 80)
# (top z of the band, colour), from bottom to top
COLUMNS = {
    "nabatean_column_a": [(0.14, WHITE), (0.25, OCHRE), (1.75, RED), (1.85, OCHRE), (5.0, WHITE), (5.13, RED),
                          (5.18, OCHRE), (5.26, BLUE), (9, RED)],
    "nabatean_column_b": [(0.14, WHITE), (0.25, RED), (4.85, WHITE), (4.95, RED), (5.13, WHITE), (5.18, OCHRE),
                          (5.26, WHITE), (9, RED)],
}

ROCK = "stone_a"     # rock material of terrain_desert_cliff_*
ROCK_UV = 0.098      # texture repeats per metre on those cliffs
BACK = 1.5           # the facades reach this far back, into the cliff
FOOT = -1.0          # and this far below the ground, for slopes
SHADE, DARK = (130, 130, 130), (60, 57, 54)
# preview views (azimuth, elevation) from the front: the facades face -y, the buildings +y
FRONT = {False: ((150, 20), (180, 5)), True: ((-35, 20), (0, 5))}


def rest_bytes(colour, normal, uv):
    r, g, b = colour
    return bytes((b, g, r, 255)) + struct.pack("<5f", *normal, *uv)  # D3DCOLOR is stored as B, G, R, A


def retexture(meshes, source, name):
    """Copy of a prop with BYZ applied; submeshes with word suffixes (x.floor) get numbers."""
    keys = [k for k in meshes if k == source or (k.startswith(source + ".") and ".lod" not in k)]
    out = []
    for i, k in enumerate(keys):
        m = dict(meshes[k])
        m["name"] = name if i == 0 else f"{name}.{i}"
        m["material"] = BYZ.get(m["material"], m["material"])
        out.append(m)
    return out


def paint(mesh, name, material, bands):
    """Vertex colours in horizontal bands. Triangles are split at the band edges, so the colours have
    hard edges. The inner copy of a double-sided mesh is dropped."""
    assert mesh["flags"] == 0x20000 and not mesh["frames"] and not mesh["bones"]
    verts = [(*mesh["pos"][i], *struct.unpack("<5f", rest[4:24])) for i, rest in mesh["verts"]]
    out = dict(mesh, name=name, material=material, pos=[], verts=[], tris=[])
    positions, index = {}, {}

    def add(v, colour):
        p = tuple(round(x, 5) for x in v[:3])
        if p not in positions:
            positions[p] = len(out["pos"])
            out["pos"].append(p)
        key = (positions[p], rest_bytes(colour, v[3:6], v[6:8]))
        if key not in index:
            index[key] = len(out["verts"])
            out["verts"].append(list(key))
        return index[key]

    def clip(poly, z, below):
        res = []
        for a, b in zip(poly, poly[1:] + poly[:1]):
            ia, ib = (a[2] <= z) == below, (b[2] <= z) == below
            if ia:
                res.append(a)
            if ia != ib:
                t = (z - a[2]) / (b[2] - a[2])
                res.append(tuple(x + (y - x) * t for x, y in zip(a, b)))
        return res

    for tri in mesh["tris"]:
        poly = [verts[i] for i in tri]
        p = np.array([v[:3] for v in poly])
        if np.dot(np.cross(p[1] - p[0], p[2] - p[0]), np.sum([v[3:6] for v in poly], 0)) < 0:
            continue
        for z, colour in bands:
            low, poly = clip(poly, z, True), clip(poly, z, False)
            for j in range(1, len(low) - 1):
                f = (add(low[0], colour), add(low[j], colour), add(low[j + 1], colour))
                if len(set(f)) == 3:
                    out["tris"].append(f)
            if len(poly) < 3:
                break
    return out


class Rock:
    """Flat-shaded solid built from blocks whose front faces -y; the backs lie in the cliff and stay open."""

    def __init__(self):
        self.pos, self.verts, self.tris = [], [], []

    @staticmethod
    def shade(points, n):
        """Baked light, so the relief stays readable on the busy rock texture: undersides dark, the
        wall darker than what stands out from it."""
        if n[2] < -0.3:
            return (95,) * 3
        if n[1] < -0.3:
            out = np.clip(-points[:, 1].mean() / 0.3, 0, 1)
            return (int(165 + 90 * out),) * 3
        return WHITE if n[2] > 0.3 else (195,) * 3

    def face(self, pts, colour=None):
        p = np.array(pts, float)
        n = np.cross(p[1] - p[0], p[2] - p[0])
        n /= np.linalg.norm(n)
        colour = colour or self.shade(p, n)
        a = int(np.argmax(np.abs(n)))
        first = len(self.verts)
        for q in p:
            u, v = {0: (q[1], -q[2]), 1: (q[0], -q[2]), 2: (q[0], q[1])}[a]
            self.pos.append(tuple(q))
            self.verts.append([len(self.pos) - 1, rest_bytes(colour, n, (u * ROCK_UV, v * ROCK_UV))])
        self.tris += [(first, first + j, first + j + 1) for j in range(1, len(p) - 1)]

    def block(self, x0, x1, y, z0, z1, top=None, bottom=True):
        """Block from y back to BACK. top = (x0, x1, y) of the upper edge, for flared or sloped blocks."""
        t0, t1, ty = top or (x0, x1, y)
        a, b, c, d = (x0, y, z0), (x1, y, z0), (x1, BACK, z0), (x0, BACK, z0)
        e, f, g, h = (t0, ty, z1), (t1, ty, z1), (t1, BACK, z1), (t0, BACK, z1)
        self.face([a, b, f, e])
        self.face([b, c, g, f])
        self.face([d, a, e, h])
        self.face([e, f, g, h])
        if bottom:
            self.face([d, c, b, a])

    def cavetto(self, x0, x1, y, z0, z1, flare, steps=3):
        """Egyptian cornice: a concave flare with a flat band on top."""
        band = (z1 - z0) * 0.3
        curve = [flare * (1 - np.cos(np.pi / 2 * i / steps)) for i in range(steps + 1)]
        h = (z1 - band - z0) / steps
        for i in range(steps):
            a, b = curve[i], curve[i + 1]
            self.block(x0 - a, x1 + a, y - a, z0 + i * h, z0 + (i + 1) * h, top=(x0 - b, x1 + b, y - b), bottom=False)
        self.block(x0 - flare, x1 + flare, y - flare, z1 - band, z1)

    def gable(self, x0, x1, y, z0, height):
        xm, zt = (x0 + x1) / 2, z0 + height
        self.face([(x0, y, z0), (x1, y, z0), (xm, y, zt)])
        self.face([(x1, y, z0), (x1, BACK, z0), (xm, BACK, zt), (xm, y, zt)])
        self.face([(xm, y, zt), (xm, BACK, zt), (x0, BACK, z0), (x0, y, z0)])
        self.face([(x0, BACK, z0), (x1, BACK, z0), (x1, y, z0), (x0, y, z0)])

    def pilaster(self, x0, x1, y, z0, z1, cap):
        """Flat pillar with a plain base and the wide, plain Nabataean capital."""
        w = (x1 - x0) * 0.22
        self.block(x0 - w / 2, x1 + w / 2, y - w / 2, FOOT, z0 + cap * 0.5)
        self.block(x0, x1, y, z0 + cap * 0.5, z1 - cap, bottom=False)
        self.block(x0, x1, y, z1 - cap, z1 - cap * 0.35, top=(x0 - w, x1 + w, y - w), bottom=False)
        self.block(x0 - w * 1.3, x1 + w * 1.3, y - w * 1.3, z1 - cap * 0.35, z1)

    def wall_with_door(self, half, top, door, height, depth):
        """Front wall at y = 0 with a dark door recess in the middle."""
        self.block(-half, -door, 0, FOOT, height)
        self.block(door, half, 0, FOOT, height)
        self.block(-half, half, 0, height, top)
        self.face([(-door, depth, FOOT), (door, depth, FOOT), (door, depth, height), (-door, depth, height)], DARK)
        self.face([(-door, 0, 0), (door, 0, 0), (door, depth, 0), (-door, depth, 0)], SHADE)

    def mesh(self, name):
        return dict(name=name, flags=0x20000, material=ROCK, pos=self.pos, bones=[], frames=[], verts=self.verts,
                    tris=self.tris)


def tomb_facade_a():
    """Large Hegra tomb: corner pilasters, door with gable, two cornices and one pair of rising crowsteps."""
    r = Rock()
    r.wall_with_door(4.0, 9.3, 0.75, 2.7, 1.0)
    for s in (-1, 1):
        r.pilaster(*sorted((s * 3.95, s * 3.15)), -0.3, 0.3, 6.3, 0.7)
        r.pilaster(*sorted((s * 1.25, s * 0.85)), -0.22, 0.2, 2.95, 0.35)
    r.block(-1.5, 1.5, -0.3, 2.95, 3.3)
    r.gable(-1.6, 1.6, -0.38, 3.3, 0.75)
    r.block(-4.1, 4.1, -0.35, 6.3, 6.65)
    r.cavetto(-4.0, 4.0, -0.25, 6.9, 7.5, 0.3)
    r.cavetto(-4.0, 4.0, -0.2, 8.4, 9.3, 0.55)
    n, w, h = 5, 0.75, 0.5
    for s in (-1, 1):
        for i in range(n):  # the steps rise from the middle to the corners
            r.block(*sorted((s * (0.25 + i * w), s * 4.0)), 0, 9.3 + i * h, 9.3 + (i + 1) * h, bottom=False)
    boxes = [(-4.0, -0.75, -0.3, FOOT, 6.3), (0.75, 4.0, -0.3, FOOT, 6.3), (-0.75, 0.75, -0.3, 2.7, 6.3),
             (-4.4, 4.4, -0.6, 6.3, 9.3), (-4.0, -2.0, 0, 9.3, 11.8), (2.0, 4.0, 0, 9.3, 11.8)]
    return r, boxes, (-0.75, 0.75, 1.0, FOOT, 2.7)


def tomb_facade_b():
    """Small Hegra tomb: plain front and door, two rows of small crowstep merlons."""
    r = Rock()
    r.wall_with_door(2.75, 7.4, 0.6, 2.2, 0.8)
    for s in (-1, 1):
        r.block(*sorted((s * 0.6, s * 0.9)), -0.12, FOOT, 2.2)
    r.block(-0.95, 0.95, -0.14, 2.2, 2.5)
    r.cavetto(-0.9, 0.9, -0.12, 2.5, 2.85, 0.18, 2)

    def merlons(count, y, z, step):
        w = 5.5 / count
        for i in range(count):
            c = -2.75 + w * (i + 0.5)
            for k in range(3):
                half = w / 2 * (1 - k / 3) - 0.04
                r.block(c - half, c + half, y, z + k * step, z + (k + 1) * step, bottom=False)

    r.cavetto(-2.75, 2.75, -0.02, 4.3, 4.8, 0.25)
    merlons(5, -0.24, 4.8, 0.32)
    r.cavetto(-2.75, 2.75, -0.02, 6.1, 6.6, 0.25)
    r.block(-2.75, 2.75, -0.02, 6.6, 7.4)
    merlons(5, -0.02, 7.4, 0.28)
    boxes = [(-2.75, -0.6, -0.1, FOOT, 7.4), (0.6, 2.75, -0.1, FOOT, 7.4), (-0.6, 0.6, -0.1, 2.2, 7.4)]
    return r, boxes, (-0.6, 0.6, 0.8, FOOT, 2.2)


def body(name, boxes):
    """Collision body (one manifold of quads) from boxes (x0, x1, y front, z0, z1)."""
    pts, faces = [], []
    for x0, x1, y, z0, z1 in boxes:
        n = len(pts)
        pts += [(x, yy, z) for z in (z0, z1) for x, yy in ((x0, y), (x1, y), (x1, BACK), (x0, BACK))]
        faces += [[n + i for i in q] for q in ((0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7),
                                               (3, 2, 1, 0))]

    def tag(s):
        return struct.pack("<I", len(s)) + s.encode("latin-1")

    data = tag(name) + tag("manifold") + struct.pack("<I", len(pts))
    data += b"".join(struct.pack("<3f", *p) for p in pts) + struct.pack("<I", len(faces))
    return data + b"".join(struct.pack("<iiI4I", -1, 0, 4, *f) for f in faces)


def append_bodies(path, bodies):
    """Add or replace collision bodies in the (single) body section of a BRF that already has one."""
    chunks = prop.read_chunks(path)
    out, done = [], False
    for t, p in chunks:
        if t == "body" and not done:
            r = brf_tool.Reader(p, path)
            kept = []
            for _ in range(r.u32()):
                start = r.p
                name = r.tag()
                brf_tool.skip_body_part(r)
                if name not in bodies:
                    kept.append(p[start:r.p])
            kept += bodies.values()
            p, done = struct.pack("<I", len(kept)) + b"".join(kept), True
        out.append((t, p))
    if not done:
        raise ValueError(f"{path}: no body section")
    data = prop.brfmesh.write_brf(out)
    with open(path, "wb") as f:
        f.write(data)
    prop.read_chunks(path)  # raises when the file does not read back identically


def tinted(meshes, mats, tex):
    """The preview ignores vertex colours: split the meshes by colour and tint the texture instead."""
    out = []
    for m in meshes:
        groups = {}
        for t in m["tris"]:
            groups.setdefault(bytes(m["verts"][t[0]][1][:3]), []).append(t)
        if m["material"] not in ("stucco_6", ROCK) or list(groups) == [b"\xff\xff\xff"]:
            out.append(m)
            continue
        for c, tris in groups.items():
            key = f"tint_{m['material']}_{c.hex()}"
            if key not in prop._tex_cache:
                img = prop.texture(mats[m["material"]], tex).astype("float32").copy()
                img[..., :3] *= np.array([c[2], c[1], c[0]]) / 255
                prop._tex_cache[key], mats[key] = img, key
            out.append(dict(m, material=key, tris=tris))
    return out


def main(mod, out_brf, preview_dir):
    res = os.path.join(mod, "Resource")
    paths = [os.path.join(res, f) for f in sorted(os.listdir(res)) if f.lower().endswith(".brf")]
    wanted = tuple(RETEXTURED.values()) + ("column_standart",)
    paths = [p for p in paths if any(w.encode() in open(p, "rb").read() for w in wanted)]
    meshes = brfany.load(paths)
    mats = prop.materials(res)
    built = {name: retexture(meshes, src, name) for name, src in RETEXTURED.items()}
    for name, bands in COLUMNS.items():
        built[name] = [paint(meshes["column_standart"], name, "stucco_6", bands)]
    bodies = {}
    for name, make in (("nabatean_tomb_facade_a", tomb_facade_a), ("nabatean_tomb_facade_b", tomb_facade_b)):
        rock, boxes, (x0, x1, y, z0, z1) = make()
        built[name] = [rock.mesh(name)]
        bodies["bo_" + name] = body("bo_" + name, boxes + [(x0, x1, y, z0, z1)])
    os.makedirs(preview_dir, exist_ok=True)
    for name, subs in built.items():
        missing = [m["material"] for m in subs if m["material"] not in mats]
        nv = sum(len(m["verts"]) for m in subs)
        print(f"{name}: {nv} vertices, {sum(len(m['tris']) for m in subs)} triangles, "
              f"{', '.join(sorted({m['material'] for m in subs}))}")
        if not subs or missing or nv > MAX_VERTS:
            sys.exit(f"{name}: missing source, missing material {missing} or over {MAX_VERTS} vertices, nothing written")
        tex = [os.path.join(mod, "Textures")]
        views = [prop.render(tinted(subs, mats, tex), mats, tex, az=az, el=el) for az, el in FRONT[name in RETEXTURED]]
        prop.sheet(os.path.join(preview_dir, name + ".png"), views, [name, "front"])
    prop.append(out_brf, [m for subs in built.values() for m in subs])
    append_bodies(out_brf, bodies)
    print("written", out_brf)


if __name__ == "__main__":
    main(*sys.argv[1:4])
