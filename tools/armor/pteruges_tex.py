"""Paints the pteruges texture sheet (straps with fringes, lappets, brooch, trims, cord).

    python pteruges_tex.py <output folder> [--png] [colour ...]

Every colour variant has the same layout, so all of them share one normal map and one specular map and a mesh changes
its colour by changing its material. The sheet is painted as a height field: normal map and ambient occlusion are
calculated from the same heights as the colours, 3 times larger than the result.

Layout (pixels of the 1024 sheet, y down), also used by pteruges.py for the UVs:
    STRAP    10 long straps, 96 wide, y 0-640, the last 80 are the fringe (alpha tested)
    LAPPET   2 rows of 10 round-ended lappets, 96 x 112, y 640-864: row 0 bronze, row 1 leather with a gilded rim
    DISC     brooch and lion mask, 160 x 160, y 864-1024
    BAND     meander trim and studded belt, 640 x 80, y 864-1024, tile in u
    ROPE     cord, x 960-992, tiles in v every 1024;  BRAID flat braid, x 992-1024, tiles in v
"""
import os
import struct
import sys

import numpy as np
from scipy import ndimage as ndi

SIZE, SS = 1024, 3
CELL, STRAP_H, FRINGE = 96, 640, 80
LAP_H, LAP_Y = 112, (640, 752)
HALF = 44                                    # half width of a strap or lappet inside its cell
DISC_Y, BAND_X = 864, 320
STRAPS = ["plain", "plain", "plain", "plain", "palmette", "palmette", "studs", "lozenge", "mask", "plain"]
LAPPETS = [["plain", "plain", "plain", "plain", "rosette", "rosette", "palmette", "palmette", "lion", "gorgon"],
           ["plain", "plain", "plain", "plain", "stud", "stud", "rosette", "rosette", "palmette", "lion"]]


def c(h):
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255


GOLD, BRONZE = c("c69a4a"), c("a88248")
COLOURS = {   # panel of the strap, line beside the border, border, fringe, header of the fringe, lappet leather
    "white": dict(base=c("cfc3a6"), line=c("8e2a22"), border=c("b98d45"), fringe=c("bd9148"), head=c("8e2a22"), lap=c("8a2a20")),
    "red": dict(base=c("7a2821"), line=c("c9a257"), border=c("bf9348"), fringe=c("c9ab70"), head=c("bf9348"), lap=c("7a241d")),
    "brown": dict(base=c("6e4a2e"), line=c("3f2817"), border=c("54361f"), fringe=c("7d5836"), head=c("4a2f1b"), lap=c("5d3c24")),
    "black": dict(base=c("332d2a"), line=c("b48a44"), border=c("b48a44"), fringe=c("bd9148"), head=c("6d2019"), lap=c("2f2926")),
}


class Sheet:
    def __init__(s, pal):
        n = SIZE * SS
        s.pal = pal
        s.h = np.zeros((n, n), np.float32)          # height in pixels of the finished sheet
        s.rgb = np.zeros((n, n, 3), np.float32)
        s.spec = np.zeros((n, n), np.float32)
        s.a = np.ones((n, n), np.float32)

    def cell(s, x, y, w, h):
        """Window of the sheet with coordinates in finished pixels, x centred, y from the top."""
        return Cell(s, slice(y * SS, (y + h) * SS), slice(x * SS, (x + w) * SS), w, h)


class Cell:
    def __init__(s, sheet, sy, sx, w, h):
        s.pal, s.w, s.hh = sheet.pal, w, h
        s.h, s.rgb, s.spec, s.a = sheet.h[sy, sx], sheet.rgb[sy, sx], sheet.spec[sy, sx], sheet.a[sy, sx]
        s.y, s.x = np.mgrid[0:h * SS, 0:w * SS].astype(np.float32) / SS + .5 / SS
        s.x -= w / 2

    def near(s, x, y, r):
        """The part of the cell around (x, y), so that small ornaments do not work on the whole cell."""
        k = lambda v, n: int(np.clip(v * SS, 0, n))
        sy = slice(k(y - r, s.h.shape[0]), k(y + r, s.h.shape[0]))
        sx = slice(k(x + s.w / 2 - r, s.h.shape[1]), k(x + s.w / 2 + r, s.h.shape[1]))
        o = object.__new__(Cell)
        o.pal, o.w, o.hh = s.pal, s.w, s.hh
        for a in ("h", "rgb", "spec", "a", "y", "x"):
            setattr(o, a, getattr(s, a)[sy, sx])
        o.ground = s.ground[sy, sx] if hasattr(s, "ground") else 0 * o.h
        o.near = lambda *_: o
        return o

    def lay(s):
        """Remembers the present heights: ornaments that follow lie on them (their h0 counts from here)."""
        s.ground = s.h.copy()

    def put(s, mask, h, rgb, spec):
        """Lays a layer on the cell. mask 0..1, h absolute height."""
        m = np.clip(mask, 0, 1)
        s.h += (h - s.h) * m
        s.rgb += (rgb - s.rgb) * m[..., None]
        s.spec += (spec - s.spec) * m

    def over(s, mask, h, rgb, spec):
        """Like put(), but only where the layer is higher than what is there."""
        s.put(mask * (h > s.h), h, rgb, spec)


