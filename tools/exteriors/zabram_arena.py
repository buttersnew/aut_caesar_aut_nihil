"""Arena of Zabram (scene town_zabram_arena): inside of the walled yard that stands south of the castle in town_zabram_center.

    python tools/exteriors/build_scene.py tools/exteriors/zabram_arena.py town_zabram_arena <out.sco>

Same wall, gate and size as in the town. The fighting ring lies 1.2 m lower than the ground, spectators sit round it on a
clay step, under sails and in an open hall opposite the gate. Visitors stand on a balcony inside the gate, closed off
from the ring and the seats by walls and barriers; the fighters have a door of their own under it. Castle and houses stand where they stand in the town."""
import functools
import math

import numpy as np

import zabram_center as town
from exterior import Exterior, smooth, turn

CODE = "0x00000001500000000004b12c0000508500003e6300001c41"
MID = (150., 150.)                                # on the terrain grid (3 m)
G, RING = 2.7, 1.5                                # ground of the spectators, floor of the ring
RX, RY = 17.5, 21.5                               # half axes of the ring
WAY = 3.3                                         # half the width of the balcony between gate and ring
FLOOR = G + .05                                   # its floor
PARAPET = G + .85
BACK = G + .03                                    # clay floor between the step and the outer wall
BENCHES, FIRES = (2, 6, 12, 16), (4, 14)          # pieces of the outer wall, 0 and 18 beside the gate, 9 behind the hall
SAILS = (1, 3, 5, 7, 11, 13, 15, 17)


def ellipse(t, d=0.):
    """Point at angle t (0 = gate) of the ring wall, d metres further out, and the direction outwards."""
    a = math.radians(t)
    x, y = RX * math.sin(a), -RY * math.cos(a)
    n = np.array([x / RX ** 2, y / RY ** 2])
    n /= np.linalg.norm(n)
    return x + n[0] * d, y + n[1] * d, math.degrees(math.atan2(n[1], n[0]))


@functools.lru_cache(None)
def ring_line():
    """Corners of the ring wall from one side of the way round to the other."""
    t = np.linspace(0, 360, 3601)
    p = np.array([ellipse(k)[:2] for k in t])
    p = p[(p[:, 1] > 0) | (abs(p[:, 0]) >= WAY)]
    way = np.r_[0, np.hypot(*np.diff(p, axis=0).T).cumsum()]
    n = 26                                         # even, so that a column at every second corner leaves the hall free
    return [(float(np.interp(k, way, p[:, 0])), float(np.interp(k, way, p[:, 1]))) for k in np.linspace(0, way[-1], n + 1)]


def build(flat=False):
    e = Exterior(CODE, 23, flat)
    p = town.Place(e, *MID, town.ARENA[2])
    terrain(e, p)
    outer_wall(p)
    ring(p)
    way_in(p)
    hall(p)
    seats(p)
    surroundings(e)
    entries(p)
    paint(e, p)
    if flat:
        no_mesh(e, p)
    return e


def local(e, p):
    """Every terrain vertex in the axes of the arena."""
    c, s = math.cos(math.radians(p.a)), math.sin(math.radians(p.a))
    x, y = e.x - p.x, e.y - p.y
    return x * c + y * s, -x * s + y * c


def outside_ring(u, v):
    """Distance from the ring wall, negative inside (good enough close to the wall)."""
    k = np.hypot(u / RX, v / RY)
    return k * (k - 1) / np.maximum(np.hypot(u / RX ** 2, v / RY ** 2), 1e-6)


def terrain(e, p):
    u, v = local(e, p)
    e.z = np.maximum(e.z, 0) * .9 + G              # flat desert, low dunes at the edges
    far = smooth((np.hypot(u, v) - 45) / 60)
    e.z += far * (.45 * np.sin(e.x / 17) * np.cos(e.y / 23) + .3 * np.sin((e.x + e.y) / 11))
    sink_ring(e, p, RING)
    e.done_terrain()


def sink_ring(e, p, floor):
    """Lowers the ground of the ring; also used by town_zabram_center, where one looks into the arena from the castle."""
    u, v = local(e, p)
    inner = outside_ring(u, v) < .3                # every corner of a cell that reaches into the ring: a level floor up to the wall
    a, b = inner[:-1, :-1] | inner[1:, 1:], inner[1:, :-1] | inner[:-1, 1:]
    cell, low = a | b, inner.copy()
    for i in (0, 1):
        for j in (0, 1):
            low[i:i + cell.shape[0], j:j + cell.shape[1]] |= cell
    e.z[low] = floor


