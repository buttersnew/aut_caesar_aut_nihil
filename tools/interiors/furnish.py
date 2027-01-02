"""Place furniture in a room the way the user wants it (rules: skill warband-interior-scenes). Room adds to
place.Scene what the reviews asked for; zabram_rooms.py shows how it is used.

    c = Room()
    c.wall(...); c.floor(...)                       # the shell first: hang(), door(), shelf(), drape() measure it
    c.door("tavern_door_b", "s", 4.55, 0)
    c.mat("d", 0, -2.7, 90, .62); c.on("table_round_a", 1, 2, 0)
    c.finish(); c.write("room.sco")                 # finish() settles heights and lays mats and shadows

side = n, s, w or e; dist = distance of that wall from the middle of the room, slide = place along the wall."""
import math

from shapely import affinity
from shapely.geometry import Polygon

import check_placing
from check_placing import outline, ray
from common import *  # noqa: F403
from place import Scene, rotation

DIRECTION = {"n": (0, 1), "s": (0, -1), "w": (-1, 0), "e": (1, 0)}
INTO_ROOM = {"w": 0, "e": 180, "n": -90, "s": 90}                 # yaw that turns local +x into the room
SHELL = "wall|keep|hut"
NO_SHADOW = ("wall|slab|roof|carpet|mat_|pillow|hut|keep|door|shadow|chain|lamp_a|portcullis|straw|cooking_fire|light|"
             "torture_tool_b|bowl|cup$")
OWN_HEIGHT = "spr_(mat_[acd]$|carpet_|headq|village_oven|cooking_fire|portcullis|date_fruit_plane)"   # settle() leaves them