def soft(d, w=.5):
    """1 inside (d < 0), 0 outside, soft over w pixels."""
    return np.clip(.5 - d / w, 0, 1)


def noise(shape, sy, sx, rng, octaves=3):
    """Smooth noise with about unit deviation; sy, sx = size of the features in finished pixels."""
    out = np.zeros(shape, np.float32)
    amp = 1.0
    for _ in range(octaves):
        gy, gx = max(2, int(shape[0] / SS / sy) + 3), max(2, int(shape[1] / SS / sx) + 3)
        z = ndi.zoom(rng.standard_normal((gy, gx)).astype(np.float32), (shape[0] / (gy - 2) + 1e-3, shape[1] / (gx - 2) + 1e-3), order=3)
        out += amp * z[:shape[0], :shape[1]]
        amp *= .5; sy = max(sy / 2, .5); sx = max(sx / 2, .5)
    return out / 1.15


def grain(cl, rng, kind):
    """Relief and brightness of the material: linen threads, leather pores or worn metal."""
    sh = cl.x.shape
    if kind == "metal":
        n = noise(sh, 14, 14, rng, 4)
        pits = np.clip(noise(sh, 2.5, 2.5, rng, 2) - 1.5, 0, 1)
        return .25 * n - .5 * pits, 1 + .07 * n - .30 * pits
    folds = noise(sh, 90, 11, rng, 3)
    pores = noise(sh, 1.6, 1.6, rng, 2)
    threads = noise(sh, 22, 1.2, rng, 1) + noise(sh, 1.2, 14, rng, 1)
    return .75 * folds + .10 * pores + .07 * threads, 1 + .045 * folds + .028 * pores + .035 * threads


def shade(rgb, k):
    return rgb * np.asarray(k)[..., None]


def cord(cl, xc, r, period, base, h0, rng, spec=.35, y0=-1e9, y1=1e9, slant=1.1):
    """Vertical twisted cord with its middle at xc (number or array)."""
    d = (cl.x - xc) / r
    prof = np.sqrt(np.clip(1 - d * d, 0, 1))
    ph = (cl.y + slant * d * r) / period
    strand = np.abs(np.sin(np.pi * ph)) ** .6
    h = h0 + r * .85 * prof + 1.1 * (strand - .6)
    m = soft((np.abs(d) - 1) * r) * soft(y0 - cl.y) * soft(cl.y - y1)
    cl.over(m, h, shade(base, .60 + .45 * strand * (.6 + .4 * prof)), spec)


def hcord(cl, yc, r, period, base, h0, x_half, spec=.35):
    d = (cl.y - yc) / r
    prof = np.sqrt(np.clip(1 - d * d, 0, 1))
    strand = np.abs(np.sin(np.pi * (cl.x + 1.1 * d * r) / period)) ** .6
    h = h0 + r * .8 * prof + 1.1 * (strand - .6)
    cl.over(soft((np.abs(d) - 1) * r) * soft(np.abs(cl.x) - x_half), h, shade(base, .60 + .45 * strand), spec)


def dome(cl, x, y, r, height, rgb, h0, spec=.9, ring=False):
    cl = cl.near(x, y, r + 5); h0 = h0 + cl.ground
    d = np.hypot(cl.x - x, cl.y - y)
    h = h0 + height * np.sqrt(np.clip(1 - (d / r) ** 2, 0, 1))
    if ring:
        h = np.maximum(h, h0 + 1.6 * np.sqrt(np.clip(1 - ((d - r - 1.6) / 1.5) ** 2, 0, 1)))
        r += 3
    cl.over(soft(d - r), h, shade(rgb, .85 + .2 * np.clip(1 - d / r, 0, 1)), spec)


