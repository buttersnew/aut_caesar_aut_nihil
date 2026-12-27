"""The siege of Zabram (scene town_zabram_walls): the town center after the market was cleared and some houses burned.

    python tools/exteriors/build_scene.py tools/exteriors/zabram_walls.py town_zabram_walls <out.sco>

Everything is built by zabram_center.py, so terrain, castle, houses and plants stand where they stand in the center. Then
its entry points, passages, market goods and signs of daily life go, three houses become ruins and the siege is set up: four
groups, each with a ladder on another side of the castle."""
import math
import re

import numpy as np

import zabram_center as town
from exterior import Exterior, turn
from zabram_center import WALK, inside, on_wall, side

# group: castle wall, place of the ladder along it (moved to the breach of the nearest damaged battlement)
LADDERS = dict(west=(4, -18), north=(3, -3.2), east=(2, .7), south=(1, -6.3))
# attackers (x, y, yaw), their archers (x, y, yaw, number of siege walls), reserves of the defenders in the court
ATTACKERS = dict(west=(236, 271, -90), north=(327, 342, 180), east=(430, 217, 90), south=(370, 150, 20))
ARCHERS = dict(west=(268, 246, -90, 6), north=(320, 313, 180, 6), east=(397, 247, 90, 5), south=(361, 193, 20, 5))
RESERVES = dict(west=(309, 245, 0), north=(322, 262, 0), east=(326, 250, 0), south=(322, 236, 0))
CUTS = ([(299, 218), (305.5, 203), (314, 189)], [(364, 221), (374, 211), (381, 206)], [(363, 279), (378, 300), (388, 318)],
        [(300, 281), (296, 296), (290, 314), (285, 326)])
BREACH = .75                       # middle of the breach in castle_i_battlement_b along its local x
RUINS = (("arabian_village_house_d", 289.6, 227.4), ("arabian_village_house_c", 319, 302), ("arabian_village_house_a", 389, 233))
# things of a town at peace; everything else of the center stays
MARKET_GOODS = (r"market_stand|village_stand|weapon_stand|barrier_box|table_|stand_cloth|carpet_with|arabian_tent|smithy|cooking_fire"
                r"|wood_heap|tree_pole|box_a|brazier|light_night")
DAILY_LIFE = r"cooking_fire|bread_|flour_sack_desk|table_trestle|merchant_sign|tavern_sign"


def build(flat=False):
    e = Exterior(town.CODE, 57, flat)
    town.terrain(e)
    town.castle(e)
    town.on_the_castle = len(e.objs)
    blocks, cuts = len(e.blocks), len(e.cuts)
    town.market(e)
    market = [id(o) for o in e.objs[town.on_the_castle:]]
    del e.blocks[blocks:], e.cuts[cuts:]
    town.temple(e)
    town.arena(e)
    for i, c in enumerate(town.COMPOUNDS):
        town.compound(e, i, *c)
    town.houses(e)
    town.oases(e)
    town.camp(e)
    town.hut_stores(e)
    town.plants(e)
    town.corners(e)
    town.entries(e)
    clear(e, set(market))
    town.arena_inside(e)
    for name, x, y in RUINS:
        take_house(e, name, x, y)
    close_gate(e)
    damage(e)
    siege(e)
    town.lean_amphorae(e)
    town.paint(e)
    return e


def take(e, gone):
    e.objs = [o for o in e.objs if not gone(o)]


def clear(e, market):
    """No entry points and passages, no market, no daily life."""
    take(e, lambda o: o["type"] in (1, 5))
    take(e, lambda o: id(o) in market and (o["type"] == 2 or re.search(MARKET_GOODS, o["name"])))
    take(e, lambda o: re.search(DAILY_LIFE, o["name"]))


def take_house(e, name, x, y):
    """A house with everything attached to it."""
    near = [o for o in e.objs if o["name"] == "spr_" + name and math.dist(o["pos"][:2], (x, y)) < 7]
    if len(near) != 1:
        raise SystemExit(f"{len(near)} houses {name} at {x}, {y}")
    x, y = near[0]["pos"][:2]
    take(e, lambda o: o is near[0] or o["type"] == 0 and math.dist(o["pos"][:2], (x, y)) < 8.5
         and re.search(r"house_extension|awning|carpet_", o["name"]))


