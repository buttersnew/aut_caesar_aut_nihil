#!/usr/bin/env python3
"""Draw the culture map and the language map of the mod, about AD 50-70, on the terrain of the campaign map, and the
maps of the changed names and places of settlements and of the new settlements that are proposed.

    python tools/culture_maps/draw_maps.py            # writes docs/maps/cultures.png, languages.png and proposals*.png
    python tools/culture_maps/draw_maps.py --list     # every settlement: culture today, researched culture, languages

data.py says which culture and which languages every settlement and every named people has; the reasons and sources
are in docs/cultures_and_languages.md. Land belongs to the nearest settlement or people of data.py, measured as
travel over the terrain. The borders are therefore approximate. The changes and proposals for the campaign map stand at
the end of data.py and are explained in docs/map_proposals.md. Needs numpy and Pillow.
"""
import argparse
import heapq
import math
import os
import re
import sys
from collections import Counter

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [HERE, os.path.join(ROOT, "tools", "map_icons"),
                os.path.join(ROOT, ".claude", "skills", "warband-factions", "scripts")]
import data  # noqa: E402
import faction_inventory  # noqa: E402
import mapinfo  # noqa: E402

MAP_TXT = os.path.join(ROOT, "Aut_Caesar_Aut_Nihil", "map.txt")
OUT = os.path.join(ROOT, "docs", "maps")

FRAME = X0, X1, Y0, Y1 = -335, 335, -262, 232  # part of the campaign map that is drawn, in map units
SCALE = 4  # pixels per map unit
HEAD = 150  # height of the title band in pixels

# Terrain codes of map.txt: 0, 6 sea and lake, 7 sea route, 8 river, 1 mountain, 5 desert, 9 empty desert
WATER = (0, 6, 7)
RIVER, MOUNTAIN, EMPTY = 8, 1, 9
COST = {0: 4.0, 6: 4.0, 7: 4.0, 8: 1.3, 1: 1.8, 5: 1.2, 10: 1.2, 11: 1.2, 12: 1.2, 13: 1.2}  # everything else 1.0
REACH = 42  # land farther from every settlement and people than this stays empty

HUES = {"blue": "#257de0", "orange": "#f47230", "aqua": "#00b894", "yellow": "#f2a600", "magenta": "#ee7fac",
        "green": "#008a17", "violet": "#6a4ce2", "red": "#ec4647", "grey": "#7a7a7a"}
TINTS = {1: 0.16, 2: 0.34, 3: 0.52, 4: 0.70}  # share of the hue in the area colour, the rest is white
SEA_COLOR, EMPTY_COLOR, RIVER_COLOR = (237, 241, 245), (250, 250, 249), (128, 152, 178)
LAND_COLOR, STAYS = (236, 233, 224), "#9b9b9b"  # maps of the proposals: land, settlements that stay as they are
INK, INK_2 = (25, 25, 25), (90, 90, 90)

FONTS = {
    "bold": ("Inter-SemiBold.otf", "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf", "seguisb.ttf", "arialbd.ttf",
             "DejaVuSans-Bold.ttf"),
    "regular": ("Inter-Regular.otf", "/usr/share/fonts/opentype/inter/Inter-Regular.otf", "segoeui.ttf", "arial.ttf",
                "DejaVuSans.ttf"),
    "italic": ("Inter-Italic.otf", "/usr/share/fonts/opentype/inter/Inter-Italic.otf", "segoeuii.ttf", "ariali.ttf",
               "DejaVuSans-Oblique.ttf"),
}


def font(style, size):
    for name in FONTS[style]:
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    sys.exit(f"No font found for the style '{style}'; add one to FONTS.")


def rgb(hexcode):
    return tuple(int(hexcode[i:i + 2], 16) for i in (1, 3, 5))


def tint(hue, step):
    share = TINTS[step] * (0.7 if hue == "grey" else 1)
    return tuple(round(255 + (c - 255) * share) for c in rgb(HUES[hue]))


# --- settlements ---------------------------------------------------------------------------------------------------

