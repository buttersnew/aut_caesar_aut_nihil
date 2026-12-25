#!/usr/bin/env python3
"""Check the regions and provinces of the campaign map and draw maps of them.

    python tools/culture_maps/draw_regions.py                  # writes docs/maps/regions*.png and provinces*.png
    python tools/culture_maps/draw_regions.py provinces        # only some of the maps, see MAPS
    python tools/culture_maps/draw_regions.py --list           # every region: villages, distances, province; no maps
    python tools/culture_maps/draw_regions.py --far            # villages that are far away or nearer to another center
    python tools/culture_maps/draw_regions.py --sizes          # number of villages per town and castle, size of the provinces

A region is a town or castle with the villages that are bound to it. A province is all centers with the same province id.
Both are read from the module. The end of data.py says what was changed and what could still be changed; the reasons are
in docs/regions_and_provinces.md. Before drawing, the script checks this list against the module. Land belongs to the nearest settlement, measured as travel over the
terrain, so the borders are approximate. Needs numpy and Pillow.
"""
import argparse
import math
import os
import re
import sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from PIL import Image, ImageDraw

import draw_maps as dm
from draw_maps import EMPTY_COLOR, FRAME, HEAD, INK, INK_2, OUT, RIVER_COLOR, ROOT, SEA_COLOR, WATER, X0, Y1, data, font, mix

REACH = {"regions": 24, "provinces": 40}  # land farther from every settlement than this stays empty
# Pale fills only keep neighbours apart; the names and the borders say what an area is
FILLS = [(247, 236, 208), (217, 232, 213), (208, 224, 240), (235, 220, 236), (226, 222, 212), (250, 222, 205)]
BEFORE, NOW, LINE = (214, 40, 40), (20, 92, 200), (88, 88, 88)

# file: (what, title, part of the campaign map, pixels per map unit, provinces of which time: before, now or plan)
MAPS = {
    "regions": ("regions", "Regions: villages and their towns and castles", FRAME, 4, "now"),
    "regions_west": ("regions", "Regions: the West", (-290, -100, -88, 112), 11, "now"),
    "regions_middle": ("regions", "Regions: Germania, Danube, Balkans", (-172, 12, -20, 166), 12, "now"),
    "regions_east": ("regions", "Regions: the East", (-10, 300, -150, 128), 8, "now"),
    "provinces": ("provinces", "Provinces", FRAME, 4, "now"),
    "provinces_before": ("provinces", "Provinces before the changes", FRAME, 4, "before"),
    "provinces_plan": ("provinces", "Plan: what could still be divided", FRAME, 4, "plan"),
}


# --- the module ----------------------------------------------------------------------------------------------------

def read(name):
    with open(os.path.join(ROOT, "module_system", name), encoding="utf-8-sig") as f:
        return f.read()


def province_names():
    """Label of every province in the game: number from module_constants.py, text from module_strings.py."""
    text = read("module_strings.py")
    labels = re.findall(r'^\("(\w+)", "([^"]*)"\)', text[text.index('("province_begin"'):], re.M)
    numbers = re.findall(r"^p_(\w+)\s*=\s*(\d+)", read("module_constants.py"), re.M)
    return {name: labels[int(number)][1] for name, number in numbers if name != "provinces_end"}


