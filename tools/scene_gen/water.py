"""Water: masks, flat water level, carved beds, fords, and the AI walkability check.

The engine has one flat water plane per scene.  The generator puts its surface at z = 0 (the
scene record's water-level field), keeps dry land slightly above it, and carves the bed below it.
The AI mesh builder treats ground below -1.0 m as impassable (WATER - WADE in
tools/aimesh/aimesh_common.py), so a bed carved to at most 2.5 m leaves a wadeable rim and
blocks only the deep middle.

    z, drop = level_river(z, mask, cell)          # optional: a sloping real river made flat
    z, depth = carve(z, mask, cell, max_depth=2.5)
    z, fords, info = ensure_crossing(z, mask, cell)
    walk = walkable(z, cell)
"""
import numpy as np
from scipy.ndimage import binary_dilation, distance_transform_edt, gaussian_filter, label

import dem

WALK_Z, WALK_SLOPE = -1.0, 45.0       # same thresholds as the AI mesh builders (aimesh_common.py)
AI_BORDER = 8.0                       # metres the AI builder keeps free at the scene edge


def carve(z, water_mask, cell, max_depth=2.5, surface=0.0, dry_margin=0.15,
          wade_cells=3.0, bank_deg=35.0, noise=None, sd=None):
    """Carve the bed inside water_mask and put the water surface at `surface`.

    Dry ground is shifted so the lowest dry vertex on the shore sits dry_margin above the
    surface.  Depth grows from ~0 at the shore to max_depth over wade_cells cells, leaving a
    shallow margin the AI can still walk through (depth below 1 m).  Dry ground further than a
    bank of bank_deg from the water is lowered to a graded shore so the river does not end in a
    cliff.  If noise (nx, ny) is given it is added (metres) to dry land only.

    `sd` is the signed distance to the shore on the vertex grid in metres (+ in water), sampled
    from the source pixels instead of the binarised grid mask: the bed and the bank grade then
    start at the true shoreline, so the waterline crosses the faces as a smooth interpolated
    curve rather than a staircase along the grid.

    Returns (z, depth).
    """
    z = np.array(z, np.float64)
    if not water_mask.any():
        if noise is not None:
            z = z + noise
        return z - z.min(), np.zeros_like(z)
    shore = binary_dilation(water_mask) & ~water_mask
    if not shore.any():
        shore = ~water_mask
    dry_min = float(z[shore].min())
    z = z + ((surface + dry_margin) - dry_min)
    if noise is not None:
        z = np.where(water_mask, z, z + noise)
    if sd is not None:
        depth = max_depth * np.clip(np.asarray(sd, np.float64) / (wade_cells * cell), 0.0, 1.0)
        d_dry = np.maximum(-np.asarray(sd, np.float64), 0.0)
    else:
        dist = distance_transform_edt(water_mask, sampling=(cell, cell))
        depth = max_depth * np.clip((dist - 0.5 * cell) / (wade_cells * cell), 0.0, 1.0)
        d_dry = distance_transform_edt(~water_mask, sampling=(cell, cell))
    z[water_mask] = surface - depth[water_mask]
    if bank_deg is not None and (~water_mask).any():
        shore_z = surface + dry_margin
        height = np.maximum(z - shore_z, 0.0)
        # ramp long enough that its steepest part stays near bank_deg, so the slope cap never
        # has to fight it; longer for taller banks
        width = np.maximum(1.6 * height / np.tan(np.radians(bank_deg)), 2.0 * cell)
        t = np.clip(d_dry / width, 0.0, 1.0)
        s = t * t * (3.0 - 2.0 * t)
        z = np.where(water_mask, z, shore_z + (z - shore_z) * s)
    return z, np.where(water_mask, depth, 0.0)


