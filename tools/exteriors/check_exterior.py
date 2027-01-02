"""Check an exterior scene file against the user's rules.

    python check_exterior.py <scene id or .sco> [--code <scene id or 0x...>] [--gap 1.6]

Prints, with <<< in front of problems to look at:
  unknown props;
  FLOATS       no part touches the ground, a wall or another prop;
  END FLOATS   one end of a stair, fence or railing hangs in the air (foot of a stair, rail without a post);
  FIELD        the edge of a date field looks out of the ground;
  STAND        market or weapon stand without a barrier cube inside;
  IN THE OPEN  box, bench, jar, sack or cart that is not beside a wall or building;
  NARROW GAP   less than --gap metres between two walls or buildings;
  ENTRY        entry point without AI mesh at its height (or no AI mesh at all).
Not every line is a mistake: chains hang, a waggon may stand in a street. --code: the scene id (or terrain code)
when the file is not named scn_<id>.sco. Needs numpy, shapely and scipy."""
import argparse
import collections
import re

import numpy as np
from shapely import STRtree
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import polygonize, unary_union

from exterior import terrain_code
from common import cache, numbers, props, read_sco, scene_path, submeshes, world
from sco_aimesh import read_ai
from terraingen import Terrain

HELPERS = r"limiter|barrier|shadow_|light_|glow|snd|sound|particle"
LONG = r"stair|fence|railing"
STANDS = r"market_stand|weapon_stand|village_stand|wooden_stand"
CLUTTER = r"^(box|bench|basket|barrel|x_amphora|amphora|jug|jar|mill_flour|sack|cart|chest|crate|bucket|table|chair)"


class Props:
    """The visible props of a scene as triangles in world coordinates."""

    def __init__(self, objs, terrain):
        meshes, _ = cache()
        table = props()
        self.unknown = sorted({o["name"] for o in objs if o["type"] == 0 and o["name"] not in table})
        self.list, self.missing = [], set()
        for o in objs:
            if o["type"] != 0 or o["name"] not in table or re.search(HELPERS, o["name"]):
                continue
            tris = [meshes[k]["pos"][meshes[k]["tri"]].reshape(-1, 3) for k in submeshes(meshes, table[o["name"]][1])
                    if len(meshes[k]["tri"])]
            if not tris:
                self.missing.add(o["name"])
                continue
            local = np.concatenate(tris)
            t = world(o, local).reshape(-1, 3, 3)
            over = t.reshape(-1, 3)[:, 2] - terrain.height(t[..., 0].ravel(), t[..., 1].ravel())
            self.list.append(dict(o=o, name=o["name"][4:], local=local, tris=t, over=over, lo=t.min((0, 1)), hi=t.max((0, 1))))

    def touches(self, p, lo, hi, eps=.06):
        """Other props with a triangle at the box lo..hi."""
        lo, hi = lo - eps, hi + eps
        for q in self.list:
            if q is not p and (q["lo"] < hi).all() and (q["hi"] > lo).all():
                if ((q["tris"].min(1) < hi) & (q["tris"].max(1) > lo)).all(1).any():
                    return q["name"]
        return None


def at(o):
    return "(%.1f, %.1f, %.1f)" % tuple(o["pos"])


def report(kind, p, text):
    print(f"<<< {kind:11s} {p['name']:28s} {at(p['o'])} {text}")


def floating(P):
    on_props = collections.Counter()
    for p in P.list:
        low = p["over"].min()
        if low > .06:
            on = P.touches(p, p["lo"], p["hi"])
            if on is None:
                report("FLOATS", p, f"{low:.2f} m above the ground, touches nothing")
            else:
                on_props[p["name"], on] += 1
        elif re.search(LONG, p["name"]):
            axis = 1 if "stair" in p["name"] else int(np.ptp(p["local"][:, 1]) > np.ptp(p["local"][:, 0]))
            c = p["local"][:, axis]
            size = np.ptp(c) * p["o"]["scale"][axis]
            for name, m in (("low", c < c.min() + .12 * np.ptp(c)), ("high", c > c.max() - .12 * np.ptp(c))):
                pts = p["tris"].reshape(-1, 3)[m]
                gap = p["over"][m].min()
                if gap > .06 and size > 1 and P.touches(p, pts.min(0), pts.max(0)) is None:
                    report("END FLOATS", p, f"its end at ({pts[:, 0].mean():.1f}, {pts[:, 1].mean():.1f}) is {gap:.2f} m above the ground")
    print("standing or hanging on other props:", ", ".join(f"{a} on {b} x{n}" for (a, b), n in on_props.items()) or "none")


def fields(P):
    for p in P.list:
        if p["name"] == "desert_field":
            edge = (abs(p["local"][:, :2]) > 5.0).any(1)
            out = (p["over"][edge] > .02).mean()
            if out:
                report("FIELD", p, f"{out * 100:.0f} % of its edge is above the ground: larger scale, or a deeper pit")


