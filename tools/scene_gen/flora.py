"""Vegetation: read Data/flora_kinds.txt and scatter type-4 flora objects over a generated scene.

A flora object stores the kind as its sub-type and the mesh variant (an index into the kind's
variant list) in the first word of its `mid` field.  The kind's 64-bit flags hold a density in
bits 32..47, terrain-condition bits in the low word (plain 0x4, steppe 0x8, snow 0x10,
desert 0x20) and type bits (grass 0x80000, rock 0x200000, tree 0x400000).  Trees, bushes and
rocks are placed; the grass is left to the engine (grass objects by the thousand crashed the game).

    kinds = read_kinds("<module>/Data/flora_kinds.txt")
    fields = probability_fields(weights, ground.SPECS, forest=forest, slope=slope, water=water)
    placed, stats = place(kinds, biome, fields, nx, ny, cell, terrain.height, avoid=avoid)
"""
import math

import numpy as np
from scipy.ndimage import map_coordinates

import ground

# ACAN uses the snow terrain bit for Mediterranean flora (cypress, olive, med_bushes, ...)
TERRAIN_BITS = {"plain": 0x4, "steppe": 0x8, "mediterranean": 0x10, "desert": 0x20}
FLAG_GRASS, FLAG_ROCK, FLAG_TREE = 0x80000, 0x200000, 0x400000
# crops, and kinds whose name lies: aspen is a rock, tree_7 and small_plant are skeletons
EXCLUDE = {"wheat", "grape_vineyard", "grape_vineyard_stake", "aspen", "tree_7", "small_plant"}

# objects per hectare before the global density factor (the engine grows the grass at any
# vegetation value)
RATES = {
    "tree": {"plain": 5.0, "steppe": 1.2, "desert": 0.8, "mediterranean": 4.0},
    "bush": {"plain": 12.0, "steppe": 6.0, "desert": 3.0, "mediterranean": 10.0},
    "rock": {"plain": 10.0, "steppe": 2.0, "desert": 3.0, "mediterranean": 3.0},
}
SPACING = {"tree": 3.5, "bush": 1.8, "rock": 2.5}


# The engine places at most this many grass tufts (WSE2: iMaxNumGrassInstances in each player's
# rgl_config.ini, default 262144), row by row from the south, and leaves the rest of the map bare.
# Tufts per hectare and unit of density, measured in game: a 900 m wide plain scene (density 5510)
# ran out 688 m from the south edge.
GRASS_LIMIT = 262144
GRASS_RATE = GRASS_LIMIT / (5510 * 900.0 * 688.0 / 10000.0)
GRASS_BITS = {"plain": (0x4, 0x400), "steppe": (0x8, 0x800), "mediterranean": (0x10, 0x1000),
              "desert": (0x20, 0x2000)}


def grass_use(kinds, biome, forest_region, size_x, size_y):
    """(share of the engine's grass limit a scene needs, longest side of a square that fits)."""
    bit = GRASS_BITS[biome][1 if forest_region else 0]
    density = sum(k["density"] for k in kinds if k["category"] == "grass" and k["terrain"] & bit)
    if not density:
        return 0.0, math.inf
    per_ha = GRASS_RATE * density
    return (per_ha * size_x * size_y / 10000.0 / GRASS_LIMIT,
            100.0 * math.sqrt(GRASS_LIMIT / per_ha))


def read_kinds(path):
    """Parse flora_kinds.txt into dicts: name, flags, density, terrain, category, variants."""
    kinds, cur = [], None
    with open(path, encoding="latin-1") as fh:
        lines = fh.readlines()
    for line in lines:
        if not line.strip():
            continue
        if line[0] in " \t":
            if cur is not None:
                # in tree kinds a second line follows each mesh line: the unused speedtree
                # alternative, " 0 0" or two names (" mb_test1 tree_a")
                cur["lines"] += 1
                if not (cur["flags"] & FLAG_TREE and cur["lines"] % 2 == 0):
                    cur["variants"].append(line.split()[0])
            continue
        p = line.split()
        if len(p) < 3:
            continue
        try:
            flags, nvar = int(p[1]), int(p[2])
        except ValueError:
            continue
        cur = {"name": p[0], "flags": flags, "density": (flags >> 32) & 0xFFFF,
               "terrain": flags & 0xFFFF, "category": _category(flags),
               "variants": [], "nvar": nvar, "index": len(kinds), "lines": 0}
        kinds.append(cur)
    for k in kinds:
        if len(k["variants"]) != k["nvar"]:
            raise ValueError(f"{path}: {k['name']} says {k['nvar']} meshes but lists "
                             f"{len(k['variants'])}")
    # the first line is the number of kinds; the game loads only that many, so a kind added
    # without raising it is silently missing in game (objects of it are invisible)
    head = lines[0].split() if lines else []
    if head and _is_number(head[0]) and int(float(head[0])) != len(kinds):
        raise ValueError(f"{path}: the first line says {head[0]} kinds but the file has "
                         f"{len(kinds)}; set it to {len(kinds)} or the game ignores the last ones")
    return kinds


