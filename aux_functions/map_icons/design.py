"""New map icons for the Arab, South Arabian and Nubian cultures, built from parts of icon_settlements.brf.
python design.py <icon_settlements.brf> <out.brf> <preview.png>
Mesh units; ground z = 0; the harbour of every *_harbour icon points to +x (party direction = sea bearing)."""
import sys
sys.path.insert(0, __file__.rsplit("\\", 1)[0])
from brfmesh import read_brf
from compose import compose, save
from render import mesh_tris, sheet

B, A, F, N, V = "icon_berber_town", "icon_arab", "icon_desert_fortress", "icon_nubia", "icon_village_desert"
BURNED = bytes([0x42, 0x42, 0x42, 0xff])

def p(src, part, x, y, scale=1.0, rot=0, top=None):
    d = dict(src=src, parts=[part], at=[x, y], scale=scale, rot=rot)
    if top is not None:
        d["top"] = top
    return d

# texture regions of steppe_fake_houses.dds (512 px): plain plaster wall, plain stone wall, flat roof
def _rect(x0, y0, x1, y1):
    return [x0 / 512, y0 / 512, x1 / 512, y1 / 512]
PLASTER = {"side": _rect(395, 98, 462, 165), "top": _rect(238, 222, 328, 328)}
STONE = {"side": _rect(140, 90, 212, 146), "top": _rect(238, 222, 328, 328)}

def box(x0, x1, y0, y1, z0, z1, tex=PLASTER):  # axis-aligned block (berber part 13) with plain texture
    return dict(src=B, parts=[13], box=[x0, x1, y0, y1, z0, z1], uv=tex)

def wall(x, y, sx, sy, sz):  # desert wall ring, sx/sy/sz relative (1 = 3.5 x 3.5 x 1.8)
    return dict(src=F, parts=[0], at=[x, y], scale=[sx, sy, sz])

def tower(x, y, s=0.8, h=1.0):
    return dict(src=F, parts=[1], at=[x, y], scale=[s, s, s * h])

def tall(src, part, x, y, h, rot=0, s=1.0):  # tower house: house stretched in height
    return dict(src=src, parts=[part], at=[x, y], scale=[s, s, s * h], rot=rot)

def stela(x, y, h, w=0.2):
    return box(x - w / 2, x + w / 2, y - w * 0.7, y + w * 0.7, -0.1, h)

def pyramid(x, y, base, height, big=False):  # Nubian pyramid
    if big:   # N2: 3.03 x 3.02 x 2.52 (z -0.08)
        return dict(src=N, parts=[2], at=[x, y], scale=[base / 3.03, base / 3.03, height / 2.52])
    return dict(src=N, parts=[3], at=[x, y], scale=[base / 1.35, base / 1.35, height / 1.51])

def harbour(xe, width=2.4, length=5.0, beacon=True, sheds=True):
    """Quay along x = xe .. xe+1.4, mole out to sea with a T head; everything extends deep down so
    it never floats where the shore drops. The tops stay close to the village ground: the Red Sea
    shore is only 0.07 to 0.25 map units lower, deeper tops end up under water or buried."""
    out = [box(xe, xe + 1.4, -width / 2, width / 2, -3.0, 0.06, STONE)]            # quay
    out += [box(xe + 1.4, xe + length, -0.25, 0.25, -3.0, -0.12, STONE)]           # mole
    out += [box(xe + length - 0.3, xe + length + 0.2, -1.0, 1.0, -3.0, -0.12, STONE)]  # mole head
    out += [box(xe + 1.4, xe + 2.9, width / 2 - 0.45, width / 2 - 0.05, -3.0, -0.1, STONE)]  # second jetty
    if sheds:
        out += [p(V, 2, xe + 0.7, -0.55, 0.75, 90, top=0.38), p(B, 16, xe + 0.75, 0.5, 0.8, top=0.4)]
    if beacon:
        out += [dict(src=F, parts=[2], at=[xe + length - 0.05, 0.0], scale=[0.4, 0.4, 0.5], top=0.65)]
    return out

designs = {}

