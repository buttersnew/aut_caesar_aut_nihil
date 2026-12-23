# Scene generator

Turns a real heightmap and a painted colour map into a playable Mount & Blade Warband scene:
terrain, ground paint, water, vegetation and a minimal AI mesh.  The output is a `.sco` file, preview
images, a text report and the `module_scenes.py` tuple to paste.

Nothing is compiled and `module_scenes.py` is never edited by the tool, so it can be run at any
time without touching the build.  Regenerating a scene that is already in the module only replaces
its `.sco`.

```
tools/scene_gen/
    scene_gen.py   command line entry point: terrain, ground, flora, output steps
    realdata.py    fetches real-world inputs (heights, satellite colours, OSM water and forest)
    synth.py       synthetic inputs for the in-game test scenes (--demo)
    paths.py       sys.path for tools/aimesh; export folder from compile_config.ini
    pngio.py       PNG reader/writer, GeoTIFF reader
    dem.py         nodata filling, resampling, blur, slope cap
    water.py       river levelling, bed carving, fords, walkability
    ground.py      colour classification, ground paint, tint, ground-paint layer block
    flora.py       flora_kinds.txt parser and tree/bush/rock scatter
    flora_zones.py    vegetation zones: plants, densities, zone of a campaign map position
    flora_scatter.py  places the plants of a zone by habitat
    flora_catalogue.py  pictures and sizes of every flora mesh, and of every zone's plants
    sco.py         .sco writer, terrain code, scene tuple
    navmesh.py     AI mesh from the terrain code (quadtree by default, sco_aivec.py for towns)
    quadmesh.py    quadtree AI mesh inside a vertex budget (the game's AI editor crashes on big meshes)
    report.py      preview images and the text report
    checks.py      slope/water/walkability checks and terrain replay verification
    texcolor.py    average colours of the ground textures (from the DDS files)
    out/<name>/    previews, report and tuple of each run (not in git)
```

Python: numpy and scipy; `realdata.py` also needs Pillow, GeoTIFF input `tifffile`.

## Quick start

The test scenes use generated heightmaps, so they need no input files.  Without `--module`
the export folder of the current branch is taken from `module_system/compile_config.ini`:

```powershell
python tools/scene_gen/scene_gen.py --demo battle --force
foreach ($k in "battle","landscape","steppe","wadi","med","lake","forest","island","marsh","coast","tint") {
    python tools/scene_gen/scene_gen.py --demo $k --force
}
```

A real heightmap:

```powershell
python tools/scene_gen/scene_gen.py --name my_valley `
    --height dem.png --colors paint.png --water-mask water.png --forest-mask forest.png `
    --size 700 --detail 2 --dem-scale 0.1 --module "$dev"
```

Real-world data for any place (heights, aerial or satellite colours, OSM rivers, lakes and forest).
Inside Austria the default sources are the 1 m laser scan (Mapterhorn) and the 0.3 m basemap.at
aerial photo; elsewhere it falls back to AWS heights (about 6 m) and Sentinel-2 (10 m).  With the
aerial photo, roads, tracks and buildings from OSM are painted over with the colours of the ground
around them (`--keep-modern` keeps them):

```powershell
python tools/scene_gen/realdata.py --lat 48.627 --lon 15.645 --size 620 --res 1 `
    --out tools/scene_gen/out/gen_kamptal/source
$s = "tools/scene_gen/out/gen_kamptal/source"
python tools/scene_gen/scene_gen.py --name gen_kamptal --height "$s/height.png" `
    --colors "$s/color.png" --water-mask "$s/water.png" --forest-mask "$s/forest.png" `
    --size 620 --detail 5 --dem-scale 0.01 --outer outer_terrain_forest --natural `
    --keep-relief --blur 0.5 --post-blur 0.5 --trees-per-forest-ha 45 --bush-density 0.15 --force
```

The largest possible scene is 1020 m with 5 m faces, but see "Scene size" below.
`--natural` paints the forest floor and bare soil on slopes from the masks and the terrain shape
instead of the photo's colours and uses the photo only for the tint's detail; `--keep-relief`
leaves the ridges of a laser scan alone instead of blurring steep places further.

`realdata.py` writes the inputs plus `params.json` and `ATTRIBUTION.txt`; keep the attribution next
to the images (Mapterhorn CC BY 4.0, basemap.at CC BY 4.0, Sentinel-2 cloudless 2020 by EOX
CC BY-NC-SA 4.0, OpenStreetMap ODbL).  It reprojects them to a north-up metric grid.  Only the
bounding box is sent to the services.  Modern features (fields, roads, villages) stay in the
colours and the classification; for an ancient look, prefer areas without towns or edit
`color.png`.

