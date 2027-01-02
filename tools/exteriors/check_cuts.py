"""Find loose things of an exterior scene that cut into other props, or do not lie level on the ground.

    python check_cuts.py <scene id or .sco> [--code <scene id or 0x...>] [--near x,y,radius] [--depth .02]

CUTS   a jar, carpet, bench, rack, stand, brazier, door or item whose triangles cross those of another prop, with the
       size of the crossing; things that only touch (less than --depth in every direction but one) are left out;
SLOPE  the ground or floor below such a thing is not level, so that one side hangs in the air, or it covers its foot.
Things that are meant to go into others (a bench into its wall) are printed too: look at each line. Needs numpy."""
import argparse
import re

import numpy as np

from exterior import terrain_code
from common import cache, items, props, read_sco, scene_path, submeshes, world
from terraingen import Terrain

LOOSE = r"^(x_amph|amph|jug|jar|carpet|mat_|pillow|bench|chair|table|basket|box|chest|barrel|sack|weapon_|archery|stand_cloth|" \
        r"brazier|market_|village_stand|wood_heap|smithy|castle_f_sally_door|well_|feeding|cart|awning)"
HELPERS = r"limiter|barrier|shadow_|light_|glow|snd|sound|particle"


def crossing(a, b):
    """Points where the edges of the triangles a go through the triangles b."""
    out = []
    for t in a:
        for i in range(3):
            o, d = t[i], t[(i + 1) % 3] - t[i]
            u, v = b[:, 1] - b[:, 0], b[:, 2] - b[:, 0]
            h = np.cross(d, v)
            k = (u * h).sum(1)
            ok = abs(k) > 1e-12
            f = 1 / np.where(ok, k, 1)
            s = o - b[:, 0]
            p, q = f * (s * h).sum(1), np.cross(s, u)
            r, w = f * (q @ d), f * (v * q).sum(1)
            for x in w[ok & (p >= 0) & (r >= 0) & (p + r <= 1) & (w >= 0) & (w <= 1)]:
                out.append(o + d * x)
    return out


def under(b, p):
    """Height of the highest triangle of b that is not more than 6 cm above the point."""
    b = b[(b[:, :, :2].min(1) <= p[:2]).all(1) & (b[:, :, :2].max(1) >= p[:2]).all(1)]
    u, v, w = b[:, 1] - b[:, 0], b[:, 2] - b[:, 0], p - b[:, 0]
    k = u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]
    ok = abs(k) > 1e-9
    f = 1 / np.where(ok, k, 1)
    q, r = f * (w[:, 0] * v[:, 1] - w[:, 1] * v[:, 0]), f * (u[:, 0] * w[:, 1] - u[:, 1] * w[:, 0])
    z = (b[:, 0, 2] + q * u[:, 2] + r * v[:, 2])[ok & (q >= 0) & (r >= 0) & (q + r <= 1)]
    return max(z[z <= p[2] + .06], default=-99.)


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("scene")
    a.add_argument("--code")
    a.add_argument("--near")
    a.add_argument("--depth", type=float, default=.02)
    a = a.parse_args()
    path = scene_path(a.scene)
    with open(path, "rb") as f:
        _, objs, tail = read_sco(f.read())
    terrain = Terrain(terrain_code(path, a.code))
    terrain.apply_sco(path)
    meshes, _ = cache()
    table, goods, things = props(), items(), []
    for o in objs:
        if o["type"] not in (0, 2) or re.search(HELPERS, o["name"]):
            continue
        if a.near:
            x, y, r = map(float, a.near.split(","))
            if np.hypot(o["pos"][0] - x, o["pos"][1] - y) > r:
                continue
        mesh = table[o["name"]][1] if o["type"] == 0 else goods.get(o["name"], "")
        t = [meshes[k]["pos"][meshes[k]["tri"]].reshape(-1, 3) for k in submeshes(meshes, mesh) if len(meshes[k]["tri"])]
        if not t:
            continue
        t = world(o, np.concatenate(t)).reshape(-1, 3, 3)
        loose = o["type"] == 2 or re.match(LOOSE, o["name"][4:])
        things.append((o, t, loose))
    for i, (o, t, loose) in enumerate(things):
        if not loose:
            continue
        name = f"{o['name'][4:]} ({o['pos'][0]:.1f}, {o['pos'][1]:.1f}, {o['pos'][2]:.2f})"
        for j, (q, w, l2) in enumerate(things):
            low, high = np.maximum(t.min((0, 1)), w.min((0, 1))), np.minimum(t.max((0, 1)), w.max((0, 1)))
            if i == j or (l2 and j < i) or (low > high).any():
                continue
            x, y = (k[(k.min(1) <= high).all(1) & (k.max(1) >= low).all(1)] for k in (t, w))      # triangles in the common box
            c = np.array(crossing(x, y) + crossing(y, x))
            if len(c) and np.sort(np.ptp(c, 0))[1] > a.depth:
                print(f"CUTS   {name} and {q['name'][4:]}: {np.round(np.ptp(c, 0), 2).tolist()} m, z {c[:, 2].min():.2f} to {c[:, 2].max():.2f}")
        p = t.reshape(-1, 3)
        foot = p[p[:, 2] < p[:, 2].min() + .1]
        ground = terrain.height(foot[:, 0], foot[:, 1])
        below = np.array([max([g] + [under(w, f) for q, w, _ in things if q is not o]) for f, g in zip(foot, ground)])
        if ground.max() - foot[:, 2].min() > .12 or (np.ptp(below) > .06 and foot[:, 2].min() - below.min() > .06):
            print(f"SLOPE  {name}: foot {foot[:, 2].min():.2f}, floor below it {below.min():.2f} to {below.max():.2f}")


if __name__ == "__main__":
    main()