def stands(P, objs):
    cubes = [o["pos"] for o in objs if o["type"] == 0 and "barrier" in o["name"]]
    for p in P.list:
        if re.search(STANDS, p["name"]) and not any(np.hypot(c[0] - p["o"]["pos"][0], c[1] - p["o"]["pos"][1]) < 1.5 for c in cubes):
            report("STAND", p, "no barrier cube inside: soldiers get stuck")


def outline(p, over):
    """Ground plan of a prop at a height above its place, closed outlines filled."""
    z = np.median(p["tris"].reshape(-1, 3)[:, 2] - p["over"]) + over
    t = p["tris"][(p["tris"][:, :, 2].min(1) < z) & (p["tris"][:, :, 2].max(1) > z)]
    lines = []
    for q in t:
        c = [q[i] + (q[(i + 1) % 3] - q[i]) * (z - q[i][2]) / (q[(i + 1) % 3][2] - q[i][2])
             for i in range(3) if (q[i][2] - z) * (q[(i + 1) % 3][2] - z) < 0]
        if len(c) == 2:
            lines.append(LineString([np.round(c[0][:2], 3), np.round(c[1][:2], 3)]))
    if not lines:
        return None
    net = unary_union(lines)
    return unary_union([net.buffer(.03), *(Polygon(g.exterior) for g in polygonize(net))])


def buildings(P):
    return [(p, g) for p in P.list if np.ptp(p["tris"][..., 2]) > 2.3 and max(p["hi"][:2] - p["lo"][:2]) > 2.5
            and not re.search(r"cliff|rock|ladder|awning|tree|" + STANDS, p["name"]) and (g := outline(p, 1.2)) is not None]


def in_the_open(P, solid):
    tree = STRtree([g for _, g in solid])
    for p in P.list:
        if re.search(CLUTTER, p["name"]):
            c = Point(p["o"]["pos"][:2])
            near = tree.nearest(c)
            d = solid[near][1].distance(c) if near is not None else 99
            if d > 2.5:
                report("IN THE OPEN", p, f"{d:.1f} m from the next wall or building")


def narrow(solid, gap):
    plan = unary_union([g for _, g in solid])
    closed = plan.buffer(gap / 2, join_style=2).buffer(-gap / 2, join_style=2).difference(plan.buffer(.02))
    for g in getattr(closed, "geoms", [closed]):
        core = g.buffer(-.08)
        if core.area > .4:
            near = sorted({p["name"] for p, q in solid if q.distance(g) < .1})
            if len(near) > 1 or sum(q.distance(g) < .1 for _, q in solid) > 1:
                x, y = g.representative_point().coords[0]
                print(f"<<< NARROW GAP  at ({x:.1f}, {y:.1f}), {g.area:.1f} m2 between {', '.join(near)}")


def entries(objs, tail):
    verts, _, faces, _ = read_ai(tail)
    if not faces:
        return print("<<< ENTRY       the scene has no AI mesh")
    polys = [Polygon([verts[i][:2] for i in f[0]]) for f in faces]
    tree = STRtree(polys)
    used = []
    for o in objs:
        if o["type"] == 1:
            c, n = Point(o["pos"][:2]), numbers(o)[0]
            used.append(n)
            zs = []
            for k in tree.query(c):
                if polys[k].covers(c):
                    p = np.array([verts[i] for i in faces[k][0]])
                    a = np.c_[p[:, :2], np.ones(len(p))]
                    zs.append(float(np.linalg.lstsq(a, p[:, 2], rcond=None)[0] @ [c.x, c.y, 1]) - .25)
            if not any(abs(z - o["pos"][2]) < 1 for z in zs):
                print(f"<<< ENTRY       {n} {at(o)}: no AI mesh here" + (f" (only at {np.round(zs, 1).tolist()})" if zs else ""))
    double = sorted({n for n in used if used.count(n) > 1})
    print("entry points:", *sorted(used), *(["; <<< used twice:", *double] if double else []))


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("scene")
    a.add_argument("--code")
    a.add_argument("--gap", type=float, default=1.6)
    a = a.parse_args()
    path = scene_path(a.scene)
    terrain = Terrain(terrain_code(path, a.code))
    terrain.apply_sco(path)
    with open(path, "rb") as f:
        _, objs, tail = read_sco(f.read())
    P = Props(objs, terrain)
    print("unknown props:", ", ".join(P.unknown) or "none", "| without mesh:", ", ".join(sorted(P.missing)) or "none")
    floating(P)
    fields(P)
    stands(P, objs)
    solid = buildings(P)
    in_the_open(P, solid)
    narrow(solid, a.gap)
    entries(objs, tail)


if __name__ == "__main__":
    main()
