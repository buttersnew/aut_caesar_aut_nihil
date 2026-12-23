---
name: warband-scene-gen
description: Generate new Mount & Blade Warband battle and field scenes from a heightmap, a colour map and water or forest masks, or from real-world data of any place (heights, satellite colours, OpenStreetMap rivers and forest), with terrain code, ground paint, tint, trees and rocks and a minimal AI mesh, and add them to the module. Use when asked to make, regenerate or test a generated scene, a scene from a real landscape or a DEM, the --demo test kinds, or about scene_gen, its options, ground paint, tint, water levels, fords or plant placement in generated scenes.
---

# Generated scenes (scene_gen)

The tool is `tools/scene_gen/` (its `README.md` has every option, what each step does,
the layer order of the ground paint and the in-game checks). It writes a `.sco` and prints the
`module_scenes.py` tuple; it never compiles or edits module files. The AI mesh comes from the
vector builder of `tools/aimesh/` (see the `warband-aimesh` skill).

| Task | Command (from the repository root) |
|------|-------------------------------------|
| A test scene | `python tools/scene_gen/scene_gen.py --demo battle --no-install --out <tmp folder> --force` (kinds: `battle landscape steppe wadi med lake forest island marsh coast tint`) |
| Inputs of a real place | `python tools/scene_gen/realdata.py --lat <lat> --lon <lon> --size 620 --res 1 --out tools/scene_gen/out/gen_<name>/source` (inside Austria: 1 m laser scan + 0.3 m aerial photo, modern features painted over) |
| Scene from those inputs | `python tools/scene_gen/scene_gen.py --name gen_<name> --height <s>/height.png --colors <s>/color.png --water-mask <s>/water.png --forest-mask <s>/forest.png --size 620 --detail 5 --dem-scale 0.01 --outer outer_terrain_forest --natural --keep-relief --blur 0.5 --post-blur 0.5 --trees-per-forest-ha 45 --bush-density 0.15 --force` |
| Try without touching the module | add `--no-install --out <tmp folder>` (the `.sco` goes next to the previews) |

Without `--module` the export folder of the current branch is used (`module_system/compile_config.ini`).
The `.sco` goes to `<export>/SceneObj/scn_<name>.sco` (a binary asset: then
`python tools/sync_assets.py status` and `pull`, see AGENTS.md). Previews, `report.txt` and
`scene_tuple.txt` go to `tools/scene_gen/out/<name>/` (not in git). `realdata.py` sends only
the bounding box to the public services; ask before fetching data for a place the user did not name.

## Read the output
- Exit code 1 and `SCENE CHECK FAILED`: trees or bushes on bare ground or steep rock, the AI mesh
  builder reported errors (no mesh written), or the replayed terrain differs from the intended one.
- `report.txt`: height range, slopes (max face slope must stay at or under `--max-slope`, 38°), water
  share and depth, fords, walkable share and its components (one connected area), paint and tint
  shares, plant counts, the ground height at the scene centre (compare in game with key O).
- `map.png` (textures x tint x hillshade), `ai.png` (walkable green, deep water blue), `slope.png`,
  `flora.png`, `tint.png`; the top of every image is north (high y).

## Adding a scene to the module
1. Paste the printed tuple into the `scenes` list of `module_system/module_scenes.py` (at the end,
   before `] #end of file`) and use the scene where it is needed (e.g. a center's slot or a battle
   scene list).
2. Format, `python tests/check.py`, compile twice (new entries), test in game (below).
3. The commit needs a `Changelog:` trailer with a player-facing sentence (module files change).

Regenerating a scene that is already in the module only replaces its `.sco` (keep the same size and
detail, or the tuple's terrain code changes too and must be pasted again).

## In-game check
The test scenes, Fortuna's test menu entry and the test mission were removed on 18.12.2026; the
outputs of the last test runs stay in `tools/scene_gen/out/<name>/` (not in git) as reference.
To look at a scene in game, open it in edit mode or from a scene testing menu (the removed mission
had keys to send soldiers across the scene and to print the ground height). Check: terrain shape and centre height against the report,
water level with the shore and no flooded hollows, soft paint edges, grass on the base ground only,
plants upright and not in water or on paths, soldiers going round deep water and over fords, no
script errors, frame rate on the large scenes.

## Decisions and findings (keep them)
- **Grass is the engine's.** Placing grass as scene objects crashed the game on entering (thousands
  of objects); the option was removed on 17.12.2026. The engine grass grows at any vegetation value;
  `--disable-grass` turns it off.
