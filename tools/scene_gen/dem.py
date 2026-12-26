"""Heightmap (DEM) handling for generated Warband scenes.

    raw = fill_nodata(raw)                        # nodata pixels from their nearest neighbours
    z = resample(raw, nx, ny)                     # (nx, ny) vertex heights, area-averaged
    z = smooth_slopes(z, cell, max_deg=38)        # blur steep steps and cap slopes
    slopes = slope_deg(z, cell)                   # (nx, ny) local slope in degrees
"""
import math

import numpy as np
from scipy.ndimage import binary_dilation, distance_transform_edt, gaussian_filter, map_coordinates


def resample(raw, nx, ny):
    """Resample raw (h, w) to (nx, ny) vertices.

    Output vertex (i, j) sits at (i + 0.5, j + 0.5) * (w/nx, h/ny) of the source - sample centres
    of equal divisions.  Downsampling supersamples each output cell so no feature is skipped;
    upsampling is bilinear with a 2x2 supersample.
    """
    h, w = raw.shape
    # one sample per source pixel (up to 32 per axis), so shrinking a large DEM is a true average
    kx = max(1, min(32, int(math.ceil(w / nx))))
    ky = max(1, min(32, int(math.ceil(h / ny))))
    ox = (np.arange(kx) + 0.5) / kx                  # offsets inside one output cell
    oy = (np.arange(ky) + 0.5) / ky
    xs = (np.arange(nx)[:, None] + ox[None, :]) * (w / nx) - 0.5      # (nx, kx)
    ys = (np.arange(ny)[:, None] + oy[None, :]) * (h / ny) - 0.5      # (ny, ky)
    acc = np.zeros((ny, nx), np.float64)
    for b in range(ky):
        for a in range(kx):
            gy, gx = np.meshgrid(ys[:, b], xs[:, a], indexing="ij")   # (ny, nx)
            acc += map_coordinates(raw, [gy, gx], order=1, mode="nearest")
    return (acc / (kx * ky)).T                                        # (nx, ny)


def fill_nodata(v, sentinel=-9999.0):
    """Replace NaN/inf and nodata sentinels (<= sentinel) with the nearest valid value."""
    v = np.asarray(v, np.float64)
    bad = ~np.isfinite(v) | (v <= sentinel)
    if not bad.any():
        return v
    if bad.all():
        raise ValueError("the heightmap contains no valid heights")
    idx = distance_transform_edt(bad, return_distances=False, return_indices=True)
    print(f"heightmap: {int(bad.sum())} nodata pixels filled from their nearest neighbours")
    return v[tuple(idx)]


def lower_mountains(z, max_height, base=0.0):
    """Lower a map whose highest point is more than max_height above base, without plateaus.

    From a fifth of max_height upwards all heights are scaled by one factor, so that the summit ends
    up at max_height: a mountain gets lower and gentler but keeps its shape, ridges and peak.  Below,
    the factor eases in from 1 at the base, so shores and river banks stay.  (Cutting off or squashing
    the top, or starting higher up the slope, leaves a gentle top on steep flanks: a plateau.)
    Returns (z, factor), factor 1 = unchanged.
    """
    z = np.asarray(z, np.float64)
    top = float(z.max()) - base
    if max_height <= 0 or top <= max_height:
        return z, 1.0
    knee = half = 0.1 * max_height                           # transition from 0 to 0.2 max_height
    factor = max((max_height - knee) / (top - knee), 0.0)
    h = z - base
    t = np.clip(h - (knee - half), 0.0, 2.0 * half)
    over = t * t / (4.0 * half) + np.maximum(h - (knee + half), 0.0)   # smooth version of h - knee
    return z - (1.0 - factor) * over, factor


def _corners(z):
    """The four corner heights of every terrain quad, each (nx-1, ny-1)."""
    return z[:-1, :-1], z[1:, :-1], z[:-1, 1:], z[1:, 1:]


def _face_grads(z):
    """Height differences (gx, gy) per cell of the four triangles a quad can be split into.

    The engine picks one of the two diagonals per quad, so all four triangles are considered:
    (00, 10, 11), (00, 11, 01), (00, 10, 01), (10, 11, 01).
    """
    z00, z10, z01, z11 = _corners(z)
    return ((z10 - z00, z11 - z10), (z11 - z01, z01 - z00),
            (z10 - z00, z01 - z00), (z11 - z01, z11 - z10))


