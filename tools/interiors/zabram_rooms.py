"""The interior scenes of Zabram, as reviewed by the user (December 2026).

    python zabram_rooms.py <shop|tavern|hall|prison> <out.sco>

Scenes: town_zabram_store, _tavern, _castle, _prison. An oasis town: mud plaster, palm trunks, reed mats, carpets.
Do not install a room over the scene of the module without scene_file.py diff: the user may have changed it."""
import math
import struct
import sys

from furnish import Room

DATES = (1.6, 1.6, 1)


def shop(c):
    c.prop("arabian_village_hut", 0, 0, 0, s=(1, 1, .82))      # lower ceiling
    c.wall("mud_wall", "s", 4.55)
    c.floor("roof_floor_stone", 0, -.5)
    c.door("tavern_door_b", "s", 4.55, 0)
    c.mat("d", 0, -2.7, 90, .62); c.mat("a", -.4, 2.35, 0, 1, 1); c.mat("c", -2.33, -.7, 90, .66, 1)
    # counter with the merchant behind it
    c.on("table_trunk_a", -.4, 1.0, 0, 0, (1.05, .8, .95))
    c.look(9, -.4, 2.1, -.4, -3); c.look(0, 0, -3.4, 0, 3)
    c.passage(0, -4.3, 1, 5, 3)
    z = .87
    for n, x in (("bowl_clay_dates", -1.5), ("bowl_clay_grapes", .7)): c.on(n, x if x < 0 else .95, 1.0, z, 20)
    c.on("bowl_wood", -.6, 1.05, z); c.on("jug", -.15, .85, z, 40); c.on("box_a", .3, 1.15, z, 10, .5)
    # back: shelves with cloth and jars, big jars
    c.shelf("n", 3.8, -2.45, ((2, "wool_cloth", .95, 90),), ((0, "jug", 1, 20), (0, "bowl_wood", 1, 0), (0, "jug", .9, 200), (0, "bowl_small", 1.2, 0)))
    c.shelf("n", 3.8, -.85, ((2, "linen", .74, 90),), ((2, "wool_cloth", .9, 90),))
    c.shelf("n", 3.8, .75, ((0, "box_a", .62, 0), (2, "raw_leather", .45, 0)), ((0, "bowl_clay_dates", .7, 0), (0, "bowl_small", 1.2, 0), (0, "jug", .9, 70)))
    for i, x in enumerate((2.25, 3.05, 2.95)):
        c.on("x_amphorae_5" if i < 2 else "x_amphorae_6", x, (3.3, 2.85, 1.95)[i], 0, 40 * i, .7)
    # west: dates, grain, salt; east: leather, wine and oil
    for i, y in enumerate((-.6, .4, -1.7)):
        c.on("basket_a", -3.0, y, 0, 30 * i, .8)
        if i == 1: c.item("grain", -3.0, y, .3, 60, .8)
        elif i == 2: c.item("wool", -3.0, y, .22, 30, .7)
        else: c.on("date_fruit_plane", -3.0, y, .40, 60 * i, DATES)
    for y in (-4.0, -2.95): c.on("mill_flour_sack", -2.95, y, 0, 80)
    for i in range(3): c.item("quest_wine", 3.0, -1.2 + 1.0 * i, 0, 90, 1.75)
    for i in range(1): c.item("oil", 3.0, -2.15 + .9 * i, 0, 90, 1.75)
    c.on("carpet_with_pillows_b", 2.25, -3.65, .006, 0, (.5, .6, .9))
    for i in range(4): c.hooked("smoked_fish", "w", 3.5, -1.7 + .55 * i, 2.1)
    c.lamp("w", 3.55, 1.6); c.lamp("e", 3.55, .2)
    c.edge("n", 3.8, -3.5, 3.5); c.edge("w", 3.5, -4.5, 3.8, .7); c.edge("e", 3.5, -4.5, 3.8, .7)


