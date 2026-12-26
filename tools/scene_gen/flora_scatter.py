"""Scatter the plants of a vegetation zone (flora_zones.py) over a generated scene.

Every vertex belongs to one habitat (forest, edge, open, water side, rocky slope) with its own number
of trees and bushes per hectare and its own mix.  Smooth noise per plant groups the same plants into
stands, and thins and thickens the open ground.  Object and vertex budgets scale all plants down
together, so the character of the zone stays.
"""
import math

import numpy as np
from scipy.ndimage import distance_transform_edt, gaussian_filter, map_coordinates

import flora
import flora_zones

EDGE_IN, EDGE_OUT = 8.0, 14.0     # metres of the forest border inside and outside the forest
WATER_SIDE = 12.0                 # metres of water-side plants beyond the bare bank
BANK = 20.0                       # bare ground (pebbles, steep faces) this close to the water counts as bank
ROCKY = 22.0                      # degrees: open ground steeper than this is a rocky slope
STAND = 28.0                      # size of the stands of one plant, metres
STAND_STRENGTH = 1.1              # 0 = plants evenly mixed


def _noise(rng, shape, sigma):
    """Smooth noise with mean 0 and standard deviation 1."""
    n = gaussian_filter(rng.normal(size=shape), sigma=max(sigma, 0.5), mode="nearest")
    return (n - n.mean()) / max(float(n.std()), 1e-9)


def procedural_forest(zone, shape, cell, seed):
    """Forest mask (0..1) with the zone's share of woodland, for scenes without a forest mask."""
    cover = flora_zones.ZONES[zone]["cover"]
    if cover <= 0:
        return np.zeros(shape)
    rng = np.random.default_rng(seed + 1000)
    n = _noise(rng, shape, 40.0 / cell) + 0.35 * _noise(rng, shape, 12.0 / cell)
    return (n >= np.quantile(n, 1.0 - cover)).astype(np.float64)


def habitats(forest, slope, water, avoid, cell):
    """{habitat: boolean mask}; every dry vertex is in exactly one."""
    far = np.full(slope.shape, 1e9)
    wood = np.asarray(forest) >= 0.5
    inside = distance_transform_edt(wood) * cell if not wood.all() else far
    outside = distance_transform_edt(~wood) * cell if wood.any() else far
    shore = far
    if water.any():
        # plants keep off the pebbles and steep faces of the bank, so their strip starts behind them
        bank = (avoid > 0.25) & (distance_transform_edt(~water) * cell <= BANK)
        shore = distance_transform_edt(~(water | bank)) * cell
    dry = ~water
    out = {"water": dry & (shore <= WATER_SIDE)}
    rest = dry & ~out["water"]
    out["forest"] = rest & wood & (inside > EDGE_IN)
    out["edge"] = rest & ~out["forest"] & (wood | (outside <= EDGE_OUT))
    rest &= ~(out["forest"] | out["edge"])
    out["rocky"] = rest & (slope > ROCKY)
    out["open"] = rest & ~out["rocky"]
    return out


