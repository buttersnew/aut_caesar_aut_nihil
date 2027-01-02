"""Synthetic heightmaps and painted masks for the in-game test scenes of the scene generator.

One landscape per test scene (KINDS, scene names in NAMES; the README lists what each tests), e.g.

    battle     a 352 m river valley with a road, a river about 18 m wide, hills on both banks
    landscape  a 900 m mixed landscape: a wide river, rolling hills, a massif, forest and a road
    tint       flat calibration strips for the tint and paint layers

    python synth.py <kind> <outdir>      # only write the inputs (scene_gen.py --demo does this too)

`make(kind, outdir)` writes height.png (16-bit, 1 cm units), color.png, water.png, forest.png
and returns the parameters the generator needs.  Arrays are built in world orientation (x first,
y up) and written with y up, which is how the generator reads images.
"""
import json
import os

import numpy as np
from scipy.ndimage import gaussian_filter

from pngio import write_png

HEIGHT_SCALE = 0.01              # metres per 16-bit height unit (1 cm)


def _smooth(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3.0 - 2.0 * x)


def _fbm(rng, shape, cell, octaves):
    """Smooth noise of unit standard deviation; octaves are (wavelength_m, amplitude)."""
    out = np.zeros(shape, np.float64)
    for wl, amp in octaves:
        n = gaussian_filter(rng.normal(size=shape), sigma=max(wl / cell, 0.5), mode="reflect")
        # centre each octave: a long wavelength on a small map is nearly constant, and without
        # this its offset would dominate after dividing by the (small) standard deviation
        n = n - float(n.mean())
        out += amp * n / max(float(n.std()), 1e-9)
    return out


def _slope(z, cell):
    gy, gx = np.gradient(z, cell)
    return np.degrees(np.arctan(np.hypot(gx, gy)))


def _grade(rgb, mask, color, strength=1.0):
    """Blend a colour into the paint image where mask is true (0..1 weights)."""
    w = (np.clip(mask, 0.0, 1.0) * strength)[..., None]
    rgb[:] = rgb * (1.0 - w) + np.asarray(color, np.float64) * w


def _hexcolor(palette):
    return np.array(palette, np.float64)


def _write_world(path, arr):
    """world array (nx, ny[, c]) with x first, y up -> PNG top-down."""
    if arr.ndim == 2:
        img = np.flipud(arr.T)
    else:
        img = np.flipud(np.transpose(arr, (1, 0, 2)))
    write_png(path, np.ascontiguousarray(img))


def _paint_variation(rng, n, cell, strength=7.0):
    return (_fbm(rng, (n, n), cell, [(45, 4.5), (14, 2.2), (5, 0.8)]) * strength / 7.0
            + rng.uniform(-3.0, 3.0, (n, n)))