def tavern(c):
    # two huts front to front make one long room with palm beams
    for s in (-1, 1):
        c.prop("arabian_village_hut", 0, 2.9 * s, 0 if s > 0 else .004, yaw=0 if s > 0 else 180, s=(1.24, 1, .82) if s > 0 else (1.236, .998, .82))
    c.floor("roof_floor_stone", 0, -1)
    W = 4.1
    for sd in "we": c.wall("mud_wall", sd, W)
    for sd in "ns": c.wall("mud_wall", sd, 6.55)
    c.door("tavern_door_b", "e", W, -4.6)
    c.passage(W - .3, -4.6, 1, 4, 3, yaw=90)
    c.look(0, 3.2, -4.6, 0, 1)
    # clay benches: west wall and south end
    c.bench("mud_wall_low", "w", 3.15, -6.5, 2.2, .5)
    c.bench("mud_wall_low", "s", 5.6, -3.3, 2.0, .5)
    for y in (-4.6, -1.9, .8): c.on("carpet_f", -3.69, y, .51, 90, (.34, .16, 1))
    for y in (-5.2, -3.6, -2.0, -.4, 1.2): c.on("pillow_a", -3.8, y, .52, 90, (.6, .5, .8))
    c.on("carpet_f", -.7, -6.14, .51, 0, (.5, .16, 1))
    for x in (-2, 0): c.on("pillow_b", x, -6.2, .51, 0, (.6, .5, .8))
    # low tables in front of the benches and between the carpets, every one with food
    def low(x, y, food, z=0, k=.55):
        c.on("table_round_a", x, y, z, 0, (k, k, .8))
        for q, (n, sc) in enumerate(food):
            a = math.radians(360 * q / len(food) + 35); d = .3 if len(food) > 1 else 0
            c.on(n, x + d * math.cos(a), y + d * math.sin(a), z + .457, 50 * q, sc)
    low(-2.45, -4.6, (("plate_wood_bread", .8), ("jug", .8), ("cup", 1)))
    low(-2.45, -2.6, (("bowl_clay_dates", .7), ("cup", 1), ("chicken_roasted", .9)))
    low(-2.45, -.6, (("plate_wood_cheese_grapes", .8), ("cup", 1), ("jug", .8)))
    low(-2.45, 1.4, (("bowl_clay_grapes", .7), ("bread_a", 1), ("cup", 1)))
    low(-.42, -4.75, (("plate_wood_bread", .8), ("cup", 1), ("jug", .8)))
    c.mat("c", -2.13, -4.1, 90, .6); c.mat("d", -2.13, -1.15, 90, .6); c.mat("c", -2.13, 1.8, 90, .6); c.mat("d", .33, -1.1, 90, .8); c.mat("a", 2.55, -4.75, 0, .95)      # side by side, no overlaps
    c.mat("a", -2.0, 4.85, 0, .9)
    # sitting places on carpets, the low table on the carpet itself
    c.on("carpet_with_pillows_a", 2.7, -1.6, .03, -90, (.75, .75, 1))
    # a common high table with stools for travellers
    c.on("tavern_table_b_meal_b", .3, -1.2, 0, 90)
    for y in (-2.6, -1.6, -.6, .4): c.on("chair_trunk_b", -.45, y, 0, 20); c.on("chair_trunk_b", 1.05, y + .2, 0, 70)
    # kitchen corner at the north end: counter, oven, jars
    c.on("tavern_table_a_meal_a", -2.12, 3.7, 0, 0)
    c.look(9, -2.2, 4.7, -2.2, 0)
    c.on("village_oven", 2.75, 5.25, 0, 0, .9); c.prop("cooking_fire", 2.75, 4.38, .32, s=.38); c.prop("light", 2.75, 3.9, .8, s=.5)
    c.shelf("n", 6.55, -2.55, ((0, "jug", 1, 20), (0, "bread_a", 1, 0), (0, "bowl_wood", 1, 0), (0, "jug", .9, 200)), ((0, "cup", 1, 0), (0, "cup", 1, 90), (0, "bowl_a", .9, 0), (0, "cup", 1, 40), (0, "jug", 1, 160)))
    c.shelf("w", W, 5.2, ((0, "bowl_clay_grapes", .7, 0), (0, "cheese_b", 1, 0)), ((0, "bread_b", 1, 30), (0, "jug", 1, 90), (0, "bowl_wood", 1, 0)))
    c.on("x_amphorae_5", -1.42, 5.95, 0, 50, .62)
    for i in range(3): c.item("quest_wine", -.5 + .95 * i, 5.95, 0, 0, 1.75)
    c.on("wood_heap", 4.02, 3.084, 0, 0, .8)      # moved by the user in the editor
    for sd, y in (("w", -3.), ("w", 2.7), ("e", .8), ("e", -3.2)): c.lamp(sd, W, y)
    for n, x, y, z, tx, ty in ((1, -3.45, -5.1, .59, 0, -5.1), (2, -3.45, -3.5, .59, 0, -3.5), (3, -3.45, -1.6, .59, 0, -1.6), (4, -3.45, .3, .59, 0, .3),
                               (5, -1.3, -5.95, .59, -1.3, 0), (6, .2, -5.95, .59, .2, 0), (7, -.45, -1.6, .62, 1, -1.6), (8, 1.05, -.4, .62, -1, -.4),
                               (10, 3.15, -1.6, .35, 0, -1.6)): c.seat(n, x, y, z, tx, ty)
    c.talk((17, 2.3, -3.4), (18, 1.5, -4.1)); c.talk((19, 3.3, .6), (20, 2.4, 1.2)); c.talk((21, -1.5, -1.7), (22, -1.4, -3.1)); c.talk((23, 1.6, 3.5), (24, .6, 3.45))
    c.talk((43, -1.6, .3), (44, -1.2, 1.4)); c.look(25, .4, 2.3, 1.2, 0); c.look(26, 1.2, -5.2, 0, -4); c.look(41, 1.3, 4.9, 0, 0); c.look(42, 2.3, 2.4, 0, 0)
    c.edge("w", 3.15, -6.5, 2.2, .8); c.edge("s", 5.6, -3.3, 2.0, .8); c.edge("n", 6.5, -W, W, .8); c.edge("e", W, -6.5, 6.5, .8)
    c.edge("n", 3.7, -4.0, -.3, 1.3)
    c.drape("carpet_c", "e", W, -1.464, 2.9, .8, .75)