def close_gate(e):
    """The way into the castle goes over the ladders only."""
    x, y = on_wall(4, 0, 3.3)
    door = [o for o in e.objs if o["name"] == "spr_castle_i_gate_house_door_b" and math.dist(o["pos"][:2], (x, y)) < 1]
    take(e, lambda o: o is door[0])
    a = side(4)[2]
    e.prop("castle_i_gate_house_door_a", x, y, door[0]["pos"][2], a + 180, (.95, 1, 1))
    if e.flat:
        e.prop("barrier_20m", x, y, door[0]["pos"][2], a, (.3, 3, 1))


# ---- damage -------------------------------------------------------------------------------------
def tilted(e, name, x, y, z, yaw, lean=0., roll=0., s=1.):
    """Prop that leans over its local x axis and is rolled over its local y axis (degrees)."""
    cl, sl, cr, sr = (f(math.radians(q)) for q in (lean, roll) for f in (math.cos, math.sin))
    m = np.array([[cr, 0, -sr], [0, 1, 0], [sr, 0, cr]]) @ np.array([[1, 0, 0], [0, cl, sl], [0, -sl, cl]])
    c, s_ = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    m = m @ np.array([[c, s_, 0], [-s_, c, 0], [0, 0, 1]])
    return e.prop(name, x, y, z, rot=[float(v) for v in m.ravel()], s=s)


def ruin(e, x, y, yaw, wide, deep, seed):
    """What is left of a clay house: the long back wall along local +x with a breach, broken on the outside, and the two side
    walls that get lower along local -y and end in rubble. Nothing of it is in the AI mesh."""
    r = np.random.default_rng(seed)

    def at(u, v):
        dx, dy = turn(u, v, yaw)
        return x + dx, y + dy
    if e.flat:
        e.cut([at(-1.2, 0), at(wide + 1.2, 0)], 3.4)
        for u in (0, wide):
            e.cut([at(u, 0), at(u, -deep - .8)], 3.)
        e.cut([at(wide / 2, 0), at(wide / 2, -4.6)], wide)
        return
    low = min(e.height(*at(u, 0)) for u in (0, wide))
    e.prop("mud_wall_destroyed", *at(wide / 2, 0), low, yaw, (wide / 13., .3, .52))
    for u0 in (0, wide):
        ends = np.linspace(-.3, deep, 4)
        for a, b, h in zip(ends, ends[1:], (3.3, 2.1, 1.) if u0 else (2.6, 1.5, .7)):
            px, py = at(u0, -(a + b) / 2)
            tilted(e, "mud_wall_low", px, py, e.height(px, py) - .5, yaw - 90, r.uniform(-3, 3), r.uniform(15, 21), ((b - a + 1.) / 4.76, .16, h / 6.9 + .06))
    # fallen pieces of the walls and the roof beams between them
    for u, v, w, q, k in ((.35, -1.7, 20, 84, .5), (.6, -3.2, 105, 80, .4), (.72, -1.9, -15, 86, .45), (.3, -3.9, 60, 85, .35)):
        px, py = at(u * wide, v)
        tilted(e, "mud_wall_low", px, py, e.height(px, py) + .1, yaw + w, q, r.uniform(-5, 5), (k, .16, .27))
    for u, v, w in ((.42, -2.6, 35), (.55, -3.4, -20), (.25, -2.2, 100)):
        px, py = at(u * wide, v)
        e.prop("mp_plank_heap", px, py, None, yaw + w, dz=.12)


def flames(e, x, y, z, big=False, light=False):
    """Fire in the rubble or on a roof. big = flames and smoke of a burning house."""
    e.prop("Village_fire_big" if big else "fire_big", x, y, z)
    if light:
        e.prop("light_night", x, y, z + .7)


def burning_house(e, name, x, y):
    """Fire on the roof of a house."""
    house = min((o for o in e.objs if o["name"] == "spr_" + name), key=lambda o: math.dist(o["pos"][:2], (x, y)))
    x, y, z = house["pos"]
    roof = 40 - town.ray(name, (0, 0, 40), (0, 0, -1))
    flames(e, x, y, z + roof - .3, big=True)


