"""Zabram, an oasis town in the desert (scene town_zabram_center).

    python tools/exteriors/build_scene.py tools/exteriors/zabram_center.py town_zabram_center <out.sco>

No town wall: a small castle of the castle_i_* set (stucco_6) stands between four oases with low walls, six family
compounds, a walled temple court, a market and a nomad camp (houses in stucco_5). Places are rounded and houses turned."""
import functools
import math
import random
import re

import numpy as np
from matplotlib.path import Path
from scipy.ndimage import gaussian_filter

from common import cache, props, submeshes
from exterior import Exterior, smooth, turn

CODE = "0x00000002500005000007d1f400007308000052e6000031c4"
CASTLE = [(302, 222), (334, 216), (360, 226), (358, 274), (304, 278)]      # counter-clockwise, the last side is the west gate
PIECES = (("a", "a"), ("a", "a"), ("a", "a", "a"), ("a", "a", "a", "a1"))
MARKET, TEMPLE, CAMP, HALL = (266., 257.), (163., 361.), (88., 212.), (268., 288.5)
ARENA = (338., 161., 180)                        # x, y, turn: open ground south of the castle, gate (local -y) to the road
ARENA_SIZE = 26., 30.                            # half axes
ARENA_GATE = 2.95                                # half the distance of the gate posts
# x, y, half axes, angles of the openings, date fields, wheat (x0, x1, y0, y1)
OASES = (
    (255, 185, 48, 28, (100, 200), [(224, 184), (240, 176), (240, 192), (256, 176), (280, 184)], [(263, 271, 188, 200)]),
    (424, 292, 30, 50, (185, 235), [(416, 260), (432, 260), (416, 276), (424, 324), (440, 308)], [(410, 430, 292, 305)]),
    (308, 428, 46, 25, (200, 260), [(280, 424), (296, 424), (296, 440), (336, 424)], [(310, 324, 432, 442)]),
    (90, 352, 27, 43, (-60, 20), [(80, 328), (80, 344), (96, 344), (88, 376)], [(80, 96, 357, 365)]))
# compounds: x, y, turn, mirrored, houses north / side / west / hut
COMPOUNDS = (
    (199, 304, 0, False, "arabian_house_b", "arabian_village_house_d", "arabian_village_house_a", "arabian_village_hut"),
    (167, 236, 100, True, "arabian_village_house_c", "arabian_village_house_a", "arabian_village_house_b", "arabian_village_hut"),
    (212, 353, 72, False, "arabian_house_d", "arabian_village_house_d", "arabian_village_house_c", "arabian_village_stable"),
    (284, 341, -88, True, "arabian_house_b", "arabian_village_house_d", "arabian_village_house_b", "arabian_village_hut"),
    (354, 334, -18, False, "arabian_village_house_c", "arabian_village_house_d", "arabian_village_house_a", "arabian_village_stable"),
    (396, 193, -100, True, "arabian_house_d", "arabian_village_house_a", "arabian_village_house_a", "arabian_village_hut"))
# houses outside the compounds: prop, x, y, yaw
HOUSES = (
    ("arabian_house_b", 131, 299, 40), ("arabian_village_house_b", 238, 299, -80), ("arabian_house_d", 237, 317, -115),
    ("arabian_village_house_c", 319, 302, 15), ("arabian_village_house_b", 337, 380, 30), ("arabian_house_new_3", 356, 389, 70),
    ("arabian_village_house_a", 389, 233, 100), ("arabian_village_house_b", 226, 143, 160), ("arabian_house_b", 246, 137, 195))
# L-shaped pairs with the corner house in their inner corner: x, y, turn, north house, side house
PAIRS = ((152, 295, -10, "arabian_house_d", "arabian_village_house_d"), (210, 236, 25, "arabian_village_house_c", "arabian_village_house_d"),
         (252, 376, -35, "arabian_house_b", "arabian_village_house_d"), (199, 143, 170, "arabian_house_d", "arabian_village_house_d"))
ROADS = ([(28, 262), (55, 268), (105, 272), (140, 268), (185, 268), (222, 264), (245, 260)], [(288, 252), (304, 250), (340, 250)],
         [(150, 268), (128, 290), (112, 330)], [(248, 270), (250, 300), (257, 345), (272, 358), (290, 400)],
         [(250, 243), (238, 222), (236, 212)], [(238, 222), (200, 205), (190, 165), (205, 158), (240, 156)],
         [(178, 268), (174, 300), (163, 341)], [(140, 268), (118, 240)], [(292, 240), (298, 210), (330, 200), (368, 196)],
         [(368, 196), (378, 222), (396, 262)], [(262, 300), (300, 306), (340, 300), (386, 278)], [(338, 199.5), (338, 188)])
AWN = 3.1
MILLS = (0, 1, 3, 5)                              # compounds with a horse mill in the yard
STAIR_U = {3: 9., 0: 8.}                          # wooden stairs to the wall walk: wall, place of the platform along it
# buildings round the market: prop, x, y, yaw
SHOPS = (("arabian_village_house_b", 239, 283, 25), ("arabian_house_d", 222, 281, 5), ("arabian_village_house_c", 289, 274, -50),
         ("arabian_village_hut", 234, 246, 75), ("arabian_village_house_d", 250, 224, 165))
SMITHY = (286., 236.5, 200)                      # x, y, turn: local -y looks to the market
WALK = 9.14                                       # wall walk over the castle ground
# limiters on the outer side of the wall walk: exterior.walkway_outline() on a first build. None inside the gate house and
# its towers: they have walls all round, and a limiter there closes the doors between them
PARAPET = (
    (298.01, 222.27, 39.0, 5.0), (299.92, 222.99, -92.3, 1.72), (300.27, 222.08, -6.1, 0.78), (300.91, 226.75, 87.0, 9.44),
    (301.4, 236.18, 87.0, 9.44), (302.32, 264.61, 88.7, 8.91), (302.53, 273.51, 88.7, 8.91),
    (302.25, 277.27, -118.5, 1.59), (300.12, 278.53, 131.7, 5.25), (300.4, 282.2, 40.1, 5.29), (303.37, 282.27, -59.9, 3.77),
    (304.21, 280.01, -99.8, 1.29), (308.6, 279.03, -4.3, 9.02), (317.59, 278.36, -4.3, 9.02), (326.58, 277.68, -4.3, 9.02),
    (335.58, 277.01, -4.3, 9.02), (344.57, 276.33, -4.3, 9.02), (353.56, 275.66, -4.3, 9.02), (357.23, 275.8, 166.4, 1.69),
    (358.34, 277.85, 43.9, 5.36), (362.05, 277.82, -46.6, 5.19), (362.01, 274.13, -135.3, 5.12),
    (360.16, 273.16, 92.4, 1.65), (359.73, 273.97, -178.6, 0.8), (359.53, 269.18, -87.6, 9.57),
    (359.92, 259.62, -87.6, 9.57), (360.32, 250.06, -87.6, 9.57), (360.72, 240.5, -87.6, 9.57),
    (361.12, 230.94, -87.6, 9.57), (361.78, 226.99, 78.8, 1.68), (363.97, 226.45, -34.0, 4.88), (364.58, 222.9, -123.0, 5.2),
    (361.09, 222.03, 147.7, 4.88), (359.88, 223.69, 22.8, 1.84), (360.58, 224.4, 112.0, 0.77),
    (356.04, 223.06, -159.0, 9.43), (347.24, 219.68, -159.0, 9.43), (340.949, 217.266, -159.0, 9.43),
    (327.065, 215.944, 169.3, 8.18), (321.97, 216.88, 169.3, 8.18), (313.93, 218.4, 169.3, 8.18),
    (305.89, 219.92, 169.3, 8.18), (302.8, 220.4, 163.3, 1.94), (301.46, 218.32, -141.5, 5.79),
    (297.63, 218.61, 126.7, 5.22),)
# the wall bends only a little at the southern corner, so the walls on both sides closed its tower. The user pushed the
# tower inwards and the walls beside it back by one merlon, into their neighbours: (wall, piece) -> x, y
SOUTH_TOWER = (333.812, 216.719)
PUSHED = {(0, 0): (323.339, 217.994), (0, 1): (310.022, 220.486), (1, 1): (342.661, 219.336)}
SOUTH_LIMITERS = ((331.354, 212.781, 14.849, 94.4, 1.243), (334.229, 211.233, 14.667, -175.4, 1.243), (336.729, 213.337, 14.722, -84.3, 1.073))