def hall(c):
    """14 x 17 m; the south side is the arcade of castle_i_square_keep_a, lowered to its arches as in the town."""
    W, S, N, SZ = 6.8, -8.0, 9.0, 1.15
    w = "egy_wall_tower5"
    c.prop("castle_i_square_keep_a", 0, S - 6.38, -10.8, yaw=180)
    # ceiling of palm trunks: two huts front to front, their own walls outside the plaster and inside the keep
    for s in (-1, 1):
        k = 1 if s > 0 else .998
        c.prop("arabian_village_hut", 0, -1.15 + 5.3 * s, 0 if s > 0 else .004, yaw=0 if s > 0 else 180, s=(2.03 * k, 1.37 * k, 1.2))
    c.floor("roof_floor_stone", 0, .5, .5)
    c.wall(w, "n", N, sx=1.05, sz=SZ)
    for sd in "we": c.wall(w, sd, W, 3.8, sx=.82, sz=SZ); c.wall(w, sd, W + .01, -4.5, sx=.82, sz=SZ)
    # raised place of the chief across the north end, benches along the sides
    D = N - 3.0
    for x in (-3.55, 3.55):                                # two rows, so that the platform reaches the wall
        for k, y in enumerate((D + .91, D + 2.6)): c.prop("egy_wall_tower4", x, y, .3 - 6.92 + (.004 if x > 0 else 0) - .006 * k, yaw=180, s=(7.6 / 4.76, 1, 1))
    for i in (-1, 1):
        for sl in (-4.9, 0.0): c.bench("egy_wall_tower4", "w" if i < 0 else "e", W - .95, sl, sl + 4.1, .5)
    c.bases = [0, .3]
    # way in: the door inside the arcade
    c.passage(1.65, S - 2.3, 1.2, 2, 3); c.look(0, 1.65, S - 1.2, .5, 6)
    for x in (-3.1, 3.1):
        for y in (-4.6, -.2, 4.2): c.on("headquarters_pole_code_only", x, y, -5.0, 0, (2.2, 2.2, 1))
    # chief's place: carpet, sofa, tables with gold plates, lamp stands
    c.on("carpet_d", 0, 7.45, .335, 0, (1.25, .5, 1))
    c.on("sofa_a", 0, 8.35, .35, 0, (.8, 1, 1))
    for x, n in ((-2.1, "bowl_gold_dates"), (2.1, "plate_gold_fruit")):
        c.on("roman_palace_table_small", x, 8.1, .35, 0, (1, 1, .8)); c.on(n, x, 8.1, .35 + .78 * .8, 30)
    for x in (-3.3, 3.3): c.on("lampa_philosopher", x, 8.3, .3); c.prop("light", x, 7.9, 1.6, s=.7)
    for x in (-5.4, 5.4): c.on("chest_c", x, 8.3, .3, 180, .55); c.on("x_amphorae_6", x + (-1.05 if x > 0 else 1.05), 8.4, .3, 0, .6)
    for x, n in ((-4.7, "carpet_b"), (-1.65, "carpet_a"), (1.65, "carpet_a"), (4.7, "carpet_b")): c.drape(n, "n", N, x, 3.9, .9, .85)
    # benches with carpets, pillows, low tables with food in front of them
    for i in (-1, 1):
        for y in (-3.8, -1.9, 1.1, 3.0): c.on("carpet_f" if y in (-3.8, 3.0) else "carpet_e", i * (W - .42), y, .52, 90, (.25, .16, 1))
        for y in (-4.3, -3.2, -2.0, .5, 1.7, 3.1): c.on("pillow_a" if i < 0 else "pillow_b", i * (W - .32), y, .53, 90, (.65, .5, .8))
        for y, n in ((-2.8, ("plate_gold_bread_cheese", "jug")), (2.1, ("plate_gold_chicken", "roman_palace_jug_2"))):
            c.on("table_round_a", i * 4.9, y, 0, 0, (.5, .5, .85))
            c.on(n[0], i * 4.9, y + .12, .485, 90, .9); c.on(n[1], i * 4.75, y - .3, .485, 30, .8); c.on("cup", i * 5.1, y - .3, .485)
    # reed mats over the paving, carpets on them; two laid tables, three fires
    for i in (-1, 1):
        for k, y in enumerate((-6.0, -2.55, .9, 4.2)): c.mat("cd"[k % 2], i * 4.68, y, 90, .66)      # clear of posts and arches
        c.mat("a", i * 1.65, -9.86, 0, .9)
    c.mat("d", 0, .1, 0, .75)
    for y, n, k in ((3.0, "a", "f"), (-3.1, "c", "f")):
        c.on("carpet_" + k, 0, y, .024, 90, (.6, .95, 1))
        c.on("roman_palace_table_large_meal_" + n, 0, y, .03, 40, .75)
        for q in range(6):
            a = math.radians(60 * q + 30); c.on("pillow_a" if q % 2 else "pillow_b", 1.45 * math.cos(a), y + 1.45 * math.sin(a), .03, 60 * q + 120, (.55, .55, .8))
    for x, y in ((0, 0), (-5.9, 5.3), (5.9, 5.3)): c.on("brazier_with_fire", x, y, .012 if x == 0 else 0); c.prop("light", x, y, 1.35, s=1.0 if x == 0 else .7)
    # weapons on the walls
    A = ("lattice", "plain_red", "rings", "cross", "plain_yellow", "plain_white")
    for i in (-1, 1):
        for q, y in enumerate((-4.4, -1.4, .4, 3.4)): c.shield("arabian_shield_" + A[(q + 2 * (i > 0)) % 6], "w" if i < 0 else "e", W, y, 2.35)
        c.spears("w" if i < 0 else "e", W, -6.6, 5)
    for i in (-1, 1):
        for y in (-2.9, 2.1): c.lamp("w" if i < 0 else "e", W, y, 2.7, .8)
        c.edge("w" if i < 0 else "e", W - 1.0, -4.9, 4.1, .9)
        c.edge("w" if i < 0 else "e", W, S, D, .8)
    c.prop("light", 0, S - 2.6, 2.6, s=.6); c.prop("light", -4, S - 2.6, 2.6, s=.5)
    c.edge("n", D - .15, -W, W, .9); c.edge("n", N, -W, W, .9, .3); c.edge("s", -S, -W, W, .9)
    c.look(6, -.2, S + .9, 0, 4); c.look(7, 3.3, S + .7, 1, 4)
    c.look(16, -.6, 7.3, -.6, 0); c.objs[-1]["pos"][2] = .37; c.look(17, .8, 7.3, .8, 0); c.objs[-1]["pos"][2] = .37      # they stand: nobody sits in a hall
    n = 18
    for a, b in (((-3.6, -6.2), (-4.4, -5.4)), ((3.6, -6.2), (4.4, -5.4)), ((-2.6, -1.0), (-2.0, .1)), ((2.6, -1.0), (2.0, .1)), ((-2.2, 5.1), (-3.3, 5.5)), ((2.2, 5.1), (3.3, 5.5)), ((-3.7, 1.9), (-3.6, .7))):
        c.talk((n, *a), (n + 1, *b)); n += 2
    # 18..31 only
    c.objs = [o for o in c.objs if not (o["type"] == 1 and struct.unpack("<II", o["mid"])[0] in (33,))]
    c.look(32, 1.5, .9, 0, 6)


