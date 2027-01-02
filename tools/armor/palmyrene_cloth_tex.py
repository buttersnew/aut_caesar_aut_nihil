"""Paints the sheet of the Palmyrene clothes: three tunics with trousers, patterned hems and sashes on one 1024 texture.

    python palmyrene_cloth_tex.py <Textures folder of the mod> <output folder> [--png]

Writes palmyrene_cloth.dds and palmyrene_cloth_normal.dds. Every variant is a strip of 340 rows: sleeve (x 0-446), trousers
(x 448-746), then a column of 266 that repeats sideways with the hem, plain cloth and the sash. Colours and hem patterns are those of
palmyran_lamellar_armor_1 to _3, the folds of sleeves and trousers those of bosphoran_tunic. palmyrene_lamellar.py has the UVs.
"""
import os
import sys

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

import pteruges_tex as T

SS, STRIP = T.SS, 340
SLEEVE, TROUSERS = (0, 691, 446, 333), (716, 680, 298, 333)      # x, y, width, height in the tunics of the mod
TROUSERS_X, COLUMN_X, COLUMN_W = 448, 752, 266
HEM, PLAIN, SASH, EDGE = (4, 64), (76, 110), (196, 64), (270, 36)                  # row and height inside the strip
FIGURES = 7                                                        # spirals or dots on the width of the column
c = T.c
LOOKS = [dict(pattern="spiral", tunic=c("4a1012"), ground=c("8a6a1e"), figure=c("a01a20"), cuff=(421, 450), sash=c("8c1a22"), legs=c("3a2a78")),
         dict(pattern="spiral", tunic=c("2c4656"), ground=c("4a1012"), figure=c("9a8238"), cuff=(402, 440), sash=c("8c1a22"), legs=c("8a1f2c")),
         dict(pattern="dots", tunic=c("6a5214"), ground=c("263458"), figure=c("a87c1c"), cuff=(383, 450), sash=c("44247c"), legs=c("23457c"))]


def tiled(rng, h, w, sy, sx):
    """Noise with unit deviation that repeats sideways."""
    n = ndi.gaussian_filter(rng.standard_normal((h * SS, w * SS)), (sy * SS, sx * SS), mode=("nearest", "wrap"))
    return n / n.std()


def weave(rng, h, w):
    y, x = np.mgrid[0:h * SS, 0:w * SS] / SS
    th = np.sin(np.pi * x) * np.sin(np.pi * y)                     # two pixels per thread, repeats with an even width
    return .10 * th + .05 * tiled(rng, h, w, .4, 3) + .05 * tiled(rng, h, w, 3, .4), 1 + .05 * th + .04 * tiled(rng, h, w, .4, 4) + .04 * tiled(rng, h, w, 4, .4) + .05 * tiled(rng, h, w, 12, 12)


