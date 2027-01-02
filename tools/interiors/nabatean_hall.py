"""Example: the banquet hall of Hegra and Dumatha (castle_nabatean_interior), as reviewed by the user.

    python nabatean_hall.py <out.sco>

Everything is beige stucco, red plaster and pale stone. Do not install it over the scene of the module without a
diff: the user may have changed that one in the editor."""
import sys

from place import Scene

c = Scene()
W, L, CE = 5.0, 7.0, 5.15  # half width, half length, ceiling

# floor: four 50 m slabs meet inside the room, so that the lamps reach their corners (lighting is per vertex)
for sx in (-1, 1):
    for sy in (-1, 1):
        c.prop("roof_floor_marble", sx * 25, .5 + sy * 25, -.125)
# walls: plain stucco side of dacian_wall, its stone base sunk; red wall 4 cm in front of it up to 1.5 m
for side, dist in (("n", L), ("s", L), ("w", W), ("e", W)):
    c.face("dacian_wall", side, dist, .805, -.80)
    c.face("arena_wall_roman_red", side, dist - .04, 1.618, 1.5 - 14.47 * .5, s=.5)
# ceiling: two more of these walls lying on their face
for sx in (-1, 1):
    c.prop("dacian_wall", sx * 5.96, 0, CE + .81, rot=(0, -sx, 0, 0, 0, 1, -sx, 0, 0))
COLUMNS = [(sx * 2.75, y) for sx in (-1, 1) for y in (-3.6, .1, 3.8)]
for x, y in COLUMNS:
    c.stand("column_standart", x, y, -.045, s=.964)
c.prop("service_forum07", 0, L - .75 + 3.009 * .75, 0, s=.75)
c.stand("b_senate_door", 0, 8.78, 0, yaw=180, s=.8)
# benches: the same walls, sunk until only the seat looks out of the floor
c.face("dacian_wall", "w", 3.85, .805, .5 - 5.96, slide=2.9 - 8.05)
c.face("dacian_wall", "e", 3.85, .805, .5 - 5.96, slide=8.09 - 2.9)
c.face("dacian_wall", "s", 5.65, .805, .62 - 5.96)

# carpets and cushions: one pattern, one colour, purple only for the lord
c.prop("carpet_f", 0, -2.0, .01, yaw=90, s=(.85, .75, 1))
for y in (-3.35, 1.0):
    for sx in (-1, 1):
        c.prop("carpet_f", sx * 4.38, y, .505, yaw=90, s=(.55, .2, 1))
c.prop("carpet_f", -.07, -6.3, .625, s=(1.1, .24, 1))
for y in (-4.4, -2.5, -.1, 2.0):
    for sx in (-1, 1):
        c.stand("roman_palace_pillow_a", sx * 4.55, y, .525, yaw=90 + 5 * sx, s=.5)
for i, x in enumerate((-2.6, -1.3, 0, 1.3, 2.6)):
    c.stand("roman_palace_pillow_b" if i == 2 else "roman_palace_pillow_a", x, -6.5, .645, yaw=3 * (i - 2), s=.52)

# light: lamps with a weak red light, four lights in the corners, brazier
for x, y, yaw, lx, ly in ((-4.98, -1, 0, -3.813, -.93), (4.95, -1, 180, 3.813, -.93), (.1, -6.98, 90, .093, -5.673)):
    c.prop("lamp_a", x, y, 2.45, yaw=yaw)
    c.prop("light_red", lx, ly, 2.45, s=.5)
for sx in (-1, 1):
    for sy in (-1, 1):
        c.prop("light", sx * 3.6, sy * 5.2, 2.9, s=1.3)
c.stand("brazier_with_fire", 0, 2.6)
c.prop("light", 0, 2.6, 1.7, s=.5)

# food and wine
c.stand("roman_palace_table_large_meal_b", 0, -4.35, 0, yaw=20)
c.stand("roman_palace_table_small_meal_a", 2.62, 6.4)
lo, hi = c.box("roman_palace_table_small")
TOP = .7 * float(hi[2] - lo[2])


def table(x, y, yaw, *things):
    c.stand("roman_palace_table_small", x, y, 0, yaw=yaw, s=.7)
    for name, dx, dy, k in things:
        c.stand(name, x + dx, y + dy, TOP, yaw=yaw, s=k)