def make_battle(seed=11, n=512, size=352.0):
    rng = np.random.default_rng(seed)
    cell = size / (n - 1)
    xs = np.linspace(0.0, size, n)
    X, Y = np.meshgrid(xs, xs, indexing="ij")
    t = Y / size

    xc = 176.0 + 38.0 * np.sin(2 * np.pi * t + 0.5) + 9.0 * np.sin(2 * np.pi * 2.7 * t + 1.3)
    dxc = (38.0 * 2 * np.pi / size * np.cos(2 * np.pi * t + 0.5)
           + 9.0 * 2 * np.pi * 2.7 / size * np.cos(2 * np.pi * 2.7 * t + 1.3))
    width = 18.0 + 4.0 * np.sin(2 * np.pi * 1.7 * t + 0.2)
    d = np.abs(X - xc) / np.sqrt(1.0 + dxc * dxc)
    edge = width / 2.0
    off = np.maximum(d - edge, 0.0)

    floor = 5.0 + 2.5 * (X / size) + 1.5 * (Y / size) \
        + 1.1 * _fbm(rng, (n, n), cell, [(180, 1.0)])
    rise = 26.0 * (1.0 - np.exp(-off / 70.0))
    hills = _fbm(rng, (n, n), cell, [(120, 5.0), (55, 2.2), (24, 0.7)]) \
        * (1.0 - np.exp(-off / 25.0))
    micro = _fbm(rng, (n, n), cell, [(18, 0.45)]) * (1.0 - np.exp(-off / 6.0))
    z_land = floor + rise + hills + micro
    cut = 3.0 * (1.0 - _smooth((d - (edge - 2.0)) / 4.0))
    z = z_land - cut
    water = d < edge
    z = z - z.min() + 6.0

    slope = _slope(z_land, cell)
    # forest patches on gentle ground away from the river
    eligible = (off > 25.0) & (slope < 26.0)
    score = _fbm(rng, (n, n), cell, [(95, 1.0), (45, 0.35)])
    thr = np.quantile(score[eligible], 0.68)
    forest = eligible & (score > thr)

    pal = {"turf": (92, 122, 58), "forest": (70, 92, 52), "steppe": (150, 142, 92),
           "earth": (124, 96, 66), "pebbles": (136, 138, 132), "gray_stone": (124, 118, 108),
           "brown_stone": (122, 100, 78), "path": (164, 140, 100)}
    var = _paint_variation(rng, n, cell)
    rgb = _hexcolor(pal["turf"])[None, None, :] + var[..., None] * np.array([0.9, 1.0, 0.85])

    # dry steppe on some sunny hillsides
    sscore = _fbm(rng, (n, n), cell, [(130, 1.0), (60, 0.3)])
    elig2 = (off > 55.0) & (slope < 15.0)
    if elig2.any():
        st = _smooth((sscore - np.quantile(sscore[elig2], 0.72)) / 0.35) * elig2
        _grade(rgb, st, pal["steppe"], 0.75)
    # rock on steep slopes
    _grade(rgb, _smooth((slope - 17.0) / 6.0), pal["brown_stone"], 0.9)
    _grade(rgb, _smooth((slope - 24.0) / 7.0), pal["gray_stone"], 0.95)
    # river banks
    banks = (_smooth((edge + 12.0 - d) / 12.0)) * (d >= edge)
    _grade(rgb, banks, pal["earth"], 0.8)
    _grade(rgb, (d >= edge) & (d < edge + 3.0), pal["pebbles"], 0.8)
    # a curving road from west to east
    road_d = np.abs(Y - (176.0 + 14.0 * np.sin((X - 40.0) / 65.0)))
    _grade(rgb, 1.0 - _smooth((road_d - 2.2) / 2.2), pal["path"], 0.85)
    # forest and water on top
    _grade(rgb, forest.astype(np.float64), pal["forest"], 0.85)
    _grade(rgb, water.astype(np.float64), pal["pebbles"], 0.95)
    rgb += rng.uniform(-5.0, 5.0, (n, n, 1))
    rgb = np.clip(rgb, 0, 255).astype(np.uint8)

    return {"name": "river_battle", "size_x": size, "size_y": size, "detail": 2.0,
            "biome": "plain", "outer": "outer_terrain_plain", "seed": seed,
            "n": n, "z": z, "rgb": rgb, "water": water, "forest": forest}


