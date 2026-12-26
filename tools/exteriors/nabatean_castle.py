"""The exterior of the Nabataean castles (scene castle_nabatean_exterior, Hegra and Dumatha). Example of exterior.py: it
shows how the parts work together; it is not a template for looks.

    python tools/exteriors/build_scene.py tools/exteriors/nabatean_castle.py castle_nabatean_exterior <out.sco>

West is the attackers' side. Lower court behind the gate, inner wall with gateway and broad stairs, upper court with palace,
garden, shrine and keep in front of the cliff; an altar on the cliff top; tombs in the south, oasis and fields outside."""

import numpy as np
from scipy.ndimage import distance_transform_edt, gaussian_filter

from exterior import Exterior, cliff_chain, smooth, turn

CODE = "0x0000000150000c800006419000006f3700004d2500002b13"
YC, LOW, UP, TOP = 170., 15., 20., 30.3          # axis of the castle; heights of the courts and of the cliff top
WALL_Z, WALL_S = 14.3, (1.16, 1.38, 1.41)        # mud_wall set
WALK = WALL_Z + 6.92 * 1.41                      # wall walk
INNER_WALK = UP + .99
CLIFF = "terrain_desert_cliff_01"
HALF = dict(mud_wall=7.9, mud_wall_tower_1=3.95, mud_wall_tower_2=3.95, mud_wall_gate=3.95)   # half lengths, scaled
# x, y on the walk behind the parapet in the middle of a wall piece, direction of the attack: south wall, west wall (2), north
LADDERS = ((203.5, 112.97, 90), (189.97, YC - 19.75, 0), (189.97, YC + 19.75, 0), (203.5, 227.03, -90))
INNER_STAIRS = (-37., -13., 13., 37.)
POOL, POOL_S = (266., 201.), 2.2
BEDS = ([(POOL[0] + u * 8.4, POOL[1] + v * 3.6, 90) for u in (-1, 1) for v in (-1, 1)]
        + [(POOL[0] + v * 3.6, POOL[1] + u * 8.4, 0) for u in (-1, 1) for v in (-1, 1)])
FIELDS_S, FIELDS_N = ((60, 84), (72, 84), (60, 72), (72, 72)), [(x, y) for x in (66, 78, 90) for y in (300, 312)]
ROAD = [(30, 122), (70, 130), (110, 142), (150, 162), (176, 170), (190, 170)]