def level_river(z, water_mask, cell, radius=250.0, sigma=40.0):
    """Make a sloping real river flat without reshaping its valley.

    The scene has one flat water plane, but a real river drops along its course.  Its surface
    profile is taken from the heights inside the mask (smoothed over `sigma` metres along the
    river), extended to the whole map from the nearest water cell, and the terrain is lowered by
    the profile's rise over the lowest point, fully at the river and fading out smoothly over
    `radius` metres.  The banks then sit at one level and carve() only adjusts centimetres.
    Returns (z, the largest correction in metres).
    """
    z = np.array(z, np.float64)
    if not water_mask.any():
        return z, 0.0
    m = water_mask.astype(np.float64)
    s = max(sigma / cell, 1.0)
    num = gaussian_filter(np.where(water_mask, z, 0.0), s, mode="nearest")
    den = gaussian_filter(m, s, mode="nearest")
    surface = np.where(den > 1e-6, num / np.maximum(den, 1e-6), 0.0)
    dist, idx = distance_transform_edt(~water_mask, sampling=(cell, cell), return_indices=True)
    level = surface[tuple(idx)]                      # river level of the nearest water cell
    # the nearest water cell switches abruptly between river sections (inside a meander the
    # upstream and downstream banks differ by metres), which would leave straight seams; smooth it
    level = gaussian_filter(level, max(radius / 3.0 / cell, 1.0), mode="nearest")
    level = np.where(water_mask, surface, level)
    offset = level - float(surface[water_mask].min())
    t = np.clip(1.0 - dist / radius, 0.0, 1.0)
    w = t * t * (3.0 - 2.0 * t)
    return z - offset * w, float(offset.max())


def walkable(z, cell, dry=WALK_Z, max_slope=WALK_SLOPE):
    return (z >= dry) & (dem.slope_deg(z, cell) <= max_slope)


def ensure_crossing(z, water_mask, cell, dry=WALK_Z, ford_depth=0.55, radius=8.0,
                    border=AI_BORDER, min_component=80, max_fords=6, max_slope=38.0,
                    verbose=True):
    """Raise a shallow bar where the map is split in two by deep water, so both banks stay reachable.

    Only water deeper than the AI limit splits the map.  For every component besides the largest,
    the narrowest gap through water is widened into a ford (a smooth bump up to ford_depth) and
    the check repeats.  Returns (z, fords, info).
    """
    z = np.array(z, np.float64)
    b = max(1, int(round(border / cell)))
    inner = np.zeros_like(water_mask)
    if z.shape[0] > 2 * b and z.shape[1] > 2 * b:
        inner[b:-b, b:-b] = True
    else:
        inner[:] = True
    fords = []
    for _ in range(max_fords):
        ok = walkable(z, cell, dry) & inner
        lab, n = label(ok)
        if n <= 1:
            break
        sizes = np.bincount(lab.ravel())
        sizes[0] = 0
        order = np.argsort(sizes)[::-1]
        main = int(order[0])
        small = [int(k) for k in order[1:] if sizes[k] >= min_component]
        if not small:
            break
        progress = False
        for comp in small:
            A, B = lab == main, lab == comp
            dA = distance_transform_edt(~A, sampling=(cell, cell))
            dB = distance_transform_edt(~B, sampling=(cell, cell))
            gap = dA + dB
            if not water_mask.any():
                continue
            best = gap[water_mask].min()
            cand = water_mask & (gap <= best + max(2.0, cell))
            if not cand.any():
                continue
            ix, iy = np.unravel_index(int(np.argmin(np.where(cand, gap, np.inf))), gap.shape)
            gx, gy = ix * cell, iy * cell
            # the ford must reach both banks, so it spans the farther one plus a margin
            rad = max(radius, max(float(dA[ix, iy]), float(dB[ix, iy])) + 2.0 * cell)
            fords.append((float(gx), float(gy)))
            xx, yy = np.meshgrid(np.arange(z.shape[0]) * cell, np.arange(z.shape[1]) * cell,
                                 indexing="ij")
            dist = np.hypot(xx - gx, yy - gy)
            # full depth inside rad - 2 cells, blended over the last 2 cells so the rim is gentle
            t = np.clip((rad - dist) / max(2.0 * cell, 1e-6), 0.0, 1.0)
            t = t * t * (3.0 - 2.0 * t)
            target = np.maximum(z, -ford_depth)
            z = z + np.where(water_mask & (dist < rad), (target - z) * t, 0.0)
            z = dem.limit_slopes(z, cell, max_slope, frozen=water_mask, iterations=80)
            progress = True
            break
        if not progress:
            break
    ok = walkable(z, cell, dry) & inner
    lab, n = label(ok)
    sizes = np.bincount(lab.ravel())[1:] if n else np.array([], np.int64)
    info = {"fords": fords, "connected": int((sizes >= min_component).sum()) <= 1}
    if verbose and fords:
        print(f"water: {len(fords)} ford(s) at " + ", ".join(f"({x:.0f}, {y:.0f})" for x, y in fords))
    return z, fords, info
