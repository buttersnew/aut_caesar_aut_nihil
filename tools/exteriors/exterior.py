"""Build an exterior scene from a terrain code and props. A scene is a script with `def build(flat): return Exterior`
(example: nabatean_castle.py); build_scene.py turns it into a .sco with AI mesh.

World coordinates in metres, z up, yaw counter-clockwise in degrees. Entry points look along their +y axis: yaw 0 looks
north, 90 west, 180 south, -90 east. `flat` is True while the AI mesh is built: date fields stay level then, and
blocks, cuts and even AI floors are added (see block, cut and ai_floor)."""
import math
import os
import random
import re
import struct
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(HERE)
sys.path[:0] = [os.path.join(TOOLS, d) for d in ("interiors", "scene_gen", "aimesh")]
from common import M, REPO, props, read_sco  # noqa: E402
import aimesh_common  # noqa: E402
import flora as kinds_file  # noqa: E402
import ground  # noqa: E402
from sco import GARBAGE, flora, write_scene, yaw as yaw_rad  # noqa: E402
from terraingen import Terrain  # noqa: E402

LIMITER = "ai_limiter_4m_double"      # 4 m long, z -2..3; its local -y is the side the soldiers walk on
AI_FLOOR = "ai_floor"                 # exists only while the AI mesh is built (build_scene.py)
STAIR = "arabian_village_stairs"      # stucco_5; steps from z -0.92 (y -4.77) to 6.64 (y 3.33), landing to y 5.13

# Barrier cube in a stand: offset in the stand's own axes and scale, taken from hand-made scenes
STAND_CUBE = {
    "market_stand_food": (.02, .19, -1.46), "market_stand_cloth": (.04, .19, -1.47),
    "market_stand_spices": (-.02, .23, -1.5), "market_stand_spices_b": (0, .36, -1.45),
    "market_stand_food_b": (.05, -.04, 0), "market_stand_cloth_b": (.04, -.06, 0), "weapon_stand": (.01, .12, -1.5),
    "village_stand": (.01, .12, -1.5)}
WIDE_STANDS = ("market_stand_food_b", "market_stand_cloth_b")
# Height of a stand's origin above the ground (median of the hand-made scenes; prop_heights.py)
STAND_HEIGHT = {"market_stand_food_b": 0, "market_stand_cloth_b": 0, "weapon_stand": 1.44, "village_stand": 1.54}


def smooth(t):
    u = np.clip(t, 0, 1)
    return u * u * (3 - 2 * u)


def yaw(degrees):
    return yaw_rad(math.radians(degrees))


def turn(x, y, degrees):
    """The vector (x, y) turned by an angle."""
    c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    return x * c - y * s, x * s + y * c


