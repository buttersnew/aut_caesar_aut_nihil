---
name: warband-aimesh
description: Build, fix or check AI meshes (navmeshes) of Mount & Blade Warband scenes automatically from the terrain code and the props' collision bodies, replace props in .sco scene files, and read the scene terrain. Use whenever a scene's AI mesh is missing, broken, outdated after props were moved or replaced, has too many tiny faces or wrong connections, or when the user asks about soldiers walking through walls, getting stuck, not using stairs, ladders or walkways, or about .sco files, scene terrain heights or terrain codes.
---

# AI meshes for scenes

All tools are in `aux_functions/scene_props/` (see its `README.md`). `<export>` is the export folder from
`module_system/compile_config.ini` (dev branch: the `dev` module). Scene files are binary assets: work
on `<export>/SceneObj/*.sco`, then `python aux_functions/sync_assets.py pull` (see AGENTS.md).

| Task | Command |
|------|---------|
| New AI mesh for a scene | `python aux_functions/scene_props/sco_aibuild.py <export> <scene id> --dry-run --png <tmp>/p.png`, check, then without `--dry-run` |
| Replace props, keep their size | `python aux_functions/scene_props/sco_replace.py <export> <file.sco> old=new ... --dry-run` |
| Quick fit of an existing mesh to new wall props | `python aux_functions/scene_props/sco_aimesh.py <export> <file.sco> "<prop regex>" --dry-run --png <tmp>/p.png` |
| Terrain heights of a scene | `python aux_functions/scene_props/terraingen.py <terrain code> --sco <file.sco>` (API: `Terrain(code)`, `.apply_sco()`, `.height(x, y)`) |

## What the user wants from an AI mesh
These came from reviews of real results in the game; keep them when changing the builder.
- **Little detail.** Big quads on open ground (6 m grid); fine detail only where it is tight (towers, gates, walkways, stairs). Hundreds of tiny triangles along walls or around thin obstacles were rejected.
- **Faces: triangles or quads, quads preferred, never more than 4 vertices.**
- **No wrong connections.** No face may span from a walkway or podium down to the ground. At every drop the AI cannot step (more than 0.6 m) a 1 m gap on the lower side is fine.
- **No edge in the air.** A vertex or edge must never hang over nothing (beyond a podium or walkway edge). Cutting into the area is fine; going a little into a wall is harmless.
- **Few vertices, square faces.** Walkways are long quads across their width with vertices only where the wall bends (no grid lines across them, no zigzag triangles). Vertices closer than ~0.75 m are merged. On open ground the 6 m grid stays square up to the outlines; do not merge grid points away along straight borders (it made saw-tooth triangles at the scene edge).
- **Automatic for any scene**, no manual cleanup. Problems are reported, not silently accepted.
- Backups go to `<export>/sco_backups/<scene>/<date_time>_<step>.sco`, never into `SceneObj` (all three scripts do this).

## How sco_aibuild.py works (short)
Full description in its docstring. Terrain from `terraingen.py` + painted elevation; props' collision
bodies sampled into 0.5 m columns; walkable = floor with 1.8 m headroom; neighbours connect up to 0.6 m
height difference; gaps below drops; layers where floors overlap (a floor less than 1.8 m under another
is dropped); prop floors split into flat patches (plane fit), terrain one patch, tiny pieces join a
neighbour they fit; outlines traced, cell staircases replaced by run midpoints, straightened by available
room but outside the area only 0.15 m at drops (0.3 m into walls), borders between patches shared
exactly, grid-line crossings inserted only where the grid cuts; terrain and wide flat patches cut by the
6 m grid, walkways not; pieces joined into convex polygons and split into strips of quads; T-junctions
repaired; siege ladders as ramps from their props; cleanup (weld 0.3 m, merge vertices along short edges
and straight borders where the faces stay convex, flat and over walkable columns, drop collinear points,
pair triangles to quads); checks; open border length "not over a walkable floor" is reported. It refuses
to write if a check fails (`--force` overrides). Debug options: `--zoom x0,x1,y0,y1` (close-up
previews), `--dump x0,x1,y0,y1` (patch and height of every column), environment `AIDEBUG=1` (outline
of every patch, T-junctions after every cleanup step).
`aimesh_geom.py` holds the mesh operations (welding, vertex merging, convex pieces and quad strips,
ladder edge insertion, T-junction repair, cleanup, checks, preview).

**Prop floors from geometry (second version):** upward collision faces of the props are matched to
the column patches; where they explain a patch, its floor is their union (straight edges, prop axes)
instead of the traced columns. Borders between patches are then resolved in order (geometry, other
prop floors, terrain) with exact height strips (`close_heights`), walkways cut across (`cross_cuts`),
wide prop floors get a turned 6 m grid, grid points bend onto outlines (`collapse(bend_from=...)`),
quads over 15 m are split (`split_long`), ladder ends become outline points first (`border_pair`).
`AINOGEO=1` switches the geometry off for comparison. Dry runs: `berenike_castle_ex` (292 props)
2833 vertices, 2553 faces, wooden stairs one quad; `ma_in_town_1` 5956 vertices, 33 of 89 prop
floors from geometry; both checks OK.

Results of the first version (dry runs, all checks OK): `berenike_castle_ex` 2832 vertices, 2551 faces (first version: 3231
vertices; off-grid vertices 1177 -> about 600; borders over nothing 35 m -> 18 m), `ma_in_town_1` 5924
vertices (first version 6132; borders over nothing 64 m -> 43 m); `petra_ex`, `village_arabian_2` and
`theben_castle` also build. Most remaining vertices are the 6 m grid on open ground. A build takes 20-40 s.