The `.sco` goes to `<module>/SceneObj/scn_<name>.sco`, previews and the report to `out/<name>/`.
The printed tuple is pasted into `module_system/module_scenes.py`; after compiling, the scene is
available in the game.  Use `--no-install` to write the `.sco` next to the previews instead.

## Inputs

| Input | Format | Notes |
|-------|--------|-------|
| `--height` | 16-bit PNG or GeoTIFF | one greyscale channel; **top row = far edge (high y)**, as on a map |
| `--colors` | PNG or GeoTIFF | any image; palette colours or a painted/satellite-like map |
| `--water-mask` | greyscale PNG | white = water; or use `--water-level` |
| `--forest-mask` | greyscale PNG | white = forest, used for flora and forest ground paint |

Masks may be 8- or 16-bit or 0..1 floats.  GeoTIFF nodata pixels (the GDAL nodata tag, NaN, or
values of −9999 and below) are filled from their nearest valid neighbours.

GeoTIFF support needs `python -m pip install tifffile`; PNG needs nothing.  `--dem-scale` is the
height of one grey level in metres (e.g. 0.1 for a DEM in decimetres, 1.0 for metres) and
`--dem-offset` shifts the whole map.  With `--water-level`, the surface is placed at that DEM height
and water is wherever the terrain is below it; with `--water-mask`, the mask is used instead and the
surface is put at 0.

The scene size is `--size` metres across the image width; the height follows the aspect ratio (or
`--size-y`).  The engine allows 40..250 terrain faces per side, so a 2 m detail scene is 80..500 m
and a 5 m scene up to 1250 m (capped at 1023 m by the terrain code).  `--detail` must be 2, 3, 4 or
5 m.

## Options

`python tools/scene_gen/scene_gen.py --help` prints them all with their defaults.

| Group | Options |
|-------|---------|
| Scene | `--name`, `--demo <kind>`, `--size`, `--size-y`, `--detail`, `--outer` (outer terrain), `--entry N X Y` (entry points; without them `sf_auto_entry_points` is used; the quick battle needs 0-31, otherwise both armies start on top of each other), `--flags` (scene flags in the printed tuple), `--seed` |
| Heights | `--height`, `--dem-scale`, `--dem-offset`, `--max-height` (80 m above the water or the lowest ground; higher maps are lowered smoothly, 0 = no limit), `--max-slope` (38°), `--blur` (0.7 cells before the slope cap), `--keep-relief` (no extra blur round steep places: ridges of a clean 1 m scan stay), `--post-blur` (0.5 cells after carving the water) |
| Water | `--water-mask` or `--water-level`, `--max-depth` (2.5 m), `--level-river R` (flatten a sloping real river, fading out over R metres), `--no-fords` |
| Ground | `--colors`, `--colors-tint-only` (satellite images), `--palette`, `--classify auto\|nearest\|palette`, `--biome` (`snow` = old name of `mediterranean`), `--forest-region`, `--blend`, `--paint-noise`, `--paint-scale`, `--paint-octaves`, `--natural`, `--paint-rock` |
| Tint | `--tint-strength`, `--no-tint`, `--tint-neutral` (see `gen_tint_test`) |
| Plants | `--forest-mask`, `--forest-amount`, `--density`, `--trees-per-forest-ha` (0 = biome tree rate), `--bush-density`, `--flora-zone <zone>\|auto`, `--map-pos X Y`, `--max-flora` (4500), `--max-flora-vertices` (2 million, zones only), `--no-flora`, `--vegetation 0..127` (engine bushes and trees), `--disable-grass` (engine grass off) |
| AI mesh | `--ai-method quadtree\|vector` (default quadtree), `--ai-budget` (7500 vertices), `--ai-max-cell` (32 m), `--no-ai` |
| Output | `--module` (default: the export folder of the current branch), `--out`, `--sco-dir`, `--no-install`, `--force` (overwrite the `.sco`), `--preview-scale` |

## What the generator does

1. **Resample** the heightmap to the vertex grid (area average when shrinking).  A map with more
   than `--max-height` (80 m) of relief is lowered: everything above the first 16 m is scaled by one
   factor, eased in from the shore, so a mountain keeps its shape and gets no flat top.  For
   comparison, the hand-made mountain battle scenes are 40 to 77 m high.
