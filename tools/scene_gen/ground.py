"""Ground paint and tint: the layer block of a .sco scene file.

The engine has 11 fixed ground specs (header_ground_types.py); their order in the .sco paint
block is fixed, followed by ground_elevation and ground_leveling:

    gray_stone brown_stone turf steppe snow earth desert forest pebbles village path
    ground_elevation (-7793, float32 metres)  ground_leveling (-12565, the RGB tint)

Spec layers are one byte of opacity per terrain vertex.  ground_leveling is misnamed by the game:
it holds the painted terrain tint as 0x00RRGGBB per vertex (Scotoleon calls it
layer_ground_tinting), 0 = not tinted.  Zero runs are run-length encoded as
[zero count][value count][values]..., the format the game's editor writes.

The scene keeps the engine's procedural ground as its base: the region's green spec (turf, steppe,
the Mediterranean "snow" ground or desert) is never painted, so the procedural texturing (rock on
steep slopes) and the engine's grass stay.  Only accents are painted, with soft, noisy edges, and
the tint adds the colour variation.

    labels, stats = classify(rgb_image, mode="auto", palette)   # (h, w) spec indices
    weights = to_weights(labels, nx, ny)                         # (11, nx, ny) 0..1
    weights = soften(weights, cell, base=...)                    # blended over metres
    w8 = quantize(weights, base=...)                             # opacity bytes, base unpainted
    tint = encode_tint(procedural_tint(...))                     # (nx, ny) 0x00RRGGBB
    block = paint_block(w8, elevation, nx, ny, tint)             # bytes after the AI mesh
"""
import math
import struct

import numpy as np
from scipy.ndimage import distance_transform_edt, gaussian_filter

SPECS = ["gray_stone", "brown_stone", "turf", "steppe", "snow", "earth", "desert", "forest",
         "pebbles", "village", "path"]
ELEVATION, LEVELING = -7793, -12565
PAINT_MAGIC = 0xFF4AD1A6
# the unpainted base ground of each biome (the procedural ground of its region type)
BASE = {"plain": "turf", "steppe": "steppe", "mediterranean": "snow", "desert": "desert"}
# display names: ACAN uses the "snow" ground as Mediterranean grass
DISPLAY = {"snow": "mediterranean"}
# the engine draws procedural rock on steep unpainted base ground.  The slopes below are where it
# starts to show and where it is fully rock; the preview replaces up to this share of the base
# ground
PROC_ROCK_START, PROC_ROCK_FULL, PROC_ROCK_PREVIEW = 26.0, 34.0, 0.8
# painted layers where trees and bushes do not grow
BARE_SPECS = ("gray_stone", "brown_stone", "pebbles", "path", "village")
# tint value that leaves the ground unchanged (the engine multiplies the texture by the tint)
TINT_NEUTRAL = 255

# Reference colours for the "nearest" mode (sRGB).  Override them with a legend file.
# `village` is left out on purpose: it is close to `path` and only wanted when painted on purpose,
# so add it to the legend to use it.
DEFAULT_PALETTE = {
    "gray_stone": (124, 118, 108),
    "brown_stone": (122, 100, 78),
    "turf": (92, 122, 58),
    "steppe": (150, 142, 92),
    "snow": (118, 124, 66),          # ACAN: Mediterranean grass ("mediterranean" in a legend)
    "earth": (124, 96, 66),
    "desert": (196, 174, 122),
    "forest": (70, 92, 52),
    "pebbles": (136, 138, 132),
    "path": (164, 140, 100),
}


def parse_legend(path):
    """A legend file: '<spec> <hex>' or '<spec> <r> <g> <b>' per line; '#' comments."""
    pal = {}
    for line in open(path, encoding="utf-8"):
        line = line.split("#", 1)[0].strip()
        if not line:
            continue
        p = line.replace(",", " ").split()
        name = p[0].lower()
        name = {v: k for k, v in DISPLAY.items()}.get(name, name)     # "mediterranean" -> "snow"
        if name not in SPECS:
            raise ValueError(f"{path}: unknown ground spec '{name}' (one of {', '.join(SPECS)})")
        if len(p) == 2:
            h = p[1].lstrip("#")
            if len(h) == 3:
                h = "".join(c * 2 for c in h)
            pal[name] = tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
        elif len(p) == 4:
            pal[name] = tuple(int(v) for v in p[1:4])
        else:
            raise ValueError(f"{path}: expected '<spec> <hex>' or '<spec> r g b'")
    return pal