# ---- walls --------------------------------------------------------------------------------------
def outer_wall(p):
    """As in town_zabram_center: temple walls and posts, closed gate, wall over the gate."""
    wall = town.arena_wall()
    for a, b in zip(wall, wall[1:]):
        yaw = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
        k = (math.dist(a, b) - .5) / 9.44
        dx, dy = turn(-.15 * k, .2, yaw)
        p.e.prop("small_wall_b", *p.at((a[0] + b[0]) / 2 - dx, (a[1] + b[1]) / 2 - dy), G - .8, p.a + yaw, (k, .8, 1.1))
    for i, (u, v) in enumerate(wall):
        p.e.prop("small_wall_connect_a", *p.at(u, v), G - .3, p.a, (1, 1, 1.3 if i in (0, len(wall) - 1) else 1.12))
    front = wall[0][1]
    p.e.prop("castle_i_gate_house_door_a", *p.at(0, front), G - .9, p.a, (1.13, 1, 1))
    k = (5.1 / 9.44, .8, .36)
    p.e.prop("small_wall_b", *p.at(.15 * k[0], front - .15), G + 3.55 + .94 * k[2], p.a, k)
    p.e.passage(*p.at(0, front + .75), G + 1.3, p.a, 3, (3.6, .8, 2.6), 6)


def clay(p, a, b, top, low, thick, over=.4, dy=0., dz=0.):
    """mud_wall_low from a to b: upper edge, lower edge, thickness at the top; dy moves it to the left of a -> b."""
    s = (top - low) / 8.2
    sy = thick / 2.32
    yaw = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
    x, y = turn(0, dy + .09 * sy, yaw)
    return p.e.prop("mud_wall_low", *p.at((a[0] + b[0]) / 2 + x, (a[1] + b[1]) / 2 + y), top - 6.91 * s + dz, p.a + yaw,
                    ((math.dist(a, b) + over) / 4.76, sy, s))


def column(p, u, v, yaw=0.):
    """Pillar of the temple wall as a column in the ring wall."""
    p.e.prop("small_wall_connect_a", *p.at(u, v), RING - 1.3, p.a + yaw, (.75, .75, 1.2))


def ring(p):
    """Ring wall, a clay step for the spectators right behind it, a level clay floor from there to the outer wall."""
    line = ring_line()
    for i in range(2, len(line) - 1, 2):
        column(p, *line[i], math.degrees(math.atan2(line[i + 1][1] - line[i - 1][1], line[i + 1][0] - line[i - 1][0])))
    for i, (a, b) in enumerate(zip(line, line[1:])):
        clay(p, a, b, PARAPET, RING - .4, .5, .16)
        if i == 0:                                  # the step keeps clear of the way
            a = a[0] + (b[0] - a[0]) * .3, a[1] + (b[1] - a[1]) * .3
        elif i == len(line) - 2:
            b = b[0] + (a[0] - b[0]) * .3, b[1] + (a[1] - b[1]) * .3
        clay(p, a, b, G + .22, RING - .9, 3.6, 1.4, -1.95, .015 * (i % 2))
        clay(p, a, b, BACK, RING - .9, 5., 2.6, -5.8, .015 * (i % 2))


def way_in(p):
    """Balcony for visitors between the gate and the ring: level floor, walls on three sides. Nobody gets from here to the
    ring or to the seats: barriers on the walls, always two back to back, because each stops people from one side only."""
    e = p.e
    front, end = town.arena_wall()[0][1], ring_line()[0][1]
    for s in (-1, 1):
        clay(p, (s * WAY, front + .3), (s * WAY, end + .1), G + 1.6, RING - .4, .5, 0)
        clay(p, (s * 5.4, front + 1.2), (s * 5.4, end - .2), G + .2, RING - .9, 3.8, 0)
        column(p, s * (WAY + .05), end + .1)
    clay(p, (0, front - .1), (0, end), FLOOR, RING - .9, 2 * WAY + .3, 0)
    clay(p, (WAY, end), (-WAY, end), PARAPET, RING - .4, .5, 0)
    # closed door of the fighters: a prop without hit points (the sally doors can be destroyed); its posts end inside the lintel
    e.prop("castle_i_gate_house_door_a", *p.at(0, end + .42), RING + 1.86 - 5.44 * .25, p.a, (.36, .36, .25))
    e.prop("mp_gate", *p.at(0, end + .4), RING + 1.62 - 4.98 * .55, p.a, (.32, .6, .55))
    middle, length = (front + end) / 2, (end - front + .6) / 8
    for a in (0, 180):
        e.prop("barrier_8m", *p.at(0, end), G + 1.5, p.a + a, (2 * WAY / 8, 1, 1))
        for s in (-1, 1):
            e.prop("barrier_8m", *p.at(s * WAY, middle), G + 1.5, p.a + 90 + a, (length, 1, 1))
    e.prop("weapon_rack_big", *p.at(WAY - .72, -25.2), FLOOR + 1.32, p.a + 90)
    for n, u, v, yaw in ((5, -2.15, -27.2, 200), (5, -2.15, -25.6, 40), (12, -2.3, -24.4, 0)):
        e.prop(f"x_amphorae_{n}", *p.at(u, v), FLOOR + .04, p.a + yaw)