# parapet side of the wall walk with its towers: walkway_outline() on a first build
PARAPET = (
    (188.53, 116.61, 46.6, 3.68), (189.57, 118.25, 126.2, 0.76), (189.38, 122.16, 89.4, 7.19), (189.42, 126.55, 89.4, 1.7),
    (189.47, 130.85, 89.4, 7), (189.21, 134.68, 131.8, 0.9), (187.1, 135.02, 180, 3.62), (185.3, 138.38, 90, 6.73),
    (187.4, 141.94, 5.1, 4.23), (189.51, 145.79, 90, 7.32), (189.51, 154.61, 90, 7.12), (186.78, 158.76, 175.4, 4.88),
    (182.83, 159.89, 148.6, 3.56), (181, 161.46, 115.7, 1.42), (181, 162.74, 64.3, 1.42), (182.81, 164.3, 31.5, 3.52),
    (186.75, 165.41, 4.3, 4.9), (189.35, 165.84, 57.4, 0.57), (189.36, 170.2, 92, 8.25),
    (186.79, 174.54, 174.8, 4.87), (183.25, 175.29, 154.5, 2.47), (181.41, 176.84, 125.7, 2.51),
    (180.99, 178.51, 64.3, 1.43), (182.82, 180.1, 31.8, 3.59), (186.78, 181.24, 4.6, 4.88),
    (189.36, 181.65, 55.8, 0.53), (189.51, 185.41, 90, 7.08), (189.51, 194.05, 90, 7), (189.21, 197.88, 131.7, 0.9),
    (187.1, 198.22, 180, 3.62), (185.3, 201.59, 90, 6.73), (187.41, 205.14, 5.1, 4.23), (189.47, 208.99, 90.7, 7.32), (189.42, 213.45, 90.7, 1.7),
    (189.37, 217.85, 90.7, 7.2), (189.56, 221.78, 53.7, 0.82), (189.08, 222.74, 138.9, 1.93),
    (187.48, 224.64, 124.7, 3.08), (186.2, 227.11, 108.5, 2.54), (185.86, 229.22, 86.1, 1.82),
    (186.37, 230.57, 45, 1.27), (187.75, 231.12, 5.7, 1.88), (190.51, 230.45, -22.6, 3.94),
    (193.56, 228.43, -46, 3.54), (195.15, 227.3, 22.1, 0.78), (199.1, 227.44, -0, 7.2), (207.8, 227.44, -0, 7),
    (215.25, 227.44, -0, 7.9), (223.15, 227.44, -0, 7.9), (227.43, 227.74, 41.8, 0.9), (227.77, 229.84, 90, 3.62),
    (231.13, 231.65, 0, 6.73), (234.69, 229.54, -84.9, 4.23), (238.84, 227.44, -0, 7.93), (246.77, 227.44, -0, 7.93),
    (254.7, 227.44, -0, 7.93), (262.63, 227.44, -0, 7.93), (266.93, 227.74, 41.8, 0.9), (267.27, 229.84, 90, 3.61),
    (270.62, 231.69, 0.8, 6.7), (274.17, 229.59, -84.6, 4.32), (279.25, 227.44, -0, 9.74), (288.99, 227.44, -0, 9.74),
    (298.73, 227.44, -0, 9.74), (194.16, 223.53, -146.4, 5.32), (192.34, 118.08, 8.1, 0.7),
    (194.56, 116.56, -40, 4.88), (298.72, 112.44, -179.3, 9.76), (288.96, 112.32, -179.3, 9.76),
    (279.19, 112.2, -179.3, 9.76), (274.16, 110.24, -94.7, 3.8), (270.65, 108.35, 180, 6.71),
    (267.11, 110.45, 95.1, 4.23), (262.96, 112.56, 180, 7.93), (255.02, 112.56, 180, 7.93),
    (247.09, 112.56, 180, 7.93), (239.16, 112.56, 180, 7.93), (234.88, 112.32, -141.9, 0.79),
    (234.55, 110.21, -90.5, 3.73), (231.16, 108.35, 180, 6.73), (227.61, 110.46, 95.1, 4.23),
    (223.43, 112.54, -179.7, 7.99), (215.44, 112.5, -179.7, 7.99), (207.87, 112.46, -179.7, 7.1),
    (199.1, 112.42, -179.7, 7.2), (195.15, 112.63, 143.4, 0.76), (194.21, 112.12, -131, 1.95),
    (191.11, 110.11, -152.6, 5.54), (187.44, 109.02, 171, 2.44), (186.01, 109.86, 109.4, 1.36),
    (185.95, 111.63, 82.2, 2.3), (186.68, 114.02, 65.2, 2.76),
)


def build(flat=False):
    e = Exterior(CODE, 94, flat)
    chains = terrain(e)
    town_wall(e)
    inner_wall(e)
    upper_court(e)
    keep_and_altar(e)
    lower_court(e)
    clutter(e)
    slave_market(e)
    rocks_and_tombs(e, chains)
    farms(e)
    plants(e)
    entries(e)
    siege(e)
    paint(e)
    return e


# ---- terrain ------------------------------------------------------------------------------------
def behind(chain, d):
    """Points d metres behind the faces of a cliff chain."""
    return [(x + turn(u, -d, a)[0], y + turn(u, -d, a)[1]) for x, y, a in chain for u in (-11, 11)]