def leaf(cl, x, y, ang, length, width, height, rgb, h0, spec):
    """Pointed oval with a groove along the middle, starts at (x, y), ang 0 = up."""
    cl = cl.near(x, y, length + 2); h0 = h0 + cl.ground
    ca, sa = np.cos(ang), np.sin(ang)
    dx, dy = cl.x - x, cl.y - y
    t = (dx * sa - dy * ca) / length
    q = (dx * ca + dy * sa) / width
    w = np.sqrt(np.clip(np.sin(np.pi * np.clip(t, 0, 1) ** .75), 1e-4, 1))
    d = np.abs(q) / w
    h = h0 + height * np.sqrt(np.clip(1 - d * d, 0, 1)) - .5 * np.exp(-(q / .16) ** 2)
    m = soft((d - 1) * width * w) * (t > 0) * (t < 1)
    cl.over(m, h, shade(rgb, .70 + .36 * np.clip(1 - d, 0, 1)), spec)


def rosette(cl, x, y, r, rgb, h0, spec, petals=8):
    for k in range(petals):
        leaf(cl, x, y, 2 * np.pi * (k + .5) / petals, r, r * .30, 1.6, rgb, h0 - .3, spec)
    for k in range(petals):
        leaf(cl, x, y, 2 * np.pi * k / petals, r * .92, r * .30, 2.2, rgb, h0, spec)
    dome(cl, x, y, r * .24, 2.4, rgb, h0 + 1.2, spec)


def palmette(cl, x, y, r, rgb, h0, spec):
    """Fan of seven leaves over two volutes, y = base."""
    cl = cl.near(x, y, r * 1.2)
    for k in (-3, 3, -2, 2, -1, 1, 0):
        leaf(cl, x + k * r * .05, y, k * .42, r * (1 - .055 * abs(k)), r * .125, 2.0, rgb, h0, spec)
    for s in (-1, 1):
        d = np.hypot(cl.x - x - s * r * .42, cl.y - y - r * .16)
        a = np.arctan2(cl.y - y - r * .16, s * (cl.x - x) - r * .42)
        ring = np.abs((d / (r * .28) - .5 - .5 * (a + np.pi) / (2 * np.pi)))
        cl.over(soft((ring - .24) * r * .3) * soft(d - r * .30), h0 + cl.ground + 1.6 * np.sqrt(np.clip(1 - (ring / .26) ** 2, 0, 1)), shade(rgb, .95 + 0 * d), spec)
    dome(cl, x, y + r * .05, r * .13, 2.2, rgb, h0 + .8, spec)


def face(cl, x, y, r, rgb, h0, spec, lion):
    """Lion head or gorgon as relief: locks of hair around a modelled face."""
    cl = cl.near(x, y, r * 1.25)
    n = 15 if lion else 17
    for row, (rr, rl) in enumerate(((.62, .44), (.50, .42))):
        for k in range(n):
            a = 2 * np.pi * (k + .5 * row) / n
            leaf(cl, x + np.sin(a) * r * rr, y - np.cos(a) * r * rr * 1.02, a + (.35 if row else -.35), r * rl, r * .13, 2.0, rgb, h0 + .5 * row, spec)
    X, Y = (cl.x - x) / r, (cl.y - y) / r
    f = np.zeros_like(X)

    def blob(px, py, rx, ry, hh, both=False):
        nonlocal f
        for s in ((-1, 1) if both else (1,)):
            e = ((X - s * px) / rx) ** 2 + ((Y - py) / ry) ** 2
            f += hh * np.exp(-e * 1.6)
    e = (X / .62) ** 2 + ((Y - .02) / .68) ** 2
    f = 3.4 * np.sqrt(np.clip(1 - e, 0, 1))
    blob(.25, -.12, .13, .09, -2.0, True)            # eye sockets
    blob(.25, -.10, .07, .05, 1.3, True)             # eyes
    blob(.25, -.27, .20, .07, 1.2, True)             # brows
    blob(0, .02, .11, .26, 1.7)                      # nose
    if lion:
        blob(.16, .27, .17, .13, 2.0, True)          # muzzle
        blob(0, .20, .12, .07, 1.0)
        blob(0, .47, .20, .06, -2.4)                 # open mouth
        blob(0, .60, .18, .07, 1.0)
        blob(.50, -.50, .13, .13, 2.2, True)         # ears
    else:
        blob(.34, .16, .16, .17, .8, True)           # cheeks
        blob(0, .36, .22, .035, -1.8)                # mouth
        blob(0, .45, .15, .05, 1.0)
        blob(0, .58, .16, .09, .8)
    m = soft((np.sqrt(e) - 1) * r * .6)
    cl.over(m, h0 + cl.ground + 1 + f, shade(rgb, np.clip(.72 + .11 * f, .45, 1.1)), spec)


