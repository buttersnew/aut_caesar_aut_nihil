"""Sanity checks for a generated scene: slope, water, walkability, flora placement, and the written
file."""
import numpy as np
from scipy.ndimage import label, map_coordinates

import paths  # noqa: F401  (tools/aimesh on the path)
import terraingen
from dem import slope_deg


def connectivity(walk, cell, border=8.0, min_component=80):
    """Components of the walkable area, ignoring the border the AI builder keeps free."""
    b = max(1, int(round(border / cell)))
    inner = np.zeros_like(walk)
    if walk.shape[0] > 2 * b and walk.shape[1] > 2 * b:
        inner[b:-b, b:-b] = True
    else:
        inner[:] = True
    lab, n = label(walk & inner)
    sizes = np.bincount(lab.ravel())[1:] if n else np.array([], np.int64)
    big = sizes[sizes >= min_component]
    total = max(int(sizes.sum()), 1)
    return {"n": int(len(big)), "largest": 100.0 * float(sizes.max() / total) if sizes.size else 0.0,
            "components": sorted((int(s) for s in big), reverse=True)}


def analyze(z, cell, depth, walk):
    slope = slope_deg(z, cell)
    water = depth > 0
    return {
        "slope_mean": float(slope.mean()),
        "slope_max": float(slope.max()),
        "slope_over30": float((slope > 30).mean() * 100.0),
        "slope_over45": float((slope > 45).mean() * 100.0),
        "water_fraction": float(water.mean() * 100.0),
        "deep_fraction": float((depth > 1.0).mean() * 100.0),
        "max_depth": float(depth.max()),
        "walk_fraction": float(walk.mean() * 100.0),
        "slope": slope,
    }


def flora_avoid_violations(placed, kind_by_index, avoid, cell, threshold=0.25):
    """Count tree and bush objects standing where `avoid` (painted bare ground plus procedural
    rock on steep slopes) is above the threshold at their final, jittered position."""
    grid = np.asarray(avoid, np.float64)
    bad = 0
    for ki, _name, _variant, x, y, *_rest in placed:
        if kind_by_index[ki]["category"] not in ("tree", "bush"):
            continue
        share = map_coordinates(grid, [[x / cell], [y / cell]], order=1, mode="nearest")[0]
        if float(share) > threshold + 1e-9:
            bad += 1
    return bad


def verify_scene(path, code, z, tint=None):
    """Replay the terrain code and the written ground_elevation; compare with the source grid.

    This proves the .sco was written correctly and that terraingen.py (the replica of the game's
    terrain generator the AI mesh builder uses) reproduces the heights.  It cannot prove what the
    game itself does; check the scene in game once.
    """
    errors = []
    layers = terraingen.read_ground_layers(path)
    if "ground_elevation" not in layers:
        return ["no ground_elevation layer was written"]
    w, h, vals = layers["ground_elevation"]
    if (w, h) != z.shape:
        errors.append(f"elevation layer is {w}x{h}, the terrain grid is {z.shape[0]}x{z.shape[1]}")
        return errors
    terr = terraingen.Terrain(code)
    applied = terr.apply_sco(path)
    if applied is None:
        errors.append("the terrain generator did not apply the elevation layer")
        return errors
    err = float(np.abs(terr.z.astype(np.float64) - np.asarray(z, np.float64)).max())
    if err > 0.01:
        errors.append(f"the replayed terrain differs from the source by {err:.3f} m")
    # the tint layer (the game calls it ground_leveling) must read back exactly
    if tint is not None and np.asarray(tint).any():
        if "ground_leveling" not in layers:
            errors.append("no tint layer (ground_leveling) was written")
        else:
            tw, th, tv = layers["ground_leveling"]
            back = np.asarray(tv, np.uint64).astype(np.uint32).reshape(th, tw).T
            if back.shape != np.asarray(tint).shape or (back != np.asarray(tint, np.uint32)).any():
                errors.append("the tint layer does not read back as written")
    return errors
