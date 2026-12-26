"""Paints the sheet of the noble Arabian tunics (arab_noble.py): arab_noble_cloth.dds and arab_noble_cloth_normal.dds (1024).

    python arab_noble_tex.py <Textures folder of the mod> <output folder> [--png]

The first strip of 340 rows has the layout of arab_cloth_tex.py (sleeve and chest, trousers, column) in a pale cloth that the
vertex colours dye. Below it are the cloth with suns and the woven bands. In the normal map the patterns stand out like embroidery.
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

import arab_cloth_tex as A
import palmyrene_cloth_tex as C
import pteruges_tex as T

c = T.c
# row, height and width; a width of 1024 repeats sideways
SUNS, PEARLS, VINE, ROSETTES, CHEVRONS, CUFF = (342, 334, 1024), (684, 20, 740), (754, 72, 1024), (832, 60, 740), (898, 44, 740), (948, 72, 440)
SQUARES = 12
PALE = dict(tunic=c("f4f0e6"), trim=c("f4f0e6"), line=c("8c8472"), legs=c("f4f0e6"), ground=c("f4f0e6"), figure=c("c8c0ac"), band=c("8c8472"), stud=c("f4f0e6"), cuff=(428, 446))
BLUE, PINK, DARK, LIGHT = "#1f568c", "#c9688a", "#1c1a26", "#c9d6d2"
DYE_BLUE = np.array([.30, .45, .80])                             # vertex colour that turns the pale cloth into the ground of the rosettes
Z = 4


class Band:
    """Drawing board of one area, Z times as large."""

    def __init__(s, area, ground):
        s.h, s.w, s.wrap = area[1], area[2], area[2] == 1024
        s.im = Image.new("RGB", (s.w * Z, s.h * Z), ground); s.d = ImageDraw.Draw(s.im)

    def each(s, x, r):
        return [x] + [x + o for o in (-s.w, s.w) if s.wrap and -r < x + o < s.w + r]

    def oval(s, x, y, rx, ry, fill, line=None, wide=0):
        for x in s.each(x, rx):
            s.d.ellipse([(x - rx) * Z, (y - ry) * Z, (x + rx) * Z, (y + ry) * Z], fill=fill, outline=line, width=int(wide * Z))

    def path(s, pts, fill, wide):
        for o in (-s.w, 0, s.w) if s.wrap else (0,):
            q = [((x + o) * Z, y * Z) for x, y in pts]
            s.d.line(q, fill=fill, width=int(wide * Z), joint="curve")
            for x, y in (q[0], q[-1]):
                s.d.ellipse([x - wide * Z / 2, y - wide * Z / 2, x + wide * Z / 2, y + wide * Z / 2], fill=fill)

    def shape(s, pts, fill):
        for o in (-s.w, 0, s.w) if s.wrap else (0,):
            s.d.polygon([((x + o) * Z, y * Z) for x, y in pts], fill=fill)

    def rect(s, x0, y0, x1, y1, fill):
        s.d.rectangle([x0 * Z, y0 * Z, x1 * Z - 1, y1 * Z - 1], fill=fill)

    def done(s):
        return np.asarray(s.im.resize((s.w, s.h), Image.LANCZOS), float) / 255


def pearls(b, y0, h, step=16):
    """Pink edge with a row of ovals between dark lines."""
    b.rect(0, y0, b.w, y0 + h, PINK)
    for y in (y0, y0 + h - 1.6):
        b.rect(0, y, b.w, y + 1.6, DARK)
    n = round(b.w / step)
    for i in range(n):
        b.oval((i + .5) * b.w / n, y0 + h / 2, 5.4, h / 2 - 3.2, "#e9b3c2", DARK, 1.5)


def flower(b, x, y, r, petals, turn=0.0):
    for i in range(petals):
        a = turn + i * 2 * np.pi / petals
        b.oval(x + np.cos(a) * r * .60, y + np.sin(a) * r * .60, r * .40, r * .40, LIGHT, "#12304e", 1.0)
    b.oval(x, y, r * .32, r * .32, "#d9b45a", "#12304e", 1.0)


def leaf(b, x, y, r, a):
    """Vine leaf with five lobes."""
    t = np.linspace(0, 2 * np.pi, 60); q = r * (.70 + .30 * np.cos(5 * t))
    b.shape(np.c_[x + q * np.cos(t + a), y + q * np.sin(t + a)], LIGHT)
    for k in (-1, 0, 1):
        b.path([(x - np.cos(a) * r * .5, y - np.sin(a) * r * .5), (x + np.cos(a + k * 1.25) * r * .6, y + np.sin(a + k * 1.25) * r * .6)], "#3a6a94", 1.0)


def vine():
    """Blue band between two rows of pearls: a wavy stem with a flower or a leaf in every bend."""
    b = Band(VINE, BLUE); mid, n = VINE[1] / 2, 16; step = b.w / n
    x = np.linspace(0, b.w, 800); b.path(np.c_[x, mid + 13 * np.cos(np.pi * x / step)], LIGHT, 2.6)
    for i in range(n):
        side = 1 if i % 2 else -1                                  # the stem is below at even places
        at = i * step, mid - side * 0 + (-1 if i % 2 == 0 else 1) * 7
        t = np.linspace(0, 1, 20)[:, None]; p0, p1 = np.array([at[0] - step * .5, mid]), np.array([at[0] - step * .22, mid - side * 15])
        b.path(p0 * (1 - t) ** 2 + 2 * p1 * t * (1 - t) + np.array(at) * t * t, LIGHT, 1.8)
        if i % 4 == 2:
            leaf(b, *at, 13.5, np.pi / 2 * side)
        else:
            flower(b, *at, 13, 8 if i % 4 == 0 else 5, i)
    for y0 in (0, VINE[1] - 15):
        pearls(b, y0, 15)
    return b.done()


def rosettes(ground, gold="#9a8a52"):
    """Frame of squares, in each a flower of four petals. The ground is the pale cloth in the dye of the blue tunic."""
    b = Band(ROSETTES, ground); step = b.w / SQUARES; h = b.h; g = 8.5
    b.rect(0, 0, b.w, g, gold); b.rect(0, h - g, b.w, h, gold)
    for i in range(SQUARES + 1):
        b.rect(i * step - g / 2, 0, i * step + g / 2, h, gold)
    for i in range(SQUARES):
        x, y = (i + .5) * step, h / 2
        for k in range(4):
            a = np.pi / 4 + k * np.pi / 2; t = np.linspace(0, 1, 24)
            for grow, col in ((1.2, "#3c3520"), (0, gold)):
                w = np.sin(np.pi * t ** .8) * 6.2 + grow * (t > 0); l = 2 + t * 17 + grow * (t - .5) * 2
                e = np.r_[np.c_[l, w], np.c_[l, -w][::-1]]
                b.shape(np.c_[x + e[:, 0] * np.cos(a) - e[:, 1] * np.sin(a), y + e[:, 0] * np.sin(a) + e[:, 1] * np.cos(a)], col)
        b.oval(x, y, 3.2, 3.2, gold, "#3c3520", 1.0)
    return b.done()


def chevrons(ground, gold="#9a8a52"):
    """Arrows along the hem, turned in the middle and at the ends."""
    b = Band(CHEVRONS, ground); h, mid = b.h, b.h / 2
    n = 24; step = b.w / n
    for i in range(n):
        s = 1 if i < n / 2 else -1; x = (i + .5) * step
        for v in (-1, 1):
            b.shape([(x - s * 11, mid + v * (mid - 5)), (x - s * 2, mid + v * (mid - 5)), (x + s * 11, mid + v * 1.2), (x + s * 2, mid + v * 1.2)], gold)
    for y, w in ((0, 5.5), (h - 5.5, 5.5), (mid - 1.2, 2.4)):
        b.rect(0, y, b.w, y + w, gold)
    return b.done()


def cuffs():
    """Blue cuff between pearls: roundels with a flower, below them two rows of rings."""
    b = Band(CUFF, BLUE); n = 7; step = b.w / n
    for i in range(n):
        x = (i + .5) * step
        b.oval(x, 32, 19, 17, "#184470", LIGHT, 2.2); b.oval(x, 32, 13, 11.5, None, LIGHT, 1.4); flower(b, x, 32, 9, 4, np.pi / 4)
    for i in range(n * 6):
        b.oval((i + .5) * step / 6, 54.5, 3.6, 3.6, None, LIGHT, 1.2)
    pearls(b, 0, 13); pearls(b, CUFF[1] - 12, 12)
    return b.done()


def suns():
    """Dark cloth with red and white suns that have rays, placed as evenly as by hand."""
    b = Band(SUNS, "#4c4a48"); rng = np.random.default_rng(12); nx, ny = 9, 3; sx, sy = b.w / nx, b.h / ny
    for i in range(nx):
        for j in range(ny):
            x = (i + .5 * (j % 2)) * sx + rng.uniform(-6, 6); y = (j + .5) * sy + rng.uniform(-5, 5); r = rng.uniform(33, 37); a0 = rng.uniform(0, 1)
            for k in range(20):
                a = a0 + k * 2 * np.pi / 20 + rng.uniform(-.05, .05); l = r + rng.uniform(7, 11)
                b.path([(x + np.cos(a) * r, y + np.sin(a) * r), (x + np.cos(a) * l, y + np.sin(a) * l)], "#ece8de", 3.6)
            b.oval(x, y, r + 1.5, r, "#ece8de"); b.oval(x, y, r - 3, r - 4.5, "#4c4a48")
            b.oval(x, y, 21.5, 22, "#cc4632"); b.oval(x, y, 10, 10.5, "#ece8de"); b.oval(x, y, 5, 5, "#cc4632")
    return b.done()


def height(area, pic, ground):
    """Relief of a band: threads on the ground stand out, dark outlines lie deep."""
    c_ = np.array([int(ground[i:i + 2], 16) for i in (1, 3, 5)]) / 255
    up = np.clip(np.abs(pic - c_).max(2) / .22, 0, 1); line = np.clip((.24 - pic.max(2)) / .12, 0, 1) * (c_.max() > .3)
    mode = ("nearest", "wrap" if area[2] == 1024 else "nearest")
    soft = ndi.gaussian_filter(up, 2.2, mode=mode)                  # broad figures are padded, not flat
    return 1.1 * ndi.gaussian_filter(up, .6, mode=mode) + 1.0 * soft * up - 1.6 * ndi.gaussian_filter(line, .6, mode=mode)


def normals(n, bands):
    """The folds of the first strip from arab_cloth_tex.py, below them weave, folds and the relief of the bands."""
    rng = np.random.default_rng(8); y, x = np.mgrid[0:1024, 0:1024]
    noise = lambda *s: (lambda q: q / q.std())(ndi.gaussian_filter(rng.standard_normal((1024, 1024)), s, mode="wrap"))
    h = .16 * np.where((x + y) % 2, 1, -1) + .10 * noise(.5, 2.5) + .10 * noise(2.5, .5)
    y0, tall, _ = SUNS; h[y0:y0 + tall] += 1.3 * noise(9, 26)[y0:y0 + tall]      # soft folds in the mantle
    for area, pic, ground in bands:
        y0, tall, w = area; h[y0:y0 + tall, :w] += height(area, pic, ground)
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / 2; gy = np.gradient(h, axis=0); v = np.dstack([-gx * .55, -gy * .55, np.ones_like(h)])
    v /= np.linalg.norm(v, axis=2, keepdims=True); out = n.copy(); out[SUNS[0] - 2:] = v[SUNS[0] - 2:] * .5 + .5
    return out


def paint(textures):
    A.LOOKS = [PALE]
    rgb, n = A.paint(textures)
    for x0, x1 in ((0, C.TROUSERS_X), (C.TROUSERS_X, C.COLUMN_X)):   # a finer, cleaner cloth than that of simple people
        q = rgb[:340, x0:x1]; mid = np.median(q, (0, 1)); rough = np.abs(q / mid - 1).max(2, keepdims=True) < .5
        rgb[:340, x0:x1] = np.where(rough, mid * (1 + (q / mid - 1) * .55), q)
    rng = np.random.default_rng(3); pale = rgb[120:240, 60:380].mean((0, 1)) / .86
    blue = "#" + "".join(f"{int(v * 255):02x}" for v in np.clip(pale * DYE_BLUE, 0, 1))
    y, x = np.mgrid[0:1024, 0:1024]
    noise = lambda *s: (lambda q: q / q.std())(ndi.gaussian_filter(rng.standard_normal((1024, 1024)), s, mode="wrap"))
    light = 1 + .055 * np.where((x + y) % 2, 1, -1) + .05 * noise(.4, 2.5) + .05 * noise(2.5, .4) + .05 * noise(9, 9)
    rgb[SUNS[0] - 2:] = c("4c4a48") * .86
    b = Band(PEARLS, PINK); pearls(b, 0, PEARLS[1])
    bands = [(SUNS, suns(), "#4c4a48"), (VINE, vine(), BLUE), (ROSETTES, rosettes(blue), blue), (CHEVRONS, chevrons(blue), blue), (CUFF, cuffs(), BLUE), (PEARLS, b.done(), PINK)]
    for area, pic, _ in bands[:-1]:
        y0, h, w = area
        wide = np.pad(pic, ((2, 2), (0, 0), (0, 0)), "edge")          # no other colour at the edges in the mipmaps
        rgb[y0 - 2:y0 + h + 2, :w] = (wide * light[y0 - 2:y0 + h + 2, :w, None] * .90)[:1024 - y0 + 2]
    y0, h, w = PEARLS; rgb[y0:y0 + h, :w] = b.done() * light[y0:y0 + h, :w, None] * .9
    return np.clip(rgb, 0, 1), normals(n, bands)


if __name__ == "__main__":
    rgb, bump = paint(sys.argv[1])
    T.dds(os.path.join(sys.argv[2], "arab_noble_cloth_normal.dds"), bump)
    T.dds(os.path.join(sys.argv[2], "arab_noble_cloth.dds"), rgb)
    if "--png" in sys.argv:
        for name, m in (("", rgb), ("_normal", bump)):
            Image.fromarray((np.clip(m, 0, 1) * 255).astype(np.uint8)).save(os.path.join(sys.argv[2], f"arab_noble_cloth{name}.png"))
