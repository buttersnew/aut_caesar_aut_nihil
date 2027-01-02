"""Check the siege setup of a castle or town scene: entry points, room for the rows of troops, siege walls, boxes under the
ladders, and which ladder each group of attackers takes.

    python tools/exteriors/check_siege.py <scene id or .sco> [--code <scene id or 0x...>] [--row 11] [--png plan.png]

Routes: soldiers take the way with the fewest AI mesh faces (experience of the user, not measured in the engine). Every
group (entries 20-23) goes to every group of defenders (16-19) over every ladder; its own ladder is the one with the shortest
way to the nearest defenders. "own 21, next 34" = faces over its own ladder and over the best other one. Two groups with the
same ladder are an error; OTHER LADDER (some defenders are nearer over another ladder) is a note.
Rows: troops appear beside each other to the right of the entry, --row men in a row 1.1 m apart, the next row 1.8 m behind.
Places without AI mesh are counted. Numbers of troops as in the mission castle_attack_walls_ladder."""
import argparse
import collections
import math
import struct
import sys

import numpy as np

from exterior import objects, terrain_code, turn
from common import scene_path
from sco_aimesh import read_ai
from terraingen import Terrain

DEFENDERS, ATTACKERS, RESERVES = (16, 17, 18, 19), (20, 21, 22, 23), (24, 25, 26, 27)
WALL_ARCHERS, FIELD_ARCHERS = tuple(range(40, 48)), (60, 61, 62, 63)
TROOPS = {**dict.fromkeys(DEFENDERS + RESERVES, 11), **dict.fromkeys(ATTACKERS, 12), **dict.fromkeys(WALL_ARCHERS, 3)}


class Mesh:
    def __init__(self, tail):
        verts, _, faces, _ = read_ai(tail)
        self.v = np.array(verts, float)
        self.f = [list(f[0]) for f in faces]
        self.lo = np.array([self.v[f][:, :2].min(0) for f in self.f])
        self.hi = np.array([self.v[f][:, :2].max(0) for f in self.f])
        sides = collections.defaultdict(list)
        for k, f in enumerate(self.f):
            for a, b in zip(f, f[1:] + f[:1]):
                sides[min(a, b), max(a, b)].append(k)
        self.next = collections.defaultdict(set)
        for ks in sides.values():
            for k in ks:
                self.next[k].update(j for j in ks if j != k)

    def face(self, p, reach=1.2):
        """The face at a point (None: no AI mesh there)."""
        best = None
        for k in np.flatnonzero((self.lo <= p[:2]).all(1) & (self.hi >= p[:2]).all(1)):
            q = self.v[self.f[k]]
            d = np.roll(q, -1, 0) - q
            side = d[:, 0] * (p[1] - q[:, 1]) - d[:, 1] * (p[0] - q[:, 0])
            if (side >= -1e-6).all() or (side <= 1e-6).all():
                off = abs(q[:, 2].mean() - .25 - p[2])
                if off < max(reach, np.ptp(q[:, 2])) and (best is None or off < best[0]):
                    best = off, int(k)
        return best and best[1]

    def nearest(self, p):
        """The face at a point or the nearest one at its height."""
        k = self.face(p)
        if k is None:
            c = [np.append(self.v[f].mean(0)[:2], self.v[f][:, 2].mean() - .25) for f in self.f]
            k = int(np.argmin([math.dist(p[:2], q[:2]) + 5 * abs(p[2] - q[2]) for q in c]))
        return k

    def ways(self, start, closed=()):
        """Number of faces from a face to all others, and the face before each."""
        dist, before, queue = {start: 0}, {}, collections.deque([start])
        while queue:
            k = queue.popleft()
            for j in self.next[k]:
                if j not in dist and j not in closed:
                    dist[j], before[j] = dist[k] + 1, k
                    queue.append(j)
        return dist, before