class Exterior:
    def __init__(self, code, seed=1, flat=False):
        self.flat, self.rng = flat, random.Random(seed)
        self.terrain = Terrain(code)
        self.cell = float(self.terrain.detail)
        self.z0 = self.terrain.z.astype("f8").copy()   # generated terrain
        self.z = self.z0.copy()                        # wanted terrain
        self.nx, self.ny = self.z.shape
        self.x, self.y = np.meshgrid(np.arange(self.nx) * self.cell, np.arange(self.ny) * self.cell, indexing="ij")
        self.names = {n: i for i, n in enumerate(props())}
        self.objs, self.blocks, self.ai_floors, self.fields, self.cuts = [], [], [], [], []
        path = os.path.join(REPO, "Aut_Caesar_Aut_Nihil", "Data", "flora_kinds.txt")
        self.kinds = {}
        for k in kinds_file.read_kinds(path):
            self.kinds[k["name"]] = k
        self.weights, self.kept = np.zeros((len(ground.SPECS), self.nx, self.ny)), []
        self.taken = []                                # plants placed by scatter: x, y, gap

    # ---- terrain (set self.z, then call done_terrain before placing anything) ------------------
    def rect(self, x0, x1, y0, y1):
        """Distance of every terrain vertex from a rectangle, 0 inside."""
        return np.hypot(np.maximum(np.maximum(x0 - self.x, self.x - x1), 0),
                        np.maximum(np.maximum(y0 - self.y, self.y - y1), 0))

    def path(self, points):
        """Distance of every terrain vertex from a line through the points."""
        best = np.full(self.x.shape, 1e9)
        for (ax, ay), (bx, by) in zip(points, points[1:]):
            t = np.clip(((self.x - ax) * (bx - ax) + (self.y - ay) * (by - ay)) / ((bx - ax) ** 2 + (by - ay) ** 2), 0, 1)
            best = np.minimum(best, np.hypot(self.x - ax - t * (bx - ax), self.y - ay - t * (by - ay)))
        return best

    def level(self, distance, z, fade, where=1.0):
        """Pull the terrain to height z (number or array) where distance is 0, fading out over `fade` metres."""
        w = (1 - smooth(distance / fade)) * where
        self.z = self.z * (1 - w) + z * w

    def sink_field(self, x, y, z):
        """A pit with an earth bank for a date field, two terrain cells to each side of x, y (12 x 12 m on a 3 m grid,
        16 x 16 m on a 4 m grid). The terrain grid has a vertex at x, y."""
        self.fields.append((x, y, z))
        if not self.flat:
            dx, dy = abs(self.x - x), abs(self.y - y)
            self.z[(dx <= 2 * self.cell + .1) & (dy <= 2 * self.cell + .1)] = z + .3

    def done_terrain(self):
        for x, y, z in () if self.flat else self.fields:
            self.z[(abs(self.x - x) <= self.cell + .1) & (abs(self.y - y) <= self.cell + .1)] = z - 1.2
        self.terrain.z = self.z.astype("f4")

    def height(self, x, y):
        return float(self.terrain.height(x, y))

    # ---- props ----------------------------------------------------------------------------------
    def prop(self, name, x, y, z=None, yaw_=0, s=1, rot=None, dz=0):
        """Prop with its origin at the point; z None = on the terrain, dz is added."""
        name = "spr_" + name
        if name not in self.names and name != "spr_" + AI_FLOOR:
            raise SystemExit(f"unknown prop {name}")
        z = self.height(x, y) if z is None else z
        s = (s,) * 3 if np.isscalar(s) else s
        self.objs.append(dict(head=struct.pack("<III", 0, self.names.get(name, 0), GARBAGE), rot=rot or yaw(yaw_),
                              pos=[float(x), float(y), float(z) + dz], name=name, mid=bytes(8),
                              scale=[float(v) for v in s], type=0))
        return self.objs[-1]

    def entry(self, number, x, y, yaw_=0, z=None):
        self.objs.append(dict(head=struct.pack("<III", 1, 0, GARBAGE), rot=yaw(yaw_),
                              pos=[x, y, self.height(x, y) if z is None else z], name="",
                              mid=struct.pack("<II", number, 0), scale=[1.] * 3, type=1))

    def item(self, name, x, y, z, yaw_=0, rot=None, s=1.):
        """An item of module_items.py ("wine", "oil") lying in the scene. Trade goods have their origin in the middle.
        rot = 9 numbers, the directions of its x, y and z axis (helmets: y up; shields: x along, z outside)."""
        with open(os.path.join(REPO, "module_system", "IDs", "ID_items.py")) as f:
            number = int(re.search(rf"^itm_{name} = (\d+)", f.read(), re.M).group(1))
        self.objs.append(dict(head=struct.pack("<III", 2, number, GARBAGE), rot=yaw(yaw_) if rot is None else rot, pos=[float(x), float(y), float(z)],
                              name="itm_" + name, mid=bytes(8), scale=[float(s)] * 3, type=2))

    def passage(self, x, y, z, yaw_, menu, s, entry=0):
        self.objs.append(dict(head=struct.pack("<III", 5, 0, GARBAGE), rot=yaw(yaw_), pos=[x, y, z], name="",
                              mid=struct.pack("<II", entry, menu), scale=[float(v) for v in s], type=5))

    # ---- soldiers: limiters, blocks -------------------------------------------------------------
    def limiter(self, a, b, z, h=1.):
        """AI limiters from a to b on a walkway at height z. The walkable side is on the RIGHT of a -> b."""
        n = max(1, math.ceil(math.dist(a, b) / 10))
        ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
        for i in range(n):
            t = (i + .5) / n
            self.prop(LIMITER, a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, z + .8 * h, ang,
                      (math.dist(a, b) / n / 4, 1, h))

    def limiter_between(self, a, b, bottom, top):
        """One AI limiter from a to b between two heights, walkable side on the right of a -> b."""
        h = (top - bottom) / 5
        self.prop(LIMITER, (a[0] + b[0]) / 2, (a[1] + b[1]) / 2, bottom + 2 * h,
                  math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])), (math.dist(a, b) / 4, 1, h))

    def block(self, x0, x1, y0, y1, z0, z1):
        """No AI mesh in this box (pool, flower bed, stand). Only used while the AI mesh is built."""
        self.blocks.append((x0, x1, y0, y1, z0, z1))

    def ai_floor(self, x0, x1, y0, y1, z):
        """An even floor for the AI mesh on a bumpy cliff top. Block everything around it."""
        self.ai_floors.append((x0, x1, y0, y1, z))

    # ---- siege ----------------------------------------------------------------------------------
    def siege_ladder(self, x, y, toward, ground, walk, breach=False):
        """siege_ladder_move_14m for a walk about 9 m above the ground. (x, y) = on the walk just behind the parapet, in the
        middle of a gap between two merlons; toward = direction from the attackers to the wall (0 east, 90 north). Its top
        ends above the parapet, so two boxes under it make a step down to the walk. AI limiters on both sides.
        breach: (x, y) = behind the middle of a gap in a damaged battlement (castle_i_battlement_b). The ladder lies lower,
        with its top level with the walk, and needs no boxes; its foot can end in the ground."""
        def at(u, v):
            dx, dy = turn(u, v, toward)
            return x + dx, y + dy

        dx, dy = turn(1, 0, toward)
        self.prop("siege_ladder_move_14m", *at(-9.42, 0), walk + .3 - 14 * .79 if breach else ground,
                  rot=[dy, -dx, 0, .79 * dx, .79 * dy, -.613, .613 * dx, .613 * dy, .79])
        for v, a in ((-.75, 179), (.75, -1)):
            self.prop(LIMITER, *at(-5.17, v), ground + 6.4, toward + a, (2.05, 1, 6))
        for v in () if breach else (-.58, .58):
            self.prop("box_a", *at(.02, v), walk, toward + 90, 1.32)

    def siege_walls(self, x, y, yaw_, n=6):
        """A row of n siege walls 1.5 m in front of an entry point where the attackers' archers stand. They are only
        there when the player has built mantlets."""
        for i in range(n):
            dx, dy = turn((i - (n - 1) / 2) * 3.85, 1.5, yaw_)
            self.prop("siege_wall_a_remove", x + dx, y + dy, None, yaw_ + 180, dz=-1.1)

    def cut(self, points, width=6., top=None):
        """No AI mesh on a strip of ground along the points: it keeps groups of attackers apart, so that each uses its own
        ladder. Start it at the wall. top = height it must stay under, for a strip that starts below a wall walk. Only
        used while the AI mesh is built."""
        for a, b in zip(points, points[1:]):
            n = max(1, round(math.dist(a, b) / 8))
            for i in range(n):
                p, q = ([a[k] + (b[k] - a[k]) * j / n for k in (0, 1)] for j in (i, i + 1))
                self.cuts.append((p, q, width, top))

    # ---- stairs ---------------------------------------------------------------------------------
    def stair(self, x, y, yaw_, s, top, ground=None, wall=0, name=STAIR):
        """STAIR whose landing is level with a walkway at height top. It rises along its local +y; what is too long goes
        into the ground. ground = height at its foot, wall = -1 or 1: the side (local x) that runs into a wall; the other
        side and the back of the landing get limiters. wall 0: no limiters. name = a copy of STAIR in another plaster."""
        self.prop(name, x, y, top - .015 - 6.64 * s[2], yaw_, s)
        if top - 7.56 * s[2] > (top if ground is None else ground):
            raise SystemExit(f"the foot of the stair at {x:.1f}, {y:.1f} ends above the ground: make it taller")
        if wall:
            self.stair_limiters(x, y, yaw_, s, top, ground, 1.6 if wall < 0 else -1.2, -.8 if wall < 0 else 1.15)

    def stair_limiters(self, x, y, yaw_, s, top, ground, side, other=None):
        """Limiters on one side (local x) of a stair, from where the steps are 1.6 m above the ground: they follow the
        steps and never stand on the ground, where they would block people. other = local x of the far end of the limiter
        behind the landing (None: no such limiter)."""
        def at(u, v):
            dx, dy = turn(u * s[0], v * s[1], yaw_)
            return x + dx, y + dy

        def step(v):
            return top - 6.64 * s[2] + min(6.64, -.92 + (v + 4.77) * 7.56 / 8.1) * s[2]

        def between(p, q, bottom, top_):
            self.limiter_between(*((p, q) if side < 0 else (q, p)), bottom, top_)

        first = next(v for v in np.arange(-4.77, 3.4, .05) if step(v) - ground >= 1.6)
        vs = list(np.linspace(first, 3.33, 5)) + [5.18]
        for u, v in zip(vs, vs[1:]):
            between(at(side, u), at(side, v), step(u) - .15, step(v) + 3.2)
        if other is not None:
            between(at(side, 5.2), at(other, 5.2), top - .3, top + 3.2)

    # ---- things that belong together ------------------------------------------------------------
    def stand(self, name, x, y, ground, yaw_=0):
        """Market or weapon stand at its right height with a barrier cube inside, so nobody gets stuck in it."""
        o = self.prop(name, x, y, ground + STAND_HEIGHT.get(name, 1.5), yaw_)
        m = np.array(o["rot"]).reshape(3, 3)
        p = np.array(o["pos"]) + np.array(STAND_CUBE[name]) @ m
        s = (7, 10, 5) if name in WIDE_STANDS else (5, 5, 5)
        self.prop("barrier_box", *p, rot=list(o["rot"]), s=s)
        e = np.abs(np.array(s[:2]) * .25 @ np.abs(m[:2, :2]))
        self.block(p[0] - e[0], p[0] + e[0], p[1] - e[1], p[1] + e[1], p[2] - .5, p[2] + 2.5)

    def fence(self, points, ground):
        """crude_fence_small along the points. It has a post at its start only: the open end gets one too."""
        for a, b in zip(points, points[1:]):
            n = max(1, round(math.dist(a, b) / 2.45))
            ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
            for i in range(n):
                self.prop("crude_fence_small", a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n,
                          ground + .36, ang, (math.dist(a, b) / n / 2.58, 1, .85))
        self.pole(*points[-1], ground)

    def pole(self, x, y, z, s=(.9, .9, 1.)):
        """tree_pole_old with its foot at the point, 15 cm in the ground (its origin is beside the pole)."""
        self.prop("tree_pole_old", x + .25 * s[0], y + .28 * s[1], z - .15, 0, s)

    def garden_wall(self, a, b, s=(.14, .2)):
        """Low mud wall along the ground. Every piece is tilted with the slope: one top line, no steps."""
        n = max(1, round(math.dist(a, b) / 6))
        ends = [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(n + 1)]
        ends = [np.array([x, y, self.height(x, y)]) for x, y in ends]
        for p, q in zip(ends, ends[1:]):
            length = np.linalg.norm(q - p)
            u = (q - p) / length
            v = np.cross([0, 0, 1], u)
            v /= np.linalg.norm(v)
            m = (p + q) / 2
            self.prop("mud_wall_low", m[0], m[1], m[2] - .05, rot=[*u, *v, *np.cross(u, v)], s=(length / 4.6, *s))

    def date_fields(self):
        """The date field prop in every pit of sink_field, 15 % larger (on a 3 m grid) so that its edges end inside the
        bank."""
        s = 1.15 * self.cell / 3
        for i, (x, y, z) in enumerate(() if self.flat else self.fields):
            self.prop("desert_field", x, y, z - .1, 180 * (i % 2), (s, s, 1.15))

    def flower_bed(self, x, y, z, yaw_=0):
        """Parterre along local x with five flowers in it, closed for soldiers."""
        self.prop("arabian_parterre_a", x, y, z, yaw_, 1)
        for i, u in enumerate((-1.45, -.72, 0, .72, 1.45)):
            dx, dy = turn(u, 0, yaw_)
            self.prop("flower" if i % 2 else "flower_2", x + dx, y + dy, z + .12, self.rng.uniform(0, 360), (.42, .42, .55))
        self.prop(LIMITER, x, y, z + .8, yaw_, (4.6 / 4, 1, 1))
        dx, dy = (2.33, 1.0) if yaw_ % 180 == 0 else (1.0, 2.33)
        self.block(x - dx, x + dx, y - dy, y + dy, z - .5, z + 3)

    # ---- plants and stones ----------------------------------------------------------------------
    def plant(self, kind, x, y, s=1, variant=None, angle=None, dz=-.05):
        k = self.kinds[kind]
        v = self.rng.randrange(len(k["variants"])) if variant is None else variant
        a = self.rng.uniform(0, 6.28) if angle is None else angle
        self.objs.append(flora(k["index"], kind, v, (x, y, self.height(x, y) + dz), a, s))

    def clear(self, kind, x0, x1, y0, y1):
        """Take the plants of a kind out of an area again. The others stay as they are."""
        self.objs = [o for o in self.objs if not (o["type"] == 4 and o["name"] == kind and x0 < o["pos"][0] < x1
                                                  and y0 < o["pos"][1] < y1)]

    def wheat(self, x0, x1, y0, y1, gap=1.):
        """Wheat field of single plants, which follow the ground by themselves."""
        r = self.rng
        for i in range(int((x1 - x0) / gap) + 1):
            for j in range(int((y1 - y0) / gap) + 1):
                v = r.randrange(4)
                x, y = x0 + i * gap + r.uniform(-.2, .2), y0 + j * gap + r.uniform(-.2, .2)
                self.plant("wheat", x, y, r.uniform(.9, 1.2), v, dz=-.02)

    def scatter(self, kind, count, x0, x1, y0, y1, gap, s=(.85, 1.2), ok=lambda x, y: True):
        """Up to count plants at random places where ok(x, y), at least about gap metres apart."""
        done = 0
        for _ in range(count * 30):
            x, y = self.rng.uniform(x0, x1), self.rng.uniform(y0, y1)
            if ok(x, y) and all((x - a) ** 2 + (y - b) ** 2 > (gap + g) ** 2 / 4 for a, b, g in self.taken):
                self.taken.append((x, y, gap))
                self.plant(kind, x, y, self.rng.uniform(*s))
                done += 1
                if done == count:
                    break

    # ---- ground paint ---------------------------------------------------------------------------
    def paint(self, layer, mask):
        """Paint a layer of ground.SPECS with a soft, noisy edge (mask 0..1)."""
        i = ground.SPECS.index(layer)
        self.weights[i] = np.maximum(self.weights[i], np.clip(mask, 0, 1))

    def paint_solid(self, layer, mask):
        """Paint at full strength over everything before it ("village" in courts, "path" round date fields); soft paint
        is thinned by the noise."""
        self.kept.append((ground.SPECS.index(layer), mask))

    def write(self, path, base="desert", seed=3):
        b, w = ground.SPECS.index(base), self.weights.copy()

        def solid():
            for i, mask in self.kept:
                old = w[i].copy()
                w[:] = w * (1 - mask)
                w[i] = np.maximum(old, mask)
        solid()
        w = ground.soften(w, self.cell, base=b, blend=3.0, noise=.35, seed=seed)
        solid()                                        # soften thinned them out
        elevation = (self.z - self.z0).astype("f4")
        elevation[abs(elevation) < 1e-3] = 0
        objs = list(self.objs)
        if self.flat:
            for box in self.blocks:
                self._box("barrier_20m", *box)
            for x0, x1, y0, y1, z in self.ai_floors:
                self._box(AI_FLOOR, x0, x1, y0, y1, z, z + .15)
            for strip in self.cuts:
                self._strip(*strip)
        write_scene(path, self.objs, ground.paint_block(ground.quantize(w, b), elevation, self.nx, self.ny))
        self.objs = objs
        print(f"{os.path.basename(path)}: {sum(o['type'] == 0 for o in objs)} props, "
              f"{sum(o['type'] == 4 for o in objs)} plants, terrain {self.z.min():.1f} to {self.z.max():.1f} m")

    def _box(self, name, x0, x1, y0, y1, z0, z1):
        """barrier_20m (20 x 0.3 x 5 m, z -2..3) as a box."""
        self.prop(name, (x0 + x1) / 2, (y0 + y1) / 2, z0 + .4 * (z1 - z0), 0, ((x1 - x0) / 20, (y1 - y0) / .3, (z1 - z0) / 5))

    def _strip(self, a, b, width, top):
        """barrier_20m as a box over the ground from a to b."""
        ang, length = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])), math.dist(a, b)
        hs = []
        for t in np.linspace(0, 1, 5):
            for v in (-.5, 0, .5):
                dx, dy = turn(0, v * width, ang)
                hs.append(self.height(a[0] + (b[0] - a[0]) * t + dx, a[1] + (b[1] - a[1]) * t + dy))
        z0, z1 = min(hs) - 1, max(hs) + 3
        z1 = z1 if top is None else min(z1, top)
        self.prop("barrier_20m", (a[0] + b[0]) / 2, (a[1] + b[1]) / 2, z0 + .4 * (z1 - z0), ang,
                  ((length + .3) / 20, width / .3, (z1 - z0) / 5))