def _lab(rgb):
    """sRGB 0..255 to CIE Lab (D65), for perceptual colour matching."""
    c = np.asarray(rgb, np.float64) / 255.0
    c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    m = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
    xyz = c @ m.T / np.array([0.95047, 1.0, 1.08883])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def classify(img, mode="auto", palette=None, prefer=None, bias=8.0):
    """Map every pixel to a ground spec index.  Returns (labels, stats).

    mode 'palette': palette colours must cover the image (else ValueError); other pixels still go
                    to the nearest colour, and the exact share is reported.
    mode 'nearest': nearest colour in Lab space for every pixel.
    mode 'auto'   : exact where a legend colour matches, nearest otherwise.
    prefer        : spec (the biome's base) that wins near-ties: its Lab distance counts `bias`
                    less, so slightly varied base colour is not turned into a similar accent.
    """
    palette = dict(palette) if palette is not None else dict(DEFAULT_PALETTE)
    names = [n for n in SPECS if n in palette]
    ref = np.array([palette[n] for n in names], np.uint8)
    ref_idx = np.array([SPECS.index(n) for n in names], np.int64)
    lab = _lab(ref)
    flat = img.reshape(-1, 3).astype(np.int16)

    exact = np.full(flat.shape[0], -1, np.int64)
    uniq, inv = np.unique(flat, axis=0, return_inverse=True)
    table = {tuple(int(c) for c in ref[k]): int(ref_idx[k]) for k in range(len(ref))}
    lut = np.array([table.get(tuple(int(c) for c in u), -1) for u in uniq], np.int64)
    exact = lut[inv.ravel()]
    n_exact = int((exact >= 0).sum())
    if mode == "palette" and n_exact < 0.5 * flat.shape[0]:
        raise ValueError(f"only {100.0 * n_exact / flat.shape[0]:.1f}% of the pixels are palette "
                         f"colours; use --classify nearest (or auto) for a painted image")

    todo = np.ones(flat.shape[0], bool) if mode == "nearest" else (exact < 0)
    labels = exact.copy()
    if todo.any():
        # nearest legend colour for every distinct colour (far fewer than pixels)
        u_todo = np.unique(inv.ravel()[todo])
        d = np.linalg.norm(_lab(uniq[u_todo].astype(np.float64))[:, None, :] - lab[None], axis=2)
        if prefer in names:
            d[:, names.index(prefer)] -= bias
        best = np.full(len(uniq), -1, np.int64)
        best[u_todo] = ref_idx[np.argmin(d, axis=1)]
        labels[todo] = best[inv.ravel()[todo]]
    stats = {"pixels": int(flat.shape[0]), "exact": n_exact,
             "exact_fraction": round(n_exact / flat.shape[0], 4),
             "specs_used": sorted({SPECS[i] for i in np.unique(labels)})}
    return labels.reshape(img.shape[:2]), stats


def to_weights(labels, nx, ny, smooth=0.6):
    """Area-average labels to the (nx, ny) vertex grid, one weight plane per spec."""
    h, w = labels.shape
    idx = labels.astype(np.int32)
    if h >= ny and w >= nx:
        by = (np.arange(h) * ny) // h            # source row -> destination y
        bx = (np.arange(w) * nx) // w            # source column -> destination x
        cell = by[:, None] * nx + bx[None, :]    # destination cell of every source pixel
        comb = cell.ravel() * len(SPECS) + idx.ravel()
        counts = np.bincount(comb, minlength=nx * ny * len(SPECS))
        weights = counts.reshape(ny, nx, len(SPECS)).transpose(1, 0, 2).astype(np.float64)
    else:
        # upsampling: nearest pixel at every vertex centre, then blur below
        sy = np.clip(((np.arange(ny) + 0.5) * h / ny).astype(int), 0, h - 1)
        sx = np.clip(((np.arange(nx) + 0.5) * w / nx).astype(int), 0, w - 1)
        sub = idx[np.ix_(sy, sx)].T              # (nx, ny)
        weights = (sub[:, :, None] == np.arange(len(SPECS))[None, None, :]).astype(np.float64)
    tot = weights.sum(axis=2, keepdims=True)
    weights = np.divide(weights, tot, out=np.zeros_like(weights), where=tot > 0)
    if smooth > 0:
        for i in range(len(SPECS)):
            weights[:, :, i] = gaussian_filter(weights[:, :, i], smooth, mode="nearest")
        tot = weights.sum(axis=2, keepdims=True)
        weights = np.divide(weights, tot, out=np.zeros_like(weights), where=tot > 0)
    return np.moveaxis(weights, 2, 0)      # (11, nx, ny)


def _noise(rng, shape, sigma):
    n = gaussian_filter(rng.normal(size=shape), max(sigma, 0.5), mode="reflect")
    n = n - float(n.mean())
    return n / max(float(n.std()), 1e-9)


