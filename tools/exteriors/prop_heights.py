"""How high props stand over the ground in the hand-made scenes.

    python prop_heights.py <prop name> ...            median height, range, usual scale and scenes of each prop
    python prop_heights.py --check <scene id or .sco> [--code <scene id or 0x...>]   compare every prop of a scene with it

A bounding box does not tell the right height: many houses have a deep base that belongs into the ground, and stands have
their origin 1.5 m above it. Looks at up to --scenes 6 scenes per prop. Needs numpy; runs on all processors."""
import argparse
import collections
import glob
import os
import re
from multiprocessing import Pool

import numpy as np

from exterior import terrain_code
from common import M, read_sco, scene_path
from aimesh_common import SF_GENERATE
from terraingen import Terrain

SKIP = r"limiter|barrier|light|sound|cliff|rock|siege|ladder|desert_field"


def codes():
    out = {}
    with open(os.path.join(M, "scenes.txt"), encoding="latin-1") as f:
        for line in f:
            m = re.match(r"scn_(\S+) \S+ (\d+) .*? (0x[0-9a-fA-F]{40,})", line)
            if m and int(m[2]) & SF_GENERATE:
                out[m[1]] = m[3]
    return out


def measure(job):
    """[(prop, scene, height over the ground, z scale)] of a scene; [] when it cannot be read."""
    path, code, wanted = job
    scene = os.path.basename(path)[4:-4]
    try:
        terrain = Terrain(code)
        terrain.apply_sco(path)
        with open(path, "rb") as f:
            objs = read_sco(f.read())[1]
    except (Exception, SystemExit):
        return []
    n = terrain.nf[0] * float(terrain.detail), terrain.nf[1] * float(terrain.detail)
    return [(o["name"], scene, o["pos"][2] - float(terrain.height(*o["pos"][:2])), o["scale"][2]) for o in objs
            if o["type"] == 0 and o["name"] in wanted and 0 < o["pos"][0] < n[0] and 0 < o["pos"][1] < n[1]
            and o["rot"][8] > .98]


def survey(names, limit, skip=()):
    jobs, seen, known = [], collections.Counter(), codes()
    for path in sorted(glob.glob(os.path.join(M, "SceneObj", "scn_*.sco"))):
        scene = os.path.basename(path)[4:-4]
        if scene not in known or scene in skip:
            continue
        with open(path, "rb") as f:
            data = f.read()
        here = {n for n in names if seen[n] < limit and n.encode() in data}
        if here:
            jobs.append((path, known[scene], here))
            seen.update(here)
    res = collections.defaultdict(list)
    with Pool() as pool:
        for rows in pool.imap_unordered(measure, jobs, 4):
            for name, *row in rows:
                res[name].append(row)
    return res


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("names", nargs="*")
    a.add_argument("--check")
    a.add_argument("--code")
    a.add_argument("--scenes", type=int, default=6)
    a = a.parse_args()
    if not a.check:
        names = {"spr_" + n.removeprefix("spr_") for n in a.names}
        res = survey(names, a.scenes)
        for n in sorted(names):
            r = res.get(n)
            if not r:
                print(f"{n[4:]:32s} not used on terrain")
                continue
            h = np.array([x[1] for x in r])
            print(f"{n[4:]:32s} median {np.median(h):6.2f}  middle half {np.percentile(h, 25):6.2f} to {np.percentile(h, 75):6.2f}"
                  f"  scale {np.median([x[2] for x in r]):.2f}  {len(r)} in {', '.join(sorted({x[0] for x in r})[:4])}")
        return
    path = scene_path(a.check)
    scene = os.path.basename(path)[4:-4]
    code = terrain_code(path, a.code)
    with open(path, "rb") as f:
        names = {o["name"] for o in read_sco(f.read())[1] if o["type"] == 0 and not re.search(SKIP, o["name"])}
    mine = collections.defaultdict(list)
    for name, _, h, s in measure((path, code, names)):
        mine[name].append((h, s))
    res = survey(names, a.scenes, {scene})
    for n in sorted(mine):
        r = [x for x in res.get(n, []) if .8 < x[2] < 1.25]
        if len(r) < 3:
            continue
        low, mid, high = np.percentile([x[1] for x in r], (20, 50, 80))
        deep = re.search(r"wall|tower|stair|keep|gate", n) is not None      # sunk on purpose
        bad = [h for h, s in mine[n] if .8 < s < 1.25 and (h > high + .4 or (h < low - .4 and not deep))]
        if bad:
            print(f"<<< {n[4:]:32s} {', '.join(f'{h:.2f}' for h in bad[:6])} over the ground, elsewhere {mid:.2f} "
                  f"({low:.2f} to {high:.2f}, {len(r)} props)")


if __name__ == "__main__":
    main()