- **Engine vegetation 0 by default**: engine bushes and trees grow by slope and ignore painted rock
  (trees on painted river banks), so the tool places trees, bushes and rocks itself, never on stone,
  pebbles, paths, village ground or steep procedural rock (more than a quarter).
- **The biome's base ground stays unpainted**, as in the hand-made ACAN scenes: the engine's
  procedural ground and its rock on steep slopes show there. Only accents are painted with soft,
  noisy edges; layers that the engine draws before the base get the base painted over their edge
  (see "Layer order and hard edges" in the README).
- **The Mediterranean is the snow region** in ACAN (`--biome mediterranean`; `snow` is the old name).
- **Slopes are capped at 38°** per triangle face (both diagonals), below the AI's 45° limit.
- **Water is flat at z = 0** (one water plane per scene); the bed is carved to 2.5 m with a wadeable
  rim under 1 m; deep water that splits the map gets a ford; dry ground below 0 is raised and
  reported. A sloping real river needs `--level-river`.
- **Tint** is the `ground_leveling` layer (0x00RRGGBB, multiplied with the texture, 0 = untinted);
  The `tint` demo kind (`gen_tint_test`) calibrates it.
- `terraingen.py` replays the written terrain exactly (to about 1e-6 m); that proves the file, not
  the game, so look at a new kind of scene in game once.
- **The AI mesh must stay small.** The in-game AI mesh editor crashed with "max number of vertices"
  on a 27,685-vertex mesh; the hand-made battle scenes that open have 6,600–7,700.  Generated
  scenes use the quadtree builder (`quadmesh.py`, within `--ai-budget` 7,500, squares down to the
  needed tolerance, max 32 m); `--ai-method vector` is the old 6 m grid, kept for the town scenes.
  The quadtree drops small unconnected walkable pockets (< 1% of walkable area) with a note and
  fails on larger disconnected walkable areas; its squares may lie up to about 2 m off the ground
  on rough terrain but stay valid (convex, correct winding, one connected component).
- **Real data look (`--natural`, `--keep-relief`).** 1 m scan heights are not blurred further where
  steep (`--keep-relief`).  Ground paint comes from the terrain shape only: pebbles and a smooth
  bank band from the signed distance to the shore, earth on slopes over 18°, a noise-patched mix
  of gray and brown stone on slopes over 25° (full at 30°, ~8% of the map, ragged edge from
  24/8 m slope noise, blended over one face only, no soft smoke band); **no forest floor layer**
  — painting it removed the grass under the trees.  Tint adds contour around full brightness
  (multi-scale folds 9/28/80 m darken hollows only, mottle 7/25 m, photo high-pass, mean ~×0.94,
  a third untinted) and no dark halo around painted rock.  Water-line is smooth: the mask's
  signed distance at source pixel resolution drives the bed depth and bank grade, so the z=0
  contour is a smooth curve (a 1 m check of the rendered heights stays within ~1 face of the
  source mask).  Flora ~4,200 objects (trees 3,056, bushes 171, rocks 966 — all rocks from the
  new `rock_floor` kind, `sa_grass_rock_1/2/3/6/9/10` and `rock2/3/4/5`, 0.4-1.4 m, scaled
  0.8-1.35, scattered on stone, pebbles, earth and grass, 10 rocks/ha on plain biomes instead of
  the old large `small_rock`/`rock` kinds), `--trees-per-forest-ha 45`, `--bush-density 0.15`.
  The plain rock rate scales all categories down slightly to fit `--max-flora` 4500 (trees
  3,160 -> 3,056); pass `--max-flora 5000` to keep both tree and rock counts, or lower the rate.