@functools.lru_cache(None)
def tris(name):
    meshes, _ = cache()
    return np.concatenate([meshes[k]["pos"][meshes[k]["tri"]].reshape(-1, 3, 3) for k in submeshes(meshes, props()["spr_" + name][1])
                           if ".lod" not in k])


def ray(name, start, way):
    """Distance along the ray to the prop in its own axes."""
    t, d, o = tris(name).astype(float), np.array(way, float), np.array(start, float)
    a, u, v = t[:, 0], t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]
    h = np.cross(d, v)
    k = (u * h).sum(1)
    ok = abs(k) > 1e-9
    f = 1 / np.where(ok, k, 1)
    p = f * ((o - a) * h).sum(1)
    q = np.cross(o - a, u)
    r, w = f * (q @ d), f * (v * q).sum(1)
    return w[ok & (p >= 0) & (r >= 0) & (p + r <= 1) & (w > 0)].min()


class Place:
    """Props in the axes of a place that is turned as a whole."""

    def __init__(self, e, x, y, a=0, mirrored=False):
        self.e, self.x, self.y, self.a, self.m = e, x, y, a, -1 if mirrored else 1

    def at(self, u, v):
        dx, dy = turn(u * self.m, v, self.a)
        return self.x + dx, self.y + dy

    def prop(self, name, u, v, yaw=0, dz=0, s=1):
        return self.e.prop(name, *self.at(u, v), None, self.m * yaw + self.a, s, dz=dz)

    def fit(self, name, yaw, x0=None, x1=None, y0=None, y1=None):
        """House with one side of its walls (0.2 to 3 m high) on the given lines. Returns pose and edges."""
        p = tris(name).reshape(-1, 3)
        p = p[(p[:, 2] > .2) & (p[:, 2] < 3)]
        x, y = turn(p[:, 0] * self.m, p[:, 1], yaw)        # a mirrored place turns the mirrored footprint
        if self.m < 0:                                     # mesh cannot be mirrored: footprint of the real one
            x, y = turn(p[:, 0], p[:, 1], -yaw)
            x = -x
        u = x0 - x.min() if x0 is not None else x1 - x.max()
        v = y0 - y.min() if y0 is not None else y1 - y.max()
        self.prop(name, u, v, yaw)
        return u, v, u + x.min(), u + x.max(), v + y.min(), v + y.max()


def on_house(e, house, kind, side, along, z, what, sink=0.):
    """Attach something to a house (a prop of e.objs). side = local direction of the wall (0 +x, 90 +y, 180 -x, 270 -y),
    along = place on it, z over the ground. Everything here has its front at local -y."""
    a = math.degrees(math.atan2(house["rot"][1], house["rot"][0]))
    n, t = turn(1, 0, side), turn(1, 0, side - 90 if side in (90, 270) else side + 90)
    if side in (0, 180):
        t = (0, 1)
    else:
        t = (1, 0)
    start = (n[0] * 30 + t[0] * along, n[1] * 30 + t[1] * along)
    d = 30 - ray(kind, (*start, z), (-n[0], -n[1], 0))
    d -= sink
    dx, dy = turn(n[0] * d + t[0] * along, n[1] * d + t[1] * along, a)
    return e.prop(what, house["pos"][0] + dx, house["pos"][1] + dy, house["pos"][2] + z, a + side + 90)


def sign_on_house(e, house, kind, side, along, z, what):
    """A sign on an arm (local +x) that stands out from the wall, so that it can be read along the street."""
    o = on_house(e, house, kind, side, along, z, what)
    a = math.degrees(math.atan2(house["rot"][1], house["rot"][0])) + side
    e.objs.remove(o)
    dx, dy = turn(.76, 0, a)
    return e.prop(what, o["pos"][0] + dx, o["pos"][1] + dy, o["pos"][2], a)


def carpet_on_house(e, house, kind, side, along, carpet):
    """A carpet hanging from the edge of a flat roof: its upper end lies on the roof, the rest hangs 4 cm before the wall."""
    a = math.degrees(math.atan2(house["rot"][1], house["rot"][0]))
    n = turn(1, 0, side)
    t = (0, 1) if side in (0, 180) else (1, 0)

    def wall(z, w):
        return 30 - ray(kind, (n[0] * 30 + t[0] * w, n[1] * 30 + t[1] * w, z), (-n[0], -n[1], 0))
    inner = wall(6.2, along) - .3
    roof = max(40 - ray(kind, (n[0] * r + t[0] * (along + w), n[1] * r + t[1] * (along + w), 40), (0, 0, -1))
               for r in (inner, inner - .2) for w in (-1.5, 0, 1.5))
    face = max(wall(z, along + w) for z in (roof - 1.9, roof - 1.2, roof - .5) for w in (-1.5, 0, 1.5))
    d = face + .04 - .12
    dx, dy = turn(n[0] * d + t[0] * along, n[1] * d + t[1] * along, a)
    e.prop(carpet, house["pos"][0] + dx, house["pos"][1] + dy, house["pos"][2] + roof - .06, a + side + 90)


def curve(points, step=4.):
    """Even curve (Catmull-Rom) through the points."""
    p = [np.array(q, float) for q in points]
    p, out = [2 * p[0] - p[1]] + p + [2 * p[-1] - p[-2]], []
    for i in range(1, len(p) - 2):
        n = max(1, round(np.linalg.norm(p[i + 1] - p[i]) / step))
        for t in np.arange(n) / n:
            a, b, c, d = p[i - 1:i + 3]
            out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return out + [p[-2]]


def clay_wall(e, points, h=2.6):
    for a, b in zip(points, points[1:]):
        length = math.dist(a, b) + .45
        e.prop("mud_wall_low", (a[0] + b[0]) / 2, (a[1] + b[1]) / 2, None,
               math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])), (length / 4.76, .15, h / 6.9))


def ring(x, y, rx, ry, seed, wobble=.07, n=72):
    """Uneven round outline."""
    r, t = np.random.default_rng(seed), np.linspace(0, 2 * np.pi, n, endpoint=False)
    q = 1 + sum(r.uniform(-wobble, wobble) * np.cos(k * t + r.uniform(0, 6.28)) for k in (2, 3, 4))
    return np.c_[x + rx * q * np.cos(t), y + ry * q * np.sin(t)]


def inside(e, points, grow=0.):
    """Distance of every terrain vertex from an outline, 0 inside."""
    pts = np.array(points, float)
    d = e.path([tuple(p) for p in pts] + [tuple(pts[0])])
    d[Path(pts).contains_points(np.c_[e.x.ravel(), e.y.ravel()]).reshape(d.shape)] = 0
    return np.maximum(d - grow, 0)


def circle(e, x, y, r):
    return np.maximum(np.hypot(e.x - x, e.y - y) - r, 0)


OUTLINE = [ring(x, y, rx, ry, 11 + i) for i, (x, y, rx, ry, *_) in enumerate(OASES)]
PLACES = {}


def build(flat=False):
    e = Exterior(CODE, 57, flat)
    terrain(e)
    castle(e)
    market(e)
    temple(e)
    arena(e)
    for i, c in enumerate(COMPOUNDS):
        compound(e, i, *c)
    houses(e)
    oases(e)
    camp(e)
    hut_stores(e)
    plants(e)
    corners(e)
    entries(e)
    arena_inside(e)
    lean_amphorae(e)
    paint(e)
    return e