2. **Smooth** pixel noise with a light Gaussian blur, blur further only where the map is still
   too steep (`--keep-relief` turns just that second blur off), then cap every triangle face at
   `--max-slope` (default 38°).  Both triangles of both diagonals are checked, because the engine
   picks the diagonal per quad.  The cap is below the AI's 45° walkable limit, so the AI mesh
   keeps its footing.
3. **Carve water**: the water surface becomes the scene's flat water level (0), the shore is
   graded at 25°, and the bed is cut up to `--max-depth` (2.5 m) using a distance transform.  The
   margins stay under 1 m deep, which is where AI soldiers may wade.  A water mask is measured by
   its signed distance from the source pixels, so the bed and bank grade follow the real shoreline
   and the waterline crosses the terrain faces as a smooth interpolated curve (not a grid
   staircase).  If deep water splits the map,
   the narrowest gap is raised into a ford (`--no-fords` disables this).  The engine has one water
   plane, so dry ground that would end up below it (an inland hollow outside the water mask) is
   raised just above it and reported; mark such places in the water mask if they should be ponds.
4. **Paint accents and tint** (see "Ground, tint and grass" below).  The biome's base ground stays
   unpainted so the engine's procedural ground and grass show; only accents (rock, banks, river
   bed, paths, forest floor) are painted, with soft, noisy edges, and the tint layer colours the
   terrain.  With `--natural` the accents come from the terrain shape (earth on slopes over 18°, a
   mottled mix of gray and brown stone on slopes over 25°, full at 30°, with a ragged noisy edge
   and a one-face blend) and the forest floor stays unpainted so the engine's grass keeps growing
   under the trees; the colour map is then only used for fine detail in the tint.
5. **Place trees, bushes and rocks** from `Data/flora_kinds.txt`, keeping the kind's terrain
   bits and density in mind, with minimum spacing per category, none in water and no plants on
   stone, pebbles, paths, village ground or steep ground where the engine draws its procedural
   rock.  Rocks use only the `rock_floor` kind (small stones and flat rubble up to ~1.5 m, scale
   0.8..1.35); the large boulder and cliff kinds are never placed by the tool.  They are scattered
   on stone, pebbles, earth and grass alike (denser on steep ground), 10 per hectare on plain
   biomes, so a rocky hillside reads as stony ground rather than bare rock.  The grass is the
   engine's (placing grass as scene objects was tried: scenes with
   thousands of them crashed the game on entering, so the option was removed).
   Use `--forest-mask` for painted forest, or `--forest-amount` for procedural patches; `--density`
   scales the count and `--max-flora` caps it.
6. **Build the AI mesh** from the terrain code and the written elevation (`navmesh.py`), keeping
   only ground above −1 m and slopes under 45°.  The default **quadtree** builder (`quadmesh.py`)
   splits the walkable ground into squares down to the tolerance needed to stay inside `--ai-budget`
   vertices (default 7,500): the game's AI mesh editor crashes on a mesh with too many vertices
   (27,685 crashed, hand-made scenes that open have 6,600–7,700), so a 6 m grid over a 1 km scene is
   not safe.  `--ai-method vector` is the old grid builder (`tools/aimesh/sco_aivec.py`),
   still used by the town scenes.  The mesh is the minimal one that keeps soldiers out of deep water.
7. **Write** the `.sco`, previews (`map`, `height`, `slope`, `water`, `ai`, `flora`, `tint`), the
   report and the module tuple.

## Scene size

Use about **620 m** (the default).  The 79 hand-made `battle_*` scenes are 372 to 620 m wide (median
580 m), and their armies start about 510 m apart.

Large scenes also lose their grass: the engine places at most 262,144 tufts (`iMaxNumGrassInstances`
in each player's `rgl_config.ini`), row by row from the south, and the rest stays bare behind a
straight edge.  A 900 m plain scene ended 688 m from the south.  The generator prints the use of the
limit and warns.  Largest square: plain 790 m, plain forest 870 m, steppe 890 m, Mediterranean over
1020 m; deserts have no engine grass.

## Vegetation zones

`--flora-zone <zone>` replaces the biome's plant mix (every kind the engine allows there, picked at
random) with natural vegetation of a region: `atlantic`, `central_european`, `mountain`,
`humid_caucasus`, `pontic_steppe`, `mediterranean`, `dry_mediterranean`, `anatolian_iranian`,
`levant_margin`, `desert`, `river_oasis`, `savanna`.  `--map-pos X Y` picks the zone of a campaign map
position.  The zone also sets the biome and the outer terrain unless they are given.