def terrain(e):
    from matplotlib.path import Path

    def inside(points):
        i = Path(points).contains_points(np.c_[e.x.ravel(), e.y.ravel()]).reshape(e.x.shape)
        return i, np.where(i, 0, distance_transform_edt(~i) * e.cell)

    north = cliff_chain(305.5, 184.4, [90, 90, 55, 28, 0, 0, 0], [.95, .95, 1, 1, 1, 1, 1])
    south = cliff_chain(305.5, 184.4, [90, 90, 90, 125, 152, 180, 180, 180], [.95, .95, .95, 1, 1, 1, 1, 1], sign=-1)
    tombs = cliff_chain(222.5, 11., [90, 90, 45, 0, -45, -90, -90])
    noise = gaussian_filter(np.random.default_rng(5).normal(0, 1, e.x.shape), 2.2)
    noise /= noise.std()

    e.level(e.rect(298, 400, -9, 95), 14.4, 30)
    e.level(e.rect(300, 400, 240, 284), 14.4, 30)
    e.level(e.rect(178, 306, 100, 240), LOW, 42)
    top, _ = inside([(max(x, 317), y) for x, y in behind(south[::-1], 10.5) + behind(north[1:], 10.5)])
    e.z[top] = np.maximum(TOP - .6 + .25 * np.maximum(e.z0 - 26, 0), 0)[top]
    e.z[(e.x >= 249) & (e.x <= 309) & (e.y >= 113.5) & (e.y <= 226.5)] = UP
    e.z[(e.x >= 184) & (e.x <= 246) & (e.y >= 113.5) & (e.y <= 226.5)] = LOW
    hill, away = inside(behind(tombs, 10.5))
    e.z[hill] = (28.9 + .5 * noise)[hill]
    e.level(e.rect(196, 224, -9, 86), 14.0, 18, away > 4)
    e.level(e.rect(228, 285, 74, 92), 14.6, 14, away > 5)
    e.level(e.path(ROAD) - 3, gaussian_filter(e.z, 4), 12, e.x < 176)
    # oasis, fields, level ground under tents and houses
    e.level(e.rect(45, 150, 42, 96), gaussian_filter(e.z, 6), 20)
    z = float(np.median(e.z[e.rect(50, 126, 54, 94) <= 0]))
    e.level(e.rect(46, 129, 52, 99) - 1, z, 22)
    for x, y in FIELDS_S:
        e.sink_field(x, y, z)
    for x, y, r in ((232, 262, 6), (252, 272, 6), (214, 276, 6), (236, 284, 6), (262, 257, 6), (38, 104, 7), (42, 82, 7), (44, 66, 6)):
        d = np.hypot(e.x - x, e.y - y)
        e.level(np.maximum(d - r, 0), float(np.median(e.z[d < 7])), 9)
    e.level(e.rect(54, 137, 288, 344) - 1, 12., 24)
    for x, y in FIELDS_N:
        e.sink_field(x, y, 12.)
    # the ground rises behind every cliff piece and stays below its foot in front
    cliffs = [(x, y, a, UP - .2, .69, .95) for x, y, a in south[:3] + north[1:2]]
    cliffs += [(x, y, a, LOW - .4, 1., 1.) for x, y, a in south[3:] + north[2:]]
    cliffs += [(x, y, a, 13.7, 1., 1.) for x, y, a in tombs]
    low = []
    for x, y, a, z, height, width in cliffs:
        u, v = turn(e.x - x, e.y - y, -a)
        u = u / width
        back = (abs(u) < 17) & (v < -10.2) & (v > -18)
        e.z[back] = np.maximum(e.z[back], z + 14.9 * height)
        low.append(((abs(u) < 15.8) & (v > -7.6) & (v < 4), max(z + .35, 14.4)))
    for m, z in low:
        e.z[m] = np.minimum(e.z[m], z)
    e.z[(e.x >= 303) & (e.x <= 312.5) & (e.y >= 113.5) & (e.y <= 226.5)] = UP
    e.done_terrain()
    return cliffs, tombs


# ---- walls --------------------------------------------------------------------------------------
def town_wall(e):
    def run(x, y, dx, dy, yaw, names):
        for n in names:
            x, y = x + dx * HALF[n], y + dy * HALF[n]
            e.prop(n, x, y, WALL_Z, yaw, WALL_S)
            x, y = x + dx * HALF[n], y + dy * HALF[n]
        return y

    wall, t1, t2 = "mud_wall", "mud_wall_tower_1", "mud_wall_tower_2"
    e.prop("mud_wall_gate", 190, YC, WALL_Z, 90, WALL_S)
    for s in (1, -1):
        y = run(190, YC + 3.95 * s, 0, s, 90, [t1, wall, t2, wall])
        e.prop(t1, 192.8, y + s * 2.8, WALL_Z, 45 * (2 - s), WALL_S)
        run(195.6, y + s * 5.6, 1, 0, 0 if s > 0 else 180, [wall, wall, t2] * 2 + [wall] * 3)
        e.objs[-1]["pos"][0] -= .35               # the last piece ends inside the cliff
    e.prop("draw_bridge_a", 189.6, YC, 14.95, 90, (.66, 1, .9))

    # stairs run a little into the wall, their landings are level with the walk
    west, north, south = 191.72, 225.35, 114.68   # inner edges of the walk
    s = (1.05, 1.27, 1.22)
    e.stair(west - .35 + 1.5 * 1.05, YC + 25, 180, s, WALK, LOW, wall=1)
    e.stair(west - .35 + 1.11 * 1.05, YC - 25, 0, s, WALK, LOW, wall=-1)
    e.stair(268, north + .3 - 1.11, -90, (1, 1, 1), WALK, UP, wall=-1)
    e.stair(272, south - .3 + 1.11, 90, (1, 1, 1), WALK, UP, wall=-1)
    for ladder in LADDERS:
        e.siege_ladder(*ladder, LOW, WALK)
    # limiters on both sides of the walk; gaps only where ladders and stairs arrive
    for x, y, a, length in PARAPET:
        e.prop("ai_limiter_4m_double", x, y, WALK + .8, a, (length / 4, 1, 1))
    for a, b in ((222.1, 195 - 3.33 * 1.27), (195 - 5.13 * 1.27, 145 + 5.13 * 1.27), (145 + 3.33 * 1.27, 118.)):
        e.limiter((west + .06, a), (west + .06, b), WALK)
    for a, b in ((303.5, 273.13), (271.33, 196.4)):
        e.limiter((a, north - .06), (b, north - .06), WALK)
    for a, b in ((196.4, 266.87), (268.67, 294.7)):
        e.limiter((a, south + .06), (b, south + .06), WALK)