# ---- terrain ------------------------------------------------------------------------------------
def terrain(e):
    """The hills in the south and at the edges stay; the town lies on gently rolling ground, every place on its own level."""
    town = smooth(1 - np.maximum(e.rect(58, 442, 150, 440), 0) / 45)
    soft = gaussian_filter(e.z, 6)
    soft = 3.5 + (soft - 3.5) * .55
    e.z = gaussian_filter(e.z, 3.5) * (1 - town) + soft * town    # even slopes, or the AI mesh leaves the hills out
    rim = smooth(1 - np.minimum.reduce([e.x, 500 - e.x, e.y, 500 - e.y]) / 60)
    e.z = e.z * (1 - rim) + gaussian_filter(e.z, 7) * rim
    e.z = np.maximum(e.z, 1.6)
    base = e.z.copy()

    def height(x, y, r=14):
        return round(float(base[np.hypot(e.x - x, e.y - y) < r].mean()), 1)

    for road in ROADS:
        e.level(np.maximum(e.path(road) - 4, 0), gaussian_filter(base, 2), 10)
    spots = [(circle(e, x, y, 8.5), height(x, y, 9), 9) for _, x, y, _ in HOUSES]
    spots += [(circle(e, x, y, 16), height(x, y), 11) for x, y, *_ in PAIRS]
    spots += [(circle(e, x, y, 26), height(x, y, 20), 14) for x, y, *_ in COMPOUNDS]
    spots += [(inside(e, OUTLINE[i], 4), height(*OASES[i][:2], 20), 16) for i in range(4)]
    level = height(*MARKET, 20)
    spots += [(circle(e, x, y, 8.5), level, 9) for x, y, _ in [q[1:] for q in SHOPS] + [SMITHY]]
    spots += [(circle(e, *TEMPLE, 21), height(*TEMPLE), 13), (circle(e, *CAMP, 42), height(*CAMP, 25), 14)]
    spots += [(inside(e, arena_outline(), 1.5), height(*ARENA[:2], 26), 16)]
    m = height(*MARKET, 20)
    spots += [(np.minimum(circle(e, *MARKET, 25), e.rect(258, 279, 275, 298)), m, 13), (inside(e, CASTLE, 7), m + 1.4, 12)]
    # places that are close to each other share the ground between them by distance
    near = np.array([d for d, _, _ in spots])
    for i, (d, z, fade) in enumerate(spots):
        others = np.delete(near, i, 0).min(0)
        w = (1 - smooth(d / fade)) * np.where(d <= 0, 1, others / np.maximum(others + d, 1e-6))
        e.z = e.z * (1 - w) + z * w
    for d, z, _ in spots:
        e.z[d <= 0] = z
    x, y = CAMP                                    # shallow trench round the camp with one way in from the north-east
    r = np.hypot((e.x - x) / 38, (e.y - y) / 33)
    way = abs((np.degrees(np.arctan2(e.y - y, e.x - x)) - 55 + 180) % 360 - 180) < 14
    e.z -= .9 * (1 - smooth(abs(r - 1) * 35 / 5.5)) * ~way
    for (*_, fields, _), o in zip(OASES, OUTLINE):
        for x, y in fields:
            e.sink_field(x, y, float(e.z[int(x / 4), int(y / 4)]))
    e.done_terrain()


# ---- castle -------------------------------------------------------------------------------------
def side(i):
    """Middle, length and turn of a castle wall: local x along it, local +y outwards."""
    a, b = np.array(CASTLE[i], float), np.array(CASTLE[(i + 1) % 5], float)
    return (a + b) / 2, math.dist(a, b), math.degrees(math.atan2(a[1] - b[1], a[0] - b[0]))


def on_wall(i, u, v):
    m, _, a = side(i)
    dx, dy = turn(u, v, a)
    return m[0] + dx, m[1] + dy


def castle(e):
    g = e.height(330, 250)
    size = dict(a=16.05, a1=8.08)
    for i, pieces in enumerate(PIECES):
        _, length, a = side(i)
        k, u = length / sum(size[p] for p in pieces), -length / 2
        for n, p in enumerate(pieces):
            e.prop("castle_i_battlement_" + p, *PUSHED.get((i, n), on_wall(i, u + size[p] * k / 2, 0)), g, a, (k, 1, 1))
            u += size[p] * k
    _, length, a = side(4)
    k = (length / 2 - 9.7) / 16.05
    e.prop("castle_i_gate_house", *on_wall(4, 0, 0), g, a)
    e.prop("castle_i_gate_house_door_b", *on_wall(4, -.05, 3.3), g, a + 180, (.95, 1, 1))
    for s in (-1, 1):
        e.prop("castle_i_tower_a", *on_wall(4, 6.5 * s, 0), g, a, (1, 1.13, 1))
        e.prop("castle_i_battlement_a", *on_wall(4, s * (9.7 + 16.05 * k / 2), 0), g, a, (k, 1, 1))
    for i in range(5):
        a, b = side(i - 1)[2], side(i)[2]
        d = (b - a + 180) % 360 - 180
        x, y = SOUTH_TOWER if i == 1 else CASTLE[i]
        e.prop("castle_i_corner_a", x, y, g, a + d / 2)
    for i, u in STAIR_U.items():
        wooden_stair(e, i, u, g)
    # inner edge of the walk: straight lines between the corners, open only where the stairs arrive
    gaps = {4: (-9.9, 9.9), **{i: (u - 1.7, u + 1.8) for i, u in STAIR_U.items()}}
    for i in range(5):
        half = side(i)[1] / 2
        cuts = [abs((side(j)[2] - side(k)[2] + 180) % 360 - 180) for j, k in ((i, i - 1), ((i + 1) % 5, i))]
        hi, lo = half - 2.2 * math.tan(math.radians(cuts[0] / 2)), -half + 2.2 * math.tan(math.radians(cuts[1] / 2))
        ends = [lo, *gaps.get(i, ()), hi]
        for a, b in zip(ends[::2], ends[1::2]):
            e.limiter(on_wall(i, b, -2.2), on_wall(i, a, -2.2), g + WALK)
    for x, y, a, length in PARAPET:
        e.prop("ai_limiter_4m_double", x, y, g + WALK + .8, a, (length / 4, 1, 1))
    for x, y, z, a, k in SOUTH_LIMITERS:
        e.prop("ai_limiter_4m", x, y, z, a, k)
    keep = e.prop("castle_i_square_keep_a", 352, 250, g + .05, -90)
    PLACES["hall"] = (keep, 0, -3.4)
    # one building with the keep: a wing on each side, from the keep to the castle walls
    e.prop("arabian_house_a", 352.5, 264.1, g, -90, (1.05, 1, 1))
    wing = e.prop("arabian_house_c", 351.4, 236.1, g, -90)
    PLACES["prison"] = (wing, 1.8, -2.5)          # its door
    e.prop("arabian_village_stable", 311, 266.5, g, -4)
    e.prop("feeding_trough_a", 317.2, 259.3, g, -4)
    e.prop("well_shaft", 335, 259.5, g, 20)
    for x, y, n in ((346., 255.2, 1), (344.6, 242.9, 4), (306.4, 260.2, 11), (306.5, 259.1, 12)):
        e.prop(f"x_amphorae_{n}", x, y, g, 40 * n)
    # archery range in the south of the court, shooting east at the corner beside the south wing
    for i in range(4):
        e.prop("archery_butt_a", 341., 223.2 + 2.7 * i, g + 1.38, -90)
    e.prop("railing_a", 320.5, 230.2, g + .1, 90, (.75, 1, 1))
    # everything beside the range stands right at the castle wall, whose face runs from x 302.8 to 303.4
    e.stand("weapon_stand", 304.35, 231.5, g, 88)
    e.prop("weapon_rack_big", 303.8, 235.6, g + 1.28, 88)
    e.block(303., 304.5, 234.4, 236.8, g - .5, g + 2.5)
    e.prop("basket_a", 303.36, 228.9, g, 30)
    e.prop("bench_tavern_b", 303.64, 238.6, g + .29, 88)
    for x, y in ((318.3, 263.7), (318.4, 264.9)):
        e.prop("mill_flour_sack", x, y, g, 50)
    for y in (246.2, 253.8):
        fire(e, 341.6, y, g)
    fire(e, 296.6, 244.6)                          # outside the gate


def wooden_stair(e, i, u, g):
    """castle_f_stairs_a on the inside of a castle wall, its platform level with the walk; it comes down towards -u."""
    k, top, a = 1.3, g + WALK, side(i)[2] + 180
    x, y = on_wall(i, u, -3.72)
    e.prop("castle_f_stairs_a", x, y, top + .01 - 9.68, a, (k, 1, 1))

    def at(q, v):
        dx, dy = turn(q * k, v, a)
        return x + dx, y + dy

    def step(q):
        return top - max(0, (q - 1.05) * 1.195)
    low = next(q for q in np.arange(9, 1, -.05) if step(q) - g >= 1.6)
    qs = [-1.5, 1.5] + list(np.linspace(1.5, low, 5))[1:]
    for p, q in zip(qs, qs[1:]):
        e.limiter_between(at(p, 1.55), at(q, 1.55), step(q) - .15, step(p) + 3.2)
    e.limiter_between(at(-1.5, -1.2), at(-1.5, 1.55), top - .3, top + 3.2)