def column(s, k, look):
    rng = np.random.default_rng(40 + k)

    def area(part):
        y = k * STRIP + part[0]
        q = slice(y * SS, (y + part[1]) * SS), slice(COLUMN_X * SS, (COLUMN_X + COLUMN_W) * SS)
        return s.h[q], s.rgb[q], *np.mgrid[0:part[1] * SS, 0:COLUMN_W * SS].astype(float) / SS
    # hem: a woven band with the pattern, below it a strip of the tunic
    h, rgb, y, x = area(HEM); wh, wc = weave(rng, HEM[1], COLUMN_W)
    band = T.soft(y - 50, 1)
    step = COLUMN_W / FIGURES
    u, v = x % step - step / 2, y - 25
    r, a = np.hypot(u, v), np.arctan2(v, u) / (2 * np.pi)
    if look["pattern"] == "spiral":
        pitch = 6.4
        d = np.abs((r / pitch - a + .5) % 1 - .5) * pitch - 1.55
        turn = (r / pitch - a + .5) // 1 + a                          # number of the turn, so that the line ends once
        fig = T.soft(d, 1) * (turn < 2.72)
    else:
        fig = T.soft(r - 8.2, 1.2)
    col = look["tunic"] + (look["ground"] - look["tunic"]) * band[..., None]
    col = col + (look["figure"] - col) * fig[..., None]
    seam = T.soft(np.abs(y - 50) - .8, .8)
    rgb[:] = col * (wc * (1 - .35 * seam))[..., None]
    h[:] = wh + .5 * band + .9 * ndi.gaussian_filter(fig, SS * .5) - .8 * seam
    # plain cloth of the tunic
    h, rgb, y, x = area(PLAIN); wh, wc = weave(rng, PLAIN[1], COLUMN_W)
    f = tiled(rng, PLAIN[1], COLUMN_W, 40, 6)
    h[:] = wh + 1.2 * f; rgb[:] = look["tunic"] * (wc * (1 + .08 * f))[..., None]
    # sash: cloth gathered to folds that run along it
    h, rgb, y, x = area(SASH); wh, wc = weave(rng, SASH[1], COLUMN_W)
    z = 2 * np.pi * x / COLUMN_W
    yy = y + 3.0 * np.sin(z + 1) + 1.6 * np.sin(3 * z + y / 9)
    f = np.abs(np.sin(np.pi * yy / 13)) ** .6 + .45 * np.abs(np.sin(np.pi * (yy + 2.5 * np.sin(2 * z)) / 7.3))
    h[:] = 4.2 * f + wh; rgb[:] = look["sash"] * (wc * (.55 + .48 * f))[..., None]

    # leather edging of the shoulder pieces: a rolled band with a seam on both sides
    h, rgb, y, x = area(EDGE)
    q = (y - 18) / 18
    f, g = tiled(rng, EDGE[1], COLUMN_W, 3, 14), tiled(rng, EDGE[1], COLUMN_W, .5, .8)
    seam = T.soft(np.abs(np.abs(q) - .72) * 18 - .9, .8)
    h[:] = 4 * np.sqrt(np.clip(1 - q * q, 0, 1)) + .15 * f + .08 * g - 1.2 * seam
    rgb[:] = c("6e2019") * ((.80 + .30 * np.sqrt(np.clip(1 - q * q, 0, 1)) + .05 * f + .04 * g) * (1 - .4 * seam))[..., None]


def paint(textures):
    pic = lambda n: np.asarray(Image.open(os.path.join(textures, n + ".dds")).convert("RGB"), float) / 255
    cloth, bump = pic("bosphoran_tunic_1").mean(2), pic("bosphoran_tunic_normal")
    s = T.Sheet(T.COLOURS["brown"])
    for k, look in enumerate(LOOKS):
        column(s, k, look)
    rgb, n, _ = T.finish(s)
    rgb, n = rgb[..., :3], n * .5 + .5
    for k, look in enumerate(LOOKS):
        for (x, y, w, hh), to, tint in ((SLEEVE, 0, look["tunic"]), (TROUSERS, TROUSERS_X, look["legs"])):
            q = cloth[y:y + hh, x:x + w]
            light = np.clip(q / np.median(q[q > .05]), .45, 1.7)
            col = tint * light[..., None]
            if to == 0:
                a, b = look["cuff"]
                col[:, a:b] = look["ground"] * light[:, a:b, None]
                col[:, a - 1:a + 1] *= .55
            t = slice(k * STRIP, k * STRIP + hh), slice(to, to + w)
            rgb[t], n[t] = col, bump[y:y + hh, x:x + w]
    near = ndi.distance_transform_edt(rgb.max(2) < .004, return_distances=False, return_indices=True)      # no black in the mipmaps
    return rgb[tuple(near)] * .86, n[tuple(near)]


if __name__ == "__main__":
    rgb, n = paint(sys.argv[1])
    out = sys.argv[2]
    T.dds(os.path.join(out, "palmyrene_cloth.dds"), np.clip(rgb, 0, 1))
    T.dds(os.path.join(out, "palmyrene_cloth_normal.dds"), n)
    if "--png" in sys.argv:
        for name, m in (("", rgb), ("_normal", n)):
            Image.fromarray((np.clip(m, 0, 1) * 255).astype(np.uint8)).save(os.path.join(out, f"palmyrene_cloth{name}.png"))