def make_landscape(seed=23, n=768, size=900.0):
    rng = np.random.default_rng(seed)
    cell = size / (n - 1)
    xs = np.linspace(0.0, size, n)
    X, Y = np.meshgrid(xs, xs, indexing="ij")
    t = X / size

    yc = 430.0 + 150.0 * np.sin(2 * np.pi * 1.15 * t + 0.3) \
        + 35.0 * np.sin(2 * np.pi * 2.6 * t + 0.9)
    dyc = (150.0 * 2 * np.pi * 1.15 / size * np.cos(2 * np.pi * 1.15 * t + 0.3)
           + 35.0 * 2 * np.pi * 2.6 / size * np.cos(2 * np.pi * 2.6 * t + 0.9))
    width = 32.0 + 8.0 * np.sin(2 * np.pi * 1.9 * t + 1.0)
    d = np.abs(Y - yc) / np.sqrt(1.0 + dyc * dyc)
    edge = width / 2.0
    off = np.maximum(d - edge, 0.0)

    floor = 16.0 + 3.0 * _fbm(rng, (n, n), cell, [(260, 1.0)])
    hills = _fbm(rng, (n, n), cell, [(340, 30.0), (170, 13.0), (85, 5.5), (38, 1.8), (17, 0.5)])
    hills = hills - hills.min()
    massif = (70.0 * np.exp(-(((X - 690.0) ** 2 + (Y - 690.0) ** 2) / (2 * 170.0 ** 2)))
              + 40.0 * np.exp(-(((X - 180.0) ** 2 + (Y - 640.0) ** 2) / (2 * 110.0 ** 2))))
    blend = 1.0 - np.exp(-off / 90.0)
    z_land = floor + np.maximum(hills + massif, 0.0) * blend
    cut = 4.0 * (1.0 - _smooth((d - (edge - 3.0)) / 6.0))
    z = z_land - cut
    water = d < edge
    z = z - z.min() + 6.0

    slope = _slope(z_land, cell)
    eligible = (off > 35.0) & (slope < 27.0)
    score = _fbm(rng, (n, n), cell, [(210, 1.0), (95, 0.4), (42, 0.15)])
    thr = np.quantile(score[eligible], 0.62)
    forest = eligible & (score > thr)

    pal = {"turf": (92, 122, 58), "forest": (70, 92, 52), "steppe": (150, 142, 92),
           "earth": (124, 96, 66), "pebbles": (136, 138, 132), "gray_stone": (124, 118, 108),
           "brown_stone": (122, 100, 78), "path": (164, 140, 100)}
    var = _paint_variation(rng, n, cell, 8.0)
    rgb = _hexcolor(pal["turf"])[None, None, :] + var[..., None] * np.array([0.9, 1.0, 0.85])

    sscore = _fbm(rng, (n, n), cell, [(230, 1.0), (100, 0.35)])
    elig2 = (off > 45.0) & (slope < 14.0)
    if elig2.any():
        st = _smooth((sscore - np.quantile(sscore[elig2], 0.7)) / 0.35) * elig2
        _grade(rgb, st, pal["steppe"], 0.75)
    _grade(rgb, _smooth((slope - 17.0) / 6.0), pal["brown_stone"], 0.9)
    _grade(rgb, _smooth((slope - 24.0) / 7.0), pal["gray_stone"], 0.95)
    high = _smooth((z_land - np.quantile(z_land, 0.93)) / 14.0)
    _grade(rgb, high, pal["gray_stone"], 0.8)
    banks = (_smooth((edge + 14.0 - d) / 14.0)) * (d >= edge)
    _grade(rgb, banks, pal["earth"], 0.8)
    _grade(rgb, (d >= edge) & (d < edge + 4.0), pal["pebbles"], 0.8)
    road_d = np.abs(Y - (0.68 * X + 80.0 + 55.0 * np.sin(X / 130.0))) / np.sqrt(1.0 + 0.68 ** 2)
    _grade(rgb, 1.0 - _smooth((road_d - 3.0) / 3.0), pal["path"], 0.85)
    _grade(rgb, forest.astype(np.float64), pal["forest"], 0.85)
    _grade(rgb, water.astype(np.float64), pal["pebbles"], 0.95)
    rgb += rng.uniform(-5.0, 5.0, (n, n, 1))
    rgb = np.clip(rgb, 0, 255).astype(np.uint8)

    return {"name": "mixed_landscape", "size_x": size, "size_y": size, "detail": 4.0,
            "biome": "plain", "outer": "outer_terrain_plain", "seed": seed,
            "n": n, "z": z, "rgb": rgb, "water": water, "forest": forest}


# ------------------------------------------------------------------------------------------------
# The eight further test scenes.  Together with battle and landscape they cover all four biomes,
# all four face sizes, water from a mask, from a level and none, sea at the map edge, an island,
# several channels, a scene without a colour map, and non-square maps.

PAL = {"turf": (92, 122, 58), "forest": (70, 92, 52), "steppe": (150, 142, 92),
       "earth": (124, 96, 66), "pebbles": (136, 138, 132), "gray_stone": (124, 118, 108),
       "brown_stone": (122, 100, 78), "path": (164, 140, 100), "desert": (196, 174, 122),
       "snow": (118, 124, 66)}       # ACAN's "snow" ground is Mediterranean grass


