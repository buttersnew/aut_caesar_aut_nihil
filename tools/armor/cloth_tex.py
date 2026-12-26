"""Other colours for the legate's tunic and the cloaks of the mod. Woven borders, belts, brooches and gold hems keep their colour.

    python cloth_tex.py <Textures folder with the source pictures> <out folder>

Writes acan_tunic_<colour>.dds (layout of legatus_legionis_west1_tunic) and acan_cape_<colour>.dds (layout of cape_diffuse).
"""
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from PIL import Image

import pteruges_tex as T

TUNICS = dict(red=(126, 34, 28), blue=(58, 78, 112), green=(84, 94, 54))
CAPES = dict(white=(196, 186, 164), purple=(84, 28, 74), ochre=(146, 102, 44))


BORDERS = ((31, 62, 485, 775), (640, 663, 486, 800), (675, 1010, 348, 371), (690, 1024, 752, 775))      # x, y of the woven borders


def tunic(folder, rgb):
    a = np.asarray(Image.open(os.path.join(folder, "legatus_legionis_west1_tunic.dds")).convert("RGB"), float)
    keep = np.zeros(a.shape[:2])
    for x0, x1, y0, y1 in BORDERS:
        keep[y0:y1, x0:x1] = 1
    keep[:70, :660] = 1                                               # belt
    keep[912:, 880:] = 1                                              # skin
    light = a.mean(2) / 178
    cloth = np.array(rgb) * (light ** 1.15)[..., None]
    return cloth * (1 - keep[..., None]) + a * keep[..., None]


def cape(folder, rgb):
    a = np.asarray(Image.open(os.path.join(folder, "cape_diffuse.dds")).convert("RGB"), float)
    keep = np.clip((a[..., 1] / np.maximum(a[..., 0], 1) - .26) / .14, 0, 1) * np.clip((a[..., 0] - 40) / 40, 0, 1)      # gold is not only red
    keep[:210, 640:830] = 1; keep[:200, 880:] = 1                     # face and fittings
    light = a[..., 0] / 92
    cloth = np.array(rgb) * (np.minimum(light, 1.5) ** .85)[..., None]
    return cloth * (1 - keep[..., None]) + a * keep[..., None]


def job(j):
    kind, name, rgb, src, out = j
    T.dds(os.path.join(out, f"acan_{kind.__name__}_{name}.dds"), np.clip(kind(src, rgb) / 255, 0, 1))


if __name__ == "__main__":
    src, out = sys.argv[1:3]
    with ProcessPoolExecutor(3) as pool:
        list(pool.map(job, [(k, n, c, src, out) for k, d in ((tunic, TUNICS), (cape, CAPES)) for n, c in d.items()]))