def inner_wall(e):
    """egy_wall_tower5 only; its walk is 1 m above the upper court and reached by stairs that lie mostly in the ground."""
    for s in (1, -1):
        for k in range(4):
            e.prop("egy_wall_tower5", 247.4, YC + s * (4.25 + 12.7375 * (k + .5)), UP + 1.0 - 6.92, 90, (12.7375 / 13.7, 1, 1))
    e.prop("nabatean_gateway", 250.2, YC, UP - .35, -90, 1.55)
    for o in INNER_STAIRS:
        e.stair(248.52 + 5.13, YC + o, 90, (1.3, 1, 1), INNER_WALK, UP)
    for s in (1, -1):
        a, b = sorted((YC + s * 4.4, YC + s * 55.1))
        e.limiter((246.95, b), (246.95, a), INNER_WALK)
        ends = [a] + [v for o in INNER_STAIRS if o * s > 0 for v in (YC + o - 1.11 * 1.3, YC + o + 1.5 * 1.3)] + [b]
        for u, v in zip(ends[::2], ends[1::2]):
            e.limiter((248.64, u), (248.64, v), INNER_WALK + .3)
    # broad stairs between the courts: three beside each other, limiters on the outer sides only
    s, x, top = (1.27, 1.6, 1), 249.1 - 5.13 * 1.6, UP - .1
    ys = [YC - k * 2.46 * 1.27 + .195 * 1.27 for k in (-1, 0, 1)]
    for y in ys:
        e.stair(x, y, -90, s, top, LOW)
    e.stair_limiters(x, ys[0], -90, s, top, LOW, -1.2)
    e.stair_limiters(x, ys[2], -90, s, top, LOW, 1.6)


# ---- upper court --------------------------------------------------------------------------------
def upper_court(e):
    front = 286 - 7.75 * 1.4
    e.prop("nabatean_palace", 286, YC, UP - .05, 90, (1.7, 1.4, 1.4))
    e.prop("b_senate_door", front + 2.05, YC, UP - .4, 90, (1.05, 1, .95))
    for x in (259.5, 263.5, 267.5, 271.5):
        for y in (163.5, 176.5):
            e.prop("nabatean_column_a", x, y, UP)
    for y in (166, 174):
        e.prop("brazier_with_fire", 273.2, y, UP, 0, 1.1)
    # garden: pool, eight flower beds, the same palm at every corner (plants)
    x, y = POOL
    e.prop("roman_bath_pool_3", x - .315 * POOL_S, y - 1.53 * POOL_S, UP - .63, 0, (POOL_S, POOL_S, .78))
    for bed in BEDS:
        e.flower_bed(bed[0], bed[1], UP, bed[2])
    r = 5.15
    corners = [(x - r, y - r), (x + r, y - r), (x + r, y + r), (x - r, y + r)]
    for a, b in zip(corners, corners[1:] + corners[:1]):
        e.limiter(a, b, UP)
    e.block(x - r, x + r, y - r, y + r, UP - .5, UP + 3)
    # shrine, open towards the court
    e.prop("nabatean_shrine", 264, 137, UP - .05, 180)
    e.prop("a_altar_1", 264, 145.5, UP, 0, 1.1)
    for x in (258, 270):
        e.prop("nabatean_column_b", x, 144, UP, 0, .8)
    for x in (261.6, 266.4):
        e.prop("brazier_with_fire", x, 143.6, UP, 0, .9)
    # archery range between garden, palace and cliff, shooting at the cliff
    for i in range(5):
        e.prop("archery_butt_a", 302.6, 184.4 + 3.3 * i, UP + 1.38, -90)
    for y in (186.2, 195.8):
        e.prop("railing_a", 283, y, UP + .1, 90, (.92, 1, 1))
    e.stand("weapon_stand", 281, 181.75, UP, 180)
    e.prop("weapon_rack_big", 277.6, 181.0, UP + 1.28)
    e.prop("basket_a", 283.6, 180.9, UP, 30)
    for y in (163.6, 176.4):
        e.prop("bench_tavern_b", 274.45, y, UP + .29, 90)
    e.prop("arabian_house_new_4", 300.5, 221.5, UP)
    e.prop("arabian_village_stable", 258, 120.5, UP)
    for i in range(3):                            # closes the gap between the stable and the town wall
        e.prop("egy_wall_tower4", 250.6 + 4.87 * (i + .5), 115.5, WALK - .02 - 6.94, 0, (4.87 / 4.57, 1, 1))