def _grid(size_x, size_y, res):
    """World grids X, Y (x first) with about `res` metres per pixel, and the real spacing."""
    nx = int(round(size_x / res)) + 1
    ny = int(round(size_y / res)) + 1
    X, Y = np.meshgrid(np.linspace(0.0, size_x, nx), np.linspace(0.0, size_y, ny), indexing="ij")
    return X, Y, size_x / (nx - 1)


def _variation(rng, shape, cell, strength=7.0):
    return (_fbm(rng, shape, cell, [(45, 4.5), (14, 2.2), (5, 0.8)]) * strength / 7.0
            + rng.uniform(-3.0, 3.0, shape))


def _paint(rng, base, cell, layers, strength=7.0):
    """Paint image: the base spec with variation, then (weight, spec, opacity) layers in order."""
    shape = layers[0][0].shape if layers else None
    var = _variation(rng, shape, cell, strength)
    rgb = np.asarray(PAL[base], np.float64)[None, None, :] + var[..., None] * np.array([0.9, 1.0, 0.85])
    for mask, spec, k in layers:
        _grade(rgb, np.asarray(mask, np.float64), PAL[spec], k)
    rgb += rng.uniform(-5.0, 5.0, shape + (1,))
    return np.clip(rgb, 0, 255).astype(np.uint8)


def _river(along, across, size, centre, waves, width):
    """Distance from a meandering centre line across = f(along); returns (d, edge)."""
    t = along / size
    c = centre + sum(a * np.sin(2 * np.pi * f * t + p) for a, f, p in waves)
    dc = sum(a * 2 * np.pi * f / size * np.cos(2 * np.pi * f * t + p) for a, f, p in waves)
    d = np.abs(across - c) / np.sqrt(1.0 + dc * dc)
    edge = width(t) / 2.0 if callable(width) else width / 2.0
    return d, edge


def _patches(rng, shape, cell, eligible, share, octaves):
    score = _fbm(rng, shape, cell, octaves)
    if not eligible.any():
        return np.zeros(shape, bool)
    return eligible & (score > np.quantile(score[eligible], 1.0 - share))


def _result(name, sx, sy, detail, biome, outer, seed, z, rgb=None, water=None, forest=None,
            water_level=None, density=1.0, note=""):
    return {"name": name, "size_x": sx, "size_y": sy, "detail": detail, "biome": biome,
            "outer": outer, "seed": seed, "z": z, "rgb": rgb, "water": water, "forest": forest,
            "water_level": water_level, "density": density, "note": note}


def make_steppe(seed=31):
    """500 m open steppe, 2 m faces, no water: rolling ground, a low ridge and a track."""
    rng = np.random.default_rng(seed)
    X, Y, cell = _grid(500.0, 500.0, 1.0)
    sh = X.shape
    z = 12.0 + _fbm(rng, sh, cell, [(260, 4.0), (120, 2.0), (45, 0.6)])
    z += 11.0 * np.exp(-((X - 380.0) ** 2) / (2 * 60.0 ** 2)) * (0.6 + 0.4 * np.sin(Y / 90.0))
    z = z - z.min() + 2.0
    slope = _slope(z, cell)
    low = _smooth((np.quantile(z, 0.25) - z) / 2.0)
    earth = _smooth((_fbm(rng, sh, cell, [(70, 1.0)]) - 1.0) / 0.5)
    road = np.abs(Y - (250.0 + 40.0 * np.sin(X / 110.0)))
    rgb = _paint(rng, "steppe", cell, [
        (low, "turf", 0.7), (earth, "earth", 0.6),
        (_smooth((slope - 12.0) / 5.0), "brown_stone", 0.8),
        (1.0 - _smooth((road - 2.0) / 2.0), "path", 0.85)])
    return _result("steppe_plain", 500.0, 500.0, 2.0, "steppe", "outer_terrain_steppe", seed, z,
                   rgb, note="steppe, no water, 2 m faces")