# ---- market -------------------------------------------------------------------------------------
def market(e):
    x, y = MARKET
    g = e.height(x, y)

    def at(angle, r):
        dx, dy = turn(r, 0, angle)
        return x + dx, y + dy

    for a, r, n in ((14, 21, "market_stand_cloth"), (40, 14.5, "market_stand_food_b"), (163, 20.5, "market_stand_spices"),
                    (199, 20.5, "market_stand_food"), (252, 21, "market_stand_cloth_b"), (62, 20, "market_stand_spices_b")):
        e.stand(n, *at(a, r), g, a - 90 + e.rng.uniform(-5, 5))
    for a, r in ((128, 23.2), (284, 24.8)):
        storage(e, *at(a, r), a + 180)
    for a, r in ((225, 20), (181, 18)):          # shade for people who rest, open towards the place
        shade(e, *at(a, r), a + 90)
    hall = e.prop("castle_i_square_keep_a", HALL[0], HALL[1], g - 10.8, 3)
    for name, u, v, yaw in SHOPS:
        dress(e, e.prop(name, u, v, g, yaw), name, e.rng)
    smithy(e, g)
    armourer(e, *at(330, 15.5), g, 330 - 90)
    PLACES["store"] = (hall, -1.6, -3.4)
    for u in (-5.2, 1.8, 5.2):                      # the arcade: carpets behind the arches
        dx, dy = turn(u, -4.75, 3)
        e.prop("carpet_with_pillows_a", HALL[0] + dx, HALL[1] + dy, g + .02, 183, (.62, .62, 1))
    dx, dy = turn(3.5, -7.6, 3)
    fire(e, HALL[0] + dx, HALL[1] + dy, g)
    e.prop("well_shaft", x - 5, y - 5, g, 35)
    e.prop("arabian_stable", 262, 224.5, None, 90)
    e.prop("feeding_trough_a", 262, 228.2, None, 0)
    e.prop("straw_a", 260.5, 224.5, dz=.02)
    for u, v in ((-7.6, -6.9), (-7.7, -5.9), (7.9, -6.6)):
        dx, dy = turn(u, v, 3)
        e.prop("x_amphorae_5", HALL[0] + dx, HALL[1] + dy, g, 30 * u)


def armourer(e, x, y, g, a):
    """A plain market stand with the goods of the armourer on it, all of them items: helmets on the table, shields leaning
    before it, armour behind it and beside it."""
    def at(u, v):
        dx, dy = turn(u, v, a)
        return x + dx, y + dy

    def axes(*rows):
        return [float(k) for r in rows for k in (*turn(r[0], r[1], a), r[2])]

    e.stand("village_stand", x, y, g, a)
    e.prop("table_trestle_small", *at(0, -.55), g, a, .8)
    top = g + .73
    for u, w, n in ((-.95, -20, "pilos_with_turban_red"), (-.33, 12, "pilos_chad"), (.3, -8, "sarranid_mail_coif"),
                    (.92, 25, "pilos_simple_2")):
        c, s = math.cos(math.radians(w)), math.sin(math.radians(w))      # upright, the face to the customers (local -y)
        e.item(n, *at(u, -.55), top + LOW[n], rot=axes((c, s, 0), (0, 0, 1), (s, -c, 0)))
    c, s = math.cos(math.radians(15)), math.sin(math.radians(15))
    for u, n in ((-.62, "arabian_oval_shield_1"), (.62, "arabian_oval_shield_3")):
        e.item(n, *at(u + .23, -1.28), g + LOW[n] * c, rot=axes((0, s, c), (-1, 0, 0), (0, -c, s)))
    for n, u, w in (("arabian_lamellar_armor_1", 0, 180), ("sarranid_cavalry_robe", 2.5, 165)):
        e.pole(*at(u, .45), g, (.45, .45, .9))
        e.item(n, *at(u, .45), g, a + w)
    e.prop("box_a", *at(-2.1, .5), g, a + 8)
    e.item("leather_gloves", *at(-2.1, .42), g + .54 + LOW["leather_gloves"], a + 80)
    e.item("leatherwork", *at(-2.2, 1.2), g, a + 5)


def smithy(e, g):
    """Forge against the back wall of the smith's house (the prop has no back), bellows at its side, anvils and grindstone
    before it under a sun sail, the weapon stand beside it."""
    x, y, a = SMITHY

    def at(name, u, v, dz=0, yaw=0, s=1):
        dx, dy = turn(u, v, a)
        return e.prop(name, x + dx, y + dy, g + dz, a + yaw, s)
    at("arabian_village_house_d", -.25, 9.6, 0, -90)
    at("smithy_forge", 0, 2.6, -.92, 90)
    at("cooking_fire", 0, 2.35, .11, 0, 1.39)
    at("smithy_forge_bellows", 2.8, 2.3, 0, -90)                # nozzle (local -y) in the side of the forge
    at("stand_cloth", 0, -1.55, .97 * 1.2, 180, 1.2)
    at("smithy_grindstone_wheel", -3.5, .1, 0, 20)
    for u in (-2.4, -3.85):
        at("wood_heap", u, 2.25, .41, 90)
    # hammers along the middle of the anvils: item, middle of its length, anvil
    for n, mid, u, v, yaw in (("roman_hammer", .13, -.9, -.8, 65), ("tools", .2, 1.1, -1.2, 110)):
        at("smithy_anvil", u, v, 0, yaw)
        dx, dy = turn(*(np.array([u, v]) - turn(0, mid, yaw + 14)), a)
        e.item(n, x + dx, y + dy, g + .9, a + yaw + 14)
    dx, dy = turn(-6., -.8, a)
    e.stand("weapon_stand", x + dx, y + dy, g, a)
    PLACES["smith"] = x, y, a


# how far the meshes of these items reach below their origin (as they are placed)
LOW = dict(pilos_with_turban_red=.09, pilos_chad=.03, sarranid_mail_coif=.1, pilos_simple_2=.03, arabian_oval_shield_1=.76,
           arabian_oval_shield_3=.76, leather_gloves=.06)


def shade(e, x, y, yaw, carpet="b"):
    """stand_cloth: poles behind, high open side at local +y; the pillows lie at the back."""
    e.prop("stand_cloth", x, y, None, yaw, dz=.97)
    e.prop("carpet_with_pillows_" + carpet, x, y, None, yaw + 180, dz=.02)


def fire(e, x, y, z=None):
    """Brazier with one of the few light sources of the scene (6: more point lights cost too much)."""
    z = e.height(x, y) if z is None else z
    e.prop("brazier_with_fire", x, y, z)
    e.prop("light_night", x, y, z + 1.08)          # in the flames, just above the rim of the bowl


JAR = 1.75                                        # wine and oil are goods of the inventory, in a scene they look tiny


def jars(e, x, y, yaw, places):
    """Big wine and oil jars at (u, v, kind) in the axes of a place."""
    r = e.rng
    for u, v, kind in places:
        dx, dy = turn(u + r.uniform(-.07, .07), v + r.uniform(-.07, .07), yaw)
        e.item(kind, x + dx, y + dy, e.height(x + dx, y + dy) + (.41 if kind == "wine" else .34) * JAR, r.uniform(0, 360), s=JAR)


POINTED = "spr_x_amphorae_1", "spr_x_amphorae_2"    # their foot is a spike: they cannot stand on their own