# ---- spectators ---------------------------------------------------------------------------------
def hall(p):
    """Open hall of the town elder opposite the gate, with a clay bench, carpets and pillows."""
    p.e.prop("arabian_village_hut", *p.at(0, 26.35), G, p.a, (1., .56, .8))
    clay(p, (-4.1, 26.3), (4.1, 26.3), G + .27, G - 1.1, 5.2, 0)
    clay(p, (-3.4, 27.3), (3.4, 27.3), G + .45, G - 1., 1.9, 0)
    for u in (-1.75, 1.75):
        p.e.prop("carpet_with_pillows_a", *p.at(u, 27.36), G + .48, p.a + 180, (.72, .62, 1))
    p.e.prop("carpet_d", *p.at(0, 24.9), G + .295, p.a, (.5, .38, 1))
    for u, a in ((-2.75, 90), (2.75, -90)):
        p.e.prop("x_amphorae_5", *p.at(u, 24.6), G + .295, p.a + a)
    for t in (163, 197):
        town.fire(p.e, *p.at(*ellipse(t, 5.6)[:2]), BACK + .02)
    middle = len(ring_line()) // 2
    for i, name in ((-2, "carpet_b"), (-1, "carpet_a"), (0, "carpet_a"), (1, "carpet_b")):
        rug(p, middle + i, name)


def rug(p, i, name):
    """Carpet hanging over piece i of the ring wall into the ring, flat on its face."""
    a, b = ring_line()[i:i + 2]
    yaw = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
    dx, dy = turn(0, .27, yaw)
    p.e.prop(name, *p.at((a[0] + b[0]) / 2 + dx, (a[1] + b[1]) / 2 + dy), PARAPET + .01, p.a + yaw + 180, .8)


def at_wall(i, along, away):
    """Point in front of piece i of the outer wall (away = distance from its middle line) and the turn of the piece."""
    a, b = (np.array(q) for q in town.arena_wall()[i:i + 2])
    yaw = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
    dx, dy = turn(along, away, yaw)
    return (a[0] + b[0]) / 2 + dx, (a[1] + b[1]) / 2 + dy, yaw