def make_wadi(seed=37):
    """600 m desert with a dry wadi canyon and a steep mesa, 3 m faces, no water."""
    rng = np.random.default_rng(seed)
    X, Y, cell = _grid(600.0, 600.0, 1.0)
    sh = X.shape
    d, edge = _river(Y, X, 600.0, 300.0, [(90.0, 1.2, 0.4), (25.0, 3.1, 1.0)], 14.0)
    plateau = 32.0 + _fbm(rng, sh, cell, [(220, 3.0), (80, 1.2), (25, 0.4)])
    z = plateau - 24.0 * (1.0 - _smooth((d - edge) / 38.0))
    mesa = np.hypot(X - 140.0, Y - 460.0) + 6.0 * _fbm(rng, sh, cell, [(30, 1.0)])
    z += 26.0 * _smooth((70.0 - mesa) / 9.0)
    z += 2.0 * np.sin(X / 23.0 + 0.4 * np.sin(Y / 31.0)) * _smooth((X - 420.0) / 60.0)   # dunes
    z = z - z.min() + 2.0
    slope = _slope(z, cell)
    rgb = _paint(rng, "desert", cell, [
        (_smooth((edge + 25.0 - d) / 20.0), "earth", 0.5),
        (_smooth((slope - 16.0) / 6.0), "brown_stone", 0.9),
        (_smooth((slope - 27.0) / 6.0), "gray_stone", 0.9),
        (d < edge + 2.0, "pebbles", 0.85)])
    return _result("desert_wadi", 600.0, 600.0, 3.0, "desert", "outer_terrain_desert", seed, z,
                   rgb, note="desert, dry canyon and mesa, 3 m faces")


def make_med_coast(seed=41):
    """800 m Mediterranean coast, 5 m faces: hills and a rocky massif down to a bay, olive and
    cypress groves, a path from the beach inland.  ACAN's Mediterranean is the snow region."""
    rng = np.random.default_rng(seed)
    X, Y, cell = _grid(800.0, 800.0, 1.6)
    sh = X.shape
    ys = 120.0 + 110.0 * np.exp(-((X - 460.0) / 120.0) ** 2) + 12.0 * np.sin(X / 45.0)
    inland = Y - ys
    sea = inland < 0.0
    h = 75.0 * _smooth((inland - 40.0) / 420.0)
    h += 80.0 * np.exp(-((X - 170.0) ** 2 + (Y - 640.0) ** 2) / (2 * 105.0 ** 2))     # massif
    # rocky headland east of the bay, fading out inland so it is not a straight ridge
    h += (30.0 * _smooth((X - 640.0) / 70.0) * _smooth((inland + 10.0) / 30.0)
          * np.exp(-np.maximum(inland, 0.0) / 140.0))
    z = 6.0 + 0.06 * np.clip(inland, -40.0, 30.0) + h
    z += _fbm(rng, sh, cell, [(120, 1.0), (40, 0.45)]) * (1.5 + 0.12 * h) * _smooth(inland / 30.0)
    z = z - z.min() + 2.0
    slope = _slope(z, cell)
    road = np.abs(X - (460.0 + 50.0 * np.sin(Y / 90.0)))
    road = np.where(inland > 0.0, road, 1e9)
    groves = _patches(rng, sh, cell, (inland > 60.0) & (slope < 20.0) & (road > 8.0)
                      & (z > np.quantile(z, 0.2)) & (z < np.quantile(z, 0.8)),
                      0.35, [(90, 1.0), (35, 0.4)])
    dry = _smooth((_fbm(rng, sh, cell, [(60, 1.0)]) - 0.8) / 0.5) * (inland > 20.0)
    rgb = _paint(rng, "snow", cell, [
        (dry, "earth", 0.55),
        (_smooth((slope - 16.0) / 6.0), "brown_stone", 0.8),
        (_smooth((slope - 26.0) / 6.0), "gray_stone", 0.9),
        ((inland >= 0.0) & (inland < 12.0), "pebbles", 0.7),
        (groves, "forest", 0.8),
        (1.0 - _smooth((road - 2.5) / 2.5), "path", 0.85),
        (sea, "pebbles", 0.95)])
    return _result("med_coast", 800.0, 800.0, 5.0, "mediterranean", "outer_terrain_beach_med", seed,
                   z, rgb, water=sea, forest=groves,
                   note="Mediterranean hills down to a bay, olive and cypress groves, 5 m faces")