def slope_deg(z, cell):
    """Slope in degrees at every vertex: the steepest triangle face touching it."""
    z = np.asarray(z, np.float64)
    if z.shape[0] < 2 or z.shape[1] < 2:
        return np.zeros_like(z)
    q = np.zeros((z.shape[0] - 1, z.shape[1] - 1))
    for gx, gy in _face_grads(z):
        q = np.maximum(q, np.hypot(gx, gy))
    d = np.zeros_like(z)
    for sx in (slice(None, -1), slice(1, None)):
        for sy in (slice(None, -1), slice(1, None)):
            d[sx, sy] = np.maximum(d[sx, sy], q)
    return np.degrees(np.arctan(d / cell))


def _max_excess(z, limit):
    ex = 0.0
    for ax in (0, 1):
        d = np.abs(np.diff(z, axis=ax)) - limit
        if d.size:
            ex = max(ex, float(d.max()))
    return ex


def _limit(z, limit, iterations=400, relax=0.5, frozen=None):
    """Pull neighbouring vertices together wherever their height difference exceeds limit.

    Vertices where `frozen` is true are never moved; their neighbours give way instead.
    """
    move = None if frozen is None else ~np.asarray(frozen, bool)
    for it in range(iterations):
        ex = _max_excess(z, limit)
        if ex <= 1e-4:
            return it
        for ax in (0, 1):
            if z.shape[ax] < 2:
                continue
            sl = [slice(None)] * 2
            sl[ax] = slice(None, -1)
            a = z[tuple(sl)]
            sl[ax] = slice(1, None)
            b = z[tuple(sl)]
            d = a - b
            over = np.maximum(np.abs(d) - limit, 0.0) * (0.5 * relax)
            if not over.any():
                continue
            s = np.sign(d) * over
            if move is not None:
                sl[ax] = slice(None, -1)
                ma = move[tuple(sl)]
                sl[ax] = slice(1, None)
                mb = move[tuple(sl)]
                # a movable vertex takes the whole correction when its neighbour is frozen
                sa = np.where(ma, np.where(mb, s, 2.0 * s), 0.0)
                sb = np.where(mb, np.where(ma, s, 2.0 * s), 0.0)
            else:
                sa = sb = s
            sl[ax] = slice(None, -1)
            z[tuple(sl)] -= sa
            sl[ax] = slice(1, None)
            z[tuple(sl)] += sb
    return iterations


# vertex corners (0 = 00, 1 = 10, 2 = 01, 3 = 11) of the triangles in _face_grads order
_TRIS = ((0, 1, 3), (0, 3, 2), (0, 1, 2), (1, 3, 2))
_CORNER_SLICES = ((slice(None, -1), slice(None, -1)), (slice(1, None), slice(None, -1)),
                  (slice(None, -1), slice(1, None)), (slice(1, None), slice(1, None)))


def _face_excess(z, limit):
    if z.shape[0] < 2 or z.shape[1] < 2:
        return 0.0
    return max(float(np.hypot(gx, gy).max()) for gx, gy in _face_grads(z)) - limit


def _limit_faces(z, limit, iterations=400, relax=0.6, frozen=None):
    """Flatten every triangle face steeper than limit (height difference per cell), in place.

    A face that is too steep has its vertices scaled towards their mean height (towards the frozen
    vertices if it has any) by the factor that brings it to the limit; the corrections of all
    faces sharing a vertex are averaged.  The face limit implies the axis limit, because every
    axis difference is a gradient component of some face.  Returns the iterations used.
    """
    if z.shape[0] < 2 or z.shape[1] < 2:
        return 0
    move = np.ones(z.shape, bool) if frozen is None else ~np.asarray(frozen, bool)
    target = limit * (1.0 - 1e-4)
    for it in range(iterations):
        corners = _corners(z)
        mcorn = [move[s] for s in _CORNER_SLICES]
        corr = np.zeros_like(z)
        cnt = np.zeros_like(z)
        worst = 0.0
        for (gx, gy), tri in zip(_face_grads(z), _TRIS):
            g = np.hypot(gx, gy)
            worst = max(worst, float(g.max()))
            over = g > limit
            if not over.any():
                continue
            s = np.where(over, target / np.maximum(g, 1e-12), 1.0)
            hs = [corners[k] for k in tri]
            ms = [mcorn[k] for k in tri]
            nfix = sum((~m).astype(np.float64) for m in ms)
            pivot_all = sum(hs) / 3.0
            pivot_fix = sum(np.where(m, 0.0, h) for h, m in zip(hs, ms)) / np.maximum(nfix, 1.0)
            pivot = np.where(nfix > 0, pivot_fix, pivot_all)
            for k, h, m in zip(tri, hs, ms):
                d = (pivot + s * (h - pivot) - h) * relax
                act = over & m
                sl = _CORNER_SLICES[k]
                corr[sl] += np.where(act, d, 0.0)
                cnt[sl] += act
        if worst <= limit:
            return it
        z += np.divide(corr, cnt, out=np.zeros_like(corr), where=cnt > 0)
    return iterations