class Room(Scene):
    def __init__(self, *a):
        super().__init__(*a)
        self.bases = [0]                                          # heights of the floor and of low platforms
        self.edges, self.flats, self.shades = [], [], []

    def wall(self, name, side, dist, slide=0, sx=1, sink=2.25, lift=0, sz=1):
        """mud_wall / egy_wall_tower5 with the plain upper part of its +y side to the room."""
        d = dist + 1.07
        x, y, yaw = {"n": (slide, d, 180), "s": (slide, -d, 0), "w": (-d, slide, -90), "e": (d, slide, 90)}[side]
        self.prop(name, x, y, -sink * sz + lift, yaw=yaw, s=(sx, 1, sz))

    def floor(self, name, x, y, s=.5):
        """Four slabs that meet at (x, y): paving, lit through the vertices in the middle."""
        for i in (-1, 1):
            for j in (-1, 1): self.prop(name, x + 25 * s * i, y + 25 * s * j, -.125 * s, s=s)

    def layers(self):
        """Mats and carpets that overlap lie clearly above each other (3 cm), or they flicker in the game."""
        self.flats = []
        for o in self.objs:
            if o["type"] or not re.match(check_placing.FLAT, o["name"]): continue
            low = float(self.box(o["name"][4:])[0][2]) * o["scale"][2]
            base = max(b for b in self.bases + [.517] if b < o["pos"][2] + .03)
            q = outline(self.meshes, self.props, o)
            z = base + .008
            for q2, z2, b2, _ in self.flats:
                if b2 == base and q.intersection(q2).area > .001: z = max(z, z2 + .03)
            o["pos"][2] = z - low
            self.flats.append((q, z, base, o))

    def settle(self):
        """Everything that stands somewhere gets its height from what is below it: small things from the highest
        point, furniture from the lowest one, so that every leg reaches the ground."""
        order = sorted((o for o in self.objs if o["type"] in (0, 2) and not re.search(check_placing.SKIP + "|" + check_placing.HUNG + "|sunk", o["name"])
                        and not re.match(OWN_HEIGHT, o["name"])), key=lambda o: o["pos"][2])
        T, own, P = check_placing.load(self.objs, self.meshes, self.props, items())
        ix = {id(o): i for i, o in enumerate(self.objs)}
        for o in order:
            i = ix[id(o)]
            q = P[i]
            lo = T.min(1)
            hi = T.max(1)
            n = (own != i) & (lo[:, :2] < q.max(0)[:2]).all(1) & (hi[:, :2] > q.min(0)[:2]).all(1)
            if not n.any(): continue
            e = q[q[:, 2] < q[:, 2].min() + .02]
            e = e[np.linspace(0, len(e) - 1, min(len(e), 12)).astype(int)]
            zb = q[:, 2].min()
            h = np.array([x[2] + .12 - ray(T[n], x + [0, 0, .12], np.array([0, 0, -1.])) for x in e])
            h = h[h > max(h.max() - .06, zb - .12)]
            if not len(h): continue
            d = (h.max() if np.ptp(q, 0)[:2].max() < .9 and np.ptp(q, 0)[2] < .8 else h.min()) - .002 - zb
            o["pos"][2] += d
            T[own == i] += [0, 0, d]
            P[i] = q + [0, 0, d]

    def ground(self):
        """Shadow circle (long things: square) under everything that stands on the floor or on a low platform."""
        it = items()
        for o in list(self.objs):
            n = o["name"]
            if o["type"] not in (0, 2) or re.search(NO_SHADOW, n): continue
            ks = submeshes(self.meshes, self.props[n][1] if o["type"] == 0 else it[n])
            P = np.concatenate([self.meshes[k]["pos"] for k in ks]) * o["scale"]
            Q = P @ np.array(o["rot"]).reshape(3, 3) + o["pos"]
            lo, hi = Q.min(0), Q.max(0)
            base = next((b for b in self.bases if abs(lo[2] - b) < .07), None)
            if re.search("headquarters_pole", n): base = 0
            if "spear" in n or base is None or max(hi[:2] - lo[:2]) < .16: continue
            low = P[Q[:, 2] < max(lo[2], base) + .6] if not re.search("oven", n) else P
            a, b = low.min(0), low.max(0)
            w = np.array([(a[0] + b[0]) / 2, (a[1] + b[1]) / 2, 0]) @ np.array(o["rot"]).reshape(3, 3) + o["pos"]
            sx, sy = b[0] - a[0], b[1] - a[1]
            k = "circle" if max(sx, sy) < 1.6 * min(sx, sy) else "square"
            self.shadows += 1
            f = 2.9 if max(sx, sy) < .9 else 2.0
            yaw = math.degrees(math.atan2(o["rot"][1], o["rot"][0]))
            self.shade(k, w[0] - self.ox, w[1] - self.oy, base, sx * f, sy * f, yaw)

    def shade(self, kind, x, y, base, sx, sy, yaw=0):
        """Painted shadow just above the highest mat below it; overlapping shadows 4 mm apart."""
        q = affinity.translate(affinity.rotate(Polygon([(-sx / 2, -sy / 2), (sx / 2, -sy / 2), (sx / 2, sy / 2), (-sx / 2, sy / 2)]), yaw, origin=(0, 0)), x + self.ox, y + self.oy)
        z = max([base] + [f[1] for f in self.flats if f[2] == base and f[0].intersects(q)]) + .012
        for q2, z2 in sorted(self.shades, key=lambda t: t[1]):
            if abs(z2 - z) < .004 and q2.intersects(q): z = z2 + .004
        self.shades.append((q, z))
        self.prop(f"shadow_{kind}_2", x, y, z, yaw=yaw, s=(sx, sy, 1))

    def edge(self, side, dist, a, b, w=.9, z=0):
        """Dark strip along the foot of a wall or bench; laid when everything else stands."""
        self.edges.append((side, dist, a, b, w * 1.9, z))

    def finish(self):
        self.layers()
        self.settle()
        for side, dist, a, b, w, z in self.edges:
            x, y = {"n": ((a + b) / 2, dist), "s": ((a + b) / 2, -dist), "w": (-dist, (a + b) / 2), "e": (dist, (a + b) / 2)}[side]
            self.shade("square", x, y, z, *((b - a, w) if side in "ns" else (w, b - a)))
        self.ground()

    def door(self, name, side, dist, slide, front=.23):
        """Single door flat on the wall, its front this far in the room, with mp_gate as frame half in the wall.
        Take a door without sokf_destructible (tavern_door_a, _b, tutorial_door_b), or the player can smash it."""
        yaw = {"s": 0, "e": 90, "n": 180, "w": -90}[side]
        R = np.array(rotation(yaw)).reshape(3, 3)
        lo, hi = self.box(name)
        self.hang(name, side, dist, slide, 2.2)
        o = self.objs[-1]
        o["rot"] = rotation(yaw)
        p = np.array(o["pos"]) + np.array([-(lo[0] + hi[0]) / 2, front - hi[1], 0]) @ R
        o["pos"] = [float(p[0]), float(p[1]), float(-lo[2])]
        w, h = float(hi[0] - lo[0]), float(hi[2] - lo[2])
        self.hang("mp_gate", side, dist, slide, 1.2, off=.09, s=(.192 * w, .62, .5))
        g = self.objs[-1]
        g["rot"] = o["rot"]
        g["pos"][2] = h - .16 - 4.98 * .5

    def shelf(self, side, dist, slide, low=(), high=()):
        """winery_wall_shelf with its posts at the wall. Goods: (kind, name, scale, yaw), laid side by side on the boards."""
        self.hang("winery_wall_shelf", side, dist, slide, 1.6, off=.0)
        o = self.objs[-1]
        o["pos"][2] = 0.0
        R = np.array(o["rot"]).reshape(3, 3)
        W, D0, D1 = 1.34, -.55, -.09
        for z, goods in ((.62, low), (1.36, high)):
            bs = []
            for typ, n, s, yaw in goods:
                ks = submeshes(self.meshes, self.props["spr_" + n][1] if typ == 0 else items()["itm_" + n])
                r_ = np.array(rotation(yaw)).reshape(3, 3)
                Q = np.concatenate([self.meshes[k]["pos"] for k in ks]) * s @ r_
                bs.append((Q.min(0), Q.max(0)))
            tot = sum(b[1][0] - b[0][0] for b in bs)
            gap = (W - tot) / max(len(bs), 1)
            assert gap > -.001, (goods, tot)
            x = -W / 2 + gap / 2
            for (typ, n, s, yaw), (a, b) in zip(goods, bs):
                assert b[1] - a[1] < D1 - D0 + .03 and (z > 1 or b[2] - a[2] < .66), (n, b - a)
                p = np.array([x - a[0], (D0 + D1) / 2 - (a[1] + b[1]) / 2, z - a[2]]) @ R
                self.add(typ, ("spr_" if typ == 0 else "itm_") + n, o["pos"][0] - self.ox + p[0], o["pos"][1] - self.oy + p[1], p[2],
                         yaw=yaw + math.degrees(math.atan2(R[0][1], R[0][0])), s=s)
                x += b[0] - a[0] + gap

    def measure(self):
        """Triangles of the walls, taken once: build the shell before anything is hung on it."""
        if not hasattr(self, "tris"):
            shell = [o for o in self.objs if re.search(SHELL, o["name"])]
            self.tris = check_placing.load(shell, self.meshes, self.props, items())[0]

    def hang(self, name, side, dist, slide, z, typ=0, s=1, off=0, **k):
        """Thing flat on a wall: moved until its back touches the wall found by a ray."""
        self.measure()
        d = DIRECTION[side]
        p = np.array([slide * abs(d[1]) + self.ox + d[0] * (dist - 1), slide * abs(d[0]) + self.oy + d[1] * (dist - 1), z])
        t = ray(self.tris, p, np.array([*d, 0.])) - off
        yaw = {"n": 0, "s": 180, "w": 90, "e": -90}[side]
        self.add(typ, ("spr_" if typ == 0 else "itm_") + name, p[0] + d[0] * t - self.ox, p[1] + d[1] * t - self.oy, z, yaw=yaw, s=s, **k)

    def shield(self, name, side, dist, slide, z): self.hang(name, side, dist, slide, z, 2, pitch=90, off=.06)

    def spears(self, side, dist, slide, n=3, name="bamboo_spear"):
        """Spears leaning on a wall."""
        for i in range(n):
            dx = (i - (n - 1) / 2) * .28
            p = math.radians(80)
            f = dist - 2.95 * math.cos(p) - .02
            x, y, yaw = {"n": (slide + dx, f, 0), "s": (slide + dx, -f, 180), "w": (-f, slide + dx, 90), "e": (f, slide + dx, -90)}[side]
            a = math.radians(yaw)
            x -= math.sin(a) * .95 * math.cos(p)
            y += math.cos(a) * .95 * math.cos(p)
            self.add(2, "itm_" + name, x, y, .95 * math.sin(p) + .005, yaw=yaw, pitch=80)

    def hooked(self, name, side, dist, slide, z, s=.85, k=1.4):
        """Fish on a hook_a: the upper bow of the hook sits in the wall, the lower bow goes through the tail; it follows the slope of the wall."""
        self.hang("hook_a", side, dist, slide, z, off=.088, s=k)
        h = self.objs[-1]
        yaw = INTO_ROOM[side]
        a = math.radians(yaw)
        ax, ay = math.cos(a), math.sin(a)
        h["rot"] = rotation(yaw)
        tail, belly = .455 * s, .10 * s + .012
        px, py, pz = h["pos"][0] + ax * .013 * k, h["pos"][1] + ay * .013 * k, z - .18 * k
        self.hang("hook_a", side, dist, slide, pz - tail - .3 * s)
        w = self.objs.pop()["pos"]      # the wall behind the belly
        out = (w[0] - px) * ax + (w[1] - py) * ay + belly
        t = max(0., math.asin(max(0., out) / (tail + .3 * s)))
        R = np.array(rotation(yaw)).reshape(3, 3).T @ np.array([[math.cos(t), 0, -math.sin(t)], [0, 1, 0], [math.sin(t), 0, math.cos(t)]])
        c = np.array([px, py, pz]) - R @ np.array([0, 0, tail])
        self.add(2, "itm_" + name, c[0] - self.ox, c[1] - self.oy, c[2], s=s, rot=R.T.ravel().tolist())
        print("hooked", name, "leans", round(math.degrees(t), 1))

    def drape(self, name, side, dist, slide, top, w, h, k=.08):
        """carpet_a/_b/_c hanging flat on a wall: made thin (k), leaning with the wall, its cloth 6 mm in front of it, the fold at the top in the wall.
        w and h scale the width (3.14) and the height (2.01 below top)."""
        self.measure()
        d = np.array([*DIRECTION[side], 0], float)
        up = np.array([0, 0, 1.])
        l = np.cross(d, up)
        mid = np.array([self.ox + slide * abs(d[1]), self.oy + slide * abs(d[0]), 0.])
        pts = [(z, ray(self.tris, mid + l * u * 1.57 * w + up * z + d * (dist - 1), d) + dist - 1) for u in (-.97, -.5, 0, .5, .97) for z in np.linspace(top - 2.0 * h, top, 7)]
        z, r = map(np.array, zip(*pts))
        m, b = np.polyfit(z, r, 1)
        b += min(0, (r - m * z - b).min())
        t = math.atan(m)
        Y, Z = d * math.cos(t) - up * math.sin(t), up * math.cos(t) + d * math.sin(t)
        o = mid + up * top + d * (m * top + b) - Y * (.006 - .118 * k)
        self.add(0, "spr_" + name, o[0] - self.ox, o[1] - self.oy, o[2], s=(w, k, h), rot=np.concatenate([np.cross(Y, Z), Y, Z]).tolist())
        print("drape", name, side, "lean %.1f deg, wall uneven by %.3f" % (math.degrees(t), np.ptp(r - m * z)))

    def mat(self, kind, x, y, yaw=0, s=1, layer=0, z=0): self.on("mat_" + kind, x, y, z + .004 + .008 * layer, yaw, (s, s, 1))

    def on(self, name, x, y, z, yaw=0, s=1, **k):
        self.stand(name, x, y, z, yaw=yaw, s=s, **k)

    def item(self, name, x, y, z, yaw=0, s=1, **k):
        """Item (trade goods, weapons, food) standing with its lowest point at height z."""
        low = min(float(self.meshes[k]["pos"][:, 2].min()) for k in submeshes(self.meshes, items()["itm_" + name]))
        self.add(2, "itm_" + name, x, y, z - low * s, yaw=yaw, s=s, **k)

    def bench(self, wall, side, dist, a, b, h=.5):
        """Clay bench from a to b: a wall without merlons, sunk until h is left; its front is dist from the middle."""
        n = max(1, math.ceil((b - a) / 5.6))
        w = (b - a) / n
        for i in range(n):
            self.wall(wall, side, dist, a + w * (i + .5), w / 4.76, sink=6.92 - h)

    def lamp(self, side, dist, slide, z=2.4, s=.7, off=.75):
        """Oil lamp on the wall with a light at its flame."""
        yaw = INTO_ROOM[side]
        a = math.radians(yaw)
        self.hang("lamp_a", side, dist, slide, z)
        o = self.objs[-1]
        o["rot"] = rotation(yaw)
        x, y = o["pos"][0] - self.ox, o["pos"][1] - self.oy
        self.prop("light", x + off * math.cos(a), y + off * math.sin(a), z + .15, s=s)

    def seat(self, n, x, y, z, tx, ty):
        """Entry point of a guest who really sits there: z about .59 on a .5 m bench, .62 on a stool, .35 on a cushion."""
        self.look(n, x, y, tx, ty)
        self.objs[-1]["pos"][2] = z