def lean_amphorae(e, tilt=15):
    """Leans every pointed amphora against the nearest wall, its handles along the wall, its spike a little in the ground.
    To be called when all props are in their places."""
    c, s = math.cos(math.radians(tilt)), math.sin(math.radians(tilt))
    for o in [o for o in e.objs if o["name"] in POINTED]:
        x, y, z = o["pos"]
        walls = [q for q in e.objs if q["type"] == 0 and math.dist(q["pos"][:2], (x, y)) < 25
                 and re.search("house|castle|hut|stable|wall", q["name"])]
        t = np.concatenate([tris(q["name"][4:]) * q["scale"] @ np.array(q["rot"]).reshape(3, 3) + q["pos"] for q in walls])
        t = t[(t[..., :2].min(1) < (x + 4, y + 4)).all(1) & (t[..., :2].max(1) > (x - 4, y - 4)).all(1)]

        def way(angle, px, py, h):
            """Distance to the first surface in this direction and the direction straight at that surface."""
            d, o_ = np.array([math.cos(angle), math.sin(angle), 0]), np.array([px, py, z + h])
            a, u, v = t[:, 0], t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]
            k = (u * np.cross(d, v)).sum(1)
            f = np.divide(1, k, out=np.zeros(len(k)), where=abs(k) > 1e-9)
            p, q = f * ((o_ - a) * np.cross(d, v)).sum(1), f * (np.cross(o_ - a, u) @ d)
            w = np.where((f != 0) & (p >= 0) & (q >= 0) & (p + q <= 1), f * (v * np.cross(o_ - a, u)).sum(1), 99)
            w[w <= 0] = 99
            i = int(w.argmin())
            n = np.cross(u[i], v[i])
            n = -n if n @ d < 0 else n
            return float(w[i]), math.atan2(n[1], n[0])
        far, angle = min(way(a, x, y, .6) for a in np.radians(range(0, 360, 5)))
        n, side_ = np.array([math.cos(angle), math.sin(angle)]), np.array([-math.sin(angle), math.cos(angle)])
        gap = [way(angle, *(np.array([x, y]) + side_ * v), h)[0] for v in (-.2, 0, .2) for h in (.35, .6, .85)]
        if far > 1.6 or max(gap) - min(gap) > .25:
            raise SystemExit(f"no even wall for the amphora at {x:.1f}, {y:.1f}: {np.round(gap, 2)}")
        pts = np.concatenate(tris(o["name"][4:]))
        up = pts[pts[:, 2] > .75]
        x_, z_ = np.array([*side_, 0]), np.array([*(n * s), c])
        if np.ptp(up[:, 0]) > np.ptp(up[:, 1]):    # handles along local x or along local y
            rot = np.array([x_, np.cross(z_, x_), z_])
        else:
            rot = np.array([np.cross(x_, z_), x_, z_])
        reach = float(((pts @ rot)[:, :2] @ n).max())
        x, y = np.array([x, y]) + n * (min(gap) - reach + .01)
        o["rot"], o["pos"] = [float(v) for v in rot.ravel()], [float(x), float(y), z - .03]


def storage(e, x, y, yaw):
    """arabian_tent_b (open towards local +x) full of wine and oil, closed for soldiers."""
    e.prop("arabian_tent_b", x, y, None, yaw)
    found = []
    for u in np.arange(-3.6, 4.6, 1.02):
        for v in np.arange(-6.12, 6.2, 1.02):
            roof = [ray("arabian_tent_b", (u + i, v + j, 0), (0, 0, 1)) if hit("arabian_tent_b", u + i, v + j) else 0
                    for i in (-.36, .36) for j in (-.36, .36)]
            if min(roof) > 1.25 and e.rng.random() < .95:      # wine jars are 1.5 m high, oil jars 1.2 m
                found.append((u, v, "wine" if v < 0 and min(roof) > 1.5 else "oil"))
    jars(e, x, y, yaw, found)
    q = np.array([f[:2] for f in found])
    lo, hi = q.min(0) - .5, q.max(0) + .5
    ends = [turn((lo[0] + hi[0]) / 2, v, yaw) for v in (lo[1], hi[1])]
    e.cut([(x + dx, y + dy) for dx, dy in ends], hi[0] - lo[0])


def hit(name, u, v):
    """True if there is something of the prop above its ground at this place."""
    try:
        return ray(name, (u, v, .3), (0, 0, 1)) > 0
    except ValueError:
        return False


def hut_stores(e):
    """Wine and oil in every open hut: two rows along the back wall (local +y), one along each side."""
    for o in [o for o in e.objs if o["name"] == "spr_arabian_village_hut"]:
        x, y, a = *o["pos"][:2], math.degrees(math.atan2(o["rot"][1], o["rot"][0]))
        wine = e.rng.random() < .5
        back = [(u, v, "wine" if (u < 0) == wine else "oil") for v in (3.2, 2.1) for u in np.arange(-2.95, 3., 1.18) if e.rng.random() < .95]
        rest = [(u, v, "wine" if (u < 0) == wine else "oil") for u in (-2.95, 2.95) for v in (1., -.1, -1.2) if e.rng.random() < .8]
        jars(e, x, y, a, back + rest)
        for p, q, width in (((-3.5, 2.7), (3.5, 2.7), 2.3), ((-3., 2.7), (-3., -1.8), 1.2), ((3., 2.7), (3., -1.8), 1.2)):
            ends = [turn(*k, a) for k in (p, q)]
            e.cut([(x + dx, y + dy) for dx, dy in ends], width)


# ---- temple -------------------------------------------------------------------------------------
def temple(e):
    x, y = TEMPLE
    g = e.height(x, y)

    def at(name, u, v, dz=0, yaw=0, s=1, cx=0, cy=0):
        k = s if not np.isscalar(s) else (s,) * 3
        dx, dy = turn(cx * k[0], cy * k[1], yaw)
        return e.prop(name, x + u - dx, y + v - dy, g + dz, yaw, s)

    p = [(2.35, -19.2), (10.5, -16.6), (15.6, -9.4), (16.4, -.8), (12.6, 6.9), (4.6, 10.6), (-4.4, 10.9), (-12.2, 7.2), (-16.6, -.2),
         (-15.6, -9.2), (-9.9, -16.2), (-2.35, -19.4)]
    for a, b in zip(p, p[1:]):
        at("small_wall_b", (a[0] + b[0]) / 2, (a[1] + b[1]) / 2, -2.4, math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])),
           ((math.dist(a, b) - .5) / 9.44, .8, 1), -.15, .2)
    for i, (u, v) in enumerate(p):
        gate = i in (0, 11)
        at("small_wall_connect_a", u, v, -.95 if gate else -1.45, 0 if gate else e.rng.uniform(-4, 4))
    at("castle_i_gate_house_door_b", 0, -19.3, -1.75, 0, (.84, 1, 1))
    at("castle_i_square_keep_a", 0, 1, -10.8 * .7, 2, .7)
    if e.flat:                                     # the narrow arcade gives slivers: no AI mesh behind its arches
        e.limiter((x - 5.6, y - 3.9), (x + 5.6, y - 3.5), g)
    ax, ay = .3, -10.8
    at("a_altar_1", ax, ay, .03)
    for i in (-1, 0, 1):
        for j in (-1, 0, 1):
            at("stone_step_c", ax + i * 3.85, ay + j * 3.2, 0, 180 * ((i + j) % 2), 1, -.08, -.8)
    at("stone_step_c", ax - .3, ay - 6.4, 0, 0, 1, -.08, -.8)
    for u in (-6.3, 6.9):
        for v in (-15.2, -6.2):
            at("small_wall_connect_a", u, v, -1.45, 0, (.75, .75, 1))
    at("well_shaft", 11.2, .8, 0, 195)
    fire(e, x + ax + 4.6, y + ay + 3.6, g)
    for u, v in ((-11.1, -8.3), (11.5, -8.3)):
        shade(e, x + u, y + v, math.degrees(math.atan2(ay - v, ax - u)) - 90)


# ---- arena --------------------------------------------------------------------------------------
def arena_wall():
    """Corners of the wall in the arena's own axes, from one gate post round to the other."""
    a, b = ARENA_SIZE
    t = np.linspace(0, 2 * np.pi, 2000)
    q = np.random.default_rng(5).uniform(-.03, .03, 4)
    w = 1 + sum(k * np.sin((i + 2) * t / 2) ** 2 for i, k in enumerate(q))
    line = np.c_[a * w * np.sin(t), -b * w * np.cos(t)]
    line = line[(line[:, 1] > 0) | (abs(line[:, 0]) > ARENA_GATE)]
    way = np.r_[0, np.hypot(*np.diff(line, axis=0).T).cumsum()]
    n = round(way[-1] / 9.3)
    return [(float(np.interp(k, way, line[:, 0])), float(np.interp(k, way, line[:, 1]))) for k in np.linspace(0, way[-1], n + 1)]


def arena_outline():
    return np.array([np.add(ARENA[:2], turn(*q, ARENA[2])) for q in arena_wall()])


def arena_inside(e):
    """Ring, balcony, hall and seats of the scene town_zabram_arena, without its barriers and point lights. To be called when
    everything else stands, with random numbers of its own: so the rest of the town stays as it is."""
    import zabram_arena as scene                   # it imports this file, so not at the top
    p, first, rng = Place(e, *ARENA), len(e.objs), e.rng
    g = e.height(*ARENA[:2])
    scene.sink_ring(e, p, g - scene.G + scene.RING)
    e.done_terrain()
    e.rng = random.Random(7)
    for part in (scene.ring, scene.way_in, scene.hall, scene.seats):
        part(p)
    e.rng = rng
    new = [o for o in e.objs[first:] if not re.search("barrier|light_night", o["name"])]
    for o in new:
        o["pos"][2] += g - scene.G
    e.objs[first:] = new