def seats(p):
    """Every sail stands in the middle of a wall piece and parallel to it: clear of the posts, everything on the clay floor."""
    e = p.e
    for n, i in enumerate(SAILS):
        u, v, a = at_wall(i, 0, 3.2)                  # local -y (poles) to the wall
        e.prop("stand_cloth", *p.at(u, v), BACK + .97, p.a + a)
        e.prop("carpet_with_pillows_" + "ab"[n % 2], *p.at(u, v), BACK + .035, p.a + a + 180)
        for k, kind, low in ((-3.1, "wine", .41), (3.1, "oil", .34)):
            if (n + (k > 0)) % 3:
                e.item(kind, *p.at(*at_wall(i, k, 1.7)[:2]), BACK + .025 + low * town.JAR, e.rng.uniform(0, 360), s=town.JAR)
        line = ring_line()
        j = min(range(len(line) - 1), key=lambda j: math.dist(np.mean(line[j:j + 2], 0), (u, v)))
        if n % 2:
            rug(p, j, ("carpet_a", "carpet_c")[n // 2 % 2])
        m = np.mean(line[j:j + 2], 0)
        w = math.degrees(math.atan2(line[j + 1][1] - line[j][1], line[j + 1][0] - line[j][0]))
        e.prop(("mat_c", "mat_d", "mat_a")[n % 3], *p.at(*(m + turn(0, -1.95, w))), G + .275, p.a + w, (.85, .85, 1))
    for i in BENCHES:                               # clay benches, their back in the wall
        a, b = at_wall(i, -2.1, .75), at_wall(i, 2.1, .75)
        clay(p, a[:2], b[:2], G + .48, G - 1., .7, 0)
    for i in FIRES:
        town.fire(e, *p.at(*at_wall(i, 0, 1.6)[:2]), BACK + .02)


def surroundings(e):
    """Castle and houses at the places they have in the town, palms and bushes of the desert."""
    ox, oy = MID[0] - town.ARENA[0], MID[1] - town.ARENA[1]
    size = dict(a=16.05, a1=8.08)
    for i, pieces in enumerate(town.PIECES):
        _, length, a = town.side(i)
        k, u = length / sum(size[q] for q in pieces), -length / 2
        for q in pieces:
            x, y = town.on_wall(i, u + size[q] * k / 2, 0)
            e.prop("castle_i_battlement_" + q, x + ox, y + oy, G + 1, a, (k, 1, 1))
            u += size[q] * k
    for i, (x, y) in enumerate(town.CASTLE):
        a, b = town.side(i - 1)[2], town.side(i)[2]
        e.prop("castle_i_corner_a", x + ox, y + oy, G + 1, a + ((b - a + 180) % 360 - 180) / 2)
    e.prop("castle_i_square_keep_a", 352 + ox, 250 + oy, G + 1, -90)
    houses = [h for h in town.HOUSES if 12 < h[1] + ox < 290 and 12 < h[2] + oy < 290]
    houses += [("arabian_house_d", 396, 193, -100), ("arabian_village_house_a", 383, 205, 80)]
    for name, x, y, a in houses:
        e.prop(name, x + ox, y + oy, None, a)

    def free(x, y):
        return math.hypot(x - MID[0], y - MID[1]) > 38 and all(math.dist((x, y), (h[1] + ox, h[2] + oy)) > 13 for h in houses) \
            and not (105 < x < 182 and 196 < y < 277)
    e.scatter("palm", 26, 80, 225, 80, 225, 7, ok=free)
    e.scatter("acacia_a", 8, 20, 280, 20, 280, 18, ok=free)
    e.scatter("desert_bush1", 60, 20, 280, 20, 280, 6, ok=free)
    e.scatter("rock_floor", 40, 20, 280, 20, 280, 6, ok=free)


# ---- entry points (docs/entry_points.md) --------------------------------------------------------
def entries(p):
    e = p.e

    def entry(n, u, v, look, z=None):
        """look = point the person looks at."""
        x, y = p.at(u, v)
        yaw = math.degrees(math.atan2(look[1] - v, look[0] - u)) - 90 + p.a
        e.entry(n, x, y, (yaw + 180) % 360 - 180, z)
    row = (1, -1, 3, -3, 5, -5, 7, -7)
    for i, k in enumerate(row):
        entry(i, 14, k, (0, k))                     # east, north, west, south
        entry(8 + i, k * .95, 17.4 if abs(k) < 6 else 16.6, (k * .95, 0))
        entry(16 + i, -14, k, (0, k))
        entry(24 + i, k * .95, -17 if abs(k) < 6 else -16.4, (k * .95, 0))
    for n, t in zip((32, 33, 34, 37, 38, 39, 35, 36), (67.5, 112.5, 157.5, 202.5, 247.5, 292.5, -22.5, 22.5)):
        u, v, _ = ellipse(t)
        entry(n, u * .62, v * .62, (0, 0))
    entry(43, -2.2, -13.5, (0, -20))
    entry(44, 2.2, -13.5, (0, -20))
    entry(50, 0, -27.6, (0, 0), FLOOR)
    entry(52, .9, -24.6, (0, -27.6), FLOOR)
    for n, t in ((40, 28), (41, 62), (42, 96), (45, 130), (46, 230), (47, 264), (48, 298), (49, 332), (54, 113), (55, 247)):
        entry(n, *ellipse(t, 2.1)[:2], (0, 0), G + .24)
    entry(56, -.8, 25.2, (0, 0), G + .29)
    entry(57, .8, 25.2, (0, 0), G + .29)


def paint(e, p):
    u, v = local(e, p)
    d = outside_ring(u, v)
    k = np.hypot(u / 26, v / 30)
    e.paint("path", .75 * (1 - smooth((k - 1) / .25)))
    e.paint_solid("path", (d < 1) * .55)


def no_mesh(e, p):
    """AI mesh only in the ring: nobody fights on the balcony, between the spectators or in the desert."""
    x0, x1, y0, y1 = MID[0] - 21, MID[0] + 21, MID[1] - 24, MID[1] + 24
    for b in ((-5, x0, -5, 310), (x1, 310, -5, 310), (x0, x1, -5, y0), (x0, x1, y1, 310)):
        e.block(*b, -3, 40)
    end = MID[1] - ring_line()[0][1] - .5              # the arena is turned by 180 degrees
    step = 1.5
    for y in np.arange(y0, y1, step):
        half = 0.
        for q in (y, y + step):
            if abs(q - MID[1]) < RY:
                half = max(half, RX * math.sqrt(1 - ((q - MID[1]) / RY) ** 2) + .1)
        if half:
            e.block(x0, MID[0] - half, y, y + step, -3, 12)
            e.block(MID[0] + half, x1, y, y + step, -3, 12)
        else:
            e.block(x0, x1, y, y + step, -3, 12)
    e.block(x0, x1, end, y1, -3, 12)