- `PLANTS` in `flora_zones.py` names the exact meshes of a plant and its height above the ground in
  metres; `ZONES` gives trees and bushes per hectare and their mix for five habitats: `forest`, `edge`
  (forest border), `open`, `water` (behind the bare bank) and `rocky` (slopes over 22 degrees).
- Without `--forest-mask` the zone's `cover` decides how much woodland there is.
- Object and vertex budgets thin all plants evenly; the report shows both and the plant counts.
- With `--demo` a zone ignores the demo's colour map and forest mask, to show the zone itself.
- `python tools/scene_gen/flora_zones.py` checks the table against the module, `--at X Y` prints the
  zone of a map position, `--map zones.png` draws all zones on the campaign map.
- `python tools/scene_gen/flora_catalogue.py` draws every flora mesh, `--zones` every zone's plants to
  scale next to a man.  Look there before using a kind: the names are misleading.

New or changed plant meshes need `python tools/flora_wind_height.py --write`, or they stand still in
the wind (see the wind notes in `mb_src.fx`).

New flora kinds go at the **end** of `flora_kinds.txt` (scenes store the index), and into
`data_sourcefiles/flora data/Flora_kinds.py`, which generates the same file.  To look at a
zone in game: `--demo landscape --flora-zone <zone> --name gen_zone_<zone>`, with entry points.

## Ground, tint and grass

This follows how the hand-made ACAN scenes work: they paint little (0..10% per layer) and let the
engine's procedural ground do the rest, and they get their grass from the terrain code.

| Part | What the generator writes | Options |
|------|---------------------------|---------|
| Region | `plain` 3, `steppe` 2, `mediterranean` 4, `desert` 5 (forest variants 11/10/12/13). ACAN uses the snow region, its ground (texture `medeterranian_gras`) and the snow flora bit for the Mediterranean; `--biome snow` still works as the old name | `--biome`, `--forest-region` |
| Vegetation | bits 21..27 of the code, **default 0**: the engine grows no bushes or trees; the tool places trees, bushes and rocks itself, never on stone, pebbles, paths, village ground or steep procedural rock.  The engine **grass** grows at any vegetation value (only `--disable-grass` switches it off).  Engine bushes and trees grow by slope and ignore painted rock (trees on painted river banks); suggested values if wanted: plain 60, steppe 50, Mediterranean 50, desert 20 | `--vegetation 0..127`, `--disable-grass` |
| Base ground | turf, steppe, Mediterranean or desert stays **unpainted**: the engine's procedural ground shows, with its rock on steep slopes and its grass | `--paint-rock` paints stone on faces over 30° as well |
| Accents | from the colour map (where it differs from the base) or from rules without one: pebbles in the river bed, earth on the banks, forest floor under the forest mask.  Blended over `--blend` metres (default 6, at least 2.5 faces) and broken up by noise (`--paint-noise`, default 0.35).  `--natural` uses the rules: pebbles and a smooth bank band from the shoreline distance, earth on slopes over 18° (up to 12%) and a mottled mix of gray and brown stone on slopes over 25° (up to 75%, full at 30°, ragged edge broken up by 24/8 m noise and painted with a one-face blend instead of the default soft ramp), no forest floor; the colour map serves the tint only | `--blend`, `--paint-noise`, `--natural`, `--paint-scale`, `--paint-octaves` |
| Tint | the layer the game calls `ground_leveling` is the RGB tint (Scotoleon: `layer_ground_tinting`), 0x00RRGGBB per vertex, 0 = untinted, the texture is multiplied by it.  Procedural: darker hollows, browner steep slopes, drier ridges, damp banks, large colour variation.  With a colour map its brightness variation is added | `--tint-strength`, `--no-tint`, `--tint-neutral` |