# ---------------------------------------------------------------- Arab (Hejaz, Nabataea, Gerrha)
arab_town_core = [
    wall(0, 0, 1.3, 1.1, 0.7),
    tower(-0.55, -1.93, 0.7, 0.9), tower(0.55, -1.93, 0.7, 0.9),     # gate towers
    p(B, 5, -1.0, 0.85), p(B, 7, 0.95, 0.95), p(B, 10, -1.25, -0.7, rot=90), p(B, 11, 0.55, -0.7),
    p(B, 8, 1.6, -0.15, 0.9), p(A, 1, -0.1, 0.15, 0.9),
    p(V, 1, -3.2, 1.0, rot=-10), p(V, 0, -3.3, -0.9, rot=20), p(A, 4, -1.5, -3.0), p(A, 2, 0.6, -3.1, rot=15),
]
designs["icon_arabian_town"] = arab_town_core + [p(B, 16, 3.1, 1.2), p(B, 19, 3.2, -1.0, rot=10)]
designs["icon_arabian_town_harbour"] = arab_town_core + harbour(2.3, length=3.3)
designs["icon_arabian_castle"] = [
    wall(0, 0, 0.8, 0.8, 0.85),
    tower(-1.25, -1.25, 0.85), tower(1.25, 1.25, 0.85),
    p(A, 0, 0.1, -0.2, 0.7, 90), p(V, 2, 2.3, -0.7, rot=15), p(A, 4, 2.0, -2.0, rot=-20), p(A, 1, -0.3, 2.3),
]
arab_village = [
    p(V, 0, -0.9, 0.7), p(V, 1, 0.6, 1.0, rot=10), p(B, 19, -0.6, -0.9, 0.9), p(A, 3, 0.9, -0.6, 0.9, rot=-15),
    # garden wall (palm garden) to the west
    box(-3.0, -1.6, 1.2, 1.32, -0.1, 0.32), box(-3.0, -1.6, -1.0, -0.88, -0.1, 0.32), box(-3.0, -2.88, -1.0, 1.32, -0.1, 0.32),
]
designs["icon_arabian_village"] = arab_village + [p(B, 17, 2.0, 0.1, 0.9)]
designs["icon_arabian_village_harbour"] = arab_village + harbour(1.6, width=2.0, length=4.5, beacon=False)

# ---------------------------------------------------------------- South Arabian (Himyar, Hadramawt, Ma'in, Axum)
sa_town_core = [
    wall(0, 0, 1.15, 1.15, 0.9),
    tower(-2.0, -2.0, 0.85, 1.15), tower(2.0, -2.0, 0.85, 1.15), tower(-2.0, 2.0, 0.85, 1.15), tower(2.0, 2.0, 0.85, 1.15),
    tall(A, 1, 0.05, 0.25, 2.4, s=1.1),                                   # palace (Ghumdan / Shiqar)
    tall(B, 8, -1.05, 1.05, 2.1), tall(B, 11, 1.05, 1.15, 1.8, s=0.85), tall(B, 14, -1.2, -0.5, 2.6),
    tall(B, 15, 1.3, -0.55, 2.3), tall(B, 9, -0.15, -1.25, 1.7),
    tall(B, 12, 0.4, 2.9, 1.6, rot=90), tall(B, 18, -1.0, -2.95, 1.5),
    stela(-2.85, -1.1, 2.3), stela(-3.2, -0.35, 3.0, 0.24), stela(-2.95, 0.45, 1.8),   # Axumite stelae
]
designs["icon_south_arabian_town"] = sa_town_core + [tall(B, 17, 2.95, 0.7, 1.7), tall(B, 19, 3.0, -0.9, 1.4)]
designs["icon_south_arabian_town_harbour"] = sa_town_core + harbour(2.5, length=3.3)
sa_castle_core = [
    wall(0, 0, 0.8, 0.8, 1.2),
    tower(-1.4, -1.4, 0.8, 1.35), tower(1.4, -1.4, 0.8, 1.35), tower(-1.4, 1.4, 0.8, 1.35), tower(1.4, 1.4, 0.8, 1.35),
    tall(A, 1, 0.0, 0.0, 2.9),                                            # keep: tall tower house
    tall(V, 2, -2.3, 0.9, 1.5),
]
designs["icon_south_arabian_castle"] = sa_castle_core + [tall(V, 0, 2.3, -0.9, 1.6)]
designs["icon_south_arabian_castle_harbour"] = sa_castle_core + harbour(1.8, width=2.2, length=3.5)
sa_village = [
    tall(V, 0, -0.2, 0.7, 1.9), tall(V, 1, 0.9, -0.3, 1.6, s=0.9), tall(B, 16, -0.6, -0.7, 2.2), tall(B, 15, 0.5, 1.4, 1.7),
    # terraced fields stepping down to the west
    box(-2.1, -1.4, -1.4, 1.6, -0.6, 0.22, STONE), box(-2.8, -2.1, -1.4, 1.6, -0.6, 0.12, STONE),
    box(-3.5, -2.8, -1.4, 1.6, -0.6, 0.02, STONE),
]
designs["icon_south_arabian_village"] = sa_village
designs["icon_south_arabian_village_harbour"] = sa_village + harbour(1.5, width=2.0, length=4.5, beacon=False)