class World:
    """Settlements with their center, owner and province: today, before the changes, or with those that are still open."""

    def __init__(self):
        self.model = dm.faction_inventory.Model()
        self.all = {s["id"]: s for s in dm.settlements()}
        self.centers = list(self.model.towns) + list(self.model.castles)
        self.today = {v: self.model.bound[v] for v in self.model.villages}

    def name(self, pid):
        return self.all[pid]["name"]

    def owner(self, pid):
        return self.model.owner.get(self.today.get(pid, pid))

    def far(self, a, b):
        return math.dist((self.all[a]["x"], self.all[a]["y"]), (self.all[b]["x"], self.all[b]["y"]))

    def bound_before(self):
        return {**self.today, **{v: row[1] for v, row in data.REGIONS.items()}}

    def bound_open(self):
        return {**self.today, **{v: row[1] for v, row in data.OPEN_REGIONS.items()}}

    def provinces(self, when="now"):
        """Villages take the province of their center (loop over the villages in the script game_start)."""
        own = {s: self.all[s]["province"] for s in self.centers + list(self.model.minor_towns)}
        if when == "before":
            own.update({c: row[1] for c, row in data.NEW_PROVINCES.items()})
        if when == "plan":
            own.update({c: name for name, (_, centers) in data.PLANNED_PROVINCES.items() for c in centers})
        return {**own, **{v: own[c] for v, c in (self.bound_before() if when == "before" else self.today).items()}}

    def check(self):
        """Errors in the lists of data.py, and towns and castles without an owner."""
        errors, known = [], province_names()
        for v, (name, center, center_name) in {**data.REGIONS, **data.OPEN_REGIONS}.items():
            if v not in self.today or center not in self.centers:
                errors.append(f"{v} or {center}: no such village, town or castle")
            elif (self.name(v), self.name(center)) != (name, center_name):
                errors.append(f"{v}, {center}: called {self.name(v)}, {self.name(center)} in the module")
            elif self.owner(v) != self.owner(center):
                errors.append(f"{name} belongs to {self.owner(v)}, {center_name} to {self.owner(center)}")
            elif self.today[v] == center and center not in data.TOWN_BEFORE:
                errors.append(f"{name} belongs to {center_name}, so nothing was or would be changed")
        for c, (name, province) in {**data.NEW_PROVINCES, **data.OPEN_PROVINCES}.items():
            if c not in self.all or self.name(c) != name:
                errors.append(f"{c}: not called {name} in the module")
            elif province not in known:
                errors.append(f"{name}: unknown province {province}")
            elif self.all[c]["province"] == province:
                errors.append(f"{name} is in {province}, so nothing was or would be changed")
        planned = [c for _, centers in data.PLANNED_PROVINCES.values() for c in centers]
        errors += [f"{c} in PLANNED_PROVINCES: no such center, or twice" for c in planned
                   if c not in self.all or c.startswith("village") or planned.count(c) > 1]
        errors += [f"{self.name(v)}: center {self.name(c)} has no owner" for v, c in self.today.items()
                   if not self.model.owner.get(c)]
        left = set(self.today.values()) - set(self.bound_open().values())
        errors += [f"{self.name(c)} would lose its last village" for c in left]
        return errors


def table(world, far):
    names, now, new = province_names(), world.provinces(), world.bound_open()
    villages = defaultdict(list)
    for v, c in world.today.items():
        villages[c].append(v)
    if far:
        print("| Village | Belongs to | Distance | Nearest center of the same owner | Distance | Could change to | Distance |")
        print("|---|---|---|---|---|---|---|")
        for v, c in sorted(world.today.items(), key=lambda p: -world.far(*p)):
            near = min((w for w in world.centers if world.owner(w) == world.owner(v)), key=lambda w: world.far(v, w))
            if world.far(v, c) > 25 or world.far(v, c) - world.far(v, near) > 4 or v in data.OPEN_REGIONS:
                better = f"{world.name(new[v])} | {world.far(v, new[v]):.0f}" if v in data.OPEN_REGIONS else "|"
                print(f"| {world.name(v)} (`{v}`) | {world.name(c)} | {world.far(v, c):.0f} "
                      f"| {world.name(near)} | {world.far(v, near):.0f} | {better} |")
        return
    print("| Province | Center | Owner | Villages and their distance |")
    print("|---|---|---|---|")
    for c in sorted(world.centers, key=lambda c: (names[now[c]], c)):
        print(f"| {names[now[c]]} | {world.name(c)} (`{c}`) | {world.owner(c)} | "
              + ", ".join(f"{world.name(v)} {world.far(v, c):.0f}" for v in villages[c]) + " |")