def soften(weights, cell, base, blend=6.0, noise=0.35, seed=1, core=1.0, scale=10.0, octaves=1,
           min_faces=2.5):
    """Blend the layers over `blend` metres and break their edges up with noise.

    weights (11, nx, ny) sum to 1 per vertex; base is the index of the unpainted base spec.  Each
    accent layer is blurred (at least `min_faces` faces; 2.5 by default, lower for crisp painted
    edges), then scaled by smooth noise (features of `scale` metres, 10 by default) so its edge
    wanders and its inside varies in opacity, like a soft brush.  With octaves 2 a coarser noise
    (3.5 times the scale) is added, so the mottling has small and large patches.  `core` > 1 lifts
    the inside of the accents towards full opacity (off by default).
    """
    w = np.array(weights, np.float64)
    sigma = max(blend, min_faces * cell) / cell / 2.0
    for i in range(w.shape[0]):
        if w[i].any():
            w[i] = gaussian_filter(w[i], sigma, mode="nearest")
    if noise > 0:
        rng = np.random.default_rng(seed + 77)
        for i in range(w.shape[0]):
            if i != base and w[i].any():
                n = _noise(rng, w[i].shape, scale / cell)
                if octaves >= 2:
                    n = (n + _noise(rng, w[i].shape, 3.5 * scale / cell)) / math.sqrt(2.0)
                w[i] = np.clip(w[i] * (1.0 + noise * n), 0.0, None)
    if core != 1.0:
        for i in range(w.shape[0]):
            if i != base:
                w[i] = w[i] * core
    acc = np.clip(sum(w[i] for i in range(w.shape[0]) if i != base), 0.0, None)
    scale = np.where(acc > 1.0, 1.0 / np.maximum(acc, 1e-9), 1.0)
    for i in range(w.shape[0]):
        if i != base:
            w[i] *= scale
    w[base] = np.clip(1.0 - sum(w[i] for i in range(w.shape[0]) if i != base), 0.0, 1.0)
    return w


# The engine leaves out the layers under a vertex whose upper layer is (almost) opaque: 254 of 255 is
# too much, 235 is not (tested in game, 23.12.2026).  Where rock meets grass, each opaque at its own
# vertices, nothing is left below the blend between them and one looks through the terrain into the
# sky.  So layers over the gray_stone underlay stay at COVER_MAX, which keeps the underlay drawn.
COVER_MAX = 230
DROPS_BELOW = 236


def solid_rock(weights, low=0.22, high=0.42):
    """Turn half-transparent rock into solid rock with a narrow edge.

    Stone at 40% or 75% over grass looks like see-through ground, not like a rock slope.  The stone
    share is pushed to 0 below `low` and to 1 above `high`, so nearly all of the transition lies in one
    terrain face; gray and brown stone get clear patches the same way.  In the hand-made scenes about
    half of the stone is opaque (up to 85%), before this step only 15% was.
    """
    w = np.array(weights, np.float64)
    stone = w[0] + w[1]

    def step(v, a, b):
        t = np.clip((v - a) / (b - a), 0.0, 1.0)
        return t * t * (3.0 - 2.0 * t)
    new = step(stone, low, high)
    gray = step(np.divide(w[0], stone, out=np.zeros_like(stone), where=stone > 1e-9), 0.35, 0.65)
    w[2:] *= np.divide(1.0 - new, 1.0 - stone, out=np.zeros_like(stone), where=stone < 1.0 - 1e-9)
    w[0], w[1] = new * gray, new * (1.0 - gray)
    return w