def strap(sheet, i, kind):
    rng = np.random.default_rng(100 + i)
    cl = sheet.cell(i * CELL, 0, CELL, STRAP_H)
    p = cl.pal
    end = STRAP_H - FRINGE                    # y of the header of the fringe
    ax = np.abs(cl.x)
    gh, gb = grain(cl, rng, "cloth")
    body = 5 + 2.2 * (1 - (cl.x / HALF) ** 2) + gh
    dirt = 1 - .16 * np.clip((cl.y - end + 160) / 160, 0, 1) ** 2 * (1 + .5 * noise(cl.x.shape, 30, 14, rng, 3))
    warm = np.array([1.0, .955, .87], np.float32) ** np.clip(.45 + .22 * noise(cl.x.shape, 60, 25, rng, 3), 0, 2)[..., None]
    cl.put(np.ones_like(cl.x), body, shade(p["base"], gb * dirt) * warm, .10)
    # sunk line with stitches beside the border
    cl.put(soft(np.abs(ax - 31.5) - 1.7), body - 1.0, shade(p["line"], gb), .10)
    st = (np.mod(cl.y, 7) < 4.4) & (np.abs(ax - 27.2) < .75)
    cl.put(ndi.gaussian_filter(st.astype(np.float32), SS * .3), body + .7, shade(p["border"], .95 * gb), .15)
    for s in (-1, 1):                         # braided border
        cord(cl, s * 38.6, 5.4, 8.5, p["border"], 5.2, rng, .30, slant=1.1 * s)
    cl.put((ax > HALF).astype(np.float32), 4, shade(p["border"], .55 + 0 * cl.x), .1)

    cl.lay()
    if kind == "studs":
        for y in (end - 26, end - 86, end - 146, end - 206, end - 266, end - 326):
            dome(cl, 0, y, 9.5, 6.5, BRONZE, .4, .85, ring=True)
    elif kind == "palmette":
        palmette(cl, 0, end - 36, 24, GOLD * .95, .5, .45)
        cl.over(soft(np.abs(cl.y - (end - 16)) - 1.6) * soft(ax - 24), cl.ground + 1.6, shade(GOLD, .9 + 0 * cl.x), .4)
        cl.over(soft(np.abs(cl.y - (end - 64)) - 1.2) * soft(ax - 24), cl.ground + 1.4, shade(GOLD, .9 + 0 * cl.x), .4)
    elif kind == "lozenge":
        yy = np.mod(cl.y - end + 1100, 44) - 22
        d = np.abs(np.abs(cl.x) / 15 + np.abs(yy) / 20 - .86) * 12
        cl.over(soft(d - 1.7), cl.ground + 1.8 - .3 * d, shade(GOLD, .92 + 0 * d), .4)
        for k in range(15):
            dome(cl, 0, end - 22 - 44 * k, 3.6, 2.6, GOLD, .4, .5)
    elif kind == "mask":
        dome(cl, 0, end - 40, 22, 2.0, BRONZE, .5, .85, ring=True)
        face(cl, 0, end - 40, 21, BRONZE, 1.8, .85, True)
        for y in (end - 106, end - 166, end - 226, end - 286):
            dome(cl, 0, y, 7.5, 5, BRONZE, .4, .85, ring=True)

    # fringe: two layers of twisted tassels under a woven header
    f = cl.y > end
    cl.h[f], cl.rgb[f], cl.spec[f] = 0, p["fringe"] * .30, .05
    top, alpha = end + 9, np.zeros_like(cl.x)
    for layer, (n, r, dark, h0) in enumerate(((13, 3.9, .62, .5), (12, 4.0, 1.0, 3.6))):
        for k in range(n):
            x0 = (k + .5) / n * 2 * (HALF - 1) - HALF + 1
            t = np.clip((cl.y - top) / (FRINGE - 9), 0, 1)
            xc = x0 * (1 + .03 * t) + t * (rng.normal(0, 2.6) + 1.5 * np.sin(2.2 * np.pi * t + rng.uniform(0, 6.3))) 
            length = FRINGE - 13 - abs(rng.normal(0, 7)) - (4 if layer == 0 else 0)
            y1 = top + length
            rr = r * (1 - .10 * t) * (.86 + .20 * np.clip((cl.y - y1 + 16) / 16, 0, 1))     # loose end is a bit thicker
            d = (cl.x - xc) / rr
            prof = np.sqrt(np.clip(1 - d * d, 0, 1))
            loose = np.clip((cl.y - y1 + 14) / 8, 0, 1)
            twist = np.abs(np.sin(np.pi * ((cl.y + 1.5 * d * rr) / 7.5 + k * .37))) ** .7 * (1 - loose) + loose * (.6 + .4 * np.sin(d * 9 + k))
            m = soft((np.abs(d) - 1) * rr) * soft(top - 6 - cl.y) * soft(cl.y - y1 - 2 * np.cos(d * 5 + k), 1.0)
            tone = dark * rng.uniform(.88, 1.10) * (.52 + .52 * twist * (.45 + .55 * prof)) * (1 - .22 * t)
            cl.over(m, h0 + rr * .8 * prof + .8 * twist, shade(p["fringe"], tone), .12)
            alpha = np.maximum(alpha, m)
    cl.a[f] = alpha[f]
    cl.a[end:end] = 1
    cl.put(soft(np.abs(cl.y - end - 4) - 7.5), 7.5 + .7 * np.sin(cl.x * 1.6) + 0 * cl.y, shade(p["head"], .85 + .15 * np.sin(cl.x * 1.6)), .15)
    hcord(cl, end - 3.5, 3.2, 6.5, p["border"], 7.4, HALF)
    hcord(cl, end + 11.5, 3.2, 6.5, p["border"], 7.4, HALF)
    hdr = np.abs(cl.y - end - 4) < 11
    cl.a[hdr] = 1


