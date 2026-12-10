"""Terrain around map positions, from the module's map.txt: where the sea or a river is, how far, how low.

    python mapinfo.py <module>/map.txt <x> <y> [<x> <y> ...]

Per position: ground height, nearest shore vertex (distance, height, bearing), and for every 30-degree
sector the distance to the nearest water (sea, type 0) and river (type 8) vertex.
Bearings are degrees counter-clockwise from +x (east): 0 = east, 90 = north, 180 = west, 270 = south.
map.txt: vertex count, "x y z" lines (z = height; x and y as in module_parties.py), face count,
"terrain flags 3 v0 v1 v2" lines."""
import math
import sys
import numpy as np

SEA, RIVER = 0, 8


def load(path):
    lines = open(path).read().split("\n")
    nv = int(lines[0])
    V = np.array([[float(x) for x in lines[1 + i].split()] for i in range(nv)])
    nf = int(lines[1 + nv])
    rows = [lines[2 + nv + i].split() for i in range(nf)]
    F = np.array([[int(x) for x in r[3:6]] for r in rows])
    T = np.array([int(r[0]) for r in rows])
    return V, F, T


def bearing(dx, dy):
    return math.degrees(math.atan2(dy, dx)) % 360


def report(V, F, T, x, y):
    d_all = np.hypot(V[:, 0] - x, V[:, 1] - y)
    ground = V[np.argsort(d_all)[:3], 2].mean()
    sea_v = np.unique(F[T == SEA].ravel())
    river_v = np.unique(F[T == RIVER].ravel())
    land_v = np.unique(F[(T != SEA) & (T != RIVER)].ravel())
    shore = np.intersect1d(sea_v, land_v)
    print(f"({x}, {y})  ground z {ground:.2f}")
    if len(shore):
        S = V[shore]; ds = np.hypot(S[:, 0] - x, S[:, 1] - y); k = np.argsort(ds)[:6]
        print(f"  shore: {ds[k[0]]:.2f} away, z {S[k[0], 2]:.2f} ({S[k[0], 2] - ground:+.2f} vs ground), "
              f"bearing {bearing((S[k, 0] - x).mean(), (S[k, 1] - y).mean()):.0f}")
    for name, idx in (("sea", sea_v), ("river", river_v)):
        W = V[idx]; d = np.hypot(W[:, 0] - x, W[:, 1] - y); a = np.degrees(np.arctan2(W[:, 1] - y, W[:, 0] - x)) % 360
        cells = []
        for s in range(0, 360, 30):
            m = ((a - s + 15) % 360) < 30
            cells.append(f"{s:3d}:{d[m].min():5.1f}" if m.any() else f"{s:3d}:  -  ")
        print(f"  {name:5s} by bearing: " + "  ".join(cells))


if __name__ == "__main__":
    V, F, T = load(sys.argv[1])
    xs = [float(v) for v in sys.argv[2:]]
    for i in range(0, len(xs) - 1, 2):
        report(V, F, T, xs[i], xs[i + 1])