def quantize(weights, base, floor=8, margin=2):
    """Opacity bytes per spec that reproduce the mix, leaving the base ground unpainted where possible.

    The engine draws the paint layers in spec order, each with its byte as opacity.  Layers that
    come after the base spec (earth, forest, pebbles, path over turf, ...) are drawn over the
    procedural base ground and blend smoothly: there the base stays unpainted and each accent gets

        alpha_i = w_i / (w_base + sum of the accent weights up to i)

    Layers that come before the base (the two stones always; turf under steppe; ...) can only show
    where the engine drops its procedural base, which it does per face: a hard, blocky edge.  So
    around them (plus `margin` faces) the base is painted explicitly, after them in the order, with
    the complementary opacity - the editor workaround of painting the base ground over a rock edge.
    There every layer gets alpha_i = w_i / (w_0 + ... + w_i), the lowest painted layer 255.
    Values below `floor` are dropped.

    In that zone gray_stone (the first spec) is also written at 255 under every painted vertex, as
    an opaque underlay.  Without it the engine draws a see-through, blue-grey haze where brown
    stone is the lowest layer and only partly opaque layers lie over it (found in game: Kamptal,
    18.12.2026; a double-click with gray_stone in the editor added exactly this underlay and
    removed the haze).  The layers above hide it wherever gray stone should not show.

    One more ring of vertices around the zone gets the base at full opacity but no stone.  Without it
    the stone and the base both faded out across the last face of the zone, where the engine draws no
    procedural ground because of the stone: together they covered only 75% in its middle, and one
    could see through the terrain along the edge of the rock (found in game, 23.12.2026).
    """
    from scipy.ndimage import binary_dilation
    w = np.moveaxis(np.clip(np.asarray(weights, np.float64), 0.0, None), 0, -1)   # (nx, ny, 11)
    # drop traces first, so a faint fringe never becomes a (hidden) full-opacity lowest layer
    # outside the zone where the base is painted over it
    w = np.where(w * 255.0 >= floor, w, 0.0)

    # outside: base unpainted, accents over the procedural ground
    acc = w.copy()
    acc[..., base] = 0.0
    cum = w[..., base:base + 1] + np.cumsum(acc, axis=2)
    soft = np.divide(acc, cum, out=np.zeros_like(acc), where=cum > 1e-12)

    # around layers drawn before the base: everything painted, base included
    cum_all = np.cumsum(w, axis=2)
    full = np.divide(w, cum_all, out=np.zeros_like(w), where=cum_all > 1e-12)
    first = (w > 1e-9) & (np.cumsum(w > 1e-9, axis=2) == 1)
    full[first] = 1.0

    below = (w[..., :base] > 0).any(axis=2) if base > 0 else np.zeros(w.shape[:2], bool)
    near = np.ones((3, 3))                          # diagonal neighbours share a face, too
    region = (binary_dilation(below, structure=near, iterations=margin)
              if below.any() and margin > 0 else below)
    ring = binary_dilation(region, structure=near) if base > 0 and region.any() else region
    alpha = np.where(ring[..., None], full, soft)
    # opaque base under the accents on the whole way from the stone to the unpainted ground
    alpha[..., base] = np.where(ring & ~below, 1.0, alpha[..., base])
    q = np.clip(np.round(alpha * 255.0), 0, 255).astype(np.int32)
    q[q < floor] = 0
    if base > 0:
        # opaque gray_stone underlay under everything painted in the zone (see above)
        under = region & (q.max(axis=2) > 0)
        q[..., 1:] = np.where(under[..., None], np.minimum(q[..., 1:], COVER_MAX), q[..., 1:])
        q[..., 0] = np.where(under, 255, q[..., 0])
        # the same for accents (river pebbles) over the opaque base of the ring
        outer = (ring & ~region)[..., None]
        q[..., base + 1:] = np.where(outer, np.minimum(q[..., base + 1:], COVER_MAX), q[..., base + 1:])
    return np.moveaxis(q.astype(np.uint8), -1, 0)


def see_through(w8, base):
    """Share of the terrain faces one can see through: faces with a layer from before the base (no
    procedural ground is drawn there) whose painted layers do not cover them completely.  Layers
    under an almost opaque one do not count, because the engine does not draw them (DROPS_BELOW)."""
    a = np.asarray(w8, np.float64) / 255.0
    hidden = np.zeros(a.shape[1:], bool)
    for i in range(a.shape[0] - 1, -1, -1):
        a[i] = np.where(hidden, 0.0, a[i])
        hidden = hidden | (a[i] >= DROPS_BELOW / 255.0)
    corners = [a[:, :-1, :-1], a[:, 1:, :-1], a[:, 1:, 1:], a[:, :-1, 1:]]
    stone = np.any([(c[:base] > 0).any(axis=0) for c in corners], axis=0)
    gap = np.zeros(stone.shape)
    for tri in ((0, 1, 2), (0, 2, 3), (0, 1, 3), (1, 2, 3)):       # both ways to split a face
        for u, v, t in ((1 / 3, 1 / 3, 1 / 3), (.5, .5, 0), (0, .5, .5), (.5, 0, .5)):
            mix = u * corners[tri[0]] + v * corners[tri[1]] + t * corners[tri[2]]
            gap = np.maximum(gap, np.prod(1.0 - mix, axis=0))
    return float((stone & (gap > 0.06)).mean())


def effective_weights(w8, base):
    """What the engine shows: each layer's share after compositing the bytes in spec order over the
    procedural base ground."""
    a = np.asarray(w8, np.float64) / 255.0
    share = np.zeros_like(a)
    cover = np.ones(a.shape[1:])                   # how much of the layers below still shows
    for i in range(a.shape[0] - 1, -1, -1):
        share[i] = a[i] * cover
        cover = cover * (1.0 - a[i])
    share[base] += cover
    return share