def tongue(cl, inset=0.0):
    """Signed distance to the outline of a lappet: straight sides and a round end."""
    r = HALF - 1 - inset
    cy = LAP_H - 4 - (HALF - 1)
    return np.where(cl.y < cy, np.abs(cl.x) - r, np.hypot(cl.x, cl.y - cy) - r)


def lappet(sheet, row, i, kind):
    rng = np.random.default_rng(300 + 20 * row + i)
    cl = sheet.cell(i * CELL, LAP_Y[row], CELL, LAP_H)
    p = cl.pal
    d = tongue(cl)
    metal = row == 0
    gh, gb = grain(cl, rng, "metal" if metal else "cloth")
    base, rim = (BRONZE, BRONZE * 1.10) if metal else (p["lap"], GOLD)
    bulge = 3.4 * np.sqrt(np.clip(1 - (cl.x / (HALF + 4)) ** 2, 0, 1)) + 1.5 * np.clip((cl.y - 30) / 60, 0, 1)
    cl.put(np.ones_like(d), 4 + bulge + gh * (.8 if metal else .5), shade(base, gb * (.80 + .035 * bulge)), .75 if metal else .12)
    cl.put(soft(np.abs(d + 8.4) - 1.1), 4 + bulge - 1.8, shade(base, .50 + 0 * d), .3 if metal else .05)       # groove inside the rim
    e = np.clip(np.abs(d + 3.6) / 4.0, 0, 1)
    cl.over(soft(np.abs(d + 3.6) - 3.9), 6.4 + bulge * .4 + 3.6 * np.sqrt(1 - e * e), shade(rim, gb * (.86 + .20 * (1 - e))), .9)
    cl.put(soft(-d - .2), 2 + 0 * d, shade(rim, .6 + 0 * d), .3)
    y, m = 52, (BRONZE * 1.08 if metal else GOLD)
    h0 = .6
    cl.lay()
    if kind == "rosette":
        rosette(cl, 0, y + 2, 25, m, h0, .9)
    elif kind == "palmette":
        palmette(cl, 0, y + 16, 34, m, h0, .9)
    elif kind == "stud":
        dome(cl, 0, y + 8, 13, 8, m, 0, .9, ring=True)
    elif kind in ("lion", "gorgon"):
        face(cl, 0, y + 2, 27, m, h0, .9, kind == "lion")


def disc(sheet, i):
    cl = sheet.cell(160 * i, DISC_Y, 160, 160)
    rng = np.random.default_rng(500 + i)
    d = np.hypot(cl.x, cl.y - 80)
    gh, gb = grain(cl, rng, "metal")
    cl.put(np.ones_like(d), 5 + 5 * np.sqrt(np.clip(1 - (d / 78) ** 2, 0, 1)) + gh, shade(GOLD, gb * .85), .8)
    cl.lay()
    for r, w, h in ((71, 4.5, 4.5), (57, 2.2, 2.4)):
        e = np.clip(np.abs(d - r) / w, 0, 1)
        cl.over(soft(np.abs(d - r) - w), cl.ground + .5 + h * np.sqrt(1 - e * e), shade(GOLD, gb), .95)
    for k in range(28):
        a = 2 * np.pi * k / 28
        dome(cl, 64 * np.sin(a), 80 - 64 * np.cos(a), 3.6, 3, GOLD * 1.05, .4, .95)
    if i == 0:
        rosette(cl, 0, 80, 48, GOLD, .8, .95, 10)
    else:
        face(cl, 0, 82, 50, GOLD, .6, .95, True)