**Layer order and hard edges.**  The engine draws the paint layers in spec order
(`gray_stone brown_stone turf steppe snow earth desert forest pebbles village path`), each with its
per-vertex opacity, so a layer that comes *after* the base ground blends smoothly over it.  A layer
that comes *before* the base (the two stones always, and e.g. turf under a steppe or desert base) can
only show where the engine drops its procedural base ground, which it does per face: a hard, blocky
edge.  The fix is the one used in the editor, painting the base ground over the edge of the rock:
around every layer that comes before the base (plus two faces; one face with `--natural`) the
generator paints the base explicitly with the complementary opacity, so it fades smoothly over the
rock.  Everywhere else the base stays unpainted.  In that zone gray_stone is also written at 255
under every painted vertex as an opaque underlay (hidden by the layers above it): where brown
stone is the lowest layer and only partly opaque layers lie over it, the engine draws a
see-through blue-grey haze (found in game in `gen_kamptal`; a double-click with gray_stone in the
editor adds the same underlay).  Hand-made scenes avoid it mostly by painting full layers over
brown stone.  With `--natural` the rock edge is kept crisp and
the tint adds no dark halo around it (the old halo read as a blue-grey smear between rock and
grass).

Trees and bushes are never placed where stone, pebbles, path or village ground show at more
than a quarter (checked at their final position), nor where the engine's procedural rock is
expected to show: steepness starts contributing at 26°, is fully rock at 34° (on unpainted base
ground), and above a quarter share (about 28° on green ground) plants are dropped.  Rock objects
may stand on stone or procedural rock.  This only holds for the tool's plants: engine vegetation
ignores painted ground and uses its own slope rules.

**`--natural`** is the look for real landscapes: the base turf stays largely unpainted (no forest
floor layer, so the grass grows under the trees), earth appears on slopes over 18° and patches of
gray and brown stone mixed by 24 m noise on slopes over 25°, with their edge made ragged by slope
noise and blended over about one face.  The tint is centred on full brightness
(median near 1.0, a third of the vertices untinted, mean around ×0.94) and shades the
folds of the relief at 9/28/80 m (hollows and gullies darker, ridges bright) plus 7/25 m mottle,
hue noise and the aerial photo's high-pass detail: it adds contour rather than darkening the whole
map.  The paint noise has two octaves.

The report shows the painted share per layer with its mean opacity, the edge sharpness (95th
percentile of the opacity change between neighbouring vertices: how wide the ramp is in which
the shader forms the irregular edge; 255 means a hard step within one face),
and the tinted share with its mean and darkest multiplier.  `map.png` shows the average texture
colours (read from the DDS files) with the tint and hillshade; `tint.png` the tint alone.

The tint formula assumes the engine multiplies the texture by the tint (white = unchanged), which
is what the existing scenes suggest.  `gen_tint_test` checks it in game: if a grey strip other
than FF looks like the untinted one, set `--tint-neutral` to that value.

## Adding the scene to the module

Paste the printed line into the `scenes` list of `module_system/module_scenes.py` and compile.  The
tuple looks like:

```python
("gen_river_battle", sf_generate|sf_auto_entry_points, "none", "none", (0, 0), (352, 352), 0,
 "0x000000003780000000058160000034560000234500001234", [], [], "outer_terrain_plain"),
```

`sf_generate` makes the engine generate the terrain from the code, and the `.sco` ground elevation
layer overrides it with the imported heights.  `sf_auto_entry_points` places the player and AI
entry points; add explicit type-1 objects if you want fixed positions.

The `.sco` is written into the export folder selected in `module_system/compile_config.ini` (the
`dev` folder for non-`main` branches).  That folder is the source of truth for binary assets; use
`python tools/sync_assets.py pull` to copy it into the repository.

## Ground colour legend

`--palette legend.txt` overrides the reference colours used to classify the colour image:

```
turf        #5c7a3a
steppe      #968e5c
earth       #7c6042
gray_stone  #7c766c
brown_stone #7a644e
forest      #465c34
pebbles     #888a84
path        #a48c64
```

`#rrggbb` or `r g b` per line; `#` also starts a comment.  Any subset of the 11 ground specs
(`gray_stone brown_stone turf steppe snow earth desert forest pebbles village path`);
`mediterranean` is accepted for `snow`.  The Mediterranean ground is only classified in the
Mediterranean biome unless the legend names it, because its colour is close to turf.  Near-ties go
to the biome's base ground, so slightly varied base colour stays unpainted.

## Checks and report

`report.txt` lists the height range, slope statistics, water depth and share, the number of fords,
the walkable share and its connectivity, the ground-paint shares (mean weight, adding up to 100%),
the paint classification quality, the flora counts and how many trees or bushes ended up on
painted bare ground or steep procedural rock (must be 0; the generator fails otherwise).  Slopes
are measured per triangle face.

