#!/usr/bin/env python3
"""Fetch real-world inputs for scene_gen.py: heightmap, colour map, water and forest masks.

    python tools/scene_gen/realdata.py --lat 48.627 --lon 15.645 --size 1020 --res 1 --out <dir>

Sources (public, no account; please keep the attribution that is written next to the images):
    heights  --heights mapterhorn (default): Mapterhorn terrain tiles, the best open data of the
             place (1 m laser scan in Austria, 30 m elsewhere), zoom 17 down to 12 as available;
             --heights aws: AWS Terrain Tiles, zoom 14 (about 6 m per pixel in Austria)
    colours  --imagery auto (default): the basemap.at aerial photo (0.3 m, CC BY 4.0) inside Austria,
             else Sentinel-2 cloudless 2020 by EOX (s2maps.eu, 10 m, CC BY-NC-SA 4.0);
             --imagery basemap-at or s2 to choose
    water    OpenStreetMap (Overpass API): rivers, streams, canals, water areas; ODbL
    forest   OpenStreetMap: landuse=forest, natural=wood; ODbL
    modern   OpenStreetMap: roads, tracks and buildings (modern.png); with the aerial photo these
             are painted over with the colours of the ground around them (--keep-modern to skip)

The square of --size metres around the centre is resampled from Web Mercator to a local metric
grid, north up, and written as height.png (16-bit, 1 cm per unit above the lowest point),
color.png, water.png, forest.png and params.json in --out.  Only the bounding box is sent to the
services; requests use a generic client name.
"""
import argparse
import io
import json
import math
import os
import time
import urllib.error
import urllib.parse
import urllib.request

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter, map_coordinates

from pngio import write_png

UA = {"User-Agent": "scene-gen/1.0 (Mount&Blade scene generator)"}
TERRARIUM = "https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png"
MAPTERHORN = "https://tiles.mapterhorn.com/{z}/{x}/{y}.webp"       # Terrarium, 512 px tiles
S2 = "https://tiles.maps.eox.at/wmts/1.0.0/s2cloudless-2020_3857/default/g/{z}/{y}/{x}.jpg"
BASEMAP_AT = "https://mapsneu.wien.gv.at/basemap/bmaporthofoto30cm/normal/google3857/{z}/{y}/{x}.jpeg"
AUSTRIA = (46.37, 49.02, 9.53, 17.16)          # south, north, west, east of the aerial photo's area
OVERPASS = ["https://overpass-api.de/api/interpreter",
            "https://overpass.kumi.systems/api/interpreter"]
M_PER_DEG = 111320.0
ATTR = {
    "aws": "Heights: AWS Terrain Tiles (Mapzen / Amazon), Terrarium encoding.\n",
    "mapterhorn": "Heights: Mapterhorn terrain tiles (https://mapterhorn.com/attribution); in Austria the\n"
                  "         Digitales Geländehöhenmodell (ALS-DGM) 1 m, (c) BEV - Bundesamt für Eich- und\n"
                  "         Vermessungswesen, CC BY 4.0.\n",
    "s2": "Colours: Sentinel-2 cloudless - https://s2maps.eu by EOX IT Services GmbH\n"
          "         (Contains modified Copernicus Sentinel data 2020), CC BY-NC-SA 4.0.\n",
    "basemap-at": "Colours: Datenquelle: basemap.at (Orthofoto), CC BY 4.0, https://basemap.at\n",
    "osm": "Water, forest, roads and buildings: (c) OpenStreetMap contributors, ODbL, via the Overpass API.\n",
}


def _get(url, data=None, timeout=90, tries=3):
    for attempt in range(tries):
        try:
            req = urllib.request.Request(url, data=data, headers=UA)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError) as e:
            code = getattr(e, "code", None)
            if attempt + 1 == tries or (code is not None and code not in (429, 502, 503, 504)):
                raise
            time.sleep(5 * (attempt + 1))


def _merc(lat, lon, z):
    """Global Web Mercator pixel coordinates (256 px tiles) at zoom z."""
    n = 256.0 * 2 ** z
    x = (lon + 180.0) / 360.0 * n
    lr = np.radians(lat)
    y = (1.0 - np.log(np.tan(lr) + 1.0 / np.cos(lr)) / math.pi) / 2.0 * n
    return x, y


def _local_grid(lat0, lon0, size, res):
    """lat/lon of a north-up grid of `size` metres at `res` metres: arrays (rows = north to south)."""
    n = int(round(size / res)) + 1
    d = np.linspace(-size / 2.0, size / 2.0, n)
    E, N = np.meshgrid(d, d[::-1])                 # row 0 = north
    lat = lat0 + N / M_PER_DEG
    lon = lon0 + E / (M_PER_DEG * math.cos(math.radians(lat0)))
    return lat, lon