def make_tint_test(seed=67):
    """240 x 160 m calibration scene, 2 m faces, nearly flat: tint and paint strips are written by
    scene_gen (ground.calibration), the inputs here are only the gentle terrain."""
    rng = np.random.default_rng(seed)
    X, Y, cell = _grid(240.0, 160.0, 0.5)
    z = 5.0 + 0.6 * _fbm(rng, X.shape, cell, [(60, 1.0)])
    z = z - z.min() + 2.0
    out = _result("tint_test", 240.0, 160.0, 2.0, "plain", "outer_terrain_plain", seed, z,
                  note="calibration: tint and paint strips")
    out["calibration"] = True
    return out


def make_lake(seed=43):
    """500 x 320 m lake shore, 2 m faces; the water comes from --water-level, not from a mask."""
    rng = np.random.default_rng(seed)
    X, Y, cell = _grid(500.0, 320.0, 0.8)
    sh = X.shape
    r = np.hypot(X - 250.0, (Y - 150.0) / 0.75) + 22.0 * _fbm(rng, sh, cell, [(120, 1.0)])
    up = _smooth((r - 60.0) / 150.0)
    hills = _fbm(rng, sh, cell, [(110, 4.0), (40, 1.2)])
    # hills only rise: the water comes from a level, so any dip below it would become a pond
    z = 6.0 + 16.0 * up + 0.8 * (hills - hills.min()) * _smooth((r - 90.0) / 80.0)
    level = 8.0
    slope = _slope(z, cell)
    forest = _patches(rng, sh, cell, (z > level + 4.0) & (slope < 25.0), 0.4, [(90, 1.0), (40, 0.3)])
    rgb = _paint(rng, "turf", cell, [
        (_smooth((slope - 17.0) / 6.0), "brown_stone", 0.9),
        ((z > level - 0.3) & (z < level + 1.0), "pebbles", 0.8),
        ((z >= level + 1.0) & (z < level + 2.5), "earth", 0.6),
        (forest, "forest", 0.85),
        (z <= level, "pebbles", 0.95)])
    return _result("lake_shore", 500.0, 320.0, 2.0, "plain", "outer_terrain_plain_2", seed, z, rgb,
                   forest=forest, water_level=level, note="lake from --water-level, non-square")


def make_forest_clearing(seed=47):
    """300 m forest with a clearing and a path, 2 m faces, no colour map (paint from the terrain)."""
    rng = np.random.default_rng(seed)
    X, Y, cell = _grid(300.0, 300.0, 0.6)
    sh = X.shape
    z = 20.0 + _fbm(rng, sh, cell, [(150, 5.0), (60, 2.0), (20, 0.5)])
    z = z - z.min() + 2.0
    clearing = np.hypot(X - 150.0, Y - 150.0) + 12.0 * _fbm(rng, sh, cell, [(40, 1.0)]) < 55.0
    path = (np.abs(X - (150.0 + 20.0 * np.sin(Y / 40.0))) < 3.0) & (Y < 150.0)
    forest = _patches(rng, sh, cell, ~clearing & ~path, 0.88, [(30, 1.0)])
    return _result("forest_clearing", 300.0, 300.0, 2.0, "plain", "outer_terrain_forest", seed, z,
                   forest=forest, density=3.0, note="dense forest, no colour map")


