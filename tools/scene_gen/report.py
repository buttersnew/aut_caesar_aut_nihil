"""Preview images and the text report for a generated scene."""
import os

import numpy as np

from pngio import write_png
import ground

WATER_RGB = np.array([44, 92, 140], np.float64)
CAT_RGB = {"tree": (30, 78, 30), "bush": (88, 122, 42), "rock": (120, 118, 112)}


def _image(arr, scale=1):
    """(nx, ny) or (nx, ny, c) with x first -> PNG rows top-down, y up."""
    a = np.asarray(arr)
    img = np.flipud(a.T) if a.ndim == 2 else np.flipud(np.transpose(a, (1, 0, 2)))
    if scale > 1:
        img = np.repeat(np.repeat(img, scale, axis=0), scale, axis=1)
    return img


def hillshade(z, cell, azimuth=315.0, altitude=45.0):
    gx, gy = np.gradient(np.asarray(z, np.float64), cell)     # z is (nx, ny): axis 0 is x
    nx, ny = -gx, -gy
    ln = np.sqrt(nx * nx + ny * ny + 1.0)
    az, alt = np.radians(azimuth), np.radians(altitude)
    lx, ly, lz = np.cos(alt) * np.sin(az), np.cos(alt) * np.cos(az), np.sin(alt)
    shade = (nx * lx + ny * ly + lz) / ln
    return np.clip(shade, 0.0, 1.0) * 0.75 + 0.25


def ground_rgb(weights, specs, palette):
    """weights (11, nx, ny) uint8 or float; palette dict name -> (r, g, b)."""
    w = np.asarray(weights, np.float64)
    if w.max() > 1.0:
        w = w / 255.0
    out = np.zeros(w.shape[1:] + (3,), np.float64)
    for i, name in enumerate(specs):
        out += w[i][..., None] * np.array(palette.get(name, ground.DEFAULT_PALETTE.get(
            name, (128, 128, 128))), np.float64)
    return out


def _save(outdir, name, img, scale):
    path = os.path.join(outdir, name)
    write_png(path, np.clip(_image(img, scale), 0, 255).astype(np.uint8))
    return path


def save_previews(outdir, z, cell, weights, specs, palette, depth, slope, walk,
                  flora_pts=None, scale=3, tint=None):
    """Write map.png, height.png, slope.png, water.png, ai.png, flora.png and tint.png.

    palette holds the average texture colour per spec, tint the (nx, ny, 3) multipliers; map.png
    shows textures x tint x hillshade.
    """
    os.makedirs(outdir, exist_ok=True)
    shade = hillshade(z, cell)
    col = ground_rgb(weights, specs, palette)
    if tint is not None:
        col = col * tint
        _save(outdir, "tint.png", np.asarray(tint) * 255.0, scale)
    # the textures are dark on their own; brighten the preview so the map reads well
    col = col * (150.0 / max(float(np.percentile(col.mean(axis=2), 75)), 1.0))
    water = depth > 0
    depth_t = np.clip(depth / max(float(depth.max()), 0.1), 0, 1)
    base = col * shade[..., None]
    wet = np.array(WATER_RGB)[None, None, :] * (0.55 + 0.45 * shade[..., None])
    blend = np.clip(0.45 + 0.55 * depth_t, 0, 1)[..., None]
    base = np.where(water[..., None], base * (1 - blend) + wet * blend, base)
    files = {"map": _save(outdir, "map.png", base, scale)}

    files["height"] = _save(outdir, "height.png", np.repeat(shade[..., None] * 255.0, 3, axis=2), scale)

    t = np.clip(slope / 45.0, 0, 1)[..., None]
    ramp = np.array([[70, 150, 60], [220, 200, 70], [200, 70, 40]], np.float64)
    lo = np.clip(t * 2.0, 0, 1)
    hi = np.clip(t * 2.0 - 1.0, 0, 1)
    sl = ramp[0] * (1 - lo) + ramp[1] * lo
    sl = sl * (1 - hi) + ramp[2] * hi
    sl = np.where((slope > 45)[..., None], np.array([200, 40, 180], np.float64), sl)
    files["slope"] = _save(outdir, "slope.png", sl * (0.75 + 0.25 * shade[..., None]), scale)

    d = np.clip(depth / 3.0, 0, 1)[..., None]
    wet_col = np.array([30, 70, 110], np.float64) * (1 - d) + np.array([40, 130, 190], np.float64) * d
    dry_col = np.array([120, 105, 70], np.float64) * shade[..., None] * 0.6
    files["water"] = _save(outdir, "water.png", np.where(water[..., None], wet_col, dry_col), scale)

    ai = np.zeros(z.shape + (3,), np.float64)
    ai[walk] = [70, 160, 70]
    ai[~walk & water & (depth > 1.0)] = [40, 70, 150]
    ai[~walk & water & (depth <= 1.0)] = [90, 140, 190]
    ai[~walk & ~water] = [190, 70, 50]
    files["ai"] = _save(outdir, "ai.png", ai * (0.6 + 0.4 * shade[..., None]), scale)

    fl = base.copy()
    for x, y, cat in flora_pts or ():
        ix, iy = int(round(x / cell)), int(round(y / cell))
        if 0 <= ix < z.shape[0] and 0 <= iy < z.shape[1]:
            fl[ix, iy] = CAT_RGB.get(cat, (255, 255, 255))
    files["flora"] = _save(outdir, "flora.png", fl, scale)
    return files