def _thin(points, spacing, rng, taken):
    """Greedy spacing: a point keeps the mean of both plants' spacings.  `taken` is a list of
    (x, y, spacing) hashed on a 12 m grid and is extended."""
    cell = 12.0
    keep = np.zeros(len(points), bool)
    for i in rng.permutation(len(points)):
        x, y, s = points[i, 0], points[i, 1], spacing[i]
        gx, gy = int(x // cell), int(y // cell)
        ok = all((px - x) ** 2 + (py - y) ** 2 >= ((s + ps) / 2.0) ** 2
                 for ax in (gx - 1, gx, gx + 1) for ay in (gy - 1, gy, gy + 1)
                 for px, py, ps in taken.get((ax, ay), ()))
        if ok:
            taken.setdefault((gx, gy), []).append((x, y, s))
            keep[i] = True
    return keep


def _stands(stems, x, y, angle, scale, water, cell, z_height):
    """True if every trunk of the mesh has its base in dry ground (a group is up to 30 m wide)."""
    c, s = math.cos(angle) * scale, math.sin(angle) * scale
    px, py = x + stems[:, 0] * c - stems[:, 1] * s, y + stems[:, 0] * s + stems[:, 1] * c
    size = (np.array(water.shape) - 1) * cell
    if px.min() < 0 or py.min() < 0 or px.max() > size[0] or py.max() > size[1]:
        return False
    if water[np.round(px / cell).astype(int), np.round(py / cell).astype(int)].any():
        return False
    ground = z_height(np.append(px, x), np.append(py, y))
    return bool((ground[:-1] >= ground[-1] + stems[:, 2] * scale - 0.1).all())


def place(kinds, sizes, zone, forest, slope, water, avoid, base_fields, cell, z_height, seed=1,
          density=1.0, bush_density=1.0, max_objects=4500, max_vertices=2_000_000):
    """Returns (placed, stats, details): placed like flora.place, stats {category: count}, details
    {"plants": {plant: count}, "vertices": n, "habitats": {habitat: hectares}, "scaled": factor}.

    base_fields are flora.probability_fields: they keep plants off paths, water and bare ground and
    spread the rocks.  sizes come from flora_catalogue.measure (height and vertices of the meshes).
    """
    z = flora_zones.ZONES[zone]
    table = flora_zones.resolve(kinds, sizes)
    rng = np.random.default_rng(seed)
    shape = slope.shape
    ha = cell * cell / 10000.0
    areas = habitats(forest, slope, water, avoid, cell)
    clear = {r: (base_fields[r] > 0).astype(np.float64) for r in ("tree", "bush", "rock")}
    # thickets and clearings: strong in the open, weak in the closed forest
    clump = np.exp(0.9 * _noise(rng, shape, 22.0 / cell))
    clump /= clump.mean()

    wanted = []                                     # (habitat, role, count, mix)
    for habitat in flora_zones.HABITATS:
        for role in ("tree", "bush"):
            rate, mix = z[habitat][role]
            n = rate * float((areas[habitat] * clear[role]).sum()) * ha * density
            wanted.append((habitat, role, n * (bush_density if role == "bush" else 1.0), mix))
    rocks = z["rocks"] * shape[0] * shape[1] * ha * density

    def mean_vertices(mix):
        total = sum(mix.values())
        return sum(w / total * np.mean([m[5] for m in table[p]]) for p, w in mix.items())
    objects = sum(n for _, _, n, _ in wanted) + rocks
    vertices = sum(n * mean_vertices(mix) for _, _, n, mix in wanted)
    factor = min(1.0, max_objects / max(objects, 1.0), max_vertices / max(vertices, 1.0))

    stands = {p: _noise(rng, shape, STAND / 2.0 / cell) for p in flora_zones.PLANTS}
    placed, plants, taken = [], {}, {"tree": {}, "bush": {}}
    n_vertices = 0
    # trees first: the bushes then only keep their distance from each other
    for habitat, role, n, mix in sorted(wanted, key=lambda w: w[1] != "tree"):
        prob = areas[habitat] * clear[role] * (clump ** 0.4 if habitat == "forest" else clump)
        idx = flora._sample_cells(prob, int(round(n * factor)), rng)
        if not len(idx):
            continue
        ix, iy = np.unravel_index(idx, shape)
        xy = np.stack([ix + rng.random(len(ix)) - 0.5, iy + rng.random(len(iy)) - 0.5], 1) * cell
        limit = (np.array(shape) - 1) * cell
        ok = ((xy >= cell) & (xy <= limit - cell)).all(axis=1)
        for mask, most in ((water.astype(np.float64), 0.05), (avoid, 0.25)):
            ok &= map_coordinates(mask, [xy[:, 0] / cell, xy[:, 1] / cell], order=1,
                                  mode="nearest") <= most
        xy, ix, iy = xy[ok], ix[ok], iy[ok]
        names = list(mix)
        w = np.stack([mix[p] * np.exp(STAND_STRENGTH * stands[p][ix, iy]) for p in names], 1)
        cum = np.cumsum(w / w.sum(axis=1, keepdims=True), axis=1)
        pick = np.minimum((rng.random(len(xy))[:, None] > cum).sum(axis=1), len(names) - 1)
        spacing = np.array([flora_zones.PLANTS[names[i]]["spacing"] for i in pick])
        for i in np.nonzero(_thin(xy, spacing, rng, taken[role]))[0]:
            for attempt in range(12):
                # turn the plant until its trunks fit the ground, then try the others of the mix
                plant = names[pick[i]] if attempt < 6 else names[int(rng.integers(len(names)))]
                ki, kname, variant, mesh, height, verts = \
                    table[plant][int(rng.integers(len(table[plant])))]
                scale = float(rng.uniform(*flora_zones.PLANTS[plant]["height"])) / height
                angle = float(rng.random() * 2 * math.pi)
                trunks = sizes[mesh].get("stems")
                if trunks is None or not len(trunks) or _stands(
                        trunks, xy[i, 0], xy[i, 1], angle, scale, water, cell, z_height):
                    break
            else:
                continue
            placed.append((ki, kname, variant, float(xy[i, 0]), float(xy[i, 1]),
                           float(z_height(xy[i:i + 1, 0], xy[i:i + 1, 1])[0]), angle, scale))
            plants[plant] = plants.get(plant, 0) + 1
            n_vertices += verts
    stats = {r: sum(c for p, c in plants.items() if flora_zones.PLANTS[p]["role"] == r)
             for r in ("tree", "bush")}
    stats["rock"] = _rocks(kinds, base_fields["rock"], int(round(rocks * factor)), cell, z_height,
                           rng, placed)
    return placed, stats, {"plants": plants, "vertices": int(n_vertices), "scaled": factor,
                           "habitats": {h: float(m.sum()) * ha for h, m in areas.items()}}


def _rocks(kinds, prob, count, cell, z_height, rng, placed):
    """The low rock_floor stones, denser on bare and steep ground; appends to placed."""
    kind = next((k for k in kinds if k["name"] == "rock_floor"), None)
    if kind is None:
        return 0
    prob = np.array(prob, np.float64)
    prob[[0, -1], :] = prob[:, [0, -1]] = 0.0
    idx = flora._sample_cells(prob, count, rng)
    ix, iy = np.unravel_index(idx, prob.shape)
    pts = np.stack([ix + rng.random(len(ix)) - 0.5, iy + rng.random(len(iy)) - 0.5], 1) * cell
    pts = flora._thin(pts, flora.SPACING["rock"], rng)
    for p in pts:
        placed.append((kind["index"], kind["name"], int(rng.integers(len(kind["variants"]))),
                       float(p[0]), float(p[1]), float(z_height(p[:1], p[1:2])[0]),
                       float(rng.random() * 2 * math.pi), float(rng.uniform(0.8, 1.35))))
    return len(pts)