def heading(o):
    return math.degrees(math.atan2(-o["rot"][3], o["rot"][4]))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("scene")
    p.add_argument("--code")
    p.add_argument("--row", type=int, default=11)
    p.add_argument("--png")
    a = p.parse_args()
    path = scene_path(a.scene)
    _, objs, tail = objects(path)
    terrain = Terrain(terrain_code(path, a.code))
    terrain.apply_sco(path)
    mesh, bad = Mesh(tail), 0
    entry = {struct.unpack("<II", o["mid"])[0]: o for o in objs if o["type"] == 1}

    def ground(o):
        x, y, z = o["pos"]
        return np.array([x, y, max(z, float(terrain.height(x, y)))])

    for no in DEFENDERS + ATTACKERS + RESERVES + WALL_ARCHERS + FIELD_ARCHERS:
        if no not in entry:
            print(f"<<< NO ENTRY  {no}")
            bad += 1
    print("room for the rows (men without AI mesh below them)")
    for no, men in TROOPS.items():
        if no in entry:
            o, off = entry[no], []
            for i in range(men):
                dx, dy = turn(1.1 * (i % a.row), -1.8 * (i // a.row), heading(o))
                x, y = o["pos"][0] + dx, o["pos"][1] + dy
                high = o["pos"][2] - float(terrain.height(*o["pos"][:2])) > 1
                if mesh.face((x, y, o["pos"][2] if high else float(terrain.height(x, y)))) is None:
                    off.append(i + 1)
            if off:
                print(f"<<< ROW       entry {no}: {len(off)} of {men}, man {', '.join(map(str, off))}")

    ladders = [o for o in objs if o["type"] == 0 and "siege_ladder" in o["name"]]
    names = {}                                    # ladder -> its faces
    for n, o in enumerate(ladders):
        d = np.array(o["rot"][6:8])
        foot, d = np.array(o["pos"][:2]), d / np.linalg.norm(d)
        names[n] = {k for k, f in enumerate(mesh.f) if np.ptp(mesh.v[f][:, 2]) > 4
                    and abs(np.cross(np.append(d, 0), np.append(mesh.v[f].mean(0)[:2] - foot, 0))[2]) < 1.2
                    and -1 < d @ (mesh.v[f].mean(0)[:2] - foot) < 12}
        boxes = [q for q in objs if q["type"] == 0 and "box" in q["name"] and "barrier" not in q["name"]
                 and 6 < d @ (np.array(q["pos"][:2]) - foot) < 13 and math.dist(q["pos"][:2], foot + 9.4 * d) < 2]
        print(f"ladder at ({o['pos'][0]:.1f}, {o['pos'][1]:.1f}): {len(names[n])} steep AI faces, {len(boxes)} boxes under its top")
        if not names[n]:
            print("<<< LADDER    without AI mesh")
            bad += 1
    print("ways of the attackers, in AI mesh faces")
    own, ways = {}, {}                            # group -> its ladder; (group, defenders) -> {ladder: faces}
    for g, no in enumerate(ATTACKERS):
        if no in entry and ladders:
            start = mesh.nearest(ground(entry[no]))
            for n in names:
                dist = mesh.ways(start, set().union(*(names[m] for m in names if m != n)))[0]
                for target in DEFENDERS:
                    if target in entry:
                        ways.setdefault((g, target), {})[n] = dist.get(mesh.nearest(entry[target]["pos"]), 999)
            own[g] = min((d, n) for (h, _), way in ways.items() if h == g for n, d in way.items())[1]
            row = []
            for target in DEFENDERS:
                if target in entry:
                    way = ways[g, target]
                    other = min((d for n, d in way.items() if n != own[g]), default=999)
                    row.append(f"{target}: own {way[own[g]]}, next {other}" + (" OTHER LADDER" if other <= way[own[g]] else ""))
            foot = ladders[own[g]]["pos"]
            print(f"   {no} over the ladder at ({foot[0]:.0f}, {foot[1]:.0f}), {math.dist(entry[no]['pos'][:2], foot[:2]):.0f} m away   "
                  + "   ".join(row))
    if len(set(own.values())) < min(len(own), len(ladders)):
        print("<<< LADDER    two groups of attackers take the same ladder")
        bad += 1
    print("ways of the reserves to their place on the wall, in AI mesh faces")
    for no, target in zip(RESERVES, DEFENDERS):
        if no in entry and target in entry:
            print(f"   {no} to {target}: {mesh.ways(mesh.nearest(ground(entry[no])))[0].get(mesh.nearest(entry[target]['pos']), 'NO WAY')}")
    print("attackers' archers: siege walls in front, ways from the attackers' entries")
    for no in FIELD_ARCHERS:
        if no in entry:
            o = entry[no]
            fx, fy = turn(0, 1, heading(o))
            n = sum(1 for q in objs if q["type"] == 0 and "siege_wall" in q["name"] and math.dist(q["pos"][:2], o["pos"][:2]) < 14
                    and 0 < (q["pos"][0] - o["pos"][0]) * fx + (q["pos"][1] - o["pos"][1]) * fy < 5)
            goal = mesh.nearest(ground(o))
            ways = [mesh.ways(mesh.nearest(ground(entry[s])))[0].get(goal, "NO WAY") for s in ATTACKERS if s in entry]
            print(f"   {no}: {n} siege walls, {', '.join(map(str, ways))} faces" + ("" if n else "   <<< NO SIEGE WALL"))
            bad += not n
    if a.png:
        draw(a.png, mesh, entry, ladders, names, own, objs, ground)
    print("RESULT:", "OK" if not bad else f"{bad} problems")
    return 1 if bad else 0


def draw(path, mesh, entry, ladders, names, own, objs, ground):
    """Plan with AI mesh, entry points with their rows, and the way of every group to the defenders nearest to its ladder."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.collections import PolyCollection
    fig, ax = plt.subplots(figsize=(13, 13))
    ax.add_collection(PolyCollection([mesh.v[f][:, :2] for f in mesh.f], array=[mesh.v[f][:, 2].mean() for f in mesh.f],
                                     cmap="YlOrBr", edgecolors="0.45", linewidths=.35, alpha=.55))
    colors = ("tab:red", "tab:blue", "tab:green", "tab:purple")
    groups = {}
    for nos in (DEFENDERS, ATTACKERS, RESERVES, FIELD_ARCHERS):
        groups.update(zip(nos, colors))
    for no in TROOPS.keys() | set(FIELD_ARCHERS):
        if no in entry:
            o, c = entry[no], groups.get(no, "k")
            dx, dy = turn(1.1 * (min(TROOPS.get(no, 1), 11) - 1), 0, heading(o))
            fx, fy = turn(0, 4, heading(o))
            x, y = o["pos"][:2]
            ax.plot([x, x + dx], [y, y + dy], c=c, lw=3)
            ax.plot([x, x + fx], [y, y + fy], c=c, lw=1.2)
            ax.annotate(str(no), (x, y), color=c, fontsize=10, weight="bold", xytext=(3, 3), textcoords="offset points")
    for o in objs:
        if o["type"] == 0 and "siege_wall" in o["name"]:
            dx, dy = turn(2, 0, heading(o))
            ax.plot([o["pos"][0] - dx, o["pos"][0] + dx], [o["pos"][1] - dy, o["pos"][1] + dy], "k", lw=4)
    for g, c in enumerate(colors):
        if ATTACKERS[g] in entry and g in own:
            foot = ladders[own[g]]["pos"]
            goal = mesh.nearest(min((entry[n]["pos"] for n in DEFENDERS if n in entry), key=lambda q: math.dist(q[:2], foot[:2])))
            _, before = mesh.ways(mesh.nearest(ground(entry[ATTACKERS[g]])))
            way = [goal]
            while way[-1] in before:
                way.append(before[way[-1]])
            pts = np.array([mesh.v[mesh.f[k]].mean(0)[:2] for k in way])
            ax.plot(*pts.T, c=c, lw=1.6, ls="--")
    for o in ladders:
        ax.plot(*o["pos"][:2], "k^", ms=8)
    pts = np.array([o["pos"][:2] for o in entry.values()])
    ax.set_xlim(pts[:, 0].min() - 25, pts[:, 0].max() + 25)
    ax.set_ylim(pts[:, 1].min() - 25, pts[:, 1].max() + 25)
    ax.set_aspect("equal")
    fig.savefig(path, dpi=90, bbox_inches="tight")


if __name__ == "__main__":
    sys.exit(main())