def sizes(world):
    """How many villages belong to every town and castle, and how many settlements to every province, now and planned."""
    count = {c: list(world.today.values()).count(c) for c in world.centers}
    for what in ("town", "castle"):
        row = {c: n for c, n in count.items() if c.startswith(what)}
        print(f"{len(row)} {what}s, {sum(row.values())} villages, on average {sum(row.values()) / len(row):.1f}")
        for n in sorted(set(row.values()), reverse=True):
            found = [world.name(c) for c in row if row[c] == n]
            print(f"  {n} villages: {len(found)}" + (f" ({', '.join(sorted(found))})" if len(found) < 20 else ""))
    names = {**province_names(), **{name: name for name in data.PLANNED_PROVINCES}}
    for when in ("now", "plan"):
        members = defaultdict(list)
        for s, p in world.provinces(when).items():
            members[p].append(s)
        print(f"\n{len(members)} provinces, {when}\n| Province | Settlements | Towns | Castles | Villages | Minor towns | Owners |")
        print("|---|---|---|---|---|---|---|")
        for p in sorted(members, key=lambda p: (-len(members[p]), names[p])):
            kinds = [kind_of(s) for s in members[p]]
            owners = sorted({world.owner(s) or "minor" for s in members[p]})
            print(f"| {names[p]} | {len(kinds)} | {kinds.count('town')} | {kinds.count('castle')} | {kinds.count('village')} "
                  f"| {kinds.count('minor')} | {', '.join(owners)} |")


def numbers(world):
    for text, bound in (("today", world.today), ("with the open changes", world.bound_open())):
        d = sorted(world.far(v, c) for v, c in bound.items())
        near = sum(world.far(v, c) - min(world.far(v, w) for w in world.centers) < 0.01
                   for v, c in bound.items())
        empty = [world.name(c) for c in world.centers if c not in bound.values()]
        print(f"{text}: median {d[len(d) // 2]:.1f}, over 25 units {sum(x > 25 for x in d)}, over 30 "
              f"{sum(x > 30 for x in d)}, longest {d[-1]:.0f}, nearest center {near} of {len(d)}, "
              f"no village: {', '.join(empty) or 'none'}")


# --- drawing -------------------------------------------------------------------------------------------------------

def paint(classes):
    """Number of a fill for every class, so that neighbours differ."""
    beside = defaultdict(set)
    # two areas also count as neighbours across a narrow strip of water or empty land
    for step in (1, 2, 3, 4, 5, 6):
        for a, b in ((classes[:, step:], classes[:, :-step]), (classes[step:], classes[:-step])):
            pair = (a != b) & (np.minimum(a, b) >= 0)
            for i, j in set(zip(a[pair].tolist(), b[pair].tolist())):
                beside[i].add(j)
                beside[j].add(i)
    fill, todo = {}, set(np.unique(classes[classes >= 0]).tolist())
    while todo:
        k = max(todo, key=lambda k: (len({fill[n] for n in beside[k] if n in fill}), len(beside[k]), -k))
        used = [fill[n] for n in beside[k] if n in fill]
        # the least used fill among the free ones keeps the map even
        fill[k] = min(range(len(FILLS)), key=lambda c: (used.count(c), sum(v == c for v in fill.values()), c))
        todo.remove(k)
    return fill