# ---------------------------------------------------------------- Nubian / Kushite (Meroe)
designs["icon_nubian_town"] = [
    wall(0.6, 0.0, 1.0, 1.2, 0.7),                                        # royal enclosure
    p(B, 5, 0.1, 0.9), p(B, 6, 1.2, -0.7), p(B, 7, 1.3, 1.1, 0.9),
    # temple of Amun: hall with two pylons
    box(-1.6, 1.4, -2.85, -2.05, -0.1, 0.75), box(1.4, 1.75, -3.15, -1.75, -0.1, 1.25),
    box(-2.0, -1.6, -3.0, -1.9, -0.1, 0.5),
    # town houses
    p(B, 9, 3.4, 1.3), p(B, 10, 3.5, -0.6, rot=90), p(B, 12, 2.8, -2.6), p(B, 17, 0.4, 2.9),
    p(B, 19, -1.0, 2.6), p(V, 0, 3.4, -2.2, 0.8), p(B, 18, 0.6, -3.9),
    # pyramid field to the west: steep Nubian pyramids
    pyramid(-2.7, 0.9, 1.35, 1.6), pyramid(-4.1, 1.5, 1.2, 1.4), pyramid(-3.0, -0.6, 1.05, 1.2),
    pyramid(-4.4, 0.0, 0.95, 1.1), pyramid(-5.4, 1.2, 0.85, 1.0), pyramid(-4.1, -1.4, 0.9, 1.05),
    pyramid(-5.4, -0.8, 0.75, 0.85),
]
designs["icon_nubian_castle"] = [
    wall(0, 0, 0.9, 0.9, 0.75),
    tower(-1.55, -1.55, 0.75, 0.75), tower(1.55, -1.55, 0.75, 0.75), tower(-1.55, 1.55, 0.75, 0.75), tower(1.55, 1.55, 0.75, 0.75),
    p(B, 6, 0.1, 0.0, 0.85),
    p(V, 1, 2.4, -0.8, 0.9), pyramid(-2.6, 0.7, 0.95, 1.1), pyramid(-3.3, -0.5, 0.75, 0.85),
]
nubian_huts = [
    dict(src=F, parts=[3], at=[x, y], scale=[s, s, 0.28 * s]) for x, y, s in
    [(-0.9, 0.5, 0.85), (0.3, 1.0, 0.8), (-0.2, -0.4, 0.9), (0.9, -0.2, 0.75), (-1.1, -0.9, 0.7)]
]
designs["icon_nubian_village"] = nubian_huts + [
    # thorn/mud enclosure (zeriba)
    box(-1.9, 1.7, 1.75, 1.85, -0.1, 0.25), box(-1.9, 1.7, -1.65, -1.55, -0.1, 0.25),
    box(-1.9, -1.8, -1.65, 1.85, -0.1, 0.25), box(1.6, 1.7, -0.2, 1.85, -0.1, 0.25),
    p(V, 2, 2.6, 0.9, 0.8), p(B, 15, 2.4, -1.2, 0.9),
]

VILLAGES = [n for n in designs if "_village" in n]
# quay start of each harbour icon (preview: sea begins shortly after the quay)
HARBOUR_X = {"icon_arabian_town_harbour": 2.3, "icon_arabian_village_harbour": 1.6, "icon_south_arabian_town_harbour": 2.5,
             "icon_south_arabian_castle_harbour": 1.8, "icon_south_arabian_village_harbour": 1.5}

if __name__ == "__main__":
    src, out_brf, preview = sys.argv[1:4]
    meshes = {m["name"]: m for t, pl in read_brf(src) if t == "mesh" for m in pl}
    clash = [n for n in designs if n in meshes]
    assert not clash, f"names already used: {clash}"
    new = []
    for n, spec in designs.items():
        new.append(compose(meshes, n, spec))
        if n in VILLAGES:
            new.append(compose(meshes, n + "_burned", spec, color=BURNED))
    save(out_brf, new)
    for m in new:
        print(f"{m['name']:40s} {len(m['verts']):5d} verts {len(m['tris']):5d} tris")
    from render import planes, mesh_uvs
    tex = None
    if len(sys.argv) > 4:  # optional: steppe_fake_houses.dds for a textured preview
        from dds import decode
        tex = decode(sys.argv[4])
    cells = []
    for m in new:
        if m["name"].endswith("_burned"):
            continue
        t = mesh_tris(m)
        sea = HARBOUR_X.get(m["name"])
        cells.append((t, m["name"].replace("icon_", ""), planes(t, None if sea is None else sea + 1.6), mesh_uvs(m)))
    sheet(cells, preview, cols=3, tex=tex)