def prison(c):
    W, L, H, FOOT = 4.2, 5.2, 3.0, 0
    # rough stone base of the castle walls, plaster above it ends in the ceiling
    w = "egy_wall_tower5"
    for sd, d in (("n", L), ("s", L), ("w", W), ("e", W)): c.wall(w, sd, d)
    # footing of rough stones, 1.3 m high
    for sd, d, sl in (("n", L, 0), ("w", W, -4), ("w", W, 4), ("e", W, -4), ("e", W, 4)):
        q = d - .02
        x, y, yaw = {"n": (sl, q, 0), "s": (sl, -q, 180), "w": (-q, sl, 90), "e": (q, sl, -90)}[sd]
        c.prop("small_wall_f", x, y, FOOT, yaw=yaw)
    # floor of rock and clay with a pit in the north-east
    P = (1.9, 2.6, 1.15)
    sl = "mud_wall"
    c.prop("roof_floor_stone", P[0] - P[2] - 12.5, 0, -.0625, s=.5)
    c.prop("roof_floor_stone", P[0] + P[2] + 12.5, 0, -.0625, s=.5)
    c.prop("roof_floor_stone", P[0], P[1] + P[2] + 12.5, -.0645, s=.5); c.prop("roof_floor_stone", P[0], P[1] - P[2] - 12.5, -.0645, s=.5)
    for dx, dy, yaw in ((0, 1, 0), (0, -1, 180), (1, 0, -90), (-1, 0, 90)):
        c.prop("small_wall_f", P[0] + dx * (P[2] + .4), P[1] + dy * (P[2] + .4), -1.75, yaw=yaw, s=(.5, 1, 1))
    c.prop("roof_floor_stone", 0, 0, -2.6)
    c.prop("portcullis", P[0] - .058, P[1] - .397, -.117, pitch=-90, s=(.62, 1, .55))  # moved by the user in the editor
    c.prop("arabian_village_hut", 0, .6, 0, s=(1.3, 1.4, .72))
    c.door("tutorial_door_b", "s", L, -1.2)
    c.passage(-1.2, -L + .4, 1, 7, 3); c.look(0, -1.2, -3.9, -1, 3)
    for x, y, a in ((-3, 3.9, 0), (-3, 1.7, 5), (-3, -.4, -8), (3.1, -.55, 85)): c.on("dungeon_bed_a", x, y, .014, a, .8)
    for x, y in ((-2.2, 2.9), (2.2, -2.7)): c.on("bowl_wood", x, y if x < 0 else -1.3, 0)
    c.on("jug", -2.1, .7, 0); c.on("bucket_b", 3.4, -.22, 0); c.on("x_amphorae_5", -3.3, -4.5, 0, 0, .7); c.on("straw_a", .2, -.4, .01, 0, .6)
    c.mat("c", -2.6, 3.0, 90, .75); c.mat("d", -2.7, -1.6, 90, .8); c.mat("a", 2.6, -1.0, 0, .9); c.mat("d", 1.9, -3.9, 0, .8, 1)
    # torture corner in the south-east: post, pillory, chains, brazier with irons, tools on a table
    c.on("torture_tool_a", 1.2, -3.6, 0, 180); c.on("torture_tool_c", 2.6, -3.9, 0, 0)
    c.on("brazier_with_fire", 3.35, -2.0, 0, 0, .8); c.prop("light", 3.35, -2.0, 1.1, s=.6)
    c.on("end_table_a", 3.45, -3.1, 0)
    for i in range(3): c.item("tools", 3.25 + .2 * i, -3.25, .78, 0, .8)
    for x in (-3.2, -1.9, -.6): c.prop("torture_tool_b", x, L - .06, 1.9, yaw=90)
    for y in (-1.6, .6): c.prop("torture_tool_b", -W + .06, y, 1.9, yaw=180)
    c.lamp("w", W, -2.4, 2.1, .5); c.lamp("e", W, .9, 2.1, .5)
    c.look(33, 1.9, -2.6, 2.6, -4)
    c.edge("s", L, -W, W); c.edge("n", L, -W, W); c.edge("w", W, -L, L); c.edge("e", W, -L, L)
    n = 16
    for g in (((-2.6, 3.6), (-1.6, 3.9), (-1.9, 2.7)), ((-3.2, 1.1), (-2.2, 1.6)), ((-3.1, -.9), (-2.1, -.6), (-2.5, -1.8)),
              ((3.2, -.4), (2.2, -.6)), ((-3.2, -2.9), (-2.4, -3.3)), ((-.5, 4.3), (.2, 3.4)), ((-.4, .1), (.4, -.6))):
        c.talk(*[(n + i, *p) for i, p in enumerate(g)]); n += len(g)


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] not in ("shop", "tavern", "hall", "prison"):
        raise SystemExit(__doc__)
    room = Room()
    globals()[sys.argv[1]](room)
    room.finish()
    room.write(sys.argv[2])
