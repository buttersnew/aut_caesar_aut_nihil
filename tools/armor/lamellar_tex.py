"""Paints the lamellar sheet: four kinds of lamellae on one 1024 texture, each a 512 quarter that tiles in both directions.

    python lamellar_tex.py <output folder> [--png]

Writes lamellar_acan.dds, lamellar_acan_normal.dds and lamellar_acan_specular.dds. Quarters: 0 iron, 1 bronze (upper row),
2 gilded and iron rows, 3 lacquered rawhide (lower row). A quarter is a tile of 480 pixels (6 rows of 16 plates) with a
gutter of 16 pixels in which the pattern goes on, so mipmaps do not mix the kinds. lamellar.py lays meshes on it.
"""
import os
import sys

import numpy as np
from scipy import ndimage as ndi

import pteruges_tex as T

TILE, GUTTER, ROWS, SS = 480, 16, 6, T.SS
c = T.c
IRON, BRONZE, GILT, HIDE = c("77787a"), c("a27c42"), c("c39a48"), c("5a2018")
KINDS = [dict(plates=16, metal=[IRON], spec=[.85], lace=c("5a2a1c"), rib=0),
         dict(plates=16, metal=[BRONZE], spec=[.90], lace=c("6d1f1a"), rib=1),
         dict(plates=16, metal=[GILT, c("6b6c70")], spec=[.95, .85], lace=c("6d1f1a"), rib=0),
         dict(plates=12, metal=[HIDE], spec=[.32], lace=c("b59a68"), rib=2)]


def noise(rng, size, stretch=1.0):
    """Noise with unit deviation that tiles; size of the features in finished pixels."""
    n = ndi.gaussian_filter(rng.standard_normal((TILE * SS,) * 2), (size * SS * stretch, size * SS), mode="wrap")
    return (n / n.std()).astype(np.float32)