def keep_and_altar(e):
    """One massive building of castle_i_* parts, joined to the cliff; its stair leads over a wall to the altar on the cliff."""
    x, z = 302.6, UP + 1.1
    e.prop("castle_i_tower_a", x, 118.2, z, 90)
    e.prop("castle_i_square_keep_a", 298.8, 128.5, UP + .05, -90)
    e.prop("castle_i_battlement_a1", x, 139.55, z, 90)
    e.prop("castle_i_tower_a", x, 146.85, z, 90)
    for y, width, door in ((118., 1.03, 298.3), (139.6, 1.2, 300.5)):    # terraces: parapet on three sides, and a door
        e.prop("castle_i_corner_a", 301.7, y, z - 5.6, 90, (width, 1, 1))
        e.prop("house_extension_g2", door, y, z + 3.6, -90)
    for i in range(10):                           # wall behind the keep, runs into the cliff
        e.prop("egy_wall_tower4", 306.5, 114.6 + 4.45 * (i + .5), TOP - .02 - 6.94 * 1.32, -90, (4.45 / 4.57, 2, 1.32))
    s = (1.2, 1.45, 1.4)
    e.stair(303., 157.6, 180, s, TOP, UP)
    e.limiter((301.2, 135.8), (301.2, 143.4), TOP)
    e.stair_limiters(303., 157.6, 180, s, TOP, UP, 1.6)
    edge = [(304.05, 152.9), (304.05, 159.2), (308, 159.2), (308, 188), (331, 188), (331, 114.7), (299.3, 114.7)]
    for a, b in zip(edge, edge[1:]):
        e.limiter(a, b, TOP)
    e.prop("altar", 322, YC, None, 90, 1.2)
    for y in (163, 177):
        e.prop("nabatean_column_b", 320, y)
    # the cliff top is bumpy: even floors for the AI mesh, everything around them blocked
    e.ai_floor(307.5, 330, 115.6, 157.3, TOP + .3)
    e.ai_floor(309, 330, 157.3, 187, TOP + .3)
    for box in ((304.6, 308, 159.5, 191), (304.6, 400, 188, 197), (331, 335, 108, 192), (306.5, 335, 105, 114.6)):
        e.block(*box, TOP - 1.2, TOP + 3)


# ---- lower court --------------------------------------------------------------------------------
def lower_court(e):
    for name, x, y, a in (("house_new_2", 216, 221, 0), ("house_new_1", 242, 220, 0), ("village_house_c", 206, 125.5, 180),
                          ("village_house_a", 222, 125, 180), ("village_house_d", 237, 126, 90), ("village_house_b", 235.4, 146, 90),
                          ("stable", 212, 140, 0), ("village_hut", 241.6, 186, 90)):
        e.prop("arabian_" + name, x, y, LOW, a)
    e.prop("feeding_trough_a", 212, 143.6, LOW)
    e.prop("well_shaft", 214, 184, LOW, 20)
    for x, y, a, n in ((206, 156, 180, "food"), (211, 155.6, 184, "spices"), (216, 156, 177, "cloth"), (221, 155.5, 182, "food_b"),
                       (204, 193, 360, "spices_b"), (209.5, 193.5, 356, "cloth_b")):
        e.stand("market_stand_" + n, x, y, LOW, a)
    e.stand("weapon_stand", 194.7, 182.2, LOW, 90)