def arena(e):
    """Large round fighting ground with the walls of the temple and a closed gate, the arena sign over it. Nobody can go in,
    the passage before the door leads to the arena, which is a scene of its own. arena_inside() fills
    it, because one looks into it from the castle."""
    p = Place(e, *ARENA)
    g = e.height(*ARENA[:2])
    wall = arena_wall()
    for a, b in zip(wall, wall[1:]):
        yaw = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
        k = (math.dist(a, b) - .5) / 9.44
        dx, dy = turn(-.15 * k, .2, yaw)
        e.prop("small_wall_b", *p.at((a[0] + b[0]) / 2 - dx, (a[1] + b[1]) / 2 - dy), g - .8, p.a + yaw, (k, .8, 1.1))
    for i, (u, v) in enumerate(wall):
        gate = i in (0, len(wall) - 1)
        e.prop("small_wall_connect_a", *p.at(u, v), g - .3, p.a, (1, 1, 1.3 if gate else 1.12))
    front = wall[0][1]
    e.prop("castle_i_gate_house_door_a", *p.at(0, front), g - .9, p.a, (1.13, 1, 1))
    # wall over the door between the posts, the sign in its middle
    k = (5.1 / 9.44, .8, .36)
    low = 3.55
    e.prop("small_wall_b", *p.at(.15 * k[0], front - .15), g + low + .94 * k[2], p.a, k)
    face = -9 + ray("small_wall_b", (0, -9, 2.4), (0, 1, 0))
    e.prop("arena_sign", *p.at(0, front - .15 + face * k[1]), g + low + 1.1, p.a, 1.45)
    # no AI mesh inside
    line = arena_outline()
    lo, hi = line[:, 1].min(), line[:, 1].max()
    for y in np.arange(lo, hi, 2.):
        x = np.linspace(line[:, 0].min(), line[:, 0].max(), 400)
        x = x[Path(line).contains_points(np.c_[x, np.full(400, min(y + 1, hi - .01))])]
        if len(x):
            e.block(x.min(), x.max(), y, min(y + 2, hi), g - 2, g + 5)


# ---- houses -------------------------------------------------------------------------------------
def corner_pair(p, north, west, x=12., y=13., top=14., gap=-.5):
    """Two houses in an L, doors to the inside, and the corner house in their inner corner."""
    n = p.fit(north, 0, x1=x, y0=y)
    a = p.e.objs[-1]
    # some houses have a recessed front beside the side house: the pair moves back against it
    p0, lat = tris(north).reshape(-1, 3), (1 if p.m > 0 else -1) * 4.6
    low = p0[(p0[:, 2] > .2) & (p0[:, 2] < 3)]
    back = -30 + ray(north, (lat, -30, 2.2), (0, 1, 0)) - low[:, 1].min()
    front = n[4] + back
    s = p.fit(west, -90, x0=x + gap, y1=top + back)
    b = p.e.objs[-1]
    if p.m > 0:
        u, v = s[2] - 1.9 + .35, front - 1.75 + .35
        p.prop("house_extension_i", u, v)
        door, yaw = (u - .72, v - .72), -45
    else:                                          # right angle of the corner house turned to the other side
        u, v = s[2] - 1.75 + .35, front - 1.9 + .35
        p.prop("house_extension_i", u, v, -90)
        door, yaw = (u - .72, v - .72), -45
    p.prop("awning_a", *door, yaw, dz=AWN)
    return a, b, n, back


def dress(e, house, kind, rng):
    """Additions of a house: a second entry, an oriel, an awning over the door, a carpet over the edge of the roof."""
    def add(side_, along, z, what, sink):
        on_house(e, house, kind, side_, along, z, what, sink)

    if kind == "arabian_house_b":
        add(270, -3.6, 3.3, "awning_b", .12)
        if rng.random() < .7:
            add(180, 1.5, 5.4, "house_extension_f3", .12)
    elif kind == "arabian_house_d":
        add(rng.choice((90, 180)), 0, 5.3, "house_extension_f3", .12)
    elif kind == "arabian_village_house_a":
        if rng.random() < .6:
            add(0, -2.5, 0, "house_extension_g3", -.62)
        carpet_on_house(e, house, kind, 0, 2., "carpet_" + rng.choice("abc"))
    elif kind == "arabian_village_house_b":
        carpet_on_house(e, house, kind, 180, 0, "carpet_" + rng.choice("abc"))
        add(180, -4., 0, "house_extension_g3", -.62)
    elif kind == "arabian_village_house_c":
        add(0, 1., 0, "house_extension_g3", -.62)
    elif kind == "arabian_village_house_d":
        carpet_on_house(e, house, kind, 90, 1.5, "carpet_" + rng.choice("abc"))
    elif kind == "arabian_village_stable":
        add(270, 0, 4.1, "awning_long", .12)


def compound(e, i, x, y, a, mirrored, north, side_, west, hut):
    """Rounded yard: two houses in an L with a corner house, two more, clay walls between them, an open entrance beside a
    low round tower, well, oven and granary."""
    r = e.rng
    p = Place(e, x, y, a, mirrored)
    pair = corner_pair(p, north, side_)
    done = [(pair[0], north), (pair[1], side_)]
    p.prop(west, -14.5, 10, 38)
    done.append((e.objs[-1], west))
    p.prop(hut, 17, -8, -112)
    done.append((e.objs[-1], hut))
    for house, kind in done:
        if house is not pair[1] or kind == "arabian_village_house_a":
            dress(e, house, kind, r)
    lines = ([(22.3, 3), (23.2, -1.5), (22.3, -6.5)], [(21, -13), (16, -18), (9, -20.5)],
             [(1.5, -21.5), (-8, -20), (-16.5, -14), (-21.5, -6), (-22, 2), (-17.5, 8)], [(-13.5, 15.5), (-7, 22.5), (-1, 21.5)])
    for line in lines:
        clay_wall(e, [p.at(*q) for q in curve(line)])
    p.prop("arabian_lighthouse_a", 9, -20.5, dz=-2.6)
    if i % 2 == 0:
        p.prop("arabian_lighthouse_a", 1.5, -21.5, dz=-3.2)
    p.prop("well_shaft", -1, -4, 60)
    dx, dy = turn(-15.2, -10., 0)
    bakery(e, *p.at(dx, dy), math.degrees(math.atan2(*(np.array(p.at(-1, -4)) - p.at(dx, dy))[::-1])) + 90, i % 2)
    if i in MILLS:
        horse_mill(e, *p.at(-5., -12.5), p.a + 70 * i)
    if i in (0, 2, 3, 5):
        p.prop("granary_a", -7.5, 18.5, 10)
    q = p.at(8.4, 4.6 + pair[3])
    if side_ == "arabian_village_house_d":
        shade(e, *q, p.a + 90 * p.m, r.choice("ab"))
    e.prop("feeding_trough_a", *p.at(-10.6, -16.), None, p.a - 28 * p.m)
    for u, v in ((pair[2][2] - .4, 15.6), (pair[2][2] - .35, 16.5)):
        e.prop(f"x_amphorae_{r.choice((1, 2, 3, 5))}", *p.at(u, v), None, r.uniform(0, 360))
    carpets(e, p, r)
    PLACES["compound", i] = p, pair[0]


def bakery(e, x, y, a, other):
    """Oven (mouth at local -y) with a fire in its mouth, and the place of the bakers before it under a sun sail: a table
    with bread on one side, flour on the other, firewood beside the oven. other = flour and bread change sides."""
    m = -1 if other else 1

    def at(name, u, v, dz=0., yaw=0, s=1):
        dx, dy = turn(u * m, v, a)
        return e.prop(name, x + dx, y + dy, None, a + yaw * m, s, dz=dz)
    e.prop("village_oven", x, y, None, a, dz=.16)
    # a dark plane closes the oven .56 m behind its mouth: the fire has to be before it, its stones not over the sill
    dx, dy = turn(-.03, -.97, a)
    e.prop("cooking_fire", x + dx, y + dy, e.height(x, y) + .215, a, .42)
    at("stand_cloth", 0, -3.55, .97, 180)                       # low side over the oven, high side open to the yard
    at("table_trestle_small", -1.4, -3.1, 0, 90, .8)
    for u, v, yaw, n in ((-1.55, -4., 20, "a"), (-1.27, -3.72, 70, "b"), (-1.56, -3.45, 110, "b"), (-1.3, -3.1, 200, "a"),
                         (-1.55, -2.85, 300, "a"), (-1.28, -2.5, 10, "b")):
        at("bread_" + n, u, v, .73, yaw)
    at("mill_flour_sack_desk_" + "ab"[other], 1.45, -3.3, 0, 90)
    at("mill_flour_sack", 1.42, -1.78, .02, 4)
    at("wood_heap", 1.75, -.1, .41, 0)
    dx, dy = turn(0, -2.5, a)
    PLACES["bakery", x] = x + dx, y + dy