def tile(kind, rng):
    k = KINDS[kind]
    n = TILE * SS
    y, x = (np.mgrid[0:n, 0:n].astype(np.float32) + .5) / SS
    H, W = TILE / ROWS, TILE / k["plates"]
    h = np.zeros((n, n), np.float32); rgb = np.zeros((n, n, 3), np.float32); spec = np.zeros((n, n), np.float32)
    lace = k["lace"]
    big, mid, fine = noise(rng, 14), noise(rng, 4), noise(rng, .7)

    def put(m, hh, col, sp):
        m = np.clip(m, 0, 1)
        h[:] += (hh - h) * m; rgb[:] += (col - rgb) * m[..., None]; spec[:] += (sp - spec) * m

    tint = rng.normal(0, 1, (ROWS, k["plates"])).astype(np.float32); lean = rng.normal(0, 1, (ROWS, k["plates"])).astype(np.float32)
    # every row covers the foot of the row above it; two passes, because the first row covers the last one
    for n_pass, r in enumerate((*range(ROWS), 0)):
        yy = (y - r * H + 12) % TILE - 12                         # from the upper edge of the row
        zone = yy < (H + 14 if n_pass < ROWS else 40)              # the second time only its upper part
        off = W / 2 * (r % 2)
        i = np.floor((x + off) / W).astype(int) % k["plates"]
        xx = (x + off) % W - W / 2                                # across the plate
        q = np.clip(np.abs(xx) - (W / 2 - 8), 0, None)            # round shoulders at the top
        top = 8 - np.sqrt(np.clip(64 - q * q, 0, None))
        inside = T.soft(top - yy, .8) * zone * T.soft(np.abs(xx) - W / 2 + .7, .8)
        t = tint[r][i]
        hh = 6.2 - 3.4 * yy / H - 1.9 * (xx / W + .5) + .25 * lean[r][i] * xx / W * 2 - 1.0 * np.clip(2.2 - np.minimum(yy - top, W / 2 - np.abs(xx)), 0, 2.2) ** 2 / 2.2
        hh = hh + (1.1 * (1 - (2 * xx / W) ** 2) if k["rib"] != 1 else 1.7 * np.exp(-(xx / 2.6) ** 2)) + (.25 * mid + .10 * big if kind == 3 else .10 * mid)
        a = r % len(k["metal"])
        shine = 1 + .075 * t + .06 * big + (.06 * mid if kind != 3 else .10 * mid) + .025 * fine
        edge = np.clip(1.6 - np.abs(np.minimum(yy - top, W / 2 - np.abs(xx)) - 1.6), 0, 1)
        col = k["metal"][a] * (shine * (1 + .16 * edge) * (1 - .16 * yy / H))[..., None]
        grime = np.clip((yy / H - .62) * 1.6 + .22 * big, 0, .55)
        col = col * (1 - .55 * grime[..., None]) + c("241a12") * (.55 * grime[..., None])
        put(zone * T.soft(top - yy - 1.5, .8), 0 * hh, c("17100b") * np.ones_like(col), .02)
        put(inside, hh, col, k["spec"][a] * np.clip(.85 + .10 * t + .12 * mid - .6 * grime, .05, 1))
        # lacing: a band along the row, wound around it from hole to hole
        yb = 25.0
        s = (x + off) / W * 2                                      # two windings on a plate
        wave = np.abs((s + (yy - yb) * .05) % 1 - .5) * 2
        band = T.soft(np.abs(yy - yb) - 3.0 - .5 * wave, .7) * zone
        put(band, 6.6 + 1.5 * np.sqrt(np.clip(1 - ((yy - yb) / 4) ** 2, 0, 1)) - 1.7 * (1 - wave) ** 2 - .045 * (yy - 12), lace * (.80 + .32 * wave + .06 * fine)[..., None], .06)
        # stitches that hold the rows together: from the band over the upper edge to the row above
        for sx in (-.24, .24):
            dx = xx - sx * W
            d = np.maximum(np.abs(dx) - 1.35, np.maximum(4 - yy - 0 * dx, yy - 19))
            put(T.soft(d, .7) * zone, hh + 1.6 * np.sqrt(np.clip(1 - (dx / 2) ** 2, 0, 1)), lace * (.95 + .07 * fine)[..., None], .06)
            hole = np.hypot(dx, yy - 47)
            put(T.soft(hole - 1.5, .7) * inside, hh - 1.3, c("120c08") * np.ones_like(col), .02)
        if k["rib"] == 2:                                          # stamped line on the rawhide
            d = np.abs(np.maximum(np.abs(xx) - (W / 2 - 7), 38 - yy)) - .7
            put(T.soft(d, .8) * inside * (yy > 36), hh - .7, col * .72, .2)
    return h, rgb, spec


def paint():
    s = T.Sheet(T.COLOURS["brown"])
    g = GUTTER * SS; q = 512 * SS
    for kind in range(4):
        a = tile(kind, np.random.default_rng(20 + kind))
        w = [np.pad(m, ((g, g), (g, g), (0, 0))[:m.ndim], mode="wrap") for m in a]
        y, x = kind // 2 * q, kind % 2 * q
        s.h[y:y + q, x:x + q], s.rgb[y:y + q, x:x + q], s.spec[y:y + q, x:x + q] = w
    return s


if __name__ == "__main__":
    out = sys.argv[1]
    d, n, sp = T.finish(paint())
    T.dds(os.path.join(out, "lamellar_acan.dds"), d[..., :3])
    T.dds(os.path.join(out, "lamellar_acan_normal.dds"), n * .5 + .5)
    T.dds(os.path.join(out, "lamellar_acan_specular.dds"), sp)
    if "--png" in sys.argv:
        from PIL import Image
        for name, m in (("", d[..., :3]), ("_normal", n * .5 + .5), ("_specular", np.repeat(sp[..., None], 3, 2))):
            Image.fromarray((np.clip(m, 0, 1) * 255).astype(np.uint8)).save(os.path.join(out, f"lamellar_acan{name}.png"))