def damage(e):
    ruin(e, 291.2, 221.6, 172, 8.6, 6.5, 1)               # the smith's house
    ruin(e, 312.2, 298.4, 105, 8.6, 6., 2)                # north of the castle
    ruin(e, 385.5, 225.8, 100, 8., 6.5, 3)                # east of the castle
    if not e.flat:
        for x, y, light in ((286.8, 223.6, True), (314.3, 302.4, True), (387.2, 229.6, True), (282.4, 220.4, False)):
            flames(e, x, y, e.height(x, y) + .25, light=light)
    burning_house(e, "arabian_house_d", 222, 281)
    burning_house(e, "arabian_village_house_c", 373, 340)
    breaches(e)
    # nobody lights the lamps of temple and tavern any more
    lamps = [o["pos"][:2] for o in e.objs if o["name"] == "spr_brazier_with_fire" and not inside_castle(o["pos"], 9)]
    take(e, lambda o: re.search("brazier|light_night", o["name"]) and any(math.dist(o["pos"][:2], p) < .1 for p in lamps))
    if e.flat:
        return
    # what was left behind on the market
    r = np.random.default_rng(4)
    for x, y in ((253.5, 240.5), (254.8, 239.7), (252.9, 238.9), (281.4, 262.2), (282.3, 263.4), (248., 266.3), (247.1, 265.1)):
        w = r.uniform(0, 360)
        c, s = math.cos(math.radians(w)), math.sin(math.radians(w))
        e.item("oil", x, y, e.height(x, y) + .3, rot=[c, s, 0, 0, 0, 1, s, -c, 0], s=town.JAR)
    x, y = 246.5, 236.5
    tilted(e, "cart", x, y, e.height(x, y) + 1.22, 35, 0, 88)


def inside_castle(p, grow):
    from matplotlib.path import Path
    return Path(town.CASTLE).contains_point(p[:2], radius=grow) or Path(town.CASTLE).contains_point(p[:2], radius=-grow)


# pieces of the yard and garden walls that have fallen (nearest piece to the point)
BREACHES = ((378.5, 199), (376.6, 181), (333.5, 320), (346, 313), (303, 330), (300, 201), (396, 268), (401, 258.5), (222, 312))


def breaches(e):
    for x, y in BREACHES:
        o = min((o for o in e.objs if o["name"] == "spr_mud_wall_low" and .13 < o["scale"][1] < .155), key=lambda q: math.dist(q["pos"][:2], (x, y)))
        px, py = o["pos"][:2]
        if any(q["name"].startswith("spr_carpet") and math.dist(q["pos"][:2], (px, py)) < 3 for q in e.objs):
            print(f"no breach at {x}, {y}: a carpet hangs there")
            continue
        take(e, lambda q: q is o)
        a = math.degrees(math.atan2(o["rot"][1], o["rot"][0]))
        if not e.flat:                             # the wall lies before its foot, the stump of one end still stands
            dx, dy = turn(0, -.5, a)
            tilted(e, "mud_wall_low", px + dx, py + dy, e.height(px, py) + .12, a + 4, 85, 2, (o["scale"][0] * .8, .15, o["scale"][2] * .85))