def settlements():
    """Every town, castle, village and minor town with its culture today and its row of data.py."""
    model = faction_inventory.Model()
    province = {}
    for script in ("initialize_government_types", "init_desert_cities", "game_start"):
        for _, _, line in model.scripts.get(script, []):
            if line.lstrip().startswith("#"):
                continue
            m = re.search(r'party_set_slot, "p_(\w+)", slot_center_province, p_(\w+)', line)
            if m:
                province[m.group(1)] = m.group(2)
    result = []
    for pid in list(model.towns) + list(model.castles) + list(model.villages) + list(model.minor_towns):
        party = model.parties[pid]
        result.append({"id": pid, "name": party["name"].replace("_", " "), "x": float(party["pos"][0]),
                       "y": float(party["pos"][1]),
                       "province": province.get(pid) or province.get(model.bound.get(pid)),
                       "today": re.sub(r"^(fac_)?culture_", "", model.center_culture(pid) or "none")})
    names = Counter(s["name"] for s in result)
    used, unknown = set(), []
    for s in result:
        key = s["id"] if s["id"] in data.PLACES else s["name"]
        if key in data.PLACES and (key == s["id"] or names[key] == 1):
            row = data.PLACES[key]
            used.add(key)
        elif s["province"] in data.PROVINCES:
            row = data.PROVINCES[s["province"]]
        else:
            unknown.append(f"{s['name']} ({s['id']}): province {s['province']} is not in PROVINCES")
            continue
        s["culture"], s["language"], s["second"] = row[:3]
        s["alone"] = data.ALONE in row[3:]
    unknown += [f"{key}: not a settlement, or a name that occurs twice" for key in set(data.PLACES) - used]
    if unknown:
        sys.exit("data.py does not fit the module:\n  " + "\n  ".join(sorted(unknown)))
    return result


def differs(s):
    """True where the mod gives the settlement another culture today than the research does."""
    return data.CULTURES[s["culture"]][3] != s["today"]


# --- areas ---------------------------------------------------------------------------------------------------------

def raster(V, F, T, scale, frame=FRAME):
    """Terrain code of every pixel."""
    x0, x1, y0, y1 = frame
    im = Image.new("L", ((x1 - x0) * scale, (y1 - y0) * scale), 0)
    draw = ImageDraw.Draw(im)
    P = np.stack([(V[:, 0] - x0) * scale, (y1 - V[:, 1]) * scale], axis=1)
    for code, tri in zip(T.tolist(), P[F].reshape(len(F), 6).tolist()):
        draw.polygon(tri, fill=code)
    return np.asarray(im)


def ground(V, F, T, scale, frame=FRAME):
    """Land, mountains and rivers of a part of the map as soft masks, 0-1. Wide parts of rivers count as lakes."""
    fine = raster(V, F, T, scale * 2, frame)
    image = lambda mask: Image.fromarray((mask * 255).astype(np.uint8))  # noqa: E731
    half = lambda mask: np.asarray(image(mask).reduce(2), np.float32) / 255  # noqa: E731
    wide = np.asarray(image(fine == RIVER).filter(ImageFilter.BoxBlur(scale * 2))) > 253
    lake = (np.asarray(image(wide).filter(ImageFilter.BoxBlur(scale * 3))) > 0) & (fine == RIVER)
    relief = np.asarray(image(half(fine == MOUNTAIN)).filter(ImageFilter.GaussianBlur(scale)), np.float32) / 255
    return half(~np.isin(fine, WATER) & ~lake), relief, half(fine == RIVER)


def grow(terrain, seeds, reach=REACH):
    """Index of the nearest seed for every map unit, by travel cost; -1 where none is in reach."""
    h, w = terrain.shape
    cost = np.ones(256)
    for code, value in COST.items():
        cost[code] = value
    cost[EMPTY] = np.inf
    step = np.pad(cost[terrain], 1, constant_values=np.inf).ravel().tolist()
    W = w + 2
    best, owner = [math.inf] * len(step), [-1] * len(step)
    heap = []
    for i, (x, y) in enumerate(seeds):
        cell = (int(Y1 - y) + 1) * W + int(x - X0) + 1
        best[cell], owner[cell] = 0.0, i
        heap.append((0.0, cell))
    heapq.heapify(heap)
    moves = [(-1, 1.0), (1, 1.0), (-W, 1.0), (W, 1.0), (-W - 1, 1.414), (-W + 1, 1.414), (W - 1, 1.414), (W + 1, 1.414)]
    while heap:
        c, cell = heapq.heappop(heap)
        if c > best[cell]:
            continue
        for d, length in moves:
            n = cell + d
            new = c + length * step[n]
            if new < best[n] and new <= reach:
                best[n], owner[n] = new, owner[cell]
                heapq.heappush(heap, (new, n))
    return np.array(owner).reshape(h + 2, W)[1:-1, 1:-1]