def _is_number(s):
    try:
        float(s)
        return True
    except ValueError:
        return False


def _category(flags):
    if flags & FLAG_TREE:
        return "tree"
    if flags & FLAG_GRASS:
        return "grass"
    if flags & FLAG_ROCK:
        return "rock"
    return "bush"


def select(kinds, biome):
    """Kinds usable in a biome, grouped by category (grass kinds too, though none are placed),
    excluding crops and empty ones."""
    bit = TERRAIN_BITS[biome]
    bits = bit | (bit << 8)                 # plain + plain_forest, steppe + steppe_forest, ...
    out = {c: [] for c in ("tree", "bush", "grass", "rock")}
    for k in kinds:
        if k["name"] in EXCLUDE or not k["variants"] or k["density"] <= 0:
            continue
        if not (k["terrain"] & bits):
            continue
        out[k["category"]].append(k)
    # rocks: only the low rock-floor kind (small stones and flat rubble), never the boulder and
    # cliff kinds (their meshes reach up to 15 m)
    floor = [k for k in out["rock"] if k["name"].startswith("rock_floor")]
    if floor:
        out["rock"] = floor
    return out


def _sample_cells(prob, count, rng):
    """Weighted sample without replacement (exponential keys), returns flat indices."""
    w = np.asarray(prob, np.float64).ravel()
    n = w.size
    count = min(count, int((w > 0).sum()))
    if count <= 0:
        return np.empty(0, np.int64)
    key = -np.log(rng.random(n) + 1e-12) / np.maximum(w, 1e-12)
    idx = np.argpartition(key, count - 1)[:count]
    return idx[key[idx] < np.inf]


def _thin(points, mindist, rng):
    """Greedy minimum-spacing filter; points are (x, y, ...) arrays."""
    if len(points) == 0:
        return np.empty((0, 3))
    order = rng.permutation(len(points))
    cell = max(mindist, 1e-6)
    grid = {}
    kept = []
    for i in order:
        x, y = points[i, 0], points[i, 1]
        gx, gy = int(x / cell), int(y / cell)
        ok = True
        for ax in (gx - 1, gx, gx + 1):
            for ay in (gy - 1, gy, gy + 1):
                for (px, py) in grid.get((ax, ay), ()):
                    if (px - x) ** 2 + (py - y) ** 2 < mindist * mindist:
                        ok = False
                        break
                if not ok:
                    break
            if not ok:
                break
        if ok:
            grid.setdefault((gx, gy), []).append((x, y))
            kept.append(i)
    return points[kept]


def probability_fields(weights, specs, forest=None, slope=None, water=None, base=None):
    """Per-vertex placement weights for each category (nx, ny).

    base is the biome's unpainted base spec (e.g. the Mediterranean "snow" ground); it counts as
    green ground.  Paths and village ground get no plants.  Steep ground where the engine draws
    procedural rock is treated like painted bare ground (see ground.avoid_share).
    """
    w = {name: np.array(weights[i], np.float64) for i, name in enumerate(specs)}
    if base and base not in ("turf", "steppe"):
        w["turf"] = w["turf"] + w[base]
    land = 1.0 if water is None else (~water).astype(np.float64)
    # no plants where stone, pebbles, paths, village ground or procedural rock show at more than
    # a quarter
    avoid = ground.avoid_share(weights, specs, slope)
    plants_ok = (avoid <= 0.25).astype(np.float64)
    land = land * np.clip(1.0 - 1.5 * (w["path"] + w["village"]), 0.0, 1.0)
    tree = 0.15 * w["forest"] + 0.04 * w["turf"] + 0.02 * w["steppe"]
    bush = 0.35 * w["forest"] + 0.30 * w["turf"] + 0.15 * w["steppe"] + 0.10 * w["earth"]
    rock = (w["gray_stone"] + w["brown_stone"] + 0.5 * w["pebbles"]
            + 0.10 * (w["turf"] + w["steppe"] + w["earth"]))
    if forest is not None:
        f = forest.astype(np.float64)
        tree = tree + 1.2 * f
        bush = bush + 0.5 * f
    if slope is not None:
        steep = np.clip((slope - 20.0) / 25.0, 0.0, 1.0)
        proc_rock = ground.procedural_rock(slope)
        tree *= (1.0 - proc_rock) ** 2
        rock *= (1.0 + 1.2 * steep)
        bush *= (1.0 - 0.5 * steep) * (1.0 - 0.7 * proc_rock)
    return {"tree": tree * land * plants_ok, "bush": bush * land * plants_ok, "rock": rock * land}


