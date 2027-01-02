#!/usr/bin/env python3
"""Generate a Mount & Blade Warband scene from a heightmap, a painted colour map and masks.

    # an in-game test scene (synthetic inputs, see README)
    python tools/scene_gen/scene_gen.py --demo battle --force

    # a real heightmap
    python tools/scene_gen/scene_gen.py --name my_scene --height dem.tif --colors paint.png \\
        --size 700 --detail 2 --water-mask water.png --forest-mask forest.png --dem-scale 0.1

Inputs are PNG or GeoTIFF (the latter needs `pip install tifffile`).  Images are read with y up:
the top row of the image is the far (high y) edge of the scene, as in a map.  The scene is
written as .sco into <module>/SceneObj (or --sco-dir / --out with --no-install), the previews and
the report go to --out, and the module_scenes.py tuple is printed for pasting.  Nothing is
compiled and module_scenes.py is not edited.  The module is the export folder of the current
branch (module_system/compile_config.ini) unless --module is given.
"""
import argparse
import copy
import os
import re
import sys

import numpy as np
from scipy.ndimage import binary_dilation, distance_transform_edt, gaussian_filter

import paths
import checks
import dem
import flora
import flora_catalogue
import flora_scatter
import flora_zones
import ground
import navmesh
import pngio
import report
import sco
import synth
import terraingen
import texcolor
import water


# ---- inputs --------------------------------------------------------------------------------------

def load_grey(path, flip=True):
    img = pngio.read_image(path)
    if img.ndim == 3:
        img = img[..., 0]
    if flip:
        img = np.flipud(img)
    return img


def load_rgb(path):
    """Colour image as (h, w, 3) uint8, y up; 16-bit images are reduced to 8 bits."""
    return np.flipud(pngio.to_rgb(pngio.read_image(path)))


def unit_mask(img):
    """A greyscale mask scaled to 0..1, whatever its bit depth (NaN counts as 0)."""
    img = np.asarray(img)
    if img.dtype == bool:
        return img.astype(np.float64)
    v = np.nan_to_num(img.astype(np.float64), nan=0.0)
    hi = float(v.max()) if v.size else 0.0
    if hi <= 1.0:
        return np.clip(v, 0.0, 1.0)                     # already 0..1 (or a 0/1 mask)
    if np.issubdtype(img.dtype, np.integer):
        return v / float(np.iinfo(img.dtype).max)
    return np.clip(v / (255.0 if hi <= 255.0 else hi), 0.0, 1.0)


def mask_to_grid(img, nx, ny, name="water", size_x=None):
    """A mask image on the vertex grid: (mask, signed distance in metres, + inside the mask).

    The mask is binarised at half coverage, but its signed distance is kept at source-pixel
    resolution and resampled to the vertices, so the shoreline can be graded smoothly between
    the grid steps.
    """
    src = unit_mask(img)
    inside = src >= 0.5
    h, w = src.shape
    px = (size_x / w) if size_x else 1.0
    if inside.any() and (~inside).any():
        sd = (distance_transform_edt(inside) - distance_transform_edt(~inside)) * px
        sd = gaussian_filter(sd, 0.7, mode="nearest")
    else:
        sd = np.where(inside, px * max(w, h), -px * max(w, h))
    sdf = dem.resample(sd, nx, ny)
    mask = sdf > 0.0
    before, after = float(inside.mean()), float(mask.mean())
    if before > 0 and after < 0.5 * before:
        print(f"warning: the {name} mask shrank from {100 * before:.1f}% to {100 * after:.1f}% of "
              f"the map on the terrain grid; features narrower than about 1.5 faces are lost "
              f"(paint them wider or use a smaller --detail)")
    return mask, sdf


def forest_to_grid(img, nx, ny):
    return np.clip(dem.resample(unit_mask(img), nx, ny), 0.0, 1.0)


def colors_to_grid(img, nx, ny):
    """Colour image (h, w, 3), y up -> (nx, ny, 3) area-averaged on the vertex grid."""
    return np.stack([dem.resample(img[..., c].astype(np.float64), nx, ny) for c in range(3)], -1)


def ground_shares(weights, base=None):
    """'spec n%' for every spec, as its mean weight over the map (the shares add up to 100%)."""
    def label(i, n):
        n = ground.DISPLAY.get(n, n)
        return f"{n} (base, unpainted)" if i == base else n
    return ", ".join(f"{label(i, n)} {100.0 * float(weights[i].mean()):.0f}%"
                     for i, n in enumerate(ground.SPECS) if float(weights[i].mean()) >= 0.005)


# The 79 hand-made battle_* scenes are 372 to 620 m wide (median 580), their armies start about 510 m
# apart.  Much larger scenes also run into the engine's grass limit (flora.grass_use).
BATTLE_SIZE = 620.0


# ---- command line --------------------------------------------------------------------------------