jug = (("roman_palace_jug", -.08, .06, .5), ("roman_palace_cup_1", .13, -.1, .6))
table(-3.4, -1.75, -30, ("bowl_clay_dates", 0, 0, .5))
table(3.4, -1.75, 30, *jug)
table(-3.4, 1.95, -75, *jug)
table(3.4, 1.95, 75, ("plate_gold_bread_cheese", 0, 0, .85))
table(-1.75, -5.2, 10, ("plate_gold_wine", 0, 0, .85))
table(1.75, -5.2, 10, ("plate_gold_fruit", 0, 0, .85))
for name, x, y, z, yaw, k in (("plate_gold_chicken", -4.15, -3.35, .528, 80, .9), ("plate_wood_cheese_grapes", -4.15, .95, .528, 20, .9),
                              ("plate_gold_fish", 4.15, -3.35, .528, 100, .9), ("bowl_gold_olives", 4.15, .95, .528, 0, .6),
                              ("plate_wood_bread", -2.0, -5.98, .648, 0, .9), ("bowl_gold_dates", 2.0, -6.0, .648, 0, .6),
                              ("bowl_clay_grapes", 4.4, -6.5, .62, 30, .7),
                              ("x_amphorae_11", -4.55, -6.6, .62, 40, 1), ("x_amphorae_12", -4.2, -6.7, .62, 160, .85),
                              ("x_amphorae_4", -4.55, 3.35, 0, 100, 1), ("x_amphorae_12", -4.65, 3.85, 0, 70, .9),
                              ("x_amphorae_11", 4.65, 3.3, 0, 200, .95), ("x_amphorae_12", 4.6, 3.75, 0, 120, .8),
                              ("x_amphorae_5", -4.3, 6.25, 0, 0, .85), ("x_amphorae_5", -4.4, 5.1, 0, 120, .75)):
    c.stand(name, x, y, z, yaw=yaw, s=k)
c.prop("x_amphorae_2", -3.2, 6.55, .02, pitch=-16)  # pointed amphora: its top leans on the north wall
c.stand("statue_postament", 4.1, 6.1, 0, s=.6)
c.stand("x_amphorae_9", 4.1, 6.1, .6 * 1.83, yaw=30, s=.8)

for x, y in COLUMNS:
    c.shadow("circle", x, y, 1.7, 1.7)
for x in (-3.696, 3.696):
    c.shadow("square", x, -1.8, .7, 9.5)
c.shadow("square", 0, -5.55, 7, .7)
c.shadow("square", 0, 7, 10, 1.5)
for x, y, r in ((-4.35, 6.15, 1.7), (-4.4, 5.05, 1.5), (4.1, 6.1, 1.9), (0, 2.6, 1.3), (0, -4.35, 2.5), (2.8, 6.4, 1.3),
                (-4.6, 3.55, 1.1), (4.6, 3.5, 1.0)):
    c.shadow("circle", x, y, r, r)

# entry points: player, door guards, lord and spouse, then groups that talk (lords fill 16, 17, 18, ... in order)
c.entry(0, 0, 5.4)
c.entry(1, .9, 5.0)
c.entry(6, -1.9, 5.6)
c.entry(7, 1.9, 5.6)
c.look(8, 1.2, 4.2, 0, 5.2)
c.look(10, .6, -2.7, 0, -2.1)
c.look(11, -.6, -2.7, 0, -2.1)
c.talk((16, -2.3, -2.6), (17, -2.3, -1.4))
c.talk((18, 2.2, -1.0), (19, 1.6, -2.05), (20, 2.8, -2.05))
c.talk((21, -1.7, 0), (22, -1.7, 1.15))
c.talk((23, 1.7, .15), (24, 1.7, 1.3))
c.talk((25, -2.3, 2.5), (26, -1.5, 3.35))
c.talk((27, 2.4, 2.5), (28, 1.55, 3.25))
c.talk((29, 3.7, 4.7), (30, 2.95, 5.3), (33, 2.6, 4.4))
c.talk((31, -3.4, 4.55), (34, -2.95, 5.6))
c.talk((5, 0, .3), (9, 0, -1.2))
c.look(32, .65, 1.6, 0, 1.1)
c.look(35, -.65, 1.6, 0, 1.1)
c.passage(0, 6.7, 1.3, entry=2, menu=8)

if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    c.write(sys.argv[1])