def place(kinds, biome, fields, nx, ny, cell, z_height, density=1.0, max_objects=2800,
          seed=1, exclusion=None, avoid=None, tree_rate=None, forest=None, bush_density=1.0):
    """Scatter trees, bushes and rocks (together at most max_objects).
    Returns (list of (kind_index, kind_name, variant, x, y, z, angle, scale), {category: count}).

    z_height(x, y) samples the final terrain; exclusion is a boolean (nx, ny) mask (e.g. water).
    avoid (nx, ny, 0..1) is the share of bare ground (stone, pebbles, path, village) plus the
    engine's procedural rock on steep slopes: plants (not rocks) are dropped where it is over 0.25
    at their final, jittered position.  tree_rate (trees per hectare) with the forest mask (nx, ny,
    0..1) sets the tree count by the forest area, so a wooded valley gets a wood instead of the
    biome's few trees per hectare of the whole map; bush_density scales the bushes.
    """
    rng = np.random.default_rng(seed)
    by_cat = select(kinds, biome)
    area_ha = ((nx - 1) * cell) * ((ny - 1) * cell) / 10000.0
    counts = {c: RATES[c][biome] * area_ha * density for c in RATES}
    counts["bush"] *= bush_density
    if tree_rate and forest is not None:
        forest_ha = float(np.clip(np.asarray(forest, np.float64), 0.0, 1.0).mean()) * area_ha
        counts["tree"] = tree_rate * forest_ha + RATES["tree"][biome] * (area_ha - forest_ha)
    total = sum(counts.values())
    if total > max_objects:
        scale = max_objects / total
        counts = {c: v * scale for c, v in counts.items()}
    out = []
    stats = {}
    for cat, want in counts.items():
        prob = np.array(fields[cat], np.float64)
        if exclusion is not None:
            prob[exclusion] = 0.0
        prob[~np.isfinite(prob)] = 0.0
        prob = np.clip(prob, 0.0, None)
        if prob.sum() <= 0 or not by_cat[cat]:
            stats[cat] = 0
            continue
        idx = _sample_cells(prob, int(round(want)), rng)
        if len(idx) == 0:
            stats[cat] = 0
            continue
        ix, iy = np.unravel_index(idx, (nx, ny))
        pts = np.stack([(ix + rng.random(len(ix)) - 0.5) * cell,
                        (iy + rng.random(len(iy)) - 0.5) * cell], axis=1)
        # drop points outside the map after jitter and those in exclusions
        ok = (pts[:, 0] >= cell) & (pts[:, 0] <= (nx - 1) * cell) \
            & (pts[:, 1] >= cell) & (pts[:, 1] <= (ny - 1) * cell)
        pts = pts[ok]
        if exclusion is not None and len(pts):
            # bilinear check, so a jittered point just inside the water edge is dropped too
            wet = map_coordinates(np.asarray(exclusion, np.float64),
                                  [pts[:, 0] / cell, pts[:, 1] / cell], order=1, mode="nearest")
            pts = pts[wet < 0.05]
        if avoid is not None and cat != "rock" and len(pts):
            bare = map_coordinates(np.asarray(avoid, np.float64),
                                   [pts[:, 0] / cell, pts[:, 1] / cell], order=1, mode="nearest")
            pts = pts[bare <= 0.25]
        pts = _thin(pts, SPACING[cat], rng)
        kinds_c = by_cat[cat]
        weights = np.array([max(k["density"], 1) for k in kinds_c], np.float64)
        weights /= weights.sum()
        for x, y in pts:
            ki = int(rng.choice(len(kinds_c), p=weights))
            k = kinds_c[ki]
            variant = int(rng.integers(0, len(k["variants"])))
            angle = float(rng.random() * 2 * math.pi)
            if cat == "tree":
                s = float(rng.uniform(0.8, 1.15))
            elif cat == "rock":
                s = float(rng.uniform(0.8, 1.35) if k["name"].startswith("rock_floor")
                          else rng.uniform(0.7, 1.4))
            else:
                s = float(rng.uniform(0.8, 1.2))
            out.append((k["index"], k["name"], variant, float(x), float(y),
                        float(z_height(np.array([x]), np.array([y]))[0]), angle, s))
        stats[cat] = len(pts)
    return out, stats