def effective_share(w8, base, names):
    """Combined shown share (nx, ny) of the named specs."""
    eff = effective_weights(w8, base)
    return sum(eff[SPECS.index(n)] for n in names)


def rule_weights(shape, base, cell, water=None, forest=None, slope=None, paint_rock=False):
    """Accent weights from the terrain alone (no colour map): river bed, banks, forest floor.

    Steep ground is left to the engine's procedural rock unless paint_rock is set.
    """
    w = np.zeros((len(SPECS),) + tuple(shape))
    if water is not None and water.any():
        w[SPECS.index("pebbles")] = water.astype(np.float64)
        d = distance_transform_edt(~water, sampling=(cell, cell))
        w[SPECS.index("earth")] = 0.7 * np.clip(1.0 - d / 7.0, 0.0, 1.0) * ~water
    if forest is not None:
        w[SPECS.index("forest")] = np.maximum(w[SPECS.index("forest")], 0.75 * forest)
    if paint_rock and slope is not None:
        w[SPECS.index("gray_stone")] = 0.8 * np.clip((slope - 30.0) / 10.0, 0.0, 1.0)
    w[base] = 0.0
    acc = w.sum(axis=0)
    scale = np.where(acc > 1.0, 1.0 / np.maximum(acc, 1e-9), 1.0)
    w *= scale[None]
    w[base] = 1.0 - w.sum(axis=0)
    return w


def natural_weights(shape, base, cell, water=None, slope=None, earth=0.12, rock=0.75,
                    rock_start=25.0, rock_full=30.0, seed=1, sd=None):
    """Accent weights of the real-landscape look (the colour map is only used for the tint).

    Pebbles in the river bed, earth on the banks, bare soil on slopes over 18 degrees and a
    mottled mix of the two rocky grounds on slopes over `rock_start` degrees, patched between
    gray and brown stone by noise.  When `sd` (signed distance to the shore, + in water) is given
    the bank and pebble bands follow the smooth shoreline instead of the grid.  The forest floor
    is not painted: the engine's grass keeps growing under the trees.
    """
    w = np.zeros((len(SPECS),) + tuple(shape))
    shape = tuple(shape)
    if water is not None and water.any():
        if sd is not None:
            sd = np.asarray(sd, np.float64)
            w[SPECS.index("pebbles")] = np.clip(sd / (0.5 * cell) + 0.5, 0.0, 1.0)
            bank = np.clip(1.0 - np.maximum(-sd, 0.0) / 7.0, 0.0, 1.0) * ~water
        else:
            w[SPECS.index("pebbles")] = water.astype(np.float64)
            d = distance_transform_edt(~water, sampling=(cell, cell))
            bank = np.clip(1.0 - d / 7.0, 0.0, 1.0) * ~water
        w[SPECS.index("earth")] = 0.7 * bank
    if slope is not None:
        s = np.asarray(slope, np.float64)
        if earth > 0:
            st = np.clip((s - 18.0) / 14.0, 0.0, 1.0)
            e = earth * st * st * (3.0 - 2.0 * st)
            if water is not None:
                e = e * ~water
            w[SPECS.index("earth")] = np.maximum(w[SPECS.index("earth")], e)
        if rock > 0:
            rng = np.random.default_rng(seed + 311)
            # ragged edge: the slope threshold wanders with a patch (24 m) and mottle (8 m) noise,
            # so rock meets grass in broken tongues instead of a soft airbrushed ramp
            rough = (_noise(rng, shape, 24.0 / cell) + 0.6 * _noise(rng, shape, 8.0 / cell))
            s_eff = s + 3.0 * np.clip(rough, -1.6, 1.6)
            rt = np.clip((s_eff - rock_start) / (rock_full - rock_start), 0.0, 1.0)
            rt = rock * rt * rt * (3.0 - 2.0 * rt)
            patch = np.clip(0.5 + 0.6 * _noise(rng, shape, 24.0 / cell), 0.0, 1.0)
            mott = np.clip(0.75 + 0.25 * _noise(rng, shape, 8.0 / cell), 0.0, 1.0)
            r = rt * mott
            w *= (1.0 - r)[None]
            w[SPECS.index("gray_stone")] = r * patch
            w[SPECS.index("brown_stone")] = r * (1.0 - patch)
    w[base] = 0.0
    acc = w.sum(axis=0)
    over = acc > 1.0
    if over.any():
        w[:, over] /= acc[None, over]
    w[base] = np.clip(1.0 - w.sum(axis=0), 0.0, 1.0)
    return w