def make_island(seed=53):
    """400 m wide river with an island, 2 m faces: the island needs its own ford."""
    rng = np.random.default_rng(seed)
    X, Y, cell = _grid(400.0, 400.0, 0.8)
    sh = X.shape
    d, edge = _river(Y, X, 400.0, 200.0, [(30.0, 0.8, 0.2), (8.0, 2.3, 1.1)], 50.0)
    off = np.maximum(d - edge, 0.0)
    z = (5.0 + 18.0 * (1.0 - np.exp(-off / 60.0))
         + _fbm(rng, sh, cell, [(110, 4.0), (40, 1.2)]) * (1.0 - np.exp(-off / 20.0)))
    z -= 3.0 * (1.0 - _smooth((d - (edge - 3.0)) / 5.0))
    t = Y / 400.0
    xc = 200.0 + 30.0 * np.sin(2 * np.pi * 0.8 * t + 0.2) + 8.0 * np.sin(2 * np.pi * 2.3 * t + 1.1)
    isl = np.hypot((X - xc) / 12.0, (Y - 200.0) / 48.0)
    island = isl < 1.0
    z = np.where(island, 5.6 + 1.5 * _smooth((1.0 - isl) / 0.5), z)
    water = (d < edge) & ~island
    z = z - z.min() + 6.0
    slope = _slope(z, cell)
    forest = _patches(rng, sh, cell, (off > 30.0) & (slope < 24.0), 0.35, [(90, 1.0), (40, 0.3)])
    forest |= island & (isl < 0.6)
    rgb = _paint(rng, "turf", cell, [
        (_smooth((slope - 17.0) / 6.0), "brown_stone", 0.9),
        (_smooth((edge + 10.0 - d) / 10.0) * (d >= edge), "earth", 0.7),
        (island & (isl >= 0.6), "pebbles", 0.7),
        (forest, "forest", 0.85),
        (water, "pebbles", 0.95)])
    return _result("island_crossing", 400.0, 400.0, 2.0, "plain", "outer_terrain_river_1", seed, z,
                   rgb, water=water, forest=forest, note="wide river with an island")


def make_marsh(seed=59):
    """450 m flat land cut by three channels, 3 m faces: needs a ford over each."""
    rng = np.random.default_rng(seed)
    X, Y, cell = _grid(450.0, 450.0, 0.9)
    sh = X.shape
    z = 4.0 + 6.0 * (Y / 450.0) + _fbm(rng, sh, cell, [(140, 1.2), (40, 0.4)])
    water = np.zeros(sh, bool)
    near = np.zeros(sh)
    for cx, ph, w in ((100.0, 0.3, 11.0), (230.0, 1.7, 9.0), (355.0, 2.9, 13.0)):
        d, edge = _river(Y, X, 450.0, cx, [(22.0, 1.4, ph), (7.0, 3.3, ph * 2)], w)
        water |= d < edge
        z -= 2.0 * (1.0 - _smooth((d - (edge - 2.0)) / 4.0))
        near = np.maximum(near, _smooth((edge + 12.0 - d) / 12.0) * (d >= edge))
    z = z - z.min() + 4.0
    tufts = _smooth((_fbm(rng, sh, cell, [(35, 1.0)]) - 0.6) / 0.4)
    rgb = _paint(rng, "turf", cell, [
        (tufts, "steppe", 0.6), (near, "earth", 0.75), (water, "pebbles", 0.95)])
    return _result("marsh_channels", 450.0, 450.0, 3.0, "plain", "outer_terrain_plain_3", seed, z,
                   rgb, water=water, note="three channels, 3 m faces")


def make_coast(seed=61):
    """600 x 400 m desert coast, 4 m faces: sea along the south edge, beach, dunes, a headland."""
    rng = np.random.default_rng(seed)
    X, Y, cell = _grid(600.0, 400.0, 1.2)
    sh = X.shape
    ys = 110.0 + 25.0 * np.sin(X / 90.0) + 10.0 * np.sin(X / 37.0 + 0.5)
    inland = Y - ys
    sea = inland < 0.0
    z = 6.0 + np.clip(inland, -40.0, None) * 0.06
    z += _smooth((inland - 40.0) / 60.0) * (3.0 * np.sin(X / 21.0 + np.sin(Y / 17.0))
                                            + _fbm(rng, sh, cell, [(120, 4.0), (40, 1.0)]))
    z += 22.0 * _smooth((X - 470.0) / 30.0) * _smooth((inland + 5.0) / 25.0)       # headland
    z = z - z.min() + 2.0
    slope = _slope(z, cell)
    oasis = np.hypot(X - 160.0, Y - 300.0) < 35.0 + 8.0 * _fbm(rng, sh, cell, [(25, 1.0)])
    rgb = _paint(rng, "desert", cell, [
        ((inland >= 0.0) & (inland < 14.0), "pebbles", 0.6),
        (_smooth((slope - 16.0) / 6.0), "brown_stone", 0.9),
        (_smooth((slope - 26.0) / 6.0), "gray_stone", 0.9),
        (oasis, "turf", 0.8),
        (sea, "pebbles", 0.95)])
    return _result("desert_coast", 600.0, 400.0, 4.0, "desert", "outer_terrain_beach_desert", seed,
                   z, rgb, water=sea, forest=oasis, note="sea at the map edge, non-square, 4 m faces")