def parse_args(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--name", help="scene id without the scn_ prefix")
    ap.add_argument("--demo", choices=list(synth.KINDS),
                    help="generate synthetic inputs and use them instead of --height/--colors "
                         "(the in-game test scenes, see README)")
    ap.add_argument("--height", help="heightmap (16-bit PNG or GeoTIFF)")
    ap.add_argument("--colors", help="painted colour map (PNG or GeoTIFF)")
    ap.add_argument("--water-mask", help="greyscale water mask (white = water)")
    ap.add_argument("--forest-mask", help="greyscale forest mask (white = trees)")
    ap.add_argument("--size", type=float,
                    help="scene width in metres (height follows the image; default 620, the size of "
                         "the hand-made battle scenes; plain --demo scenes keep their own)")
    ap.add_argument("--size-y", type=float, help="scene height in metres")
    ap.add_argument("--detail", type=float, default=2.0, help="terrain face size: 2, 3, 4 or 5 m")
    ap.add_argument("--dem-scale", type=float, default=1.0, help="metres per height unit")
    ap.add_argument("--dem-offset", type=float, default=0.0, help="metres added to every height")
    ap.add_argument("--water-level", type=float, help="water surface in DEM metres (instead of a mask)")
    ap.add_argument("--max-height", type=float, default=80.0,
                    help="highest point in metres above the water, or above the lowest ground of a "
                         "dry map; higher maps are lowered smoothly, keeping the shape of the peaks "
                         "(default 80; 0 = no limit)")
    ap.add_argument("--max-slope", type=float, default=38.0, help="slope cap in degrees")
    ap.add_argument("--blur", type=float, default=0.7, help="Gaussian blur before the slope cap, cells")
    ap.add_argument("--keep-relief", action="store_true",
                    help="no extra blur round steep places: only the slope cap changes a clean "
                         "laser-scan heightmap (sharp ridges and gullies stay)")
    ap.add_argument("--post-blur", type=float, default=0.7,
                    help="blur (cells) after the river carving, which softens the limiter's steps; "
                         "twice")
    ap.add_argument("--max-depth", type=float, default=2.5, help="deepest river bed, metres")
    ap.add_argument("--level-river", type=float, default=0.0, metavar="R",
                    help="real rivers slope, the scene's water is flat: lower the terrain by the "
                         "river's drop, fading out over R metres from the water (e.g. 250)")
    ap.add_argument("--colors-tint-only", action="store_true",
                    help="use the colour map only for the tint, not for the ground types (for "
                         "satellite images, whose colours do not match the ground textures)")
    ap.add_argument("--palette", help="legend file: '<ground spec> <hex|r g b>' per line")
    ap.add_argument("--classify", choices=["auto", "palette", "nearest"], default="auto",
                    help="how the colour map becomes ground types: auto = legend colours exactly, "
                         "other pixels by the nearest legend colour; nearest = every pixel by the "
                         "nearest legend colour (photos, satellite images); palette = like auto, "
                         "but at least half the pixels must be legend colours")
    ap.add_argument("--biome", choices=["plain", "steppe", "mediterranean", "desert", "snow"],
                    help="region type (default: the one of --flora-zone, or plain); 'snow' is the old name of 'mediterranean' (ACAN uses the "
                         "snow region, ground and flora for the Mediterranean)")
    ap.add_argument("--forest-region", action="store_true",
                    help="use the forest variant of the region (more engine trees, forest ground)")
    ap.add_argument("--vegetation", type=int, default=0,
                    help="engine vegetation 0..127 written into the terrain code: the engine's "
                         "bushes and trees (default 0: none, the tool places them).  Engine plants "
                         "grow by slope and ignore painted rock; suggested values if wanted: plain "
                         "60, steppe 50, Mediterranean 50, desert 20.  The engine grass grows at "
                         "any vegetation; --disable-grass switches it off")
    ap.add_argument("--disable-grass", action="store_true", help="set the terrain code's no-grass flag")
    ap.add_argument("--blend", type=float, default=6.0,
                    help="width of the transitions between ground textures, metres "
                         "(at least 2.5 faces)")
    ap.add_argument("--paint-noise", type=float, default=None,
                    help="how much noise breaks up the texture edges (0 = smooth edges; default "
                         "0.35, 0.9 with --natural)")
    ap.add_argument("--paint-scale", type=float, default=None,
                    help="size of the noise patches in metres (default 10, 6 with --natural)")
    ap.add_argument("--paint-octaves", type=int, choices=[1, 2], default=None,
                    help="1 = patches of one size, 2 = small and large patches (default 1, 2 with "
                         "--natural)")
    ap.add_argument("--natural", action="store_true",
                    help="detailed look for real landscapes: mottled forest floor and bare soil on "
                         "slopes from the forest mask and the terrain shape (the colour map is "
                         "used for the tint only), and a tint with shading at several scales plus "
                         "the colour map's detail")
    ap.add_argument("--paint-rock", action="store_true",
                    help="paint stone on steep faces (normally the engine's procedural ground does)")
    ap.add_argument("--tint-strength", type=float, default=1.0,
                    help="strength of the procedural terrain tint (0 = none, 1 = default)")
    ap.add_argument("--no-tint", action="store_true", help="write no tint layer at all")
    ap.add_argument("--tint-neutral", type=int, default=ground.TINT_NEUTRAL,
                    help="tint byte that leaves the ground unchanged (255 if the engine "
                         "multiplies; see the gen_tint_test scene)")
    ap.add_argument("--forest-amount", type=float, default=0.0,
                    help="procedural forest strength (0..1) when no forest mask is given")
    ap.add_argument("--density", type=float, default=1.0, help="flora density multiplier")
    ap.add_argument("--trees-per-forest-ha", type=float, default=0.0,
                    help="trees per hectare of forest mask (0 = the biome's tree rate for the whole "
                         "map, spread by the mask); the open ground keeps the biome's rate")
    ap.add_argument("--bush-density", type=float, default=1.0, help="bush count multiplier")
    ap.add_argument("--max-flora", type=int, default=4500, help="upper bound on flora objects")
    ap.add_argument("--flora-zone", choices=["auto"] + list(flora_zones.ZONES),
                    help="vegetation zone (flora_zones.py): natural plants per habitat instead of "
                         "the biome's mix; auto = from --map-pos.  Without a forest mask the zone "
                         "decides how much woodland there is; --trees-per-forest-ha is not used")
    ap.add_argument("--map-pos", nargs=2, type=float, metavar=("X", "Y"),
                    help="campaign map position of the scene, for --flora-zone auto")
    ap.add_argument("--max-flora-vertices", type=int, default=2_000_000,
                    help="with --flora-zone: upper bound on the vertices of all plants together")
    ap.add_argument("--no-flora", action="store_true", help="place no trees, bushes or rocks")
    ap.add_argument("--no-fords", action="store_true", help="do not keep both banks AI-reachable")
    ap.add_argument("--no-ai", action="store_true", help="write an empty AI mesh")
    ap.add_argument("--ai-method", choices=["quadtree", "vector"], default="quadtree",
                    help="AI mesh builder: quadtree = big squares on flat ground within a vertex "
                         "budget (default); vector = the 6 m grid of the town scenes (tens of "
                         "thousands of vertices on a 1 km scene)")
    ap.add_argument("--ai-budget", type=int, default=7500,
                    help="quadtree AI mesh: most vertices (the game's AI mesh editor crashes on "
                         "27,000; the 500 m battle scenes that open have 6,600-7,700)")
    ap.add_argument("--ai-max-cell", type=float, default=32.0,
                    help="quadtree AI mesh: longest side of a face, metres")
    ap.add_argument("--module", help="export folder (default: the current branch's folder in "
                                     "module_system/compile_config.ini)")
    ap.add_argument("--out", help="preview/report folder (default: scene_gen/out/<name>)")
    ap.add_argument("--sco-dir", help="where the .sco goes (default: <module>/SceneObj)")
    ap.add_argument("--no-install", action="store_true", help="write the .sco into --out only")
    ap.add_argument("--outer", help="outer terrain id (default: the one of --flora-zone, or "
                                    "outer_terrain_plain)")
    ap.add_argument("--entry", nargs=3, type=float, action="append", default=[],
                    metavar=("N", "X", "Y"),
                    help="place entry point N at X, Y metres, looking north (repeatable); without "
                         "any the scene relies on sf_auto_entry_points.  The quick battle needs "
                         "points 0-31, or both armies start on top of each other")
    ap.add_argument("--flags", help="scene flags for the printed module_scenes.py tuple (default "
                                    "sf_generate, plus sf_auto_entry_points without --entry)")
    ap.add_argument("--seed", type=int, default=1, help="random seed (paint noise, tint, flora)")
    ap.add_argument("--preview-scale", type=int, default=3, help="pixels per vertex in the previews")
    ap.add_argument("--force", action="store_true", help="overwrite an existing .sco")
    return ap, ap.parse_args(argv)


def apply_demo(a):
    """--demo: write the synthetic inputs and take their settings.  Returns True for the tint
    calibration scene."""
    if not a.name:
        a.name = "gen_" + synth.NAMES[a.demo]
    src = os.path.join(a.out or os.path.join(paths.HERE, "out", a.name), "source")
    params = synth.make(a.demo, src)
    inputs = params["inputs"]
    a.height = os.path.join(src, "height.png")
    a.colors = os.path.join(src, "color.png") if "color.png" in inputs else None
    a.water_mask = os.path.join(src, "water.png") if "water.png" in inputs else None
    a.forest_mask = os.path.join(src, "forest.png") if "forest.png" in inputs else None
    if a.flora_zone:
        # show the zone itself: its own share of woodland and natural ground, not the painted maps
        a.colors = a.forest_mask = None
        a.natural = True
    a.water_level = params.get("water_level")
    if a.flora_zone or a.size:
        a.size = a.size or BATTLE_SIZE              # the same landscape, squeezed to that size
        a.size_y = a.size * params["size_y"] / params["size_x"]
    else:
        a.size, a.size_y = params["size_x"], params["size_y"]
    a.detail = params["detail"]
    a.dem_scale, a.dem_offset = params["dem_scale"], params["dem_offset"]
    if not a.biome and not a.flora_zone:
        a.biome = params["biome"]
    if not a.flora_zone:
        a.outer = params["outer"]
    if a.density == 1.0:
        a.density = params.get("density", 1.0)
    if a.vegetation == 0 and params.get("vegetation"):
        a.vegetation = params["vegetation"]
    a.forest_region = a.forest_region or bool(params.get("forest_region"))
    return bool(params.get("calibration"))


def check_args(ap, a, module):
    """Validate the options; returns the scene name."""
    if a.map_pos and not a.flora_zone:
        a.flora_zone = "auto"
    if a.flora_zone == "auto":
        if not a.map_pos or not module:
            ap.error("--flora-zone auto needs --map-pos and the module folder (map.txt)")
        terrain, height = flora_zones.map_position(module, *a.map_pos)
        a.flora_zone = flora_zones.zone_at(*a.map_pos, terrain, height)
        if not a.flora_zone:
            ap.error(f"map position {a.map_pos} is water or impassable (terrain {terrain}); "
                     f"choose a --flora-zone")
        print(f"flora zone: {a.flora_zone} (map terrain {terrain}, height {height:.2f})")
    if not a.flags:
        a.flags = "sf_generate" if a.entry else "sf_generate|sf_auto_entry_points"
    if not a.outer:
        a.outer = (flora_zones.ZONES[a.flora_zone]["outer"] if a.flora_zone
                   else "outer_terrain_plain")
    if not a.biome:
        a.biome = flora_zones.ZONES[a.flora_zone]["biome"] if a.flora_zone else "plain"
    if a.biome == "snow":
        a.biome = "mediterranean"
    # the noise of the paint: defaults of the standard look, or of --natural
    if a.paint_noise is None:
        a.paint_noise = 0.9 if a.natural else 0.35
    if a.paint_scale is None:
        a.paint_scale = 6.0 if a.natural else 10.0
    if a.paint_octaves is None:
        a.paint_octaves = 2 if a.natural else 1
    if not a.name:
        ap.error("--name is required unless --demo is used")
    if not a.height:
        ap.error("--height or --demo is required")
    name = re.sub(r"^scn_", "", a.name.strip())
    if not re.fullmatch(r"[a-z0-9_]+", name):
        ap.error("scene name must contain only a-z, 0-9 and _")
    if a.detail not in (2.0, 3.0, 4.0, 5.0):
        ap.error("--detail must be 2, 3, 4 or 5")
    if a.water_mask and a.water_level is not None:
        ap.error("use either --water-mask or --water-level, not both")
    if a.size is None:
        a.size = BATTLE_SIZE
    if not 0 <= a.vegetation <= 127:
        ap.error("--vegetation must be 0..127")
    return name


# ---- steps ---------------------------------------------------------------------------------------

def build_terrain(ap, a):
    """Terrain code, heights, water and walkability on the vertex grid (a dict)."""
    raw = dem.fill_nodata(load_grey(a.height)) * a.dem_scale + a.dem_offset
    if a.water_level is not None:
        raw = raw - a.water_level
    h, w = raw.shape
    size_x = int(round(a.size / a.detail)) * a.detail
    size_y = a.size_y or a.size * h / w
    size_y = int(round(size_y / a.detail)) * a.detail
    region = (sco.FOREST_REGION if a.forest_region else sco.REGION)[a.biome]
    try:
        code = sco.make_code(size_x, size_y, int(a.detail) - 2, region=region,
                             vegetation=a.vegetation, disable_grass=a.disable_grass)
    except ValueError as e:
        ap.error(f"{e} (scene {size_x:g} x {size_y:g} m)")
    terr = terraingen.Terrain(code)
    nx, ny = terr.nf[0] + 1, terr.nf[1] + 1
    size_x, size_y = int(terr.size[0]), int(terr.size[1])
    print(f"terrain: {nx} x {ny} vertices, {size_x} x {size_y} m, {a.detail:g} m faces")

    z0 = dem.resample(raw, nx, ny)
    sd = None
    if a.water_mask:
        wmask, sd = mask_to_grid(load_grey(a.water_mask), nx, ny, "water", size_x)
    elif a.water_level is not None:
        wmask = z0 <= 0.0
    else:
        wmask = np.zeros((nx, ny), bool)

    # height 0 of the finished scene: the lowest shore (see water.carve), or the lowest ground
    shore = binary_dilation(wmask) & ~wmask
    base = float(z0[shore].min()) if shore.any() else float(z0.min())
    top = float(z0.max()) - base
    z0, factor = dem.lower_mountains(z0, a.max_height, base)
    if factor < 1.0:
        print(f"heights: highest point lowered from {top:.0f} m to {a.max_height:g} m "
              f"(upper slopes x{factor:.2f})")

    z, sinfo = dem.smooth_slopes(z0, a.detail, a.max_slope, a.blur, adaptive=not a.keep_relief)
    print(f"slopes: blur {sinfo['blur_sigma']} cells, max before cap "
          f"{sinfo['max_slope_before_limiter']:.1f} deg, after {sinfo['max_slope_after']:.1f} deg")

    if a.level_river > 0 and wmask.any():
        z, drop = water.level_river(z, wmask, a.detail, radius=a.level_river)
        print(f"water: river levelled, it dropped {drop:.1f} m along its course "
              f"(terrain corrected within {a.level_river:g} m of the water)")
    z, _ = water.carve(z, wmask, a.detail, max_depth=a.max_depth, sd=sd)
    fords = []
    if wmask.any():
        # dry slopes first, so the crossing search only has to deal with deep water
        z = dem.limit_slopes(z, a.detail, a.max_slope, frozen=wmask)
        if not a.no_fords:
            z, fords, _ = water.ensure_crossing(z, wmask, a.detail, max_slope=a.max_slope)
        z = dem.limit_slopes(z, a.detail, a.max_slope, frozen=wmask, iterations=80)
    # soften the stair steps the slope limiter leaves behind, then restore the cap
    lim = {}
    for _ in range(2):
        z = dem.blur_outside(z, wmask, a.post_blur)
        z = dem.limit_slopes(z, a.detail, a.max_slope, frozen=wmask, iterations=250, report=lim)
    if lim.get("excess_deg", 0.0) > 0.5:
        print(f"warning: the slope limiter stopped {lim['excess_deg']:.1f} deg above "
              f"--max-slope {a.max_slope:g} (usually next to water, whose bed is fixed)")
    flooded = 0
    if wmask.any():
        # the engine has one water plane at z = 0: dry ground below it would be flooded.  Raising
        # it to a floor never makes a neighbour difference larger, so the slope cap still holds.
        floor = 0.05
        low = ~wmask & (z < 0.0)
        flooded = int(low.sum())
        if flooded:
            bank = int((low & binary_dilation(wmask, iterations=2)).sum())
            deepest = float(-z[low].min())
            z = np.where(low, floor, z)
            print(f"water: raised {flooded} dry vertices that lay up to {deepest:.2f} m below the "
                  f"water surface ({bank} on the banks, {flooded - bank} inland; mark inland ones "
                  f"in the water mask if they should be water)")
    return {"code": code, "terr": terr, "nx": nx, "ny": ny, "size_x": size_x, "size_y": size_y,
            "z": z, "wmask": wmask, "sd": sd, "fords": fords, "flooded": flooded,
            "depth": np.where(wmask, np.maximum(-z, 0.0), 0.0),
            "slope": dem.slope_deg(z, a.detail), "walk": water.walkable(z, a.detail)}


def build_ground(a, module, t, calibration):
    """Ground paint, tint and the paint block of the .sco (a dict).

    The base ground of the biome stays unpainted: the engine's procedural ground (with its rock on
    steep slopes and its grass) shows there.  Only accents are painted, with soft edges, and the
    tint layer adds the colour variation.
    """
    nx, ny, z, slope, wmask = t["nx"], t["ny"], t["z"], t["slope"], t["wmask"]
    base = ground.SPECS.index(ground.BASE[a.biome])
    palette = dict(ground.DEFAULT_PALETTE)
    if a.biome != "mediterranean":
        # the Mediterranean grass is close to turf; outside that biome only a legend asks for it
        palette.pop("snow", None)
    if a.palette:
        palette.update(ground.parse_legend(a.palette))
    texcols = dict(ground.DEFAULT_PALETTE)
    texcols.update(texcolor.ground_colours(module, paths.native_textures(module)))
    cstats = None
    forest_grid = forest_to_grid(load_grey(a.forest_mask), nx, ny) if a.forest_mask else None
    tint_f = np.ones((nx, ny, 3))
    if calibration:
        w8, tint = ground.calibration(nx, ny, a.detail, base)
        tint_f = ground.decode_tint(tint, a.tint_neutral)
    else:
        img = load_rgb(a.colors) if a.colors else None
        if a.natural:
            weights = ground.natural_weights((nx, ny), base, a.detail, water=wmask,
                                             slope=slope, seed=a.seed, sd=t.get("sd"))
        elif a.colors and not a.colors_tint_only:
            labels, cstats = ground.classify(img, mode=a.classify, palette=palette,
                                             prefer=ground.SPECS[base])
            weights = ground.to_weights(labels, nx, ny, smooth=0.0)
            if forest_grid is not None:
                # the forest mask also paints forest ground where the colour map did not
                fi = ground.SPECS.index("forest")
                weights = weights * (1.0 - 0.75 * forest_grid)[None]
                weights[fi] += 0.75 * forest_grid
            if a.paint_rock:
                rock = ground.rule_weights((nx, ny), base, a.detail, slope=slope, paint_rock=True)
                gi = ground.SPECS.index("gray_stone")
                weights = weights * (1.0 - rock[gi])[None]
                weights[gi] += rock[gi]
        else:
            # without a colour map (or with --colors-tint-only) the forest floor is lighter, so the
            # green base still shows between the trees
            weights = ground.rule_weights((nx, ny), base, a.detail, water=wmask,
                                          forest=None if forest_grid is None else 0.6 * forest_grid,
                                          slope=slope, paint_rock=a.paint_rock)
        if wmask.any():
            # grass does not grow under water: green ground in the river bed becomes pebbles
            green = sorted({ground.SPECS.index(n) for n in ("turf", "steppe", "forest")} | {base})
            moved = weights[green].sum(axis=0) * wmask
            weights[green] *= ~wmask
            weights[ground.SPECS.index("pebbles")] += moved
        # --natural paints crisp, noisy rock edges (one face), not a broad airbrushed fringe
        weights = ground.soften(weights, a.detail, base,
                                blend=min(a.blend, 3.0) if a.natural else a.blend,
                                noise=a.paint_noise, seed=a.seed, scale=a.paint_scale,
                                octaves=a.paint_octaves,
                                min_faces=0.6 if a.natural else 2.5)
        if a.natural:
            weights = ground.solid_rock(weights)
        w8 = ground.quantize(weights, base, margin=1 if a.natural else 2)
        if not a.no_tint and a.tint_strength > 0 and a.natural:
            photo = (colors_to_grid(img, nx, ny).mean(axis=2) if img is not None else None)
            tint_f = ground.natural_tint(z, a.detail, slope, wmask, a.tint_strength, a.seed,
                                         photo=photo, sd=t.get("sd"))
        elif not a.no_tint and a.tint_strength > 0:
            rock = (ground.effective_share(w8, base, ("gray_stone", "brown_stone"))
                    if (w8[0].any() or w8[1].any()) else None)
            tint_f = ground.procedural_tint(z, a.detail, slope, wmask, a.tint_strength, a.seed,
                                            rock=rock)
        if not a.no_tint and a.colors and not a.natural:
            # the colour map's variation around its legend colours becomes tint
            tint_f = tint_f * ground.colour_tint(colors_to_grid(img, nx, ny), weights, palette,
                                                 floor=0.55)
        tint = None if a.no_tint else ground.encode_tint(tint_f, a.tint_neutral)
        tint_f = np.ones_like(tint_f) if tint is None else ground.decode_tint(tint, a.tint_neutral)
    weights = ground.effective_weights(w8, base)
    elevation = (z - t["terr"].z.astype(np.float64)).astype(np.float32)
    g = {"base": base, "w8": w8, "weights": weights, "tint": tint, "tint_f": tint_f,
         "texcols": texcols, "forest_grid": forest_grid, "elevation": elevation,
         "avoid": ground.avoid_share(weights, ground.SPECS, slope),
         "paint": ground.paint_block(w8, elevation, nx, ny, tint)}
    painted = {ground.DISPLAY.get(n, n): (100.0 * float((w8[i] > 0).mean()),
                                         100.0 * float(w8[i][w8[i] > 0].mean() / 255.0)
                                         if (w8[i] > 0).any() else 0.0)
               for i, n in enumerate(ground.SPECS) if (w8[i] > 0).any()}
    g["stats"] = {"specs": ground_shares(weights, base), "paint": cstats, "painted": painted,
                  "painted_any": 100.0 * float((w8 > 0).any(axis=0).mean()),
                  "edge": ground.sharpness(w8, skip=base),
                  "tinted": 0.0 if tint is None else 100.0 * float((tint != 0).mean()),
                  "tint_mean": float(tint_f.mean()), "tint_min": float(tint_f.mean(axis=2).min())}
    s = g["stats"]
    print("ground: " + s["specs"])
    print(f"paint: {s['painted_any']:.0f}% of the vertices painted, edge step p95 {s['edge']:.0f}/255; "
          f"tint on {s['tinted']:.0f}% (mean x{s['tint_mean']:.2f}, darkest x{s['tint_min']:.2f})")
    return g


def place_flora(a, module, t, g):
    """Trees, bushes and rocks: (sco objects, stats, placed tuples, kinds by index, violations)."""
    objs, fstats, kind_by_index, placed, avoid_bad = [], {}, {}, [], 0
    if a.no_flora or not module:
        return objs, fstats, placed, kind_by_index, avoid_bad
    kinds_path = os.path.join(module, "Data", "flora_kinds.txt")
    if not os.path.exists(kinds_path):
        print(f"flora: skipped, {kinds_path} not found")
        return objs, fstats, placed, kind_by_index, avoid_bad
    nx, ny = t["nx"], t["ny"]
    kinds = flora.read_kinds(kinds_path)
    kind_by_index = {i: k for i, k in enumerate(kinds)}
    if not a.disable_grass:
        use, longest = flora.grass_use(kinds, a.biome, a.forest_region, t["size_x"], t["size_y"])
        g["grass"] = f"grass     {100 * use:.0f}% of the engine's limit"
        if use > 0.95:
            g["grass"] += (f": the north of the map stays bare; at most about {0.97 * longest:.0f} m "
                           f"x {0.97 * longest:.0f} m in this biome")
            print("warning: " + g["grass"])
    forest = g["forest_grid"]
    if forest is None and a.forest_amount > 0:
        rng = np.random.default_rng(a.seed + 1000)
        n = gaussian_filter(rng.normal(size=(nx, ny)), sigma=max(18.0 / a.detail, 1.0))
        n = (n - n.min()) / max(float(n.max() - n.min()), 1e-9)
        forest = np.clip((n - 0.45) / 0.3, 0.0, 1.0) * a.forest_amount
    if forest is None and a.flora_zone:
        forest = flora_scatter.procedural_forest(a.flora_zone, (nx, ny), a.detail, a.seed)
    fields = flora.probability_fields(g["weights"], ground.SPECS, forest=forest, slope=t["slope"],
                                      water=t["wmask"], base=ground.SPECS[g["base"]])
    # heights on the game's triangles: the terrain code plus the elevation layer, exactly as the
    # game (and terraingen's apply_sco) adds them
    terr = copy.copy(t["terr"])
    terr.z = terr.z + g["elevation"].astype(terr.z.dtype)
    if a.flora_zone:
        names = {m[0] for p in flora_zones.PLANTS.values() for m in p["meshes"]}
        sizes, _ = flora_catalogue.measure([k for k in kinds if k["name"] in names],
                                           os.path.join(module, "Resource"))
        placed, fstats, info = flora_scatter.place(
            kinds, sizes, a.flora_zone, forest, t["slope"], t["wmask"], g["avoid"], fields,
            a.detail, terr.height, seed=a.seed, density=a.density, bush_density=a.bush_density,
            max_objects=a.max_flora, max_vertices=a.max_flora_vertices)
        g["flora_zone"] = [
            f"zone      {a.flora_zone}: {info['vertices'] / 1e6:.2f} million plant vertices"
            + (f", thinned to {100 * info['scaled']:.0f}% by the budget" if info["scaled"] < 1 else ""),
            "habitats  " + ", ".join(f"{h} {v:.1f} ha" for h, v in info["habitats"].items() if v),
            "plants    " + ", ".join(f"{p} {n}" for p, n in
                                     sorted(info["plants"].items(), key=lambda kv: -kv[1]))]
        print("\n".join(g["flora_zone"]))
    else:
        placed, fstats = flora.place(kinds, a.biome, fields, nx, ny, a.detail, terr.height,
                                     density=a.density, max_objects=a.max_flora,
                                     seed=a.seed, exclusion=t["wmask"], avoid=g["avoid"],
                                     tree_rate=a.trees_per_forest_ha, forest=forest,
                                     bush_density=a.bush_density)
    avoid_bad = checks.flora_avoid_violations(placed, kind_by_index, g["avoid"], a.detail)
    for ki, kname, variant, x, y, zz, angle, scale in placed:
        objs.append(sco.flora(ki, kname, variant, (x, y, zz), angle, scale))
    print(f"flora: {len(objs)} objects " + ", ".join(f"{k} {v}" for k, v in fstats.items()))
    return objs, fstats, placed, kind_by_index, avoid_bad


# ---- main ----------------------------------------------------------------------------------------

def main(argv=None):
    ap, a = parse_args(argv)
    module = a.module or paths.export_dir()
    calibration = apply_demo(a) if a.demo else False
    name = check_args(ap, a, module)

    out = a.out or os.path.join(paths.HERE, "out", name)
    os.makedirs(out, exist_ok=True)
    if a.no_install or not module:
        sco_dir = a.sco_dir or out
    else:
        sco_dir = a.sco_dir or os.path.join(module, "SceneObj")
    os.makedirs(sco_dir, exist_ok=True)
    sco_path = os.path.join(sco_dir, f"scn_{name}.sco")
    if os.path.exists(sco_path) and not a.force:
        ap.error(f"{sco_path} exists; choose another name or pass --force")
    if not module:
        print("no export folder found (--module or compile_config.ini): flora and the AI mesh "
              "are skipped and the .sco is written next to the previews")

    t = build_terrain(ap, a)
    g = build_ground(a, module, t, calibration)
    if calibration:
        a.no_flora = True
    objs, fstats, placed, kind_by_index, avoid_bad = place_flora(a, module, t, g)
    code, z, wmask = t["code"], t["z"], t["wmask"]
    if a.entry:
        terr = copy.copy(t["terr"])
        terr.z = terr.z + g["elevation"].astype(terr.z.dtype)
    entries = []
    for n, x, y in a.entry:
        if not (0 <= x <= t["size_x"] and 0 <= y <= t["size_y"]) \
                or wmask[int(round(x / a.detail)), int(round(y / a.detail))]:
            ap.error(f"entry point {n:g} at ({x:g}, {y:g}) is in the water or outside the map")
        entries.append(sco.entry_point(n, (x, y, float(terr.height(np.array([x]), np.array([y]))[0]))))

    # ---- write and check -------------------------------------------------------------------------
    sco.write_scene(sco_path, entries + objs, g["paint"])
    errors = []
    if avoid_bad:
        errors.append(f"{avoid_bad} trees or bushes stand on painted bare ground or steep "
                      f"procedural rock")
    # the calibration pattern has hard stripes on purpose
    holes = 0.0 if calibration else ground.see_through(g["w8"], g["base"])
    if holes > 0:
        errors.append(f"{100 * holes:.2f}% of the terrain faces are see-through (paint layers)")
    if not a.no_ai and module:
        ai = navmesh.build(module, sco_path, code, water_level=0.0 if wmask.any() else None,
                           method=a.ai_method, budget=a.ai_budget, max_cell=a.ai_max_cell)
        errors += [f"AI mesh not written: {e}" for e in ai.get("errors") or []]
    print(f"written {sco_path} ({os.path.getsize(sco_path) // 1024} KiB)")
    errors += checks.verify_scene(sco_path, code, z, g["tint"])
    # ground height at the scene centre on the game's triangles, to compare with the in-game test
    # mission (key O jumps there and prints the ground height)
    replay = terraingen.Terrain(code)
    replay.apply_sco(sco_path)
    centre = (t["size_x"] / 2.0, t["size_y"] / 2.0)
    centre_z = float(replay.height(np.array([centre[0]]), np.array([centre[1]]))[0])
    if errors:
        print("SCENE CHECK FAILED:")
        for e in errors:
            print("   " + e)

    # ---- previews and report ---------------------------------------------------------------------
    flora_pts = [(x, y, kind_by_index[ki]["category"]) for ki, _n, _v, x, y, _z, _a, _s in placed]
    # preview of what the engine shows: its procedural rock on steep base ground (approximately),
    # the painted layers over it, and the tint
    shown = g["weights"].copy()
    rock = ground.procedural_rock(t["slope"], shown[g["base"]])
    shown[g["base"]] -= rock
    shown[ground.SPECS.index("gray_stone")] += rock
    report.save_previews(out, z, a.detail, shown, ground.SPECS, g["texcols"], t["depth"], t["slope"],
                         t["walk"], flora_pts, scale=a.preview_scale, tint=g["tint_f"])
    comp = checks.connectivity(t["walk"], a.detail)
    stats = checks.analyze(z, a.detail, t["depth"], t["walk"])
    text = report.report({"name": name, "objects": len(objs), "fords": t["fords"],
                          "flooded": t["flooded"], "centre": (centre[0], centre[1], centre_z),
                          "flora_avoid": avoid_bad,
                          "terrain": f"{a.biome}{' forest' if a.forest_region else ''} region, "
                                     f"engine vegetation {a.vegetation}"
                                     f"{' (no engine bushes or trees)' if a.vegetation == 0 else ''}"
                                     f"{', engine grass off' if a.disable_grass else ', engine grass'}"},
                         z, a.detail, stats["slope"], t["depth"], t["walk"], comp, g["stats"], fstats)
    if g.get("grass"):
        text += "\n" + g["grass"]
    if g.get("flora_zone"):
        text += "\n" + "\n".join(g["flora_zone"])
    with open(os.path.join(out, "report.txt"), "w", encoding="utf-8") as fh:
        fh.write(text + "\n")
    line = sco.scene_tuple(name, t["size_x"], t["size_y"], 0.0 if wmask.any() else None, code,
                           outer=a.outer, flags=a.flags)
    with open(os.path.join(out, "scene_tuple.txt"), "w", encoding="utf-8") as fh:
        fh.write(line + "\n")
    print()
    print(text)
    print()
    print("paste into module_system/module_scenes.py:")
    print(line)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