def procedural_rock(slope, base_share=None):
    """The engine's procedural rock on steep ground, 0..1.

    Without base_share: the steepness factor (none below PROC_ROCK_START, full at PROC_ROCK_FULL)
    used to keep plants off rock ground.  With base_share: the visible rock share in the preview
    (it only replaces unpainted base ground).
    """
    steep = np.clip((np.asarray(slope, np.float64) - PROC_ROCK_START)
                    / (PROC_ROCK_FULL - PROC_ROCK_START), 0.0, 1.0)
    if base_share is None:
        return steep
    return steep * np.asarray(base_share, np.float64) * PROC_ROCK_PREVIEW


def avoid_share(weights, specs, slope=None):
    """0..1 ground share trees and bushes must avoid: visible painted bare ground (stone, pebbles,
    path, village) plus the engine's procedural rock on steep slopes."""
    w = np.asarray(weights, np.float64)
    bare = sum(w[specs.index(n)] for n in BARE_SPECS if n in specs)
    if slope is not None:
        bare = bare + procedural_rock(slope)
    return np.clip(bare, 0.0, 1.0)


def procedural_tint(z, cell, slope, water=None, strength=1.0, seed=1, rock=None):
    """Per-vertex colour multiplier (nx, ny, 3), 1 = unchanged: the 'painted' look.

    Darker hollows and valleys (ambient occlusion), browner steep slopes, drier (yellower) ridges,
    damp banks near water, a grey-green fringe in the grass around painted rock (rock (nx, ny) is
    its opacity share) and large low-contrast colour variation.  strength scales all of it.
    """
    z = np.asarray(z, np.float64)
    f = np.ones(z.shape + (3,))
    big = gaussian_filter(z, max(14.0 / cell, 1.0), mode="nearest")
    hollow = np.clip((big - z) / 2.5, 0.0, 1.0)[..., None]
    ridge = np.clip((z - big) / 2.5, 0.0, 1.0)[..., None]
    steep = np.clip((slope - 16.0) / 22.0, 0.0, 1.0)[..., None]
    f *= 1.0 - hollow * np.array([0.24, 0.20, 0.17])
    f *= 1.0 - steep * np.array([0.10, 0.15, 0.24])
    f *= 1.0 - ridge * np.array([0.00, 0.05, 0.16])
    if water is not None and water.any():
        d = distance_transform_edt(~water, sampling=(cell, cell))
        damp = (np.clip(1.0 - d / 9.0, 0.0, 1.0) * ~water)[..., None]
        f *= 1.0 - damp * np.array([0.16, 0.13, 0.10])
    if rock is not None and np.asarray(rock).any():
        # grass leading into rock gets greyer and a little darker over about 6 m
        near = np.clip(gaussian_filter(np.asarray(rock, np.float64), max(3.0 / cell, 0.7),
                                       mode="nearest") * 2.0, 0.0, 1.0)
        near = (near * (1.0 - np.clip(np.asarray(rock, np.float64) * 2.0, 0.0, 1.0)))[..., None]
        f *= 1.0 - near * np.array([0.10, 0.16, 0.08])
    rng = np.random.default_rng(seed + 991)
    light = _noise(rng, z.shape, 35.0 / cell)
    hue = _noise(rng, z.shape, 80.0 / cell)
    f *= (1.0 - 0.07 * np.clip(light, 0.0, None))[..., None]
    f *= 1.0 - np.clip(hue, 0.0, None)[..., None] * np.array([0.0, 0.03, 0.08])
    f *= 1.0 - np.clip(-hue, 0.0, None)[..., None] * np.array([0.06, 0.02, 0.0])
    return np.clip(1.0 - strength * (1.0 - f), 0.0, 1.0)


def _unit(a, pct=90.0):
    """a scaled so that its pct-th percentile of |a| is 1."""
    return a / max(float(np.percentile(np.abs(a), pct)), 1e-6)