def horse_mill(e, x, y, a):
    """Mill with a free circle of 3.5 m for the animal and flour sacks outside of it. No horse_mill_collar: without a horse
    it floats in the air."""
    e.prop("horse_mill", x, y, None, a)
    for w, r, yaw, dz in ((150, 4., 10, .02), (166, 4.1, 80, .02), (157, 4.05, 45, .27)):
        dx, dy = turn(r, 0, a + w)
        e.prop("mill_flour_sack", x + dx, y + dy, None, a + yaw, dz=dz)
    PLACES["mill", x] = x, y


def carpets(e, p, r):
    """Two carpets drying over the yard wall, hanging down on the inside."""
    for (a, b) in (((-16.5, -14), (-21.5, -6)), ((-8, -20), (-16.5, -14))):
        line = curve([(1.5, -21.5), (-8, -20), (-16.5, -14), (-21.5, -6), (-22, 2), (-17.5, 8)])
        m = (np.array(a) + b) / 2
        k = min(range(len(line) - 1), key=lambda j: math.dist((line[j] + line[j + 1]) / 2, m))
        q0, q1 = np.array(p.at(*line[k])), np.array(p.at(*line[k + 1]))
        mid, t = (q0 + q1) / 2, (q1 - q0) / math.dist(q0, q1)
        n = np.array([-t[1], t[0]])
        if n @ (np.array(p.at(0, 0)) - mid) < 0:
            n = -n
        c = mid + n * .24
        e.prop("carpet_" + r.choice("abc"), *c, None, math.degrees(math.atan2(n[1], n[0])) + 90, (.85, .55, .8), dz=2.6 - .055)


def houses(e):
    for name, x, y, a in HOUSES:
        e.prop(name, x, y, None, a)
        dress(e, e.objs[-1], name, e.rng)
    for i, (x, y, a, north, side_) in enumerate(PAIRS):
        p = Place(e, x, y, a)
        pair = corner_pair(p, north, side_, 4, -1, 0)
        dress(e, pair[0], north, e.rng)
        carpet_on_house(e, pair[1], side_, 90, 1.5, "carpet_a")
        shade(e, *p.at(.4, -9.4 + pair[3]), p.a + 90)
        bakery(e, *p.at(-9.5, -4.2), p.a + 20, i % 2)


# ---- oases --------------------------------------------------------------------------------------
def oases(e):
    for (x, y, rx, ry, gaps, *_), line in zip(OASES, OUTLINE):
        ang = np.degrees(np.arctan2(line[:, 1] - y, line[:, 0] - x))
        open_ = np.zeros(len(line), bool)
        for g in gaps:
            d = np.hypot(*(line - (x + rx * math.cos(math.radians(g)), y + ry * math.sin(math.radians(g)))).T)
            open_ |= d < max(3.6, d.min() + .1)
        first = int(np.argmax(open_))
        run = []
        for k in range(len(line) + 1):
            j = (first + k) % len(line)
            if open_[j]:
                if len(run) > 1:
                    clay_wall(e, run, 1.7)
                run = []
            else:
                run.append(tuple(line[j]))
        if len(run) > 1:
            clay_wall(e, run, 1.7)
    e.date_fields()
    for name, x, y, a in (("arabian_village_hut", 280, 200, 150), ("arabian_village_hut", 432, 279, 20),
                          ("arabian_village_stable", 318, 418, 170), ("arabian_village_hut", 104, 366, -60)):
        e.prop(name, x, y, None, a)
    for x, y in ((258, 191), (424, 312), (312, 427), (98, 354)):
        e.prop("well_shaft", x, y, None, e.rng.uniform(0, 360), dz=-.12)


# ---- nomad camp ---------------------------------------------------------------------------------
def camp(e):
    x, y = CAMP
    for i, a in enumerate((8, 100, 150, 200, 255, 308)):
        r = 1 / math.hypot(math.cos(math.radians(a)) / 25.5, math.sin(math.radians(a)) / 21.5)
        dx, dy = turn(r, 0, a)
        if i == 2:
            storage(e, x + dx, y + dy, a + 180)
        else:
            e.prop("arabian_tent" if i in (1, 4) else "arabian_tent_b", x + dx, y + dy, None, a + 180 + (90 if i in (1, 4) else 0))
            if i not in (1, 4):
                e.prop("carpet_with_pillows_" + "ab"[i % 2], x + dx, y + dy, None, a - 90, dz=.02)
    e.prop("cooking_fire", x - 4, y + 2)
    e.prop("cooking_fire", x + 8, y - 5)
    e.prop("arabian_stable", x + 3, y - 9, None, 80)
    e.prop("feeding_trough_a", x + 3, y - 5.4, None, -10)
    e.prop("well_shaft", x + 2, y + 9, None, 15)


# ---- plants -------------------------------------------------------------------------------------
def plants(e):
    r = e.rng
    for (x, y, rx, ry, _, fields, wheat), line in zip(OASES, OUTLINE):
        shape = Path((line - (x, y)) * .88 + (x, y))
        for w in wheat:
            e.wheat(*w, 1.15)

        def ok(u, v):
            return (shape.contains_point((u, v)) and all(max(abs(u - a), abs(v - b)) > 7.2 for a, b in fields)
                    and not any(a - 1 < u < b + 1 and c - 1 < v < d + 1 for a, b, c, d in wheat) and free(e, u, v, 5))
        e.scatter("palm", 24, x - rx, x + rx, y - ry, y + ry, 5.5, ok=ok)
        e.scatter("bushes_palm", 12, x - rx, x + rx, y - ry, y + ry, 3, (.7, 1.1), ok=ok)
        e.scatter("grass_bush_g", 40, x - rx, x + rx, y - ry, y + ry, 1.5, ok=ok)
    for p in [v[0] for k, v in PLACES.items() if k[0] == "compound"]:
        for u, v in ((-11.5, 1.), (4, -14.5)):
            e.plant("palm", *p.at(u + r.uniform(-1, 1), v), r.uniform(.85, 1.05))
    everywhere = [Path(o) for o in OUTLINE]

    def desert(u, v):
        return not any(q.contains_point((u, v)) for q in everywhere) and free(e, u, v, 5) and not in_town(u, v)
    e.scatter("palm", 26, 60, 440, 130, 440, 14, ok=desert)
    e.scatter("desert_bush1", 170, 10, 490, 10, 490, 6, ok=desert)
    e.scatter("acacia_a", 22, 15, 485, 15, 485, 18, (.8, 1.1), ok=lambda u, v: desert(u, v) and (v < 140 or v > 400 or u < 50 or u > 450))
    e.scatter("rock_floor", 150, 10, 490, 10, 490, 6, (.8, 1.7), ok=desert)
    e.scatter("valleyRock_rounded", 34, 20, 480, 12, 120, 9, (.7, 1.5), ok=desert)


def in_town(u, v):
    """Yards, courts, castle, market, camp and roads stay free of wild plants."""
    if Path(CASTLE).contains_point((u, v), radius=8) or Path(CASTLE).contains_point((u, v), radius=-8):
        return True
    rounds = [(x, y, 27) for x, y, *_ in COMPOUNDS] + [(*MARKET, 28), (*TEMPLE, 21), (*ARENA[:2], 32), (*CAMP, 40), (*HALL, 14)]
    if any(math.hypot(u - x, v - y) < q for x, y, q in rounds):
        return True
    for road in ROADS:
        for (ax, ay), (bx, by) in zip(road, road[1:]):
            t = min(1, max(0, ((u - ax) * (bx - ax) + (v - ay) * (by - ay)) / ((bx - ax) ** 2 + (by - ay) ** 2)))
            if math.hypot(u - ax - t * (bx - ax), v - ay - t * (by - ay)) < 4.5:
                return True
    return False