The generator replays the terrain code plus the written elevation layer with `terraingen.py` and
fails if it does not reproduce the intended heights (normally to a few 1e-6 m).  This proves the
file is written correctly and that the replica the AI mesh builder uses agrees; it cannot prove
what the game does, so look at a new kind of scene in game once.  The run also fails (exit code 1)
when the AI mesh builder reports errors and writes no mesh.

Add `--no-ai` to skip the AI mesh, `--no-flora` to skip vegetation, and `--preview-scale` to change
the PNG size.

## The test scenes

Built from synthetic inputs in `synth.py` (`--demo <kind>`).  Together they cover all four biomes
and face sizes, water from a mask, from a level and none, sea at the map edge, an island, several
channels, a scene without a colour map and non-square maps; `tint` is the calibration scene.

| `--demo` | Scene | Size | Faces | Biome | What it tests |
|----------|-------|------|-------|-------|---------------|
| `battle` | `gen_river_battle` | 352 m | 2 m | plain | narrow river, 1 ford |
| `landscape` | `gen_mixed_landscape` | 900 m | 4 m | plain | wide river, massif, inland hollows raised |
| `steppe` | `gen_steppe_plain` | 500 m | 2 m | steppe | dry scene, gentle relief |
| `wadi` | `gen_desert_wadi` | 600 m | 3 m | desert | canyon and mesa at the slope cap |
| `med` | `gen_med_coast` | 800 m | 5 m | mediterranean | hills to a bay, olive/cypress groves |
| `lake` | `gen_lake_shore` | 500 x 320 m | 2 m | plain | `--water-level`, non-square |
| `forest` | `gen_forest_clearing` | 300 m | 2 m | plain | no colour map, forest mask, density 3 |
| `island` | `gen_island_crossing` | 400 m | 2 m | plain | island reached by a ford |
| `marsh` | `gen_marsh_channels` | 450 m | 3 m | plain | three channels, 2 fords |
| `coast` | `gen_desert_coast` | 600 x 400 m | 4 m | desert | sea along the map edge, non-square |
| `tint` | `gen_tint_test` | 240 x 160 m | 2 m | plain | calibration strips for tint and paint |

Water share, painted share and the counts of trees, bushes and rocks of each scene are in its
`out/<name>/report.txt`.  Trees, bushes and rocks are placed by the tool (engine vegetation 0), the
grass by the engine.

`gen_kamptal` (real data, not `--demo`; generated with the real-world command above): 1020 m,
5 m faces, 3,400-odd trees, bushes and rocks placed as objects, about the load of a hand-made scene.

All have a maximum face slope of 38° or less, one connected walkable area and no slope over 45°.
Reports are in `out/<name>/report.txt`, tuples in `out/<name>/scene_tuple.txt`.

The test scenes were in the module for in-game checks until 18.12.2026 (Fortuna's scene testing
menu and a test mission); they were removed. `out/` (not in git) keeps the outputs of the last
runs as reference: use `--no-install --out <tmp>` for new test runs, so nothing is written into
the export folder, and compare with `out/<name>/`.

## In-game verification

Paste the tuple into `module_scenes.py`, compile and open the scene (edit mode or a scene testing
menu).  Check per scene:

1. **Terrain**: compare the ground height at the scene centre with the `centre` line of the
   report, and the shape with `out/<name>/map.png` and `height.png` (top = north = high y).
2. **Water**: the surface is level with the shore, no dry hollows are flooded, no z-fighting.
3. **Ground**: the base ground is the region's own (with procedural rock on steep slopes); the
   accents blend softly into it, without hard borders; the tint looks like `map.png`.
4. **Grass and flora**: engine grass grows on the base ground, not on paths or stone; trees and
   bushes upright, at ground height, none in water, on paths or floating.
5. **AI**: soldiers must go around deep water and cross at a ford (`ai.png` shows walkable
   ground green, deep water blue).
6. No script errors or crash on loading; note the loading time and the frame rate on large scenes.

The `tint` kind (`gen_tint_test`, flat, 240 x 160 m) answers how the engine applies paint and
tint.  North half, west to east, 30 m strips: untinted, grey `40`, `80`, `C0`, `FF`, green
`80A060`, brown `A08060`, blue `6080A0`.  South half, west to east, 60 m strips: unpainted, base
grass painted at 255, at 128, gray stone at 128.  Note which tint strip looks like the untinted one
(the neutral value), whether any strip is brighter than untinted ground, and on which south strips
grass grows.

If the water looks wrong at level 0, the fallback would be a water level of −0.5 m with the terrain
shifted by the same amount (not implemented).