def bands(sheet):
    rng = np.random.default_rng(600)
    p = sheet.pal
    cl = sheet.cell(BAND_X, DISC_Y, 640, 80)
    gh, gb = grain(cl, rng, "metal")
    cl.put(np.ones_like(cl.x), 5 + .6 * gh, shade(p["lap"], .9 * gb), .15)
    u, v = np.mod(cl.x + 320, 40) / 40, (cl.y - 18) / 44            # meander: 40 px long, 44 high
    grid = ["111111111", "100000000", "101111101", "101000101", "101011101", "101000001", "101111111"]
    g = np.array([[int(q) for q in r[:8]] for r in grid], np.float32)
    iy, ix = np.clip((v * 7).astype(int), 0, 6), np.clip((u * 8).astype(int), 0, 7)
    m = ndi.gaussian_filter(g[iy, ix] * ((v >= 0) & (v < 1)), SS * .55)
    cl.put(np.clip(m * 1.6 - .3, 0, 1), 5 + 3.2 * m, shade(GOLD, gb), .7)
    for y in (6, 74):
        e = np.clip(np.abs(cl.y - y) / 5, 0, 1)
        cl.over(soft(np.abs(cl.y - y) - 5), 6 + 4 * np.sqrt(1 - e * e), shade(GOLD, gb), .8)
    cl = sheet.cell(BAND_X, DISC_Y + 80, 640, 80)
    gh, gb = grain(cl, rng, "cloth")
    cl.put(np.ones_like(cl.x), 5 + 2 * (1 - ((cl.y - 40) / 40) ** 2) + .5 * gh, shade(c("5a3a22"), gb), .22)
    for y in (6, 74):
        e = np.clip(np.abs(cl.y - y) / 5, 0, 1)
        cl.over(soft(np.abs(cl.y - y) - 5), 6 + 3 * np.sqrt(1 - e * e), shade(c("462b18"), gb), .25)
    cl.lay()
    for k in range(16):
        dome(cl, -300 + 40 * k, 40, 11, 7, BRONZE, .4, .9, ring=True)


def cords(sheet):
    rng = np.random.default_rng(700)
    cl = sheet.cell(960, 0, 32, 1024)
    t = np.mod(cl.y, 1024)
    cl.put(np.ones_like(t), 2 + 0 * t, shade(c("6b4a22"), .6 + 0 * t), .1)
    cl.y[:] = t
    cord(cl, 0, 15.5, 1024 / 60, c("b98f4c"), 2, rng, .30, slant=.9)
    cl = sheet.cell(992, 0, 32, 1024)
    cl.put(np.ones_like(cl.x), 3 + 0 * cl.x, shade(GOLD, .45 + 0 * cl.x), .2)
    per = 1024 / 72
    for s in (-1, 1):                                                 # flat braid: two crossing sets of strands
        ph = np.mod(cl.y / per + s * cl.x / 26, 1) - .5
        e = np.clip(np.abs(ph) / .34, 0, 1)
        over = .8 * np.sin(2 * np.pi * (cl.y / per + s * .25)) * s
        cl.over(soft((np.abs(ph) - .34) * per), 4.2 + 2.4 * np.sqrt(1 - e * e) + over, shade(GOLD, .72 + .3 * (1 - e)), .4)


def down(a):
    n = SIZE
    return a.reshape(n, SS, n, SS, *a.shape[2:]).mean((1, 3))


def paint(colour):
    s = Sheet(COLOURS[colour])
    for i, k in enumerate(STRAPS):
        strap(s, i, k)
    for r in (0, 1):
        for i, k in enumerate(LAPPETS[r]):
            lappet(s, r, i, k)
    disc(s, 0); disc(s, 1); bands(s); cords(s)
    return s