def _mosaic(url, lat, lon, z, decode, tile=256, res=None):
    """Fetch the tiles covering lat/lon at zoom z and sample them bilinearly onto the grid.

    tile is the tile size in pixels (Mapterhorn's are 512 px, so its zoom z has the pixel grid of a
    256 px zoom z + 1).  When the tiles are much finer than the target grid (res metres per pixel)
    the mosaic is smoothed first, so the sampling averages instead of skipping pixels.
    """
    zz = z + (1 if tile == 512 else 0)
    px, py = _merc(lat, lon, zz)
    tx0, tx1 = int(px.min() // tile), int(px.max() // tile)
    ty0, ty1 = int(py.min() // tile), int(py.max() // tile)
    rows = []
    for ty in range(ty0, ty1 + 1):
        row = []
        for tx in range(tx0, tx1 + 1):
            img = Image.open(io.BytesIO(_get(url.format(z=z, x=tx, y=ty)))).convert("RGB")
            row.append(decode(np.asarray(img, np.float32)))
        rows.append(np.concatenate(row, axis=1))
    mos = np.concatenate(rows, axis=0)
    if res:
        m_per_px = 156543.03392 * math.cos(math.radians(float(np.mean(lat)))) / 2 ** zz
        sigma = res / m_per_px / 2.0
        if sigma > 0.6:
            mos = (np.stack([gaussian_filter(mos[..., c], sigma) for c in range(mos.shape[2])], -1)
                   if mos.ndim == 3 else gaussian_filter(mos, sigma))
    gx, gy = px - tx0 * tile - 0.5, py - ty0 * tile - 0.5
    if mos.ndim == 2:
        return map_coordinates(mos, [gy, gx], order=1, mode="nearest")
    return np.stack([map_coordinates(mos[..., c], [gy, gx], order=1, mode="nearest")
                     for c in range(mos.shape[2])], -1)


def _terrarium(a):
    return a[..., 0] * 256.0 + a[..., 1] + a[..., 2] / 256.0 - 32768.0


def fetch_heights(source, lat, lon, res):
    """Heights (m above sea level) on the grid; Mapterhorn at the best zoom that has tiles."""
    if source == "mapterhorn":
        for z in (17, 16, 15, 14, 13, 12):
            try:
                h = _mosaic(MAPTERHORN, lat, lon, z, _terrarium, tile=512, res=res)
                print(f"   Mapterhorn zoom {z}")
                return h
            except urllib.error.HTTPError as e:
                if e.code != 404:
                    raise
        print("   no Mapterhorn tiles; falling back to AWS Terrain Tiles")
    return _mosaic(TERRARIUM, lat, lon, 14, _terrarium, res=res)


def fetch_colours(source, lat, lon, res):
    if source == "basemap-at":
        c = _mosaic(BASEMAP_AT, lat, lon, 18, lambda a: a, res=res)
    else:
        c = _mosaic(S2, lat, lon, 15, lambda a: a, res=res)
    return np.clip(c, 0, 255).astype(np.uint8)


def _overpass(s, w, n, e, modern=False):
    extra = ""
    if modern:
        extra = f"""
  way["highway"~"^(motorway|trunk|primary|secondary|tertiary|unclassified|residential|service|track|living_street|road)(_link)?$"]({s},{w},{n},{e});
  way["building"]({s},{w},{n},{e});
  way["railway"="rail"]({s},{w},{n},{e});"""
    q = f"""[out:json][timeout:90];
(
  way["waterway"~"^(river|stream|canal)$"]({s},{w},{n},{e});
  way["natural"="water"]({s},{w},{n},{e});
  relation["natural"="water"]({s},{w},{n},{e});
  way["waterway"="riverbank"]({s},{w},{n},{e});
  way["landuse"="forest"]({s},{w},{n},{e});
  way["natural"="wood"]({s},{w},{n},{e});
  relation["landuse"="forest"]({s},{w},{n},{e});
  relation["natural"="wood"]({s},{w},{n},{e});{extra}
);
out geom;"""
    body = urllib.parse.urlencode({"data": q}).encode()
    for i, url in enumerate(OVERPASS):
        try:
            return json.loads(_get(url, body, timeout=180))
        except Exception as e:                       # busy server: try the next mirror
            if i + 1 == len(OVERPASS):
                raise
            print(f"   {url} failed ({e}); trying {OVERPASS[i + 1]}")


def _rings(el):
    """(outer rings, inner rings) of a way or multipolygon relation, as lists of (lat, lon)."""
    if el["type"] == "way":
        g = [(p["lat"], p["lon"]) for p in el.get("geometry", [])]
        return ([g] if len(g) > 2 else []), []
    outer, inner = [], []
    for m in el.get("members", []):
        g = [(p["lat"], p["lon"]) for p in m.get("geometry", []) or []]
        if len(g) > 1:
            (inner if m.get("role") == "inner" else outer).append(g)
    return _join(outer), _join(inner)


def _join(parts):
    """Join open way pieces of a multipolygon into closed rings (by matching end points)."""
    parts = [list(p) for p in parts]
    rings = []
    while parts:
        ring = parts.pop(0)
        changed = True
        while ring[0] != ring[-1] and changed:
            changed = False
            for i, p in enumerate(parts):
                if p[0] == ring[-1]:
                    ring += p[1:]
                elif p[-1] == ring[-1]:
                    ring += p[::-1][1:]
                elif p[-1] == ring[0]:
                    ring = p[:-1] + ring
                elif p[0] == ring[0]:
                    ring = p[::-1][:-1] + ring
                else:
                    continue
                parts.pop(i)
                changed = True
                break
        if len(ring) > 2:
            rings.append(ring)
    return rings


def _raster(features, lat0, lon0, size, res):
    """Rasterise [(kind, outer, inner, width_m)] onto the north-up grid as a 0/255 uint8 mask."""
    n = int(round(size / res)) + 1
    img = Image.new("L", (n, n), 0)
    dr = ImageDraw.Draw(img)
    k = M_PER_DEG * math.cos(math.radians(lat0))

    def xy(pts):
        return [((lon - lon0) * k / res + (n - 1) / 2.0, (n - 1) / 2.0 - (lat - lat0) * M_PER_DEG / res)
                for lat, lon in pts]
    for kind, outer, inner, width in features:
        if kind == "line":
            for line in outer:
                dr.line(xy(line), fill=255, width=max(1, int(round(width / res))), joint="curve")
        else:
            for ring in outer:
                dr.polygon(xy(ring), fill=255)
            for ring in inner:
                dr.polygon(xy(ring), fill=0)
    return np.asarray(img)


def _paint_over(colour, mask, sigma_px=6.0):
    """Replace the masked pixels by the colours around them (normalised blur of the unmasked ones),
    with the local brightness noise of the neighbourhood so the patch does not look smeared."""
    m = mask.astype(np.float32)
    keep = 1.0 - gaussian_filter(m, 0.7)             # a one pixel margin round the mask is unreliable too
    keep = (keep > 0.99).astype(np.float32)
    out = np.empty(colour.shape, np.float32)
    den = gaussian_filter(keep, sigma_px)
    for c in range(3):
        num = gaussian_filter(colour[..., c].astype(np.float32) * keep, sigma_px)
        fill = np.where(den > 1e-3, num / np.maximum(den, 1e-3), colour[..., c])
        out[..., c] = np.where(m > 0, fill, colour[..., c])
    # blend the patch edge over two pixels
    soft = np.clip(gaussian_filter(m, 1.0) * 1.5, 0.0, 1.0)[..., None]
    mix = colour.astype(np.float32) * (1.0 - soft) + out * soft
    return np.clip(mix, 0, 255).astype(np.uint8)


def fetch(lat0, lon0, size, out, res=2.0, min_river_width=8.0, heights="mapterhorn",
          imagery="auto", keep_modern=False):
    os.makedirs(out, exist_ok=True)
    margin = size * 0.55
    s = lat0 - margin / M_PER_DEG
    n = lat0 + margin / M_PER_DEG
    dlon = margin / (M_PER_DEG * math.cos(math.radians(lat0)))
    w, e = lon0 - dlon, lon0 + dlon
    if imagery == "auto":
        imagery = "basemap-at" if AUSTRIA[0] <= lat0 <= AUSTRIA[1] and AUSTRIA[2] <= lon0 <= AUSTRIA[3] else "s2"
    paint_modern = imagery == "basemap-at" and not keep_modern

    print(f"heights: {'Mapterhorn' if heights == 'mapterhorn' else 'AWS Terrain Tiles'} ...")
    lat, lon = _local_grid(lat0, lon0, size, res)
    height = fetch_heights(heights, lat, lon, res)
    print(f"   {height.min():.1f} .. {height.max():.1f} m above sea level")

    print(f"colours: {'basemap.at aerial photo' if imagery == 'basemap-at' else 'Sentinel-2 cloudless'} ...")
    colour = fetch_colours(imagery, lat, lon, res)

    print("water, forest" + (", roads and buildings" if paint_modern else "") + ": OpenStreetMap ...")
    osm = _overpass(s, w, n, e, modern=paint_modern)
    water, forest, modern = [], [], []
    for el in osm.get("elements", []):
        t = el.get("tags", {})
        if "highway" in t and el["type"] == "way":
            kind = t["highway"].replace("_link", "")
            width = {"motorway": 14.0, "trunk": 12.0, "primary": 10.0, "secondary": 8.0, "tertiary": 7.0,
                     "unclassified": 6.0, "residential": 6.0, "living_street": 5.0, "road": 6.0,
                     "service": 4.0, "track": 4.0}.get(kind, 5.0)
            modern.append(("line", [[(p["lat"], p["lon"]) for p in el["geometry"]]], [], width))
        elif "building" in t and el["type"] == "way":
            o, i = _rings(el)
            modern.append(("area", o, i, 0.0))
        elif t.get("railway") == "rail" and el["type"] == "way":
            modern.append(("line", [[(p["lat"], p["lon"]) for p in el["geometry"]]], [], 6.0))
        elif t.get("waterway") in ("river", "stream", "canal") and el["type"] == "way":
            default = {"river": 25.0, "canal": 10.0, "stream": 3.0}[t["waterway"]]
            try:
                width = float(str(t.get("width", default)).split()[0].replace(",", "."))
            except ValueError:
                width = default
            if width >= min_river_width:
                water.append(("line", [[(p["lat"], p["lon"]) for p in el["geometry"]]], [], width))
        elif t.get("natural") == "water" or t.get("waterway") == "riverbank":
            o, i = _rings(el)
            water.append(("area", o, i, 0.0))
        elif t.get("landuse") == "forest" or t.get("natural") == "wood":
            o, i = _rings(el)
            forest.append(("area", o, i, 0.0))
    wmask = _raster(water, lat0, lon0, size, res)
    fmask = _raster(forest, lat0, lon0, size, res)
    print(f"   {len(water)} water and {len(forest)} forest features; water {100 * (wmask > 0).mean():.1f}%, "
          f"forest {100 * (fmask > 0).mean():.1f}% of the map")
    if modern:
        mmask = _raster(modern, lat0, lon0, size, res) > 0
        # roads over the river (bridges) are not painted over: the water mask wins
        mmask &= ~(wmask > 0)
        print(f"   {len(modern)} roads, tracks and buildings painted over ({100 * mmask.mean():.1f}% of the map)")
        colour = _paint_over(colour, mmask, sigma_px=max(2.0, 6.0 / res))
        write_png(os.path.join(out, "modern.png"), (mmask * 255).astype(np.uint8))

    low = float(height.min())
    raw = np.round((height - low) / 0.01)
    if raw.max() > 65535:
        raise SystemExit(f"relief {height.max() - low:.0f} m does not fit 16 bits at 1 cm; use a smaller area")
    write_png(os.path.join(out, "height.png"), raw.astype(np.uint16))
    write_png(os.path.join(out, "color.png"), colour)
    write_png(os.path.join(out, "water.png"), wmask.astype(np.uint8))
    write_png(os.path.join(out, "forest.png"), fmask.astype(np.uint8))
    params = {"lat": lat0, "lon": lon0, "size": size, "pixel_m": res, "dem_scale": 0.01,
              "dem_offset": 0.0, "height_above_sea": [low, float(height.max())],
              "heights": heights, "imagery": imagery,
              "water_fraction": float((wmask > 0).mean()), "forest_fraction": float((fmask > 0).mean())}
    with open(os.path.join(out, "params.json"), "w", encoding="utf-8") as fh:
        json.dump(params, fh, indent=2)
    with open(os.path.join(out, "ATTRIBUTION.txt"), "w", encoding="utf-8") as fh:
        fh.write(ATTR[heights if heights in ATTR else "aws"] + ATTR[imagery] + ATTR["osm"])
    print(f"written to {out}")
    return params


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--lat", type=float, required=True, help="centre latitude (WGS84)")
    ap.add_argument("--lon", type=float, required=True, help="centre longitude (WGS84)")
    ap.add_argument("--size", type=float, default=620.0,
                    help="square size in metres (default 620, like the hand-made battle scenes; max 1023)")
    ap.add_argument("--res", type=float, default=2.0,
                    help="pixel size of the written images, metres (1 for 5 m faces with the "
                         "1 m laser scan)")
    ap.add_argument("--min-river-width", type=float, default=8.0,
                    help="narrower OSM streams are left out (the terrain grid cannot show them)")
    ap.add_argument("--heights", choices=["mapterhorn", "aws"], default="mapterhorn",
                    help="height source (default: Mapterhorn, 1 m in Austria; aws: 6 m)")
    ap.add_argument("--imagery", choices=["auto", "basemap-at", "s2"], default="auto",
                    help="colour source: auto = the basemap.at aerial photo in Austria, else "
                         "Sentinel-2 cloudless")
    ap.add_argument("--keep-modern", action="store_true",
                    help="keep roads and buildings in the aerial photo (default: painted over)")
    ap.add_argument("--out", required=True, help="folder for the input images")
    a = ap.parse_args()
    fetch(a.lat, a.lon, a.size, a.out, a.res, a.min_river_width, a.heights, a.imagery, a.keep_modern)