def natural_tint(z, cell, slope, water=None, strength=1.0, seed=1, photo=None, floor=0.5,
                 sd=None):
    """Relief tint (nx, ny, 3), 1 = unchanged: the detailed 'hand painted' look, centred on
    full brightness.

    The folds of the terrain are shaded at three scales (9, 28 and 80 m): gullies, hollows and lee
    folds are darkened, ridges and spurs stay bright, so the tint draws the contour of the land
    instead of darkening the whole map.  Damp banks, a mottled grass-like noise of 7 and 25 m, a
    hue noise and the high-pass detail of the aerial photo round 30 m (tree crowns, clearings)
    add local variation.  The result is normalised so the brightest third stays untinted
    (luminance 1.0) and the median stays close to it; only the folds are darker, down to `floor`.
    """
    z = np.asarray(z, np.float64)
    f = np.ones(z.shape + (3,))
    for sigma_m, wgt, rgb in ((9.0, 0.42, (0.26, 0.22, 0.17)),
                              (28.0, 0.30, (0.26, 0.22, 0.17)),
                              (80.0, 0.18, (0.22, 0.19, 0.15))):
        big = gaussian_filter(z, max(sigma_m / cell, 0.8), mode="nearest")
        d = _unit(big - z)                               # > 0 in a hollow, < 0 on a ridge
        f *= 1.0 - wgt * np.clip(d, 0.0, 1.0)[..., None] * np.asarray(rgb)
    if water is not None and water.any():
        if sd is not None:
            damp = np.clip(1.0 - np.maximum(-np.asarray(sd, np.float64), 0.0) / 9.0, 0.0, 1.0) * ~water
        else:
            d = distance_transform_edt(~water, sampling=(cell, cell))
            damp = np.clip(1.0 - d / 9.0, 0.0, 1.0) * ~water
        f *= 1.0 - damp[..., None] * np.array([0.12, 0.10, 0.08])
    rng = np.random.default_rng(seed + 991)
    for sigma_m, amp in ((7.0, 0.08), (25.0, 0.06)):
        u = np.clip(0.5 + 0.45 * _noise(rng, z.shape, sigma_m / cell), 0.0, 1.0)
        f *= 1.0 - amp * u[..., None]
    hue = _noise(rng, z.shape, 90.0 / cell)
    f *= 1.0 - np.clip(hue, 0.0, None)[..., None] * np.array([0.0, 0.02, 0.05])
    f *= 1.0 - np.clip(-hue, 0.0, None)[..., None] * np.array([0.05, 0.02, 0.0])
    if photo is not None:
        p = np.asarray(photo, np.float64)
        base = np.maximum(gaussian_filter(p, max(30.0 / cell, 1.2), mode="nearest"), 1.0)
        d = p / base - 1.0
        s = max(float(np.percentile(np.abs(d), 90)), 1e-4)
        d = np.clip(d / s, -1.5, 1.5)
        f *= 1.0 + 0.16 * d[..., None]
    f = np.clip(1.0 - strength * (1.0 - f), 0.05, 1.0)
    lum = f.mean(axis=2)
    top = max(float(np.percentile(lum, 62)), 1e-3)
    f = np.clip(f / top, floor, 1.0)
    return f


def colour_tint(rgb_grid, weights, colours, hue_limit=0.0, floor=0.0):
    """Tint that makes the textures look like the colour map: painted / expected colour.

    rgb_grid (nx, ny, 3) is the colour map on the vertex grid, weights (11, nx, ny) the ground mix
    and colours the average texture colour per spec.  The tint can only darken (the engine
    multiplies), so the map is scaled to put its typical (median) brightness at 'unchanged'; only
    darker-than-usual places are tinted.
    """
    expect = np.zeros(rgb_grid.shape)
    for i, name in enumerate(SPECS):
        if name in colours:
            expect += weights[i][..., None] * np.asarray(colours[name], np.float64)
    ratio = np.asarray(rgb_grid, np.float64) / np.maximum(expect, 8.0)
    lum = ratio.mean(axis=2)
    top = max(float(np.percentile(lum, 50)), 1e-3)
    ratio, lum = ratio / top, lum / top
    # brightness only by default: comparing the hard colour classes with the softened ground mix
    # gives false hues at the edges (brown over green reads as "less green" = pink)
    ratio = np.clip(ratio, lum[..., None] * (1.0 - hue_limit), lum[..., None] * (1.0 + hue_limit))
    return np.clip(ratio, floor, 1.0)


def encode_tint(f, neutral=TINT_NEUTRAL):
    """(nx, ny, 3) multipliers -> (nx, ny) uint32 0x00RRGGBB; unchanged vertices become 0."""
    b = np.clip(np.round(np.asarray(f) * neutral), 1, 255).astype(np.uint32)
    v = (b[..., 0] << 16) | (b[..., 1] << 8) | b[..., 2]
    unchanged = (b >= neutral - 1).all(axis=2)
    return np.where(unchanged, 0, v).astype(np.uint32)


def decode_tint(v, neutral=TINT_NEUTRAL):
    """(nx, ny) uint32 -> (nx, ny, 3) multipliers, 0 = unchanged."""
    v = np.asarray(v, np.uint32)
    f = np.stack([(v >> 16) & 255, (v >> 8) & 255, v & 255], -1).astype(np.float64) / neutral
    return np.where((v == 0)[..., None], 1.0, f)


# gen_tint_test: tint strips (north half, west to east) and paint strips (south half)
CALIBRATION_TINTS = [0, 0x404040, 0x808080, 0xC0C0C0, 0xFFFFFF, 0x80A060, 0xA08060, 0x6080A0]
CALIBRATION_PAINT = [None, ("base", 255), ("base", 128), ("gray_stone", 128)]