def _pct(mask):
    return 100.0 * float(mask.mean()) if mask.size else 0.0


def report(info, z, cell, slope, depth, walk, comp, weight_stats, flora_stats):
    """Human-readable summary printed and saved next to the previews."""
    nx, ny = z.shape
    lines = [f"scene     {info['name']}",
             f"terrain   {nx} x {ny} vertices, {cell:g} m faces, {(nx - 1) * cell:g} x {(ny - 1) * cell:g} m",
             f"height    {z.min():.2f} .. {z.max():.2f} m "
             f"(relief {z.max() - z.min():.1f} m)",
             f"slope     mean {slope.mean():.1f} deg, max {slope.max():.1f} deg; "
             f"over 30: {_pct(slope > 30):.1f}%, over 45: {_pct(slope > 45):.1f}%"]
    if depth.max() > 0:
        lines.append(f"water     {_pct(depth > 0):.1f}% of the map, max depth {depth.max():.2f} m; "
                     f"deeper than 1 m: {_pct(depth > 1.0):.1f}%; "
                     f"fords: {len(info.get('fords', []))}")
        if info.get("flooded"):
            lines.append(f"          {info['flooded']} dry vertices below the water surface were raised "
                         f"above it")
    else:
        lines.append("water     none")
    lines.append(f"AI        walkable {_pct(walk):.1f}% of the terrain, {comp['n']} component(s), "
                 f"largest {comp['largest']:.0f}% of the walkable ground")
    if info.get("terrain"):
        lines.append(f"code      {info['terrain']}")
    lines.append(f"ground    {weight_stats.get('specs', '')}")
    if weight_stats.get("painted") is not None:
        layers = ", ".join(f"{n} {cover:.0f}% (opacity {op:.0f}%)"
                           for n, (cover, op) in weight_stats["painted"].items())
        lines.append(f"painted   {weight_stats.get('painted_any', 0.0):.0f}% of the vertices"
                     + (f": {layers}" if layers else "")
                     + f"; edge step p95 {weight_stats.get('edge', 0.0):.0f}/255 per vertex")
        lines.append(f"tint      {weight_stats.get('tinted', 0.0):.0f}% of the vertices tinted, "
                     f"mean x{weight_stats.get('tint_mean', 1.0):.2f}, "
                     f"darkest x{weight_stats.get('tint_min', 1.0):.2f}")
    p = weight_stats.get("paint")
    if p:
        lines.append(f"colours   {p['pixels']} px, {p['exact_fraction'] * 100:.1f}% exact palette "
                     f"colours")
    total = sum(flora_stats.values())
    lines.append(f"flora     {total} objects"
                 + (": " + ", ".join(f"{k} {v}" for k, v in flora_stats.items()) if total else ""))
    if "flora_avoid" in info:
        lines.append(f"          trees/bushes on painted bare ground or steep procedural rock: "
                     f"{info['flora_avoid']} (must be 0)")
    lines.append(f"objects   {info['objects']} flora objects (entry points are placed by the game)")
    if info.get("centre"):
        cx, cy, cz = info["centre"]
        lines.append(f"centre    ground at ({cx:g}, {cy:g}) m is {cz:.2f} m "
                     f"(in game: x {cx * 100:.0f} y {cy * 100:.0f} cm, ground z {cz * 100:.0f} cm)")
    return "\n".join(lines)