def clutter(e):
    """Jars, sacks, boxes, baskets and carts: only beside walls and buildings, never in the middle of a court."""
    r = e.rng
    for i, (x, y) in enumerate(((206.5, 204.4), (205.6, 204.4), (214.2, 204.3), (224.5, 201.4), (225.4, 201.5), (200.9, 130.4),
                                (201.8, 130.5), (233.2, 133.7), (234.1, 133.9), (245.9, 191.6), (258.5, 132.7), (269.5, 132.7),
                                (274.4, 161.0), (274.4, 179.2))):
        e.prop(f"x_amphorae_{(1, 2, 3, 4, 12, 5, 10)[i % 7]}", x, y, None, r.uniform(0, 360))
    for x, y in ((204.2, 133.), (205.1, 133.1), (226.6, 201.4), (245.8, 192.8), (219.8, 133.)):
        e.prop("mill_flour_sack", x, y, None, r.uniform(0, 360))
    e.prop("cart", 232.5, 200.7, None, 90, dz=.57)
    e.prop("cart", 194.4, 131.5, None, 0, dz=.57)
    for x, y in ((197, 163.5), (197, 176.5), (243.5, 161.5), (243.5, 178.5)):
        e.prop("brazier_with_fire", x, y)
    for x, y, a in ((239.2, 191.3, 3), (240.7, 191.4, -6), (252.8, 127.5, 4), (286.1, 203.2, 0), (286.1, 204.7, 5)):
        e.prop("box2", x, y, None, a, dz=1.75)
    for x, y in ((207.6, 132.9), (208.5, 133.), (228., 201.4), (235.6, 134.), (241.9, 191.4)):
        e.prop("basket_a", x, y, None, r.uniform(0, 90))


def slave_market(e):
    """Platform against the wall of a house, posts with chains, awnings, a pen."""
    x = 227.3
    e.prop("brewery_bucket_platform_b", x, 145.6, LOW - .02, 90)
    e.prop("mp_stairs_small", x - .5, 150.5, LOW + .11, 0, (1.15, 1, .65))
    for y in (142.4, 144.6, 146.8, 149.):
        e.prop("tree_pole_old", x + 1.6, y + .28 * .8, LOW + 1.2, 0, (.8, .8, 1.1))
        for q in (-.13, .13):
            e.prop("chain_1m", x + 1.28, y + q, LOW + 2.65, 90)
    for y in (143.7, 148.3):
        e.prop("awning_long", x + 2.35, y, LOW + 4.3, -90)
    e.fence([(225.2, 136.6), (225.2, 141.5)], LOW)
    e.fence([(225.2, 136.5), (230., 136.5)], LOW)
    e.prop("straw_a", 227.6, 138.6, LOW + .02, 20)
    e.prop("bucket_a", 228.9, 140.2, dz=-.78)
    e.prop("table_trestle_small", 231.8, 153.1)


# ---- outside ------------------------------------------------------------------------------------
def rocks_and_tombs(e, chains):
    cliffs, tombs = chains
    for x, y, a, z, height, width in cliffs:
        e.prop(CLIFF, x, y, z, a, (width, 1, height))
    facades = ((("a", -6.5, -.2, .95), ("b", 8, .3, .95)), (("b", -6, .2, 1.0),), (("b", -6.5, 0, 1.1), ("a", 8.7, .1, .9)),
               (("b", -6, .2, .95),))
    for (x, y, a), row in zip(tombs[1:], facades):
        for kind, u, v, s in row:
            dx, dy = turn(u, v, a)
            e.prop("nabatean_tomb_facade_" + kind, x + dx, y + dy, 14.2, a + 180, (s, 1.7, s))