def finish(s):
    """Finished maps: diffuse with baked occlusion + alpha, normal (DirectX, green down), specular."""
    h = s.h
    occ = np.zeros_like(h)
    for sig, k in ((1.2, .55), (3.5, .45), (9, .25)):
        occ += k * np.clip(ndi.gaussian_filter(h, sig * SS, mode="nearest") - h, -1.2, 6) * (1.2 / sig ** .6)
    ao = np.clip(1.04 - .20 * occ, .30, 1.16)
    rgb = np.clip(s.rgb * ao[..., None], 0, 1)
    gy, gx = np.gradient(ndi.gaussian_filter(h, SS * .35), 1 / SS)
    k = .85
    nx, ny = -gx * k, -gy * k                                        # y down in the sheet = DirectX green
    n = np.stack([nx, ny, np.ones_like(nx)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    a = down(s.a)
    w = s.a[..., None] + 1e-4                                        # cut-out pixels take the colour of their neighbours
    col = down(rgb * w) / down(w)
    n = down(n); n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return np.dstack([col, a]), n, down(s.spec * np.clip(ao, 0, 1.1))


def mip_alpha(a, ref=.5):
    """Scale the alpha of a mip level so that as much of it passes the alpha test as in the full picture."""
    def f(src, cover):
        lo, hi = .5, 4.0
        for _ in range(18):
            m = (lo + hi) / 2
            lo, hi = (m, hi) if (src * m > ref).mean() < cover else (lo, m)
        return np.clip(src * lo, 0, 1)
    cover = (a > ref).mean()
    return lambda src: f(src, cover)


def mips(img, alpha=False):
    out, cur = [img], img
    fix = mip_alpha(img[..., 3]) if alpha else None
    while cur.shape[0] > 1:
        n = cur.shape[0] // 2
        if alpha:
            w = cur[..., 3:] + 1e-3
            rgb = (cur[..., :3] * w).reshape(n, 2, n, 2, 3).mean((1, 3)) / w.reshape(n, 2, n, 2, 1).mean((1, 3))
            cur = np.dstack([rgb, cur[..., 3].reshape(n, 2, n, 2).mean((1, 3))])
            out.append(np.dstack([rgb, fix(cur[..., 3])]) if n >= 8 else cur)
        else:
            cur = cur.reshape(n, 2, n, 2, -1).mean((1, 3))
            out.append(cur)
    return out


def _blocks(img):
    h, w = img.shape[:2]
    ph, pw = max(4, h), max(4, w)
    if (ph, pw) != (h, w):
        img = np.pad(img, ((0, ph - h), (0, pw - w), (0, 0)), "edge")
    return img.reshape(ph // 4, 4, pw // 4, 4, -1).transpose(0, 2, 1, 3, 4).reshape(-1, 16, img.shape[2])


def _pack565(x):
    q = np.round(np.clip(x, 0, 1) * [31, 63, 31]).astype(np.uint32)
    return q[:, 0] << 11 | q[:, 1] << 5 | q[:, 2]


def _unpack565(v):
    return np.stack([(v >> 11 & 31) / 31, (v >> 5 & 63) / 63, (v & 31) / 31], -1)


def bc1(rgb):
    """BC1 colour blocks (always 4 colours): main axis, then two least squares passes over the end points."""
    b = rgb.astype(np.float64)
    m = b.mean(1, keepdims=True); d = b - m
    cov = np.einsum("nij,nik->njk", d, d)
    v = np.ones((len(b), 3)) + [0, .1, 0]
    for _ in range(8):
        v = np.einsum("nij,nj->ni", cov, v); v /= np.linalg.norm(v, axis=1, keepdims=True) + 1e-12
    t = np.einsum("nij,nj->ni", d, v)
    e0, e1 = m[:, 0] + v * t.max(1)[:, None], m[:, 0] + v * t.min(1)[:, None]
    W = np.array([1, 0, 2 / 3, 1 / 3])
    best = None
    for it in range(3):
        c0, c1 = _pack565(e0), _pack565(e1)
        sw = c0 < c1
        c0, c1 = np.where(sw, c1, c0), np.where(sw, c0, c1)
        p0, p1 = _unpack565(c0), _unpack565(c1)
        pal = p0[:, None] * W[None, :, None] + p1[:, None] * (1 - W)[None, :, None]
        err = ((b[:, :, None] - pal[:, None]) ** 2).sum(-1)
        idx = err.argmin(2); tot = err.min(2).sum(1)
        idx = np.where((c0 == c1)[:, None], 0, idx)
        if best is None:
            best = [c0, c1, idx, tot]
        else:
            k = tot < best[3]
            best = [np.where(k, c0, best[0]), np.where(k, c1, best[1]), np.where(k[:, None], idx, best[2]), np.where(k, tot, best[3])]
        a = W[idx]; q = 1 - a
        A, B, C = (a * a).sum(1), (a * q).sum(1), (q * q).sum(1)
        det = A * C - B * B; ok = det > 1e-6; det = np.where(ok, det, 1)
        x, y = np.einsum("ni,nij->nj", a, b), np.einsum("ni,nij->nj", q, b)
        e0 = np.where(ok[:, None], (x * C[:, None] - y * B[:, None]) / det[:, None], p0)
        e1 = np.where(ok[:, None], (y * A[:, None] - x * B[:, None]) / det[:, None], p1)
    c0, c1, idx, _ = best
    bits = (idx.astype(np.uint64) << (2 * np.arange(16, dtype=np.uint64))).sum(1).astype(np.uint32)
    out = np.zeros(len(b), dtype=[("a", "<u2"), ("b", "<u2"), ("c", "<u4")])
    out["a"], out["b"], out["c"] = c0, c1, bits
    return out


def bc3_alpha(a):
    a = np.round(np.clip(a, 0, 1) * 255)
    a0, a1 = a.max(1), a.min(1)
    a0 = np.where(a0 == a1, np.minimum(a0 + 1, 255), a0); a1 = np.where(a0 == a1, a1 - 1, a1)
    W = np.array([7, 0, 6, 5, 4, 3, 2, 1]) / 7
    pal = a0[:, None] * W + a1[:, None] * (1 - W)
    idx = np.abs(a[:, :, None] - pal[:, None]).argmin(2).astype(np.uint64)
    bits = (idx << (3 * np.arange(16, dtype=np.uint64))).sum(1)
    out = np.zeros((len(a), 8), np.uint8)
    out[:, 0], out[:, 1] = a0, a1
    for k in range(6):
        out[:, 2 + k] = (bits >> np.uint64(8 * k)) & np.uint64(255)
    return out


def dds(path, img, alpha=False):
    """Writes DXT1 (rgb) or DXT5 (rgba) with all mip levels."""
    img = np.asarray(img, np.float64)
    if img.ndim == 2:
        img = np.repeat(img[..., None], 3, 2)
    lv = mips(img, alpha); data = []
    for m in lv:
        b = _blocks(m); col = bc1(b[..., :3])
        if alpha:
            al = bc3_alpha(b[..., 3]); o = np.zeros((len(col), 16), np.uint8)
            o[:, :8] = al; o[:, 8:] = np.frombuffer(col.tobytes(), np.uint8).reshape(-1, 8); data.append(o.tobytes())
        else:
            data.append(col.tobytes())
    n = img.shape[0]
    head = struct.pack("<4s7I44x", b"DDS ", 124, 0xA1007, n, n, len(data[0]), 0, len(lv))
    head += struct.pack("<2I4s5I", 32, 4, b"DXT5" if alpha else b"DXT1", 0, 0, 0, 0, 0) + struct.pack("<5I", 0x401008, 0, 0, 0, 0)
    assert len(head) == 128
    with open(path, "wb") as f:
        f.write(head + b"".join(data))


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    out, cols = args[0], args[1:] or list(COLOURS)
    if len(cols) > 1:                                                # one process per colour, two at a time
        import subprocess
        extra = [a for a in sys.argv[1:] if a.startswith("--")]
        for k in range(0, len(cols), 2):
            jobs = [subprocess.Popen([sys.executable, __file__, out, col, *extra, *(["--no-maps"] if col != cols[0] else [])]) for col in cols[k:k + 2]]
            if any(j.wait() for j in jobs):
                sys.exit("painting failed")
        return
    for col in cols:
        i = int("--no-maps" in sys.argv)
        d, n, sp = finish(paint(col))
        dds(os.path.join(out, f"pteruges_{col}.dds"), d, True)
        if i == 0:
            dds(os.path.join(out, "pteruges_normal.dds"), n * .5 + .5)
            dds(os.path.join(out, "pteruges_specular.dds"), sp)
        if "--png" in sys.argv:
            from PIL import Image
            Image.fromarray((np.clip(d, 0, 1) * 255).astype(np.uint8)).save(os.path.join(out, f"pteruges_{col}.png"))
            if i == 0:
                Image.fromarray(((n * .5 + .5) * 255).astype(np.uint8)).save(os.path.join(out, "pteruges_normal.png"))
                Image.fromarray((np.clip(sp, 0, 1) * 255).astype(np.uint8)).save(os.path.join(out, "pteruges_specular.png"))
        print("painted", col, flush=True)


if __name__ == "__main__":
    main()