def siege(e):
    g = e.height(330, 250)
    for i, name in enumerate(("west", "north", "east", "south")):
        wall, u = LADDERS[name]
        a = side(wall)[2]
        u = damaged_battlement(e, wall, u)
        if not e.flat:                             # the AI mesh needs a straight edge of the walk at the top of the ladder
            split_limiters(e, np.array(on_wall(wall, u, 1.6)), a, g + WALK)
        first = len(e.objs)
        e.siege_ladder(*on_wall(wall, u, .35), a - 90, g, g + WALK, breach=True)
        ladder = e.objs[first]                     # the ground outside is lower than the court: make it longer at its foot
        up, top = np.array(ladder["rot"][6:]), np.array(ladder["pos"]) + 14 * np.array(ladder["rot"][6:])
        length = next(n for n in np.arange(10., 18., .02) if (top - n * up)[2] < e.height(*(top - n * up)[:2]) - .1)
        ladder["pos"], ladder["scale"] = [float(v) for v in top - length * up], [1., 1., float(length / 14)]
        # clean hole in the AI mesh under the ladder, with one edge at its foot
        e.cut([on_wall(wall, u, 2.2), [float(p - .25 * d) for p, d in zip(ladder["pos"], turn(0, 1, a))]], 1.3, g + 3)
        if e.flat:                                 # and none on the merlons that the damaged wall lacks
            e.prop("barrier_20m", *on_wall(wall, u, 1.7), g + WALK + 1.4, a, (.15, 6, .8))
        # troops appear in a row to the right of their entry, so it stands left of the ladder and of the free ground
        e.entry(16 + i, *on_wall(wall, u - 5., .1), a, g + WALK + .05)
        e.entry(20 + i, *ATTACKERS[name])
        e.entry(24 + i, *RESERVES[name])
        x, y, yaw, n = ARCHERS[name]
        e.entry(60 + i, x, y, yaw)
        e.siege_walls(x, y, yaw, n)
    # archers of the defenders: both gate towers, four corners, the south-western wall and the wall north of the gate
    a = side(4)[2]
    for no, s in ((40, -1), (41, 1)):
        e.entry(no, *on_wall(4, 6.5 * s - 1.1, 1.7), a, g + 15.95)
    for no, i in ((42, 0), (43, 4), (44, 3), (45, 2)):
        corner = next(o for o in e.objs if o["name"] == "spr_castle_i_corner_a" and math.dist(o["pos"][:2], town.CASTLE[i]) < .1)
        yaw = math.degrees(math.atan2(corner["rot"][1], corner["rot"][0]))
        dx, dy = turn(-1.1, 3.6, yaw)
        e.entry(no, town.CASTLE[i][0] + dx, town.CASTLE[i][1] + dy, yaw, g + WALK + .05)
    e.entry(46, *on_wall(0, -5., -.2), side(0)[2], g + WALK + .05)
    e.entry(47, *on_wall(4, 15., -.2), a, g + WALK + .05)
    # the sally of the defenders (castle_attack_walls_defenders_sally): besiegers and defenders on the road to the gate
    e.entry(0, 196, 273, -90)
    e.entry(3, 282, 244, 90)
    # strips without AI mesh from the wall outwards: every group has only its own ladder near by
    for line in CUTS:
        e.cut(line, top=g + 6)


def damaged_battlement(e, wall, u):
    """Puts the damaged battlement in place of the one at u and returns the middle of its breach along the wall. The AI mesh
    is built with the whole one: its walk is even."""
    (x0, y0), a = side(wall)[0], side(wall)[2]
    dx, dy = turn(1, 0, a)
    place = {id(o): (o["pos"][0] - x0) * dx + (o["pos"][1] - y0) * dy for o in e.objs if o["name"] == "spr_castle_i_battlement_a"
             and abs((o["pos"][1] - y0) * dx - (o["pos"][0] - x0) * dy) < .1}
    o = min((o for o in e.objs if id(o) in place), key=lambda o: abs(place[id(o)] - u))
    if not e.flat:
        o["name"] = "spr_castle_i_battlement_b"
    return place[id(o)] + BREACH * o["scale"][0]


def split_limiters(e, p, a, z):
    """Opens the limiters along the parapet for a ladder at p (1.5 m)."""
    d = np.array(turn(1, 0, a))
    for o in [o for o in e.objs if o["name"] == "spr_ai_limiter_4m_double" and abs(o["pos"][2] - z - .8) < .01]:
        m, half = np.array(o["pos"][:2]), o["scale"][0] * 2
        t = np.array([o["rot"][0], o["rot"][1]])
        if abs(t @ d) < .99 or abs((m - p) @ np.array([-d[1], d[0]])) > 1.2 or abs((m - p) @ d) > half + .75:
            continue
        take(e, lambda q: q is o)
        c = (p - m) @ t
        for lo, hi in ((-half, c - .75), (c + .75, half)):
            if hi - lo > .45:
                q = m + t * (lo + hi) / 2
                e.prop("ai_limiter_4m_double", *q, z + .8, math.degrees(math.atan2(t[1], t[0])), ((hi - lo) / 4, 1, 1))