KINDS = {
    "battle": lambda: dict(make_battle(), note="narrow river with a ford, 2 m faces"),
    "landscape": lambda: dict(make_landscape(), note="wide river, hills, massif, 4 m faces"),
    "steppe": make_steppe,
    "wadi": make_wadi,
    "med": make_med_coast,
    "lake": make_lake,
    "forest": make_forest_clearing,
    "island": make_island,
    "marsh": make_marsh,
    "coast": make_coast,
    "tint": make_tint_test,
}
# scene id (without gen_) of every kind; the order is the order of the in-game test scenes
NAMES = {"battle": "river_battle", "landscape": "mixed_landscape", "steppe": "steppe_plain",
         "wadi": "desert_wadi", "med": "med_coast", "lake": "lake_shore",
         "forest": "forest_clearing", "island": "island_crossing", "marsh": "marsh_channels",
         "coast": "desert_coast", "tint": "tint_test"}
INPUTS = ("height.png", "color.png", "water.png", "forest.png")


def _write_masks(outdir, data):
    """Write the inputs that exist for this scene; stale ones from older runs are removed."""
    for f in INPUTS:
        p = os.path.join(outdir, f)
        if os.path.exists(p):
            os.remove(p)
    z = data["z"]
    raw = np.round(z / HEIGHT_SCALE).astype(np.int64)
    if raw.min() < 0 or raw.max() > 65535:
        raise ValueError(f"height range {z.min():.1f}..{z.max():.1f} m does not fit 16 bits "
                         f"at {HEIGHT_SCALE} m/unit")
    _write_world(os.path.join(outdir, "height.png"), raw.astype(np.uint16))
    if data.get("rgb") is not None:
        _write_world(os.path.join(outdir, "color.png"), data["rgb"])
    if data.get("water") is not None:
        _write_world(os.path.join(outdir, "water.png"),
                     np.where(data["water"], 255, 0).astype(np.uint8))
    if data.get("forest") is not None:
        _write_world(os.path.join(outdir, "forest.png"),
                     np.where(data["forest"], 255, 0).astype(np.uint8))
    params = {k: data[k] for k in ("name", "size_x", "size_y", "detail", "biome", "outer", "seed")}
    params.update({"dem_scale": HEIGHT_SCALE, "dem_offset": 0.0,
                   "water_level": data.get("water_level"), "density": data.get("density", 1.0),
                   "note": data.get("note", ""), "calibration": bool(data.get("calibration")),
                   "inputs": [f for f in INPUTS if os.path.exists(os.path.join(outdir, f))],
                   "height_range": [float(z.min()), float(z.max())]})
    if data.get("water") is not None:
        params["water_fraction"] = float(data["water"].mean())
    if data.get("forest") is not None:
        params["forest_fraction"] = float(data["forest"].mean())
    with open(os.path.join(outdir, "params.json"), "w", encoding="utf-8") as f:
        json.dump(params, f, indent=2)
    return params


def make(kind, outdir):
    """Write a demo input set (height.png and whichever of color/water/forest.png it uses, and
    params.json) and return the parameters."""
    if kind not in KINDS:
        raise ValueError(f"demo kind must be one of {', '.join(KINDS)}")
    os.makedirs(outdir, exist_ok=True)
    return _write_masks(outdir, KINDS[kind]())


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description="Write synthetic demo inputs for scene_gen.py")
    ap.add_argument("kind", choices=list(KINDS))
    ap.add_argument("outdir")
    a = ap.parse_args()
    p = make(a.kind, a.outdir)
    print(json.dumps(p, indent=2))