def free(e, u, v, gap):
    """No building near: distance from the footprint of every prop."""
    if not hasattr(e, "feet"):
        e.feet = []
        for o in e.objs:
            if o["type"] == 0 and "limiter" not in o["name"] and "barrier" not in o["name"] and "light_night" not in o["name"]:
                t = tris(o["name"][4:])[:, :, :2]
                r = abs(t).max((0, 1)) * o["scale"][:2]
                e.feet.append((o["pos"][0], o["pos"][1], math.degrees(math.atan2(o["rot"][1], o["rot"][0])), *r))
        e.feet = np.array(e.feet)
    f = e.feet
    c, s = np.cos(np.radians(f[:, 2])), np.sin(np.radians(f[:, 2]))
    dx, dy = u - f[:, 0], v - f[:, 1]
    p, q = abs(dx * c + dy * s) - f[:, 3], abs(dy * c - dx * s) - f[:, 4]
    return bool((np.hypot(np.maximum(p, 0), np.maximum(q, 0)) > gap * .5).all())


# ---- entries ------------------------------------------------------------------------------------
def corners(e):
    """Bushes of young palms in quiet corners: beside houses and walls, never in a way."""
    g = []
    work = [q for k, q in PLACES.items() if k[0] in ("bakery", "mill")]
    for p in [q[0] for k, q in PLACES.items() if k[0] == "compound"]:
        found = []                                 # three in every yard, close to a wall or a house
        for _ in range(300):
            q, w = e.rng.uniform(9, 20), e.rng.uniform(0, 360)
            c = p.at(*turn(q, 0, w))
            if all(math.dist(c, f) > 9 for f in found) and all(math.dist(c, f) > 5.5 for f in work) and clear_of(e, *c, .75) and not clear_of(e, *c, 1.5):
                found.append(c)
                if len(found) == 3:
                    break
        g += found
    g += [(307, 224.6), (343.6, 270.2), (322, 272.6), (347.2, 225.4)]                    # castle
    g += [(258.6, 283.), (277.6, 284.5), (230.8, 289.5), (296.5, 268.), (242.6, 218.4), (227.4, 251.)]    # market
    g += [(TEMPLE[0] + u, TEMPLE[1] + v) for u, v in ((-13.6, .5), (13.6, -4.6), (-9., 6.4), (8.6, 7.))]
    for i, (u, v) in enumerate(g):
        if clear_of(e, u, v, .7):
            e.plant("bushes_palm", u, v, e.rng.uniform(.7, 1.))
        else:
            print(f"no palm bush at {u:.1f}, {v:.1f}")


def clear_of(e, u, v, gap):
    """No prop part up to 2 m above the ground within gap metres."""
    z = e.height(u, v)
    for o in e.objs:
        if o["type"] == 0 and math.dist(o["pos"][:2], (u, v)) < 14 and not o["name"].startswith(("spr_ai_", "spr_light", "spr_barrier")):
            t = (tris(o["name"][4:]) * o["scale"]) @ np.array(o["rot"]).reshape(3, 3) + o["pos"]
            t = t[(t[:, :, 2].min(1) < z + 2) & (t[:, :, 2].max(1) > z + .1)]
            w = np.array([[i, j, 6 - i - j] for i in range(7) for j in range(7 - i)]) / 6
            q = np.einsum("wk,tkc->twc", w, t)[:, :, :2].reshape(-1, 2)
            if len(q) and np.hypot(*(q - (u, v)).T).min() < gap:
                return False
    return True


def entries(e):
    def before(key, out):
        """Point in front of a door and the yaw that looks out of it."""
        o, u, v = PLACES[key]
        a = math.degrees(math.atan2(o["rot"][1], o["rot"][0]))
        dx, dy = turn(u, v - out, a)
        return o["pos"][0] + dx, o["pos"][1] + dy, a + 180

    PLACES["tavern"] = (PLACES["compound", 0][1], -3.6, -5.2)
    hall, store, tavern, prison = (before(k, d) for k, d in (("hall", 6.6), ("store", 6.), ("tavern", 3.), ("prison", 4.)))
    guard = before("prison", 1.7)                  # beside the door, not in the way of the player
    guard = guard[0], guard[1] + 1.2
    # shop sign at a pillar of the arcade, tavern sign beside the door of the tavern
    sign_on_house(e, PLACES["store"][0], "castle_i_square_keep_a", 270, -.45, 10.8 + 3.1, "merchant_sign")
    sign_on_house(e, PLACES["tavern"][0], "arabian_house_b", 270, -1.7, 3.2, "tavern_sign")
    fire(e, tavern[0] - 2.6, tavern[1] + 1.6)
    def beside(angle, r):
        dx, dy = turn(r, 0, angle)
        return MARKET[0] + dx, MARKET[1] + dy

    def merchant(x, y, yaw, u):
        """Right before the table of a stand, looking at the customers."""
        dx, dy = turn(u, -2.2, yaw)
        return x + dx, y + dy, yaw + 180

    dx, dy = turn(-6., -.8, SMITHY[2])
    smith = merchant(SMITHY[0] + dx, SMITHY[1] + dy, SMITHY[2], .3)
    e.entry(0, 44, 266, -90)
    e.entry(1, 238, 262, -90)
    e.entry(2, *hall)
    e.entry(3, 252, 262, -90)
    e.entry(4, *tavern)
    e.entry(5, *store)
    e.entry(6, *Place(e, *ARENA).at(0, arena_wall()[0][1] - 4), ARENA[2] + 180)       # out of the arena
    e.entry(7, *prison)
    for no, x, y, a in (
            (9, *merchant(*beside(330, 15.5), 240, .9)), (10, *smith), (11, *merchant(*beside(62, 20), -28, .6)), (12, 264.4, 227.9, 0),
            (23, 344.2, 252.9, hall[2]), (24, *guard[:2], prison[2]),
            (25, 297.5, 247., 90), (26, 297.5, 253., 90), (27, 307.7, 247.2, -90), (28, 307.7, 252.7, -90),
            (29, tavern[0] + 2.4, tavern[1] - 1, tavern[2]), (30, 258, 268, 160), (31, 274, 262, 60),
            (32, 254, 250, -60), (33, 200, 268, 90), (34, 272, 246, 20), (35, 163, 338, 0), (36, 236, 216, 180), (37, 250, 322, 0),
            (38, 118, 238, 120), (39, 300, 306, -90), (40, 326, 244, 90)):
        e.entry(no, x, y, a)
    for key, menu, s, h in (("hall", 2, (2.6, 1.4, 2), 2.9), ("prison", 7, (1.6, 1.2, 1.8), 1.4), ("tavern", 4, (1.6, 1.2, 1.8), 1.4),
                            ("store", 5, (1.6, 1.2, 1.8), 1.4)):
        x, y, a = before(key, .2)
        e.passage(x, y, e.height(x, y) + h, a, menu, s)
    x, y = Place(e, *ARENA).at(0, arena_wall()[0][1] - .4)       # before the closed door of the arena
    e.passage(x, y, e.height(x, y) + 1.4, ARENA[2] + 180, 6, (2.4, 1.2, 1.8))



# ---- ground paint -------------------------------------------------------------------------------
def paint(e):
    def soft(distance, start, width, strength=1.):
        return strength * (1 - smooth((distance - start) / width))

    for road in ROADS:
        e.paint("path", soft(e.path(road), 1.5, 3.5, .85))
    e.paint("path", soft(circle(e, *MARKET, 20), 0, 6, .8))
    e.paint("path", soft(inside(e, arena_outline()), 0, 4, .8))
    for x, y, *_ in COMPOUNDS:
        e.paint("path", soft(circle(e, x, y, 15), 0, 8, .6))
    for key in [k for k in PLACES if k[0] == "mill"]:           # trodden circle of the animal
        e.paint("earth", soft(abs(np.hypot(e.x - PLACES[key][0], e.y - PLACES[key][1]) - 2.4), .6, 1.4, .6))
    for o in OUTLINE:
        d = inside(e, o)
        e.paint("steppe", soft(d, 0, 9, .7))
        e.paint("earth", soft(d, 0, 3, .45))
    gy, gx = np.gradient(gaussian_filter(e.z, .7), e.cell)
    steep = smooth((np.degrees(np.arctan(np.hypot(gx, gy))) - 24) / 12)
    e.paint("brown_stone", steep * ((e.y < 150) | (e.x > 450) | (e.x < 30) | (e.y > 455)))
    e.paint_solid("village", soft(inside(e, CASTLE), 0, 3))
    e.paint_solid("village", soft(circle(e, TEMPLE[0], TEMPLE[1] - 4, 12), 0, 4))
    fields = np.minimum.reduce([e.rect(x - 8, x + 8, y - 8, y + 8) for *_, f, _ in OASES for x, y in f])
    e.paint_solid("path", soft(fields + np.random.default_rng(9).normal(0, .5, e.x.shape), 1.5, 4.5))