def calibration(nx, ny, cell, base):
    """Opacity bytes and tint of the calibration scene.

    North half: eight 1/8-wide strips with the tints of CALIBRATION_TINTS (the first untinted).
    South half: four strips - unpainted, base ground painted at 255, at 128, gray stone at 128.
    """
    X, Y = np.meshgrid(np.arange(nx) * cell, np.arange(ny) * cell, indexing="ij")
    sx, sy = (nx - 1) * cell, (ny - 1) * cell
    north = Y >= sy / 2.0
    k = np.clip((X / (sx / len(CALIBRATION_TINTS))).astype(int), 0, len(CALIBRATION_TINTS) - 1)
    tint = np.where(north, np.asarray(CALIBRATION_TINTS, np.uint32)[k], 0).astype(np.uint32)
    w8 = np.zeros((len(SPECS), nx, ny), np.uint8)
    m = np.clip((X / (sx / len(CALIBRATION_PAINT))).astype(int), 0, len(CALIBRATION_PAINT) - 1)
    for j, entry in enumerate(CALIBRATION_PAINT):
        if entry is None:
            continue
        spec, value = entry
        i = base if spec == "base" else SPECS.index(spec)
        w8[i][~north & (m == j)] = value
    return w8, tint


def sharpness(w8, skip=None):
    """95th percentile of the change of a layer's *shown* share (0..255) between neighbouring
    vertices, after compositing (a rock byte hidden under the painted base does not count).

    skip: the base spec, whose explicit paint around rock ends next to the same (procedural)
    ground and so is no visible edge."""
    shown = np.round(effective_weights(w8, skip if skip is not None else 0) * 255.0).astype(np.int32)
    vals = []
    for i, layer in enumerate(shown):
        if i == skip or not (np.asarray(w8)[i] > 0).any():
            continue
        for ax in (0, 1):
            d = np.abs(np.diff(layer, axis=ax))
            m = d[d > 0]
            if m.size:
                vals.append(m)
    return float(np.percentile(np.concatenate(vals), 95)) if vals else 0.0


def _rle_u8(vals):
    out = bytearray()
    n = len(vals)
    i = 0
    while i < n:
        j = i
        while j < n and vals[j] == 0:
            j += 1
        out += struct.pack("<I", j - i)
        i = j
        if i >= n:
            break
        j = i
        while j < n and vals[j] != 0:
            j += 1
        out += struct.pack("<I", j - i)
        out += vals[i:j].tobytes()
        i = j
    return bytes(out)


def _rle_f32(vals, dtype=np.float32):
    out = bytearray()
    n = len(vals)
    i = 0
    while i < n:
        j = i
        while j < n and vals[j] == 0:
            j += 1
        out += struct.pack("<I", j - i)
        i = j
        if i >= n:
            break
        j = i
        while j < n and vals[j] != 0:
            j += 1
        out += struct.pack("<I", j - i)
        out += np.asarray(vals[i:j], dtype).astype("<" + np.dtype(dtype).str[1:]).tobytes()
        i = j
    return bytes(out)


def paint_block(weights_u8, elevation, w, h, tint=None):
    """The ground paint block: magic, size, layer count, size, and the 13 layers.

    weights_u8: (11, w, h) uint8, elevation: (w, h) float32, tint: (w, h) uint32 0x00RRGGBB or
    None.  File order is y-major.
    """
    body = bytearray()
    for i, name in enumerate(SPECS):
        vals = weights_u8[i].T.ravel()             # w[x, y] -> index y*w + x
        enabled = 1 if vals.any() else 0
        nm = name.encode("latin-1")
        body += struct.pack("<iI", i, len(nm)) + nm + struct.pack("<I", enabled)
        if enabled:
            body += _rle_u8(np.ascontiguousarray(vals))
    if tint is not None and not np.asarray(tint).any():
        tint = None
    for idx, name, vals, dtype in ((ELEVATION, "ground_elevation", elevation, np.float32),
                                   (LEVELING, "ground_leveling", tint, np.uint32)):
        nm = name.encode("latin-1")
        enabled = 1 if vals is not None else 0
        body += struct.pack("<iI", idx, len(nm)) + nm + struct.pack("<I", enabled)
        if enabled:
            body += _rle_f32(np.ascontiguousarray(np.asarray(vals, dtype).T.ravel()), dtype)
    size = 12 + len(body)                          # the three ints after the size field + layers
    return (struct.pack("<I", PAINT_MAGIC) + struct.pack("<I", size)
            + struct.pack("<III", len(SPECS) + 2, w, h) + bytes(body))