def lines(full, rows):
    """Lines (x1, y1, x2, y2, colour, width, dashed) in pixels, smooth."""
    s = 2
    layer = Image.new("RGBA", (full.width * s, full.height * s), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    for x1, y1, x2, y2, color, width, dashed in rows:
        length = math.hypot(x2 - x1, y2 - y1)
        n = max(int(length / 11), 1) if dashed else 1
        for i in range(n):
            a, b = i / n, (i + (0.58 if dashed else 1)) / n
            draw.line([(x1 + (x2 - x1) * a) * s, (y1 + (y2 - y1) * a) * s, (x1 + (x2 - x1) * b) * s,
                       (y1 + (y2 - y1) * b) * s], fill=color + (255,), width=round(width * s))
    layer = layer.reduce(s)
    full.paste(layer, (0, 0), layer)


def mark(kind, size, color=INK, hollow=False):
    """Town: square, castle: hollow square, village: dot, minor town: diamond."""
    s, r = 8, size
    im = Image.new("RGBA", ((2 * r + 6) * s,) * 2, (0, 0, 0, 0))
    draw, m = ImageDraw.Draw(im), (r + 3) * s

    def shape(radius, fill):
        d = radius * s
        if kind == "village":
            draw.ellipse([m - d, m - d, m + d, m + d], fill=fill + (255,))
        elif kind == "minor":
            draw.polygon([(m - 1.3 * d, m), (m, m - 1.3 * d), (m + 1.3 * d, m), (m, m + 1.3 * d)], fill=fill + (255,))
        else:
            draw.rectangle([m - d, m - d, m + d, m + d], fill=fill + (255,))

    shape(r + 1.5, (255, 255, 255))
    shape(r, color)
    if kind == "castle" or hollow:
        shape(r * 0.5, (255, 255, 255))
    return im.resize((2 * r + 6,) * 2, Image.LANCZOS)


def kind_of(pid):
    return pid.split("_")[0] if pid.split("_")[0] in ("town", "castle", "village") else "minor"


def background(world, terrain, frame, scale, key, reach):
    """Terrain with an area for every value of key(settlement id), and the class map in map units."""
    x0, x1, y0, y1 = frame
    places = list(world.all.values())
    keys = sorted({key(s["id"]) for s in places})
    index = np.array([keys.index(key(s["id"])) for s in places] + [-1])
    units = dm.raster(*terrain, 1)
    cells = index[dm.grow(units, [(s["x"], s["y"]) for s in places], reach)]
    fill = paint(np.where(np.isin(units, WATER), -1, cells))
    part = (slice(Y1 - y1, Y1 - y0), slice(x0 - X0, x1 - X0))
    cells, units = cells[part], units[part]
    areas = dm.smooth(cells, len(keys), scale)
    land, relief, river = dm.ground(*terrain, scale, frame)
    colors = np.array([FILLS[fill[k]] if k in fill else EMPTY_COLOR for k in range(len(keys))] + [EMPTY_COLOR], np.float32)
    image = colors[areas]
    mix(image, (60, 60, 60), relief * 0.09)
    mix(image, RIVER_COLOR, river * 0.45)
    return image, areas, land, cells, units, keys


def finish(image, land):
    mix(image, SEA_COLOR, 1 - land)
    mix(image, (150, 160, 170), dm.edges((land > 0.5).astype(int), 1) * 0.8)
    full = Image.new("RGB", (image.shape[1], image.shape[0] + HEAD), (255, 255, 255))
    full.paste(Image.fromarray(np.clip(image, 0, 255).astype(np.uint8)), (0, HEAD))
    return full


def heading(full, title, subtitle, rows):
    """Title on the left; legend in two columns on the right: (draw function or mark, text)."""
    draw = ImageDraw.Draw(full)
    draw.text((40, 28), title, font=font("bold", 46), fill=INK)
    draw.text((40, 96), subtitle, font=font("regular", 25), fill=INK_2)
    left = full.width - 1010
    for i, (sign, text) in enumerate(rows):
        x, y = left + i // 3 * 500, 36 + i % 3 * 39
        if isinstance(sign, Image.Image):
            full.paste(sign, (x - sign.width // 2, y - sign.height // 2), sign)
        else:
            lines(full, [(x - 24, y, x + 12, y) + sign])
        draw.text((x + 24, y), text, font=font("regular", 22), fill=INK, anchor="lm")


def draw_regions(world, title, frame, scale, terrain):
    now, before = world.today, world.bound_before()
    image, areas, land, _, _, _ = background(world, terrain, frame, scale, lambda s: now.get(s, s), REACH["regions"])
    mix(image, (110, 110, 110), dm.edges(areas, 3) * 0.55)
    full = finish(image, land)
    detail, big = scale > 4, scale >= 8
    x0, x1, y0, y1 = frame
    at = lambda s: ((world.all[s]["x"] - x0) * scale, (y1 - world.all[s]["y"]) * scale)  # noqa: E731
    inside = lambda s: x0 < world.all[s]["x"] < x1 and y0 < world.all[s]["y"] < y1  # noqa: E731
    shown = [s for s in world.all if inside(s)]
    rows = []
    for v, c in now.items():
        if v not in data.REGIONS and (inside(v) or inside(c)):
            rows.append(at(v) + at(c) + (LINE, 1.6 if big else 1.2, False))
    for v in filter(inside, data.OPEN_REGIONS):
        rows.append(at(v) + at(data.OPEN_REGIONS[v][1]) + (NOW, 2.6 if big else 2, True))
    for v in filter(inside, data.REGIONS):
        old = data.TOWN_BEFORE.get(before[v], before[v])
        rows += [at(v) + at(old) + (BEFORE, 2.6 if big else 2, True)] if old != v else []
        rows.append(at(v) + at(now[v]) + (NOW, 3.4 if big else 2.6, False))
    lines(full, [(a, b + HEAD, c, d + HEAD, *rest) for a, b, c, d, *rest in rows])
    draw = ImageDraw.Draw(full)
    draw.rectangle([0, 0, full.width, HEAD - 1], fill=(255, 255, 255))
    labels = dm.Labels(draw, (image.shape[0] // dm.SCALE + 1, image.shape[1] // dm.SCALE + 1))
    for a, b, c, d, color, _, _ in rows:
        for t in np.linspace(0, 1, max(int(math.hypot(c - a, d - b) / 12), 2)):
            labels.reserve(a + (c - a) * t, b + (d - b) * t, 6, 6, 0.10 if color == LINE else 0.35)
    for s in sorted(shown, key=lambda s: kind_of(s) != "village"):
        kind = kind_of(s)
        size = {"town": 7, "castle": 6, "village": 4, "minor": 5}[kind] - (0 if big else 1)
        sign = mark(kind, size, LINE if kind == "village" else INK)
        if s in data.REGIONS or s in data.OPEN_REGIONS:
            sign = mark(kind, size + 3, NOW, s in data.OPEN_REGIONS)
        x, y = at(s)
        full.paste(sign, (round(x - sign.width / 2), round(y - sign.height / 2) + HEAD), sign)
        labels.reserve(x, y, 14, 14, 1.0)
    flagged = {**data.REGIONS, **data.OPEN_REGIONS}
    ends = {c for v, row in flagged.items() for c in (now[v], row[1])}
    for s in [s for s in shown if s in flagged]:
        labels.beside(world.name(s), *at(s), "bold", 23 if big else 21, NOW)
    for s in [s for s in shown if s in ends]:
        labels.beside(world.name(s), *at(s), "bold", 21 if big else 18, INK)
    for s in [s for s in shown if s not in ends and kind_of(s) != "village"]:
        labels.beside(world.name(s), *at(s), "regular", 19 if big else 17, INK, limit=6 if detail else 2)
    if detail:
        for s in [s for s in shown if kind_of(s) == "village" and s not in flagged]:
            labels.beside(world.name(s), *at(s), "regular", 16, INK_2, limit=6)
    heading(full, title, "Reasons: docs/regions_and_provinces.md", [
        (mark("town", 7), "Town"), (mark("castle", 6), "Castle"), (mark("village", 4, LINE), "Village, line to its center"),
        (mark("village", 7, NOW), "Got a new center (white: could get one)"), ((NOW, 3.4, False), "Its new center"),
        ((BEFORE, 2.6, True), "Its center before (blue: could be better)")])
    return full


def draw_provinces(world, title, frame, scale, terrain, when):
    old, new, now = world.provinces("before"), world.provinces(), world.provinces(when)
    before, plan, color = when == "before", when == "plan", BEFORE if when == "before" else NOW
    names = {**province_names(), **{name: name for name in data.PLANNED_PROVINCES}}
    names_before = {**names, **data.LABELS_BEFORE}
    image, areas, land, cells, units, keys = background(world, terrain, frame, scale, now.get, REACH["provinces"])
    mix(image, (255, 255, 255), dm.edges(areas, 7) * 0.9)
    mix(image, (60, 60, 60), dm.edges(areas, 3) * 0.8)
    full = finish(image, land)
    x0, _, _, y1 = frame
    at = lambda s: ((world.all[s]["x"] - x0) * scale, (y1 - world.all[s]["y"]) * scale)  # noqa: E731
    draw = ImageDraw.Draw(full)
    labels = dm.Labels(draw, cells.shape)
    flagged = {} if plan else {**data.NEW_PROVINCES, **data.OPEN_PROVINCES}
    for s in sorted(world.all, key=lambda s: (kind_of(s) != "village", s in flagged)):
        kind = kind_of(s)
        size = {"town": 6, "castle": 5, "village": 3, "minor": 5}[kind]
        if s in flagged:
            sign = mark("village", 8, color, s in data.OPEN_PROVINCES)
        elif (new[s] != now[s]) if plan else (old[s] != new[s]):
            sign = mark(kind, size + 1, color)
        else:
            sign = mark(kind, size, LINE if kind == "village" else INK)
        x, y = at(s)
        full.paste(sign, (round(x - sign.width / 2), round(y - sign.height / 2) + HEAD), sign)
        labels.reserve(x, y, 14, 14, 0.7 if s in flagged else 0.15)
    for s, (name, province) in flagged.items():
        note = f"or {names[province]}" if s in data.OPEN_PROVINCES else f"now {names[new[s]]}" if before else \
            f"was {names_before[old[s]]}"
        labels.beside(name, *at(s), "bold", 20, color, note)
    on_land = ~np.isin(units, WATER)
    jobs = []
    for k in range(len(keys)):
        for i, part in enumerate(dm.components(cells == k)):
            size = int(on_land[part[:, 0], part[:, 1]].sum())
            if size >= (1 if i == 0 else 500):
                jobs.append((size, k, part))
    for size, k, part in sorted(jobs, key=lambda j: -j[0]):
        text = (names_before if before else names)[keys[k]]
        f = font("bold", 34 if size > 5000 else 28 if size > 1800 else 23 if size > 600 else 20)
        if labels.size(text, f)[0] > 1.5 * scale * math.sqrt(size) and " " in text:
            half = min((i for i, c in enumerate(text) if c == " "), key=lambda i: abs(i - len(text) / 2))
            text = text[:half] + "\n" + text[half + 1:]
        labels.put(text, *labels.in_area(text, (cells == k) & on_land, part, f), f)
    signs = [(mark("town", 6), "Town"), (mark("castle", 5), "Castle"), (mark("village", 3, LINE), "Village")]
    if plan:
        heading(full, title, "Not in the game. Reasons: docs/regions_and_provinces.md", signs + [
            (mark("town", 7, color), "Town in a new province"), (mark("castle", 6, color), "Castle in a new province"),
            (mark("village", 4, color), "Village in a new province")])
        return full
    heading(full, title, "Labels as in the game. Reasons: docs/regions_and_provinces.md", signs + [
        (mark("village", 8, color), "Center that got a new province"), (mark("village", 8, color, True), "Could change too"),
        (mark("village", 4, color), "Village that moved with it")])
    return full


def render(name):
    what, title, frame, scale, when = MAPS[name]
    world, terrain = World(), dm.mapinfo.load(dm.MAP_TXT)
    image = draw_regions(world, title, frame, scale, terrain) if what == "regions" else \
        draw_provinces(world, title, frame, scale, terrain, when)
    path = os.path.join(OUT, name + ".png")
    image.save(path, optimize=True)
    return f"{os.path.relpath(path, ROOT)}: {image.width} x {image.height}, {os.path.getsize(path) // 1024} KB"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("maps", nargs="*", help="maps to draw (default: all): " + ", ".join(MAPS))
    parser.add_argument("--list", action="store_true", help="print the table of all regions and draw nothing")
    parser.add_argument("--far", action="store_true", help="print the villages that lie badly and draw nothing")
    parser.add_argument("--sizes", action="store_true", help="print the sizes of regions and provinces and draw nothing")
    args = parser.parse_args()
    if set(args.maps) - set(MAPS):
        parser.error(f"unknown map; there are {', '.join(MAPS)}")
    world = World()
    errors = world.check()
    if errors:
        sys.exit("data.py does not fit the module:\n  " + "\n  ".join(errors))
    if args.list or args.far:
        table(world, args.far)
        return
    if args.sizes:
        sizes(world)
        return
    numbers(world)
    os.makedirs(OUT, exist_ok=True)
    with ProcessPoolExecutor(max_workers=min(4, os.cpu_count() or 1)) as pool:
        for line in pool.map(render, args.maps or MAPS):
            print(line)


if __name__ == "__main__":
    main()