def cliff_chain(x, y, yaws, widths=1., step=14., back=-2.8, sign=1):
    """Poses (x, y, yaw) of terrain_desert_cliff_01 in a row, each face running into the next one. widths = x scales,
    sign 1 goes on towards local +x."""
    out, before = [], None
    for i, a in enumerate(yaws):
        w = widths[i] if isinstance(widths, (list, tuple)) else widths
        if before:
            (px, py), (qx, qy) = turn(sign * step * before[1], back, before[0]), turn(-sign * step * w, back, a)
            x, y = x + px - qx, y + py - qy
        out.append((x, y, a))
        before = a, w
    return out


def walkway_outline(sco, z, area, gaps=(), out=.35):
    """AI limiters (x, y, yaw, length) round the outside of a walkway, from its faces in the AI mesh of a first build.
    z = height of the walkway, area and gaps = (x0, x1, y0, y1); gaps are where stairs and ladders arrive. Paste the
    result into the scene script. For straight inner edges Exterior.limiter is cleaner."""
    from shapely.geometry import LineString, Point, Polygon, box
    from shapely.ops import unary_union
    from sco_aimesh import read_ai
    verts, _, faces, _ = read_ai(objects(sco)[2])
    keep = []
    for f in faces:
        p = [verts[i] for i in f[0]]
        if all(abs(v[2] - z - .25) < .12 and area[0] < v[0] < area[1] and area[2] < v[1] < area[3] for v in p):
            keep.append(Polygon([v[:2] for v in p]).buffer(.02, join_style=2))
    walk = unary_union(keep)
    line = walk.simplify(.3).buffer(out, join_style=2).simplify(.25)
    holes = unary_union([box(x0, y0, x1, y1) for x0, x1, y0, y1 in gaps])
    res = []
    for poly in getattr(line, "geoms", [line]):
        for ring in (poly.exterior, *poly.interiors):
            cut = LineString(ring.coords).difference(holes)
            for part in getattr(cut, "geoms", [cut]):
                c = list(part.coords)
                for a, b in zip(c, c[1:]):
                    length = math.dist(a, b)
                    if length < .5:
                        continue
                    n, ang = max(1, math.ceil(length / 10)), math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
                    for i in range(n):
                        x, y = (a[k] + (b[k] - a[k]) * (i + .5) / n for k in (0, 1))
                        dx, dy = turn(0, .6, ang)      # local +y must point away from the walkway
                        flip = 180 if walk.contains(Point(x + dx, y + dy)) else 0
                        res.append((round(x, 2), round(y, 2), round(ang + flip, 1), round(length / n, 2)))
    return res


def objects(path):
    with open(path, "rb") as f:
        return read_sco(f.read())


def terrain_code(path, given=None):
    """Terrain code of a scene file. given = a code, or the id of the scene when the file has another name."""
    if given and given.startswith("0x"):
        return given
    name = given or os.path.splitext(os.path.basename(path))[0]
    code = aimesh_common.scene_info(M, name)["code"]
    if not code:
        raise SystemExit(f"no terrain code for {name} in scenes.txt: give --code <scene id or 0x...>")
    return code
