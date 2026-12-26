"""Paints the sheet of the Arabian lamellar armours: three tunics with trousers, patterned borders, trim, belt and brooch.

    python arab_cloth_tex.py <Textures folder of the mod> <output folder> [--png]

Writes arab_cloth.dds (1024) and arab_cloth_normal.dds (512). Same layout as palmyrene_cloth_tex.py: strips of 340 rows with
sleeve, trousers and a column that repeats sideways.
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

import palmyrene_cloth_tex as C
import pteruges_tex as T

SS, STRIP, W = T.SS, C.STRIP, C.COLUMN_W
SCROLL, PLAIN, TRIM, LEATHER, STUDS, BROOCH = (4, 64), C.PLAIN, (192, 28), (226, 34), (266, 30), (300, 38)      # row and height inside the strip
EDGE = 51                                                        # the border ends here, below it is its pale edge
c = T.c
LOOKS = [dict(tunic=c("d0a020"), trim=c("e6d8a4"), line=c("b89a50"), legs=c("d2cec6"), ground=c("467c5a"), figure=c("eadfa8"), band=c("7e2426"), stud=c("c98c80"), cuff=(428, 446)),
         dict(tunic=c("c8bda2"), trim=c("7c2224"), line=c("c8a048"), legs=c("6c5638"), ground=c("741e24"), figure=c("d8b458"), band=c("27405e"), stud=c("cbb88c"), cuff=(428, 446)),
         dict(tunic=c("7a1c2a"), trim=c("d2ac54"), line=c("7a5a20"), legs=c("cfc6b4"), ground=c("1f3a60"), figure=c("e0c070"), band=c("5a3a1c"), stud=c("d8b868"), cuff=(428, 446))]


def scroll(h):
    """Running wave: one round spiral after the other, each linked to the next by a line that rises over it. 1 on the line, 0 beside it."""
    n, z, r = 6, 3, 17.5
    im = Image.new("L", (W * SS * z, h * SS * z)); d = ImageDraw.Draw(im); q = SS * z
    step, y = W / n, EDGE / 2 + 1.5
    for i in range(-1, n + 1):
        x = step * (i + .5)
        t = np.linspace(0, 1, 90)
        a = -np.pi * .62 + t * 2 * np.pi * 1.72                       # from the top left over the right side inwards (rows grow downwards)
        rr = r * (1 - .86 * t ** .85)
        curl = np.c_[x + rr * np.cos(a), y + rr * np.sin(a)]
        p0 = np.array([x - step + r * .30, y + r * .80]); p3 = curl[0]     # leaves the spiral before at its foot
        u = curl[0] - curl[1]; u /= np.linalg.norm(u)
        p1, p2 = p0 + [step * .42, r * .12], p3 + u * step * .30
        s = np.linspace(0, 1, 40)[:-1, None]
        link = p0 * (1 - s) ** 3 + 3 * p1 * s * (1 - s) ** 2 + 3 * p2 * s * s * (1 - s) + p3 * s ** 3
        pts = np.r_[link, curl]
        width = np.r_[np.linspace(2.6, 5.0, len(link)), np.linspace(5.0, 3.4, len(curl))]      # swells like a brush stroke
        for (px, py), w in zip(pts, width):
            d.ellipse([(px - w / 2) * q, (py - w / 2) * q, (px + w / 2) * q, (py + w / 2) * q], fill=255)
        for a_, b_, w in zip(pts, pts[1:], width):
            d.line([tuple(a_ * q), tuple(b_ * q)], fill=255, width=int(w * q))
    return np.asarray(im.resize((W * SS, h * SS), Image.LANCZOS), float) / 255


def column(s, k, look):
    rng = np.random.default_rng(60 + k)

    def area(part):
        y = k * STRIP + part[0]
        q = slice(y * SS, (y + part[1]) * SS), slice(C.COLUMN_X * SS, (C.COLUMN_X + W) * SS)
        return s.h[q], s.rgb[q], *np.mgrid[0:part[1] * SS, 0:W * SS].astype(float) / SS
    mix = lambda a, b, m: a + (b - a) * m[..., None]
    # embroidered border: running wave, below it a pale edge
    h, rgb, y, x = area(SCROLL); wh, wc = C.weave(rng, SCROLL[1], W)
    fig = scroll(SCROLL[1])
    hem = T.soft(EDGE - y, .8); line = T.soft(np.minimum(np.abs(y - EDGE), y) - 1.0, .8)
    col = mix(mix(mix(np.ones_like(rgb) * look["ground"], look["figure"], fig), look["figure"], hem), look["ground"] * .35, line)
    rgb[:] = col * wc[..., None]; h[:] = wh + 1.2 * ndi.gaussian_filter(np.maximum(fig, hem), SS * .5) - .8 * line
    # plain cloth
    h, rgb, y, x = area(PLAIN); wh, wc = C.weave(rng, PLAIN[1], W); f = C.tiled(rng, PLAIN[1], W, 40, 6)
    h[:] = wh + 1.2 * f; rgb[:] = look["tunic"] * (wc * (1 + .08 * f))[..., None]
    # woven trim
    h, rgb, y, x = area(TRIM); wh, wc = C.weave(rng, TRIM[1], W)
    seam = T.soft(np.abs(np.abs(y - 14) - 10.5) - .8, .8)
    rgb[:] = mix(np.ones_like(rgb) * look["trim"], look["line"], seam * .8) * wc[..., None]; h[:] = wh + .8 - 1.0 * seam
    # belt
    h, rgb, y, x = area(LEATHER); f, g = C.tiled(rng, LEATHER[1], W, 2, 12), C.tiled(rng, LEATHER[1], W, .6, .8)
    q = np.abs(y - 17) / 17; seam = T.soft(np.abs(q - .74) * 17 - .8, .8) * (.35 + .65 * (np.sin(2 * np.pi * x / (W / 48)) > -.4))
    h[:] = 2.2 * np.sqrt(np.clip(1 - q ** 4, 0, 1)) + .18 * f + .10 * g - .9 * seam
    rgb[:] = c("5e3a20") * ((.92 + .07 * f + .06 * g) * (1 - .35 * seam) * (1 - .35 * T.soft(15.5 - np.abs(y - 17), 1) * 0))[..., None]
    # band of square plaques with a stud
    h, rgb, y, x = area(STUDS); wh, wc = C.weave(rng, STUDS[1], W)
    step = W / 14; u, v = x % step - step / 2, y - 15
    sq = T.soft(np.maximum(np.abs(u) - 6.8, np.abs(v) - 8.5), .8); r = np.hypot(u, v); dot = T.soft(r - 2.8, .8)
    col = mix(mix(np.ones_like(rgb) * look["band"], look["stud"], sq), look["band"] * .6, dot)
    rgb[:] = col * (wc * (1 - .45 * T.soft(np.abs(y - 15) * -1 + 13.6, .8)))[..., None]
    h[:] = wh + 1.4 * sq + 1.2 * dot * np.sqrt(np.clip(1 - (r / 3.2) ** 2, 0, 1))
    # brooch (enamel with a ring of pearls), plain bronze and dark iron beside it
    h, rgb, y, x = area(BROOCH); u, v = x - 19, y - 19
    r, a = np.hypot(u, v), np.arctan2(v, u)
    bronze = np.ones_like(rgb) * c("a8803a") * (1 + .10 * C.tiled(rng, BROOCH[1], W, 1.5, 1.5))[..., None]
    pearl = np.hypot(r - 13.2, ((a / (2 * np.pi) * 14) % 1 - .5) * 2 * np.pi * 13.2 / 14)
    core, pe = T.soft(r - 7.6, .8), T.soft(pearl - 2.3, .7)
    dark = T.soft(np.abs(r - 13.2) - 3.6, .8)
    col = mix(mix(mix(bronze, c("2a2018"), dark), c("e2dccb"), pe), c("a02a28"), core)
    rgb[:] = np.where((x < 40)[..., None], col, bronze)
    h[:] = np.where(x < 40, 1.8 * pe + 2.4 * core * np.sqrt(np.clip(1 - (r / 8.2) ** 2, 0, 1)) - .8 * dark, 0)


def paint(textures):
    pic = lambda n: np.asarray(Image.open(os.path.join(textures, n + ".dds")).convert("RGB"), float) / 255
    cloth, bump = pic("bosphoran_tunic_1").mean(2), pic("bosphoran_tunic_normal")
    s = T.Sheet(T.COLOURS["brown"])
    for k, look in enumerate(LOOKS):
        column(s, k, look)
    rgb, n, _ = T.finish(s)
    rgb, n = rgb[..., :3], n * .5 + .5
    for k, look in enumerate(LOOKS):
        for (x, y, w, hh), to, tint in ((C.SLEEVE, 0, look["tunic"]), (C.TROUSERS, C.TROUSERS_X, look["legs"])):
            q = cloth[y:y + hh, x:x + w]
            light = np.clip(q / np.median(q[q > .05]), .45, 1.45)
            col = tint * light[..., None]
            if to == 0:
                a, b = look["cuff"]
                col[:, a:b] = look["trim"] * light[:, a:b, None]; col[:, a - 1:a + 1] *= .55
            t = slice(k * STRIP, k * STRIP + hh), slice(to, to + w)
            rgb[t], n[t] = col, bump[y:y + hh, x:x + w]
    near = ndi.distance_transform_edt(rgb.max(2) < .004, return_distances=False, return_indices=True)      # no black in the mipmaps
    return rgb[tuple(near)] * .86, n[tuple(near)]


if __name__ == "__main__":
    rgb, n = paint(sys.argv[1])
    out = sys.argv[2]
    n = n.reshape(512, 2, 512, 2, 3).mean((1, 3)); v = n * 2 - 1; n = v / np.linalg.norm(v, axis=2, keepdims=True) * .5 + .5
    T.dds(os.path.join(out, "arab_cloth.dds"), np.clip(rgb, 0, 1))
    T.dds(os.path.join(out, "arab_cloth_normal.dds"), n)
    if "--png" in sys.argv:
        for name, m in (("", rgb), ("_normal", n)):
            Image.fromarray((np.clip(m, 0, 1) * 255).astype(np.uint8)).save(os.path.join(out, f"arab_cloth{name}.png"))