def smooth(classes, count, scale=SCALE):
    """Class map in map units -> class map in pixels with rounded borders."""
    h, w = classes.shape
    best = np.full((h * scale, w * scale), 0.08, np.float32)
    winner = np.full(best.shape, -1, np.int16)
    kernel = np.array([1, 4, 6, 4, 1], np.float32) / 16
    for k in range(count):
        ys, xs = np.nonzero(classes == k)
        if not len(ys):
            continue
        a, b, c, d = max(ys.min() - 4, 0), min(ys.max() + 5, h), max(xs.min() - 4, 0), min(xs.max() + 5, w)
        field = (classes[a:b, c:d] == k).astype(np.float32)
        for axis in (0, 1):
            field = np.apply_along_axis(np.convolve, axis, field, kernel, mode="same")
        size = ((d - c) * scale, (b - a) * scale)
        big = np.asarray(Image.fromarray(field.astype(np.float32)).resize(size, Image.BICUBIC))
        view = (slice(a * scale, b * scale), slice(c * scale, d * scale))
        better = big > best[view]
        best[view][better] = big[better]
        winner[view][better] = k
    return winner


def edges(classes, width):
    """Soft line, 0-1, along the borders between two classes of a class map (-1 is no class)."""
    e = np.zeros(classes.shape, bool)
    for a, b, line in ((classes[:, 1:], classes[:, :-1], e[:, 1:]), (classes[1:], classes[:-1], e[1:])):
        line |= (a != b) & (np.minimum(a, b) >= 0)
    im = Image.fromarray((e * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(width))
    return np.asarray(im.filter(ImageFilter.GaussianBlur(0.8)), np.float32) / 255


def mix(image, color, alpha):
    image += (np.array(color, np.float32) - image) * alpha[..., None]


# --- labels --------------------------------------------------------------------------------------------------------

def components(mask):
    """Connected parts of a mask, largest first."""
    todo = mask.copy()
    parts = []
    for y, x in zip(*np.nonzero(mask)):
        if not todo[y, x]:
            continue
        todo[y, x] = False
        stack, part = [(y, x)], []
        while stack:
            cy, cx = stack.pop()
            part.append((cy, cx))
            for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
                if 0 <= ny < mask.shape[0] and 0 <= nx < mask.shape[1] and todo[ny, nx]:
                    todo[ny, nx] = False
                    stack.append((ny, nx))
        parts.append(np.array(part))
    return sorted(parts, key=len, reverse=True)


class Labels:
    """Places labels so that they lie in their area and do not cover each other."""

    def __init__(self, draw, shape):
        self.draw, self.taken = draw, np.zeros(shape, np.float32)  # in map units

    def size(self, text, f):
        box = self.draw.multiline_textbbox((0, 0), text, font=f, spacing=2, align="center")
        return box[2] - box[0], box[3] - box[1]

    def reserve(self, x, y, w, h, weight=1.0):
        u = 1 / SCALE
        self.taken[max(int((y - h / 2) * u), 0):int((y + h / 2) * u) + 1,
                   max(int((x - w / 2) * u), 0):int((x + w / 2) * u) + 1] += weight

    def room(self, spot, w, h, layer=None):
        """How much of a box in pixels is covered by labels, or by another layer in map units."""
        (x, y), layer = spot, self.taken if layer is None else layer
        return layer[max(int((y - h / 2) / SCALE), 0):int((y + h / 2) / SCALE) + 1,
                     max(int((x - w / 2) / SCALE), 0):int((x + w / 2) / SCALE) + 1].sum()

    def put(self, text, x, y, f, fill=INK):
        self.draw.multiline_text((x, y + HEAD), text, font=f, fill=fill, anchor="mm", spacing=2, align="center",
                                 stroke_width=3, stroke_fill=(255, 255, 255))
        self.reserve(x, y, *self.size(text, f))

    def beside(self, text, x, y, style, size, color=INK, note="", limit=1e9):
        """Write the name of a settlement, and a note below it, beside its mark (pixels), where there is room."""
        f, small = font(style, size), font("regular", size - 4)
        w, h = self.size(text, f)[0], size
        if note:
            w, h = max(w, self.size(note, small)[0]), h + size
        spots = [(x + d + w / 2, y + e, "l") for d in (15, 24) for e in (0, -h / 2, h / 2)]
        spots += [(x - d - w / 2, y + e, "r") for d in (15, 24) for e in (0, -h / 2, h / 2)]
        spots += [(x, y + e * (14 + h / 2), "m") for e in (1, -1)]
        width, height = self.draw.im.size[0], self.draw.im.size[1] - HEAD
        spots = [p for p in spots if w / 2 + 4 < p[0] < width - w / 2 - 4 and h / 2 + 4 < p[1] < height - h / 2 - 4]
        order = {p: i for i, p in enumerate(spots)}
        spot = min(spots, key=lambda p: self.room(p[:2], w, h) + order[p] * 0.4, default=None)
        if not spot or self.room(spot[:2], w, h) > limit:
            return
        px = {"l": spot[0] - w / 2, "m": spot[0], "r": spot[0] + w / 2}[spot[2]]
        lines = [(text, f, color)] + ([(note, small, INK_2)] if note else [])
        for i, (line, face, fill) in enumerate(lines):
            self.draw.text((px, HEAD + spot[1] + (i - (len(lines) - 1) / 2) * size), line, font=face, fill=fill,
                           anchor=spot[2] + "m", stroke_width=3, stroke_fill=(255, 255, 255))
        self.reserve(spot[0], spot[1], w, h)

    def in_area(self, text, mask, part, f):
        """Best position (pixels) for the text in one part of an area: most of the box inside, nothing covered."""
        w, h = (int(math.ceil(v / SCALE)) + 1 for v in self.size(text, f))
        inside = np.pad(np.cumsum(np.cumsum(mask * 1.0 - 3.0 * self.taken, 0), 1), ((1, 0), (1, 0)))
        H, W = mask.shape
        score = (inside[h:, w:] - inside[:-h, w:] - inside[h:, :-w] + inside[:-h, :-w]) / (w * h)
        cy, cx = part.mean(0)
        yy, xx = np.mgrid[0:score.shape[0], 0:score.shape[1]]
        spread = math.sqrt(len(part)) + 8
        score = score - 0.25 * np.hypot(yy + h / 2 - cy, xx + w / 2 - cx) / spread
        y, x = np.unravel_index(np.argmax(score), score.shape)
        return (x + w / 2) * SCALE, (y + h / 2) * SCALE


def dot(hue, ring, big, diamond=False):
    """Marker of a settlement: filled = as in the mod today, ring = another culture in the mod today."""
    r, s = (8 if big else 6), 8
    if diamond:
        r += 2
    im = Image.new("RGBA", ((2 * r + 6) * s,) * 2, (0, 0, 0, 0))
    draw, m = ImageDraw.Draw(im), (r + 3) * s

    def shape(radius, color):
        d = radius * s
        if diamond:
            draw.polygon([(m - d, m), (m, m - d), (m + d, m), (m, m + d)], fill=color + (255,))
        else:
            draw.ellipse([m - d, m - d, m + d, m + d], fill=color + (255,))

    color = rgb(HUES.get(hue, hue))
    shape(r + 1.5, (255, 255, 255))
    shape(r, INK if big else color)
    shape(r - (2.8 if diamond else 2), color)
    if ring:
        shape(4 if diamond else 2.6, (255, 255, 255))
    return im.resize((2 * r + 6,) * 2, Image.LANCZOS)


# Names that read better at a fixed place (map units) than at the one found automatically
FIXED = {"Roman": (-134, 56), "Latin": (-134, 56)}

# Towns that are named for orientation
TOWNS = """Roma,Londinium,Lutetia,Lugdunum,Massilia,Corduba,Gades,Tarraco,Carthago,Leptis Magna,Athenae,Alexandria,Byzantium,
Ephesus,Ancyra,Antiochia,Palmyra,Hierosolyma,Petra,Ctesiphon,Babylon,Ecbatana,Istakhr,Susa,Artaxata,Mtskheta,Panticapeum,
Olbia,Sarmizegetuza,Carnuntum,Colonia Agrippina,Truso,Garama,Medewi,Axum,Zafar,Sabwat,Gerrha,Yathrib,Asaak,Nishapur,
Thebae,Tingis,Iol Caesarea,Dun Ailinne,Pinnata Castra,Cyrene,Suche,Tarsus,Trapezus,Salona,Syracusae,Augusta,Burdigala,Gelonos""".replace(
    "\n", "").split(",")


# --- drawing -------------------------------------------------------------------------------------------------------

def draw_map(kind, title, subtitle, places, terrain, owner, land, relief, river):
    """kind: 'culture' or 'language'."""
    table = data.CULTURES if kind == "culture" else data.LANGUAGES
    groups = data.CULTURE_GROUPS if kind == "culture" else data.LANGUAGE_FAMILIES
    keys = list(table)
    seeds = [s for s in places if not s["alone"]] + \
            [dict(zip(("name", "x", "y", "culture", "language", "second"), p)) for p in data.PEOPLES]
    index = np.array([keys.index(s[kind]) for s in seeds] + [-1])
    cells = index[owner]
    areas = smooth(cells, len(keys))

    image = np.empty(areas.shape + (3,), np.float32)
    colors = np.array([tint(table[k][1], table[k][2]) for k in keys] + [EMPTY_COLOR], np.float32)
    image[:] = colors[areas]
    if kind == "language":  # stripes in the colour of the second language
        seconds = sorted({s["second"] for s in seeds if s["second"]})
        second = smooth(np.array([seconds.index(s["second"]) if s["second"] else -1 for s in seeds] + [-1])[owner],
                        len(seconds))
        yy, xx = np.mgrid[0:areas.shape[0], 0:areas.shape[1]].astype(np.float32)
        stripe = np.clip(2.2 - np.abs((xx + yy) / math.sqrt(2) % 17 - 8.5) + 0.5, 0, 1)
        stripe *= (second >= 0) & (areas >= 0)
        mix(image, np.array([tint(table[k][1], 3) for k in seconds] + [EMPTY_COLOR], np.float32)[second], stripe)
    mix(image, (60, 60, 60), relief * (areas >= 0) * 0.09)
    mix(image, RIVER_COLOR, river * 0.45)
    border = edges(areas, 7)
    mix(image, (255, 255, 255), border)
    mix(image, (70, 70, 70), edges(areas, 3) * 0.75)
    mix(image, SEA_COLOR, 1 - land)
    mix(image, (150, 160, 170), edges((land > 0.5).astype(int), 1) * 0.8)

    full = Image.new("RGB", (image.shape[1], image.shape[0] + HEAD), (255, 255, 255))
    full.paste(Image.fromarray(np.clip(image, 0, 255).astype(np.uint8)), (0, HEAD))
    draw = ImageDraw.Draw(full)

    labels = Labels(draw, cells.shape)
    at = lambda s: ((s["x"] - X0) * SCALE, (Y1 - s["y"]) * SCALE)  # noqa: E731
    for s in sorted(places, key=lambda s: s["alone"]):
        x, y = at(s)
        mark = dot(table[s[kind]][1], kind == "culture" and differs(s), s["alone"])
        full.paste(mark, (round(x - mark.width / 2), round(y - mark.height / 2) + HEAD), mark)
        labels.reserve(x, y, 14, 14, 0.5 if s["alone"] else 0.12)

    # names of the areas, largest first
    jobs = []
    for k, key in enumerate(keys):
        for part in components(cells == k):
            on_land = int((~np.isin(terrain[part[:, 0], part[:, 1]], WATER)).sum())
            jobs.append((on_land, k, part))
    seen = set()
    for on_land, k, part in sorted(jobs, key=lambda j: -j[0]):
        if on_land < (60 if keys[k] not in seen else 350):
            continue
        name = table[keys[k]][0]
        if kind == "language" and not table[keys[k]][3]:
            name += " ?"
        if kind == "culture" and table[keys[k]][3] is None and table[keys[k]][1] != "grey":
            name += " *"
        f = font("bold", 42 if on_land > 4500 else 34 if on_land > 1500 else 27 if on_land > 500 else 23)
        if name in FIXED and keys[k] not in seen:
            x, y = at(dict(zip("xy", FIXED[name])))
        else:
            x, y = labels.in_area(name, (cells == k) & ~np.isin(terrain, WATER), part, f)
        labels.put(name, x, y, f)
        seen.add(keys[k])
    missing = {s[kind] for s in seeds} - seen

    if kind == "language":  # second languages
        f = font("regular", 22)
        extra = second[SCALE // 2::SCALE, SCALE // 2::SCALE]
        for k, j in sorted({(k, j) for k, j in zip(cells.flat, extra.flat) if k >= 0 and j >= 0}):
            text = "+ " + table[seconds[j]][0].split(" (")[0]
            mask = (cells == k) & (extra == j) & ~np.isin(terrain, WATER)
            for part in components(mask):
                if len(part) >= 450:
                    labels.put(text, *labels.in_area(text, mask, part, f), f, INK_2)

    # peoples without a settlement, close to their place in data.py
    f, room = font("italic", 22), labels.room
    named = {table[k][0][:4] for k in seen}
    on_land = ~np.isin(terrain, WATER)
    for s in seeds[-len(data.PEOPLES):]:
        name = s["name"].split(",")[0]
        if name[:4] in named:
            continue
        named.add(name[:4])
        w, h = labels.size(name, f)
        x, y = at(s)
        foreign = on_land & (cells != keys.index(s[kind]))
        spots = [(x + dx, y + dy) for dx in range(-135, 136, 15) for dy in range(-60, 61, 10)
                 if w / 2 < x + dx < image.shape[1] - w / 2]
        labels.put(name, *min(spots, key=lambda p: room(p, w, h) + 0.15 * room(p, w, h, foreign)
                              + math.hypot(p[0] - x, p[1] - y) / 25), f, INK_2)

    # towns for orientation: right, left, below or above the dot, where there is room
    f = font("regular", 19)
    by_name = {s["name"]: s for s in places}
    for name in TOWNS:
        if name not in by_name:
            continue
        x, y = at(by_name[name])
        w, h = labels.size(name, f)
        spots = [(x + 13 + w / 2, y), (x - 13 - w / 2, y), (x, y + 21), (x, y - 21)]
        spot = min(spots, key=lambda p: room(p, w, h))
        if room(spot, w, h) < 6:
            labels.put(name, *spot, f, INK_2)

    legend(draw, full, kind, groups, {table[s[kind]][1:3] for s in seeds + places})
    draw.text((40, 28), title, font=font("bold", 54), fill=INK)
    draw.text((40, 96), subtitle, font=font("regular", 28), fill=INK_2)
    return full, missing


def legend(draw, full, kind, groups, used):
    x, y = 40, HEAD + 1545
    draw.text((x, y), "Colour: group of cultures" if kind == "culture" else "Colour: language family",
              font=font("bold", 28), fill=INK)
    y += 48
    f = font("regular", 25)
    for hue, name in groups:
        steps = [step for step in TINTS if (hue, step) in used]
        for i, step in enumerate(steps):
            draw.rectangle([x + i * 30, y, x + i * 30 + 28, y + 24], fill=tint(hue, step))
        draw.text((x + 134, y + 12), name, font=f, fill=INK, anchor="lm")
        y += 36
    x, y = 670, HEAD + 1593
    rows = []
    if kind == "culture":
        rows = [(dot("green", False, False), "Settlement, same culture in the mod today"),
                (dot("green", True, False), "Settlement, another culture in the mod today"),
                (dot("red", False, True), "Town of another people: colony, camp, port, residence"),
                ("*", "Culture that the mod does not have yet"),
                ("Aorsi", "People without a settlement in the mod")]
    else:
        rows = [(dot("green", False, False), "Settlement, colour of its main language"),
                (dot("red", False, True), "Town of another people: colony, camp, port, residence"),
                ("stripes", "Stripes and +: second language, colour of its family"),
                ("?", "Language uncertain; colour of a possible family"),
                ("Aorsi", "People without a settlement in the mod")]
    for mark, text in rows:
        if mark == "stripes":
            draw.rectangle([x - 4, y, x + 24, y + 24], fill=tint("green", 2))
            for i in range(-1, 3):
                draw.line([x - 4 + i * 14, y + 24, x + 20 + i * 14, y], fill=tint("red", 2), width=5)
            draw.rectangle([x - 40, y - 2, x - 5, y + 26], fill=EMPTY_COLOR)
            draw.rectangle([x + 25, y - 2, x + 60, y + 26], fill=EMPTY_COLOR)
        elif isinstance(mark, str):
            people = len(mark) > 1
            draw.text((x + (30 if people else 10), y + 12), mark, font=font("italic", 22) if people else font("bold", 27),
                      fill=INK_2 if people else INK, anchor="rm" if people else "mm")
        else:
            full.paste(mark, (x + 10 - mark.width // 2, y + 12 - mark.height // 2), mark)
        draw.text((x + 40, y + 12), text, font=f, fill=INK, anchor="lm")
        y += 36
    y += 14
    note = ("Borders are approximate: land belongs to the nearest\nsettlement or named people. Pale land has none.\n"
            "Sources: docs/cultures_and_languages.md")
    draw.multiline_text((x, y), note, font=font("regular", 22), fill=INK_2, spacing=8)


# --- proposals -----------------------------------------------------------------------------------------------------

# file, title, part of the campaign map, pixels per map unit
PROPOSAL_MAPS = [
    ("proposals", "Changes to the campaign map", FRAME, SCALE),
    ("proposals_danube", "Changes: Germania and Danube", (-172, 14, 20, 142), 14),
    ("proposals_east", "Changes: Black Sea, Anatolia, Armenia", (20, 200, -12, 92), 14),
]
RENAMED, MOVED, NEW = "blue", "orange", "aqua"


def proposals(places):
    """The changes and proposals of data.py as marks: name, note, place, old place, colour, second choice."""
    today = {s["id"]: s for s in places}
    result, unknown = [], []
    for pid, (old, name, spot, choice) in data.CHANGES.items():
        s = today.get(pid)
        if not s or s["name"] != name:
            unknown.append(f"{pid}: called {s['name'] if s else 'nothing'} in the module, not {name}")
            continue
        result.append({"id": pid, "name": name, "note": f"was {old}" if name != old else "", "x": s["x"], "y": s["y"],
                       "from": spot, "hue": RENAMED if name != old else MOVED, "second": choice == 2})
    for pid, (name, choice) in data.ADDED.items():
        s = today.get(pid)
        if not s or s["name"] != name:
            unknown.append(f"{pid}: called {s['name'] if s else 'nothing'} in the module, not {name}")
            continue
        result.append({"id": pid, "name": name, "note": "", "x": s["x"], "y": s["y"], "from": None, "hue": NEW,
                       "second": choice == 2})
    for name, x, y, choice in data.NEW_SETTLEMENTS:
        result.append({"id": None, "name": name, "note": "proposal", "x": x, "y": y, "from": None, "hue": NEW,
                       "second": choice == 2})
    if unknown:
        sys.exit("CHANGES or ADDED in data.py does not fit the module:\n  " + "\n  ".join(unknown))
    return result


def arrow(full, a, b, hue, gap=12):
    """Arrow in pixels from an old place to a new one. It starts with a small ring and ends before the mark."""
    length = math.hypot(b[0] - a[0], b[1] - a[1])
    ux, uy = (b[0] - a[0]) / length, (b[1] - a[1]) / length
    s, pad = 4, 14
    left, top = math.floor(min(a[0], b[0])) - pad, math.floor(min(a[1], b[1])) - pad
    size = [math.ceil(max(a[i], b[i])) + pad - (left, top)[i] for i in (0, 1)]
    im = Image.new("RGBA", (size[0] * s, size[1] * s), (0, 0, 0, 0))
    draw = ImageDraw.Draw(im)
    ax, ay, bx, by = (a[0] - left) * s, (a[1] - top) * s, (b[0] - left) * s, (b[1] - top) * s
    color = rgb(HUES[hue]) + (255,)
    tip = (bx - ux * gap * s, by - uy * gap * s)
    neck = (tip[0] - ux * 13 * s, tip[1] - uy * 13 * s)
    if length > gap + 14:
        draw.line([(ax, ay), neck], fill=color, width=3 * s)
        draw.polygon([tip, (neck[0] - uy * 6 * s, neck[1] + ux * 6 * s), (neck[0] + uy * 6 * s, neck[1] - ux * 6 * s)],
                     fill=color)
    draw.ellipse([ax - 5 * s, ay - 5 * s, ax + 5 * s, ay + 5 * s], fill=color)
    draw.ellipse([ax - 2.6 * s, ay - 2.6 * s, ax + 2.6 * s, ay + 2.6 * s], fill=(255, 255, 255, 255))
    im = im.resize(size, Image.LANCZOS)
    full.paste(im, (left, top), im)


def draw_proposals(title, frame, scale, places, marks, terrain):
    x0, x1, y0, y1 = frame
    land, relief, river = ground(*terrain, scale, frame)
    image = np.empty(land.shape + (3,), np.float32)
    image[:] = LAND_COLOR
    image[raster(*terrain, scale, frame) == EMPTY] = EMPTY_COLOR
    mix(image, (60, 60, 60), relief * 0.12)
    mix(image, RIVER_COLOR, river * 0.45)
    mix(image, SEA_COLOR, 1 - land)
    mix(image, (150, 160, 170), edges((land > 0.5).astype(int), 1) * 0.8)
    full = Image.new("RGB", (image.shape[1], image.shape[0] + HEAD), (255, 255, 255))
    full.paste(Image.fromarray(np.clip(image, 0, 255).astype(np.uint8)), (0, HEAD))
    draw = ImageDraw.Draw(full)
    labels = Labels(draw, (image.shape[0] // SCALE + 1, image.shape[1] // SCALE + 1))
    at = lambda x, y: ((x - x0) * scale, (y1 - y) * scale)  # noqa: E731
    inside = lambda x, y, f=frame: f[0] <= x < f[1] and f[2] <= y < f[3]  # noqa: E731
    detail = scale > SCALE

    def paste(mark, x, y):
        full.paste(mark, (round(x - mark.width / 2), round(y - mark.height / 2) + HEAD), mark)

    boxes = [] if detail else [(i, title.split(": ")[1], f) for i, (_, title, f, _) in enumerate(PROPOSAL_MAPS, 1) if i > 1]
    changed = {m["id"] for m in marks}
    marks = [m for m in marks if inside(m["x"], m["y"])]
    stay = [s for s in places if s["id"] not in changed and inside(s["x"], s["y"])]
    for s in stay:
        x, y = at(s["x"], s["y"])
        paste(dot(STAYS, False, False), x, y)
        labels.reserve(x, y, 14, 14, 0.6)
    for m in marks:
        if m["from"]:
            a, b = at(*m["from"]), at(m["x"], m["y"])
            arrow(full, (a[0], a[1] + HEAD), (b[0], b[1] + HEAD), m["hue"])
            for t in np.linspace(0, 1, 12):
                labels.reserve(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, 8, 8, 0.5 if t else 2)
    for m in marks:
        x, y = at(m["x"], m["y"])
        paste(dot(m["hue"], m["second"], True, m["hue"] == NEW), x, y)
        labels.reserve(x, y, 18, 18, 1.5)
    for i, text, f in boxes:
        (a, b), (c, d), text, face = at(f[0], f[3]), at(f[1], f[2]), f"Map {i}: {text}", font("bold", 20)
        w, h = labels.size(text, face)[0] + 16, 26
        draw.rectangle([a, b + HEAD, c, d + HEAD], outline=INK_2, width=2)
        x, y = min(((x, y) for y in (b + 16, d - 16, b - 16, d + 16) for x in (a + w / 2, c - w / 2)),
                   key=lambda p: labels.room(p, w, h))
        draw.text((x, y + HEAD), text, font=face, fill=INK, anchor="mm", stroke_width=3, stroke_fill=(255, 255, 255))
        labels.reserve(x, y, w, h, 3)
    for m in sorted(marks, key=lambda m: m["second"]):
        if not any(inside(m["x"], m["y"], f) for _, _, f in boxes):
            labels.beside(m["name"], *at(m["x"], m["y"]), "bold", 23 if detail else 21, note=m["note"])
    if detail:
        for s in stay:
            labels.beside(s["name"], *at(s["x"], s["y"]), "regular", 18, INK_2, limit=4)

    draw.text((40, 28), title, font=font("bold", 50), fill=INK)
    draw.text((40, 96), "In the game, except the settlement marked as a proposal. Reasons: docs/map_proposals.md", font=font("regular", 26),
              fill=INK_2)
    f = font("regular", 23)
    left = image.shape[1] - 1160
    for column, rows in enumerate((((STAYS, False, "Stays as it is"), (RENAMED, False, "New name, same place"),
                                    (MOVED, True, "Same name, new place")),
                                   ((RENAMED, True, "New name and new place"), (NEW, False, "New settlement"),
                                    (None, False, "White centre: second choice")))):
        for row, (hue, moved, text) in enumerate(rows):
            x, y = left + column * 540, 36 + row * 39
            if moved:
                arrow(full, (x - 46, y), (x, y), hue)
            if hue:
                mark = dot(hue, False, hue != STAYS, hue == NEW)
                full.paste(mark, (x - mark.width // 2, y - mark.height // 2), mark)
            else:
                for i, h in enumerate((RENAMED, MOVED, NEW)):
                    mark = dot(h, True, True, h == NEW)
                    full.paste(mark, (x - 46 + 23 * i - mark.width // 2, y - mark.height // 2), mark)
            draw.text((x + 22, y), text, font=f, fill=INK, anchor="lm")
    return full


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("maps", nargs="*", choices=["cultures", "languages", "proposals", []],
                        help="maps to draw (default: all)")
    parser.add_argument("--list", action="store_true", help="print the table of settlements and draw nothing")
    args = parser.parse_args()
    places = settlements()
    if args.list:
        print("| Settlement | Id | Province | Culture today | Culture | Language | Second language |")
        print("|---|---|---|---|---|---|---|")
        for s in sorted(places, key=lambda s: (s["province"], s["name"])):
            today = s["today"] if not differs(s) else f"**{s['today']}**"
            print(f"| {s['name']} | `{s['id']}` | {s['province']} | {today} | {s['culture']} | {s['language']} "
                  f"| {s['second'] or ''} |")
        return
    V, F, T = mapinfo.load(MAP_TXT)
    os.makedirs(OUT, exist_ok=True)

    def save(image, name, missing=()):
        path = os.path.join(OUT, name + ".png")
        image.save(path, optimize=True)
        print(f"{os.path.relpath(path, ROOT)}: {image.width} x {image.height}, {os.path.getsize(path) // 1024} KB"
              + (f"; areas without a name: {', '.join(sorted(missing))}" if missing else ""))

    wanted = args.maps or ["cultures", "languages", "proposals"]
    if "proposals" in wanted:
        marks = proposals(places)
        for name, title, frame, scale in PROPOSAL_MAPS:
            save(draw_proposals(title, frame, scale, places, marks, (V, F, T)), name)
    if not {"cultures", "languages"} & set(wanted):
        return
    terrain = raster(V, F, T, 1)
    seeds = [(s["x"], s["y"]) for s in places if not s["alone"]] + [(p[1], p[2]) for p in data.PEOPLES]
    owner = grow(terrain, seeds)
    land, relief, river = ground(V, F, T, SCALE)
    for kind, title, subtitle in (
            ("culture", "Cultures about AD 50–70", "Way of life of the peoples on the campaign map"),
            ("language", "Languages about AD 50–70", "Language spoken at home, on the campaign map")):
        if kind + "s" in wanted:
            image, missing = draw_map(kind, title, subtitle, places, terrain, owner, land, relief, river)
            save(image, kind + "s", missing)


if __name__ == "__main__":
    main()