## Facts worth knowing
- **.sco layout** (Swyter's `mab-tools`, public domain, has a 010 template): header `0xFFFFFD33`, version 4, objects (type, id, garbage, 3x3 rotation rows = local x/y/z axes in world, pos, string tag, entry_no, menu_item_no, scale), then the AI mesh block (byte size, vertices xyz, edges `(-1, a, b, -1, -1)` - the engine recomputes the face links, faces `n, verts[n], edges[n], 1, 0` with edge k = vertex k to k+1, counter-clockwise), then ground paint (`0xFF4AD1A6`, layers with RLE; `ground_elevation` = floats per terrain vertex, rows in y). `sco_replace.read_sco/write_sco` and `sco_aimesh.read_ai/write_ai` read and write these losslessly.
- **Terrain** = generated heights (`terraingen.py`, port of cmpxchg8b's TerrainGen via `Swyter/warband-terraingen`, credited in the file header) **plus** the `ground_elevation` layer. Verified: 79 % of the vertices of a hand-made mesh lie exactly 0.25 m above it (within 2 cm).
- **AI vertices lie 0.25 m above the surface** in meshes made in the game's editor; the builder uses the same.
- Terrain code, flags (`sf_generate` 0x100, `sf_indoors` 0x1) and the indoor body come from `<export>/scenes.txt`. The scene bounds there (0,0)-(100,100) are not the walkable area; use the terrain size minus 8 m and water (level 0) less than 1 m deep.
- **Prop types** (`scene_props.txt`, flags & 0xFF): AI limiters (8) and barriers (9) are obstacles; player limiters (0xD) are ignored. Type ladder (0xB) is used for **stairs too** (`castle_stairs_a`, `castle_f_stairs_a`, `stone_stairs_b`, `arabian_castle_stairs_c`): a ladder prop whose collision has a walkable slope is a staircase, one without is a ladder (ramp built from its mesh). A ladder whose top has no floor (`spr_ladder` in `ma_in_town_1`) is left out with a warning.
- Native collision bodies are in the game's `CommonRes`; `sco_aimesh.body_polys()` reads the module's `Resource` first, then `CommonRes`.
- Closed gates: doors count as obstacles, so inside and outside of a castle connect through ladders and stairs, as in the hand-made meshes.
- Python deps: numpy, scipy, shapely (2.x, installed with pip).

## Pitfalls already met (do not repeat)
- A plane fit on points in one row is undetermined: start a patch with the local slope and refit only when the points span an area (stairs fell apart into one patch per row).
- Outline tracing must treat neighbouring columns of one layer with more than 0.6 m height difference as a border, and at junctions never take the U-turn (2-point rings, unconnected platforms).
- Heights for a piece come only from its own patch (plane or terrain), never from the nearest column (faces pulled down walls).
- Douglas-Peucker with 1.2 m tolerance flattens thin obstacles to a line: small holes skip it and become a rectangle.
- Points 1 cm beside a grid line make sliver faces: outline points within 5 cm of a grid line are snapped onto it.
- `pull` copies everything new in the export folder; keep backups outside `SceneObj` and check `git status` afterwards.
- Symmetric Douglas-Peucker let outlines bulge up to 1.2 m over drops (edges in the air beside podiums): use the one-sided tolerance.
- Flat patches over 150 m2 were cut by the grid even when they were long walkways: a grid line and two vertices every 6 m. Only wide patches (inscribed radius 3 m) get the grid.
- Floors 0.35-0.45 m apart in one column both counted as walkable (the upper one is below `CLEAR_LO`); the lower one became a separate layer and left rows of 1-cell holes.
- `shapely.make_valid` can return a MultiPolygon inside a GeometryCollection: flatten it (`polygons_in`), or whole terrain patches disappear.
- An outline point snapped onto a grid line where only one side's piece has it is a T-junction: `fix_t_junctions` splits the neighbour's edge.
- Splitting outlines where the label changes between wall and drop adds fixed points; keep one chain and give each point its own outward tolerance.
- Deciding "same height" per overlap piece from one sample point disconnected stairs from the ground (a stair is low at one end, high at the other): cut the exact strip where the two planes are within a step.
- Clipping prop faces by the raw columns brings the 0.5 m staircase back; clip by the straightened outline.
- A ladder top lying along a walkway made `attach_edge` cut a chord through the whole walkway quad: put ladder ends on the outline before meshing and use `border_pair`.
- The T-junction test compared a vertex with the mean height of an edge; on ladder edges (2 m to 11 m) that split the ladder face. Use the height at that point of the edge.
- The file view of the edit tool went stale once and an edit overwrote earlier changes: verify markers on disk after edits (and keep the files LF).

## Open points
- Not yet tested: indoor scenes (`sf_indoors` with a scene body) and scenes with a river in the terrain code.
- Trees and plants (`flora_kinds.txt` bodies) are ignored.
- Verify in the game after building; the user reviews in the editor's AI mesh view. Siege towers are not handled.
- Slightly bent walkways still get long thin triangles (vertices on the two sides do not line up).
- 6 m terrain faces on bumpy ground (painted ditches beside walls) lie up to ~0.5 m off the ground between grid points.
- Cliff edges in `petra_ex` look stepped at the 6 m scale; not looked at yet.

## Commits
Tooling: `Changelog: none`. Scenes with a new AI mesh change what players see, e.g.
`Changelog: Changed: Soldiers in Berenike's castle find their way along the walls, stairs and siege ladders.`