def farms(e):
    for x0, y0, x1, y1 in ((52, 92, 84, 94), (92, 94, 122, 92), (52, 92, 50, 58), (50, 58, 86, 54), (94, 54, 124, 56),
                           (122, 92, 124, 56), (88, 94, 90, 74), (57, 291, 99, 291), (99, 291, 99, 303), (99, 309, 99, 321),
                           (99, 321, 57, 321), (57, 321, 57, 291)):
        e.garden_wall((x0, y0), (x1, y1))
    e.date_fields()
    e.prop("well_shaft", 103, 325, None, 20)
    e.prop("arabian_village_house_b", 116, 333, None, 180)
    e.prop("arabian_village_hut", 131, 332, None, 150)
    e.prop("well_shaft", 88, 64, None, 70)
    for x, y, a in ((232, 262, 20), (252, 272, -35), (214, 276, 80), (236, 284, 140)):
        e.prop("arabian_tent_b", x, y, None, a)
    for name, x, y, a in (("house_c", 38, 104, -100), ("house_b", 42, 82, -80), ("hut", 44, 66, -90)):
        e.prop("arabian_village_" + name, x, y, None, a, dz=-.2)
    e.prop("cooking_fire", 233, 273)
    e.prop("arabian_stable", 262, 256, None, 15)
    e.prop("feeding_trough_a", 262, 260, None, 15)


def plants(e):
    for x0, x1, y0, y1, gap in ((94.5, 105.5, 70, 87.5, .85), (108.5, 119.5, 70, 87.5, .85), (104.5, 117.5, 293, 319, 1.),
                                (121, 134, 293, 319, 1.), (60, 96, 326, 341, 1.)):
        e.wheat(x0, x1, y0, y1, gap)
    road, height, r = e.path(ROAD), e.height, e.rng

    def from_road(x, y):
        return road[int(round(x / e.cell)), int(round(y / e.cell))]

    def fields_s(x, y):
        return (53 < x < 79 and 65 < y < 91) or (92 < x < 122 and 68 < y < 90)

    def fields_n(x, y):
        return ((55 < x < 101 and 289 < y < 323) or (102.5 < x < 136 and 291 < y < 321) or (58 < x < 98 and 324 < y < 343)
                or (106 < x < 140 and 323 < y < 342) or (100 < x < 106 and 322 < y < 328))

    def free(x, y):
        return (from_road(x, y) > 5 and not (160 < x < 300 and 100 < y < 240) and not (196 < x < 296 and 28 < y < 92)
                and not (46 < x < 144 and 280 < y < 352))

    e.scatter("palm", 46, 46, 132, 46, 112, 5.2, ok=lambda x, y: from_road(x, y) > 8 and not fields_s(x, y))
    e.scatter("palm", 34, 196, 320, 246, 300, 6,
              ok=lambda x, y: not (205 < x < 268 and 252 < y < 290 and r.random() < .8) and height(x, y) < 24)
    e.scatter("palm", 40, 48, 142, 282, 350, 5.4, ok=lambda x, y: not fields_n(x, y))
    corners = [(POOL[0] + u * 8.4, POOL[1] + v * 8.4) for u in (-1, 1) for v in (-1, 1)]
    for x, y in corners + [(254.6, 143.5), (273.4, 143.5), (198.5, 201.5), (228, 199), (200, 140)]:
        e.plant("palm", x, y, .95, variant=7)
    e.scatter("desert_bush1", 130, 12, 388, 12, 388, 5, ok=free)
    e.scatter("rock_floor", 90, 12, 388, 12, 388, 5, (.8, 1.5), ok=free)
    e.scatter("rock_floor", 40, 300, 350, 60, 280, 4, (1, 2), ok=lambda x, y: height(x, y) < 19 and x > 300 or height(x, y) > 29.5
              and not (312 < x < 330 and 155 < y < 185))
    e.scatter("rock_floor", 26, 196, 290, 30, 94, 4, (1, 2), ok=lambda x, y: height(x, y) < 17 and x < 205)


def entries(e):
    front = 286 - 7.75 * 1.4 - 2.2
    for no, x, y, a in (
            (1, 203, 170, -90), (2, front, YC, 90), (3, 200, 166, 90), (9, 213, 160, 0), (10, 266, 189.5, 0), (11, front, 167, 90),
            (12, 264, 148, 180), (7, 288., 128.5, 90),
            # townspeople
            (28, 199, 187, -90),
            (30, 222, 166, 90), (31, 214, 176, 90), (32, 207, 159, 180), (33, 224, 176, 60), (34, 222.5, 146, -90),
            (35, 206, 198, 10), (36, 262, 170, 90), (37, 255, 190, -40), (38, 281, 188.3, -90), (39, 272, 148, 30),
            (0, 120, 146, -70)):
        e.entry(no, x, y, a)
    e.passage(front + 1.8, YC, UP + 1.5, 90, 2, (3, 1.5, 2))
    e.passage(293.8, 128.5, UP + 2.9, 90, 7, (1.8, 1.2, 1.8))