def limit_slopes(z, cell, max_deg=38.0, frozen=None, iterations=400, report=None):
    """Enforce max_deg on every triangle face without blurring; frozen vertices stay put.

    If report is a dict, its 'excess_deg' is set to how far the steepest face is still above
    max_deg (0 when the limit was reached).
    """
    z = np.array(z, np.float64)
    limit = math.tan(math.radians(max_deg)) * cell
    _limit(z, limit, iterations=iterations, frozen=frozen)
    _limit_faces(z, limit, iterations=iterations, frozen=frozen)
    if report is not None:
        steep = limit + max(_face_excess(z, limit), 0.0)
        report["excess_deg"] = max(math.degrees(math.atan(steep / cell)) - max_deg, 0.0)
    return z


def blur_outside(z, mask, sigma=0.5):
    """Gaussian blur of the vertices where mask is false; masked vertices keep their height."""
    z = np.asarray(z, np.float64)
    keep = ~np.asarray(mask, bool)
    if sigma <= 0 or not keep.any() or keep.all():
        return z
    w = keep.astype(np.float64)
    num = gaussian_filter(np.where(keep, z, 0.0), sigma, mode="nearest")
    den = gaussian_filter(w, sigma, mode="nearest")
    sm = np.divide(num, den, out=np.zeros_like(num), where=den > 1e-9)
    return np.where(keep, sm, z)


def smooth_slopes(z, cell, max_deg=38.0, blur_sigma=0.7, iterations=400, adaptive=True):
    """Remove DEM steps and keep every triangle face at or below max_deg.

    A light Gaussian blur (blur_sigma cells, 0 to skip) removes pixel noise.  Where the map is
    still much steeper than the limit, only those places (and a margin around them) are blurred
    further, so one cliff does not flatten the whole map; then an iterative limiter enforces the
    cap exactly.  Returns (z, info dict).

    adaptive=False skips the extra blur and leaves the cap to the limiter alone, which keeps the
    sharp ridges and gullies of a clean laser-scan DEM (the extra blur reaches 3.5 cells round
    every steep place, 17 m on 5 m faces).
    """
    z = np.array(z, np.float64)
    if blur_sigma > 0:
        z = gaussian_filter(z, blur_sigma, mode="nearest")
    limit = math.tan(math.radians(max_deg)) * cell
    sigma = blur_sigma
    for _ in range(8 if adaptive else 0):
        steep = slope_deg(z, cell) > math.degrees(math.atan(limit * 1.1 / cell))
        if not steep.any():
            break
        sigma = max(sigma * 1.5, 0.8)
        grow = max(1, int(math.ceil(2.0 * sigma)))
        wgt = gaussian_filter(binary_dilation(steep, iterations=grow).astype(np.float64),
                              sigma, mode="nearest")
        wgt = np.clip(2.0 * wgt, 0.0, 1.0)
        z = z + (gaussian_filter(z, sigma, mode="nearest") - z) * wgt
    before = slope_deg(z, cell).max()
    its = _limit(z, limit, iterations=iterations)
    its += _limit_faces(z, limit, iterations=iterations)
    after = slope_deg(z, cell).max()
    return z, {"blur_sigma": round(sigma, 2), "limit_iterations": its,
               "max_slope_before_limiter": round(float(before), 2),
               "max_slope_after": round(float(after), 2)}