- **Gray stone underlay (18.12.2026).** Brown stone as the lowest painted layer with only partly
  opaque layers over it renders as a see-through blue-grey haze in game. `ground.quantize` writes
  gray_stone 255 under every painted vertex of the rock zone; the layers above hide it. Do not
  remove it to "save paint": visible shares are unchanged, only the hidden gray share grows.
- **Rock is solid** (`--natural`, `ground.solid_rock`): half-transparent stone over grass reads as see-through
  ground.  About 80% of the stone is opaque, like in the better hand-made scenes; the edge is one face.
- **No see-through edges (tested in game, 23.12.2026).** The engine does not draw the layers under a vertex
  whose upper layer is almost opaque (254 of 255 is too much, 235 is not), and draws no procedural ground
  in faces with stone.  Opaque rock next to opaque grass therefore showed the sky.  `ground.quantize` keeps
  layers over the gray_stone underlay at `COVER_MAX` (230) and adds a ring of opaque base without stone;
  `ground.see_through` models this and fails the scene check.  Judge paint changes by a screenshot of a
  rock edge, not by this check alone.
- **`Data/flora_kinds.txt` starts with the number of kinds**, and the game loads only that many.
  A kind appended without raising it is invisible in game (`rock_floor` was, 17.12.2026);
  `flora.read_kinds` now refuses such a file. `Data/` is not covered by `sync_assets.py`: copy the
  file to the dev export folder (and the Steam copy) by hand.
- **The AI mesh is built with `sco_aivec.build` (vector) or `quadmesh.build` (quadtree)** and the
  water level passed in `info["water"]`; its edges are written with face counts and links
  (`ai_edges(links=True)`).

- **Flora kind names are misleading (23.12.2026).** `aspen` is a rock, `tree_7` and `small_plant` are
  skeletons, four `small_rock` meshes are spruces, `beech`/`tree_f`/`tree_15` have autumn leaves all year.
  `flora_catalogue.py` draws them.  Tree groups reach up to 19 m below the ground, so heights are
  measured from the mesh origin.
- **Vegetation zones** (`--flora-zone`, `flora_zones.py`): natural plants per region and habitat,
  12 zones covering the campaign map; see "Vegetation zones" in the README.  Do not change terrain
  flags in `flora_kinds.txt` for this: they change the engine's plants in existing scenes.  Only
  meshes under 2,000 vertices.  Farmed land near settlements is a later option, not included.

- **Scene size: 620 m** (default), like the hand-made battle scenes (372-620 m, median 580).  Bigger plain
  and steppe scenes hit the engine's grass limit and have a bare strip in the north; the generator warns
  (`flora.grass_use`, see "Scene size" in the README).
- **Height limit** (`--max-height`, default 80 m): `dem.lower_mountains` scales the whole mountain by one
  factor.  Squashing only the upper part left a gentle top on steep flanks, which looks like a plateau.
- **Entry points.** `--entry N X Y` (repeatable) writes entry point N at X, Y metres, looking north, and
  drops `sf_auto_entry_points` from the tuple.  The quick battle (and `tests/check.py engine shot`)
  needs points 0-31; with missing points both armies started on top of each other.  Without
  `--camera` the shot looks from the map corner (0, 0) under the terrain edge, where the buried part
  of the trunks looks like floating trees: always pass a camera.
  Open (issue #55): placing the points of both armies automatically on dry, flat, connected ground,
  and testing whether `sf_auto_entry_points` is enough in campaign battles.

## Code layout
`scene_gen.py` is the command line (`parse_args`, `apply_demo`, `check_args`) and the steps
`build_terrain`, `build_ground`, `place_flora` (`flora_scatter.place` with a zone), then writing, checks, previews and the report in `main`.
`paths.py` is imported first by every module that needs `tools/aimesh`. To check a
refactoring, generate all `--demo` scenes and `gen_kamptal` with `--no-install --out <tmp>` before and
after and compare the `.sco`, PNG and report files byte for byte.