def siege(e):
    """Four groups A to D: south wall, west wall south and north of the gate, north wall. Troops appear in a row to the right
    of their entry point (about 10 to 12, then a second row behind it), so every entry stands left of the middle."""
    for no, (x, y, toward) in zip((16, 17, 18, 19), LADDERS):          # defenders at the ladders
        dx, dy = turn(.1, -4.5, toward)
        e.entry(no, x + dx, y + dy, toward + 90, WALK + .05)
    for no, x, y, a in ((24, 282, 118, 90), (25, 256.5, 152, 90), (26, 256.5, 176, 90), (27, 285, 211, 90),   # their reinforcements
                        (20, 198, 48, 0), (21, 110, 148, -90), (22, 110, 204, -90), (23, 190, 290, -155)):    # attackers
        e.entry(no, x, y, a)
    for no, x, y, a in ((60, 203, 80, 0), (61, 152, 143, -90), (62, 151, 198, -90), (63, 189, 262, -155)):    # and their archers
        e.entry(no, x, y, a)
        e.siege_walls(x, y, a)
    e.clear("palm", 170, 209, 240, 300)               # free ways and places for the troops
    e.clear("rock_floor", 180, 196, 280, 295)
    e.clear("rock_floor", 190, 216, 40, 86)
    # strips without AI mesh from the wall outwards: every group has only its own ladder near by
    e.cut([(187, 109.5), (150, 88), (135, 76)], top=23)
    e.cut([(188, YC), (90, YC)], top=23)
    e.cut([(187, 230.5), (150, 250), (135, 262)], top=23)
    for no, x, y in ((40, 185.6, -7.9), (41, 185.6, 7.9), (42, 188.6, -31.6), (43, 188.6, 31.6), (44, 190.6, -55.55), (45, 190.6, 55.55)):
        e.entry(no, x, YC + y, 90, WALK + .05)     # defenders' archers
    for no, y in ((46, -8.), (47, 8.)):            # two of them on both sides of the inner gate
        e.entry(no, 247.85, YC + y, 90, INNER_WALK + .05)


# ---- ground paint -------------------------------------------------------------------------------
def paint(e):
    def soft(distance, start, width, strength=1.):
        return strength * (1 - smooth((distance - start) / width))

    e.paint("path", soft(e.path(ROAD), 2.5, 4))
    e.paint("path", soft(e.path([(190, 170), (247, 170)]), 3, 4))
    e.paint("village", soft(e.rect(193, 244, 118, 222), 0, 4, .75))
    fields = [e.rect(*r) for r in ((58, 98, 292, 320), (104, 118, 293, 319), (121, 134, 293, 319), (60, 96, 326, 341))]
    e.paint("earth", soft(e.rect(52, 122, 58, 91), 0, 8, .8))
    e.paint("steppe", soft(e.rect(50, 128, 50, 98), 0, 16, .55))
    e.paint("steppe", soft(e.rect(200, 305, 250, 296), 0, 18, .45))
    e.paint("steppe", soft(e.rect(56, 136, 290, 342), 0, 16, .55))
    e.paint("earth", soft(np.minimum.reduce(fields), 0, 4, .8))
    e.paint("pebbles", soft(e.path([(300, 115), (300, 225)]), 1, 5, .5))
    e.paint("pebbles", soft(e.path([(218, 28), (222, 60), (240, 80), (290, 84)]), 3, 9, .55))
    gy, gx = np.gradient(gaussian_filter(e.z, .7), e.cell)
    steep = smooth((np.degrees(np.arctan(np.hypot(gx, gy))) - 30) / 12)
    x, y, court = e.x, e.y, (e.y > 104) & (e.y < 236)
    e.paint("brown_stone", steep * ((x > 300) & ~court | (y < 96) & (x > 222) & (x < 310) | (x > 300) & (e.z > 23) & ~((x < 322) & court)))
    # palace, garden, shrine and keep; date fields
    d = np.minimum.reduce([e.rect(*r) for r in ((252, 277, 155, 185), (254.5, 277.5, 183, 213), (255, 276, 142, 157),
                                                 (264, 293, 120, 148), (275, 283, 184, 199))])
    e.paint_solid("village", soft(d + np.random.default_rng(8).normal(0, .35, x.shape), .5, 3))
    d = np.minimum(e.rect(54, 78, 66, 90), e.rect(60, 96, 294, 318))
    e.paint_solid("path", soft(d + np.random.default_rng(9).normal(0, .5, x.shape), 1.5, 4.5))
