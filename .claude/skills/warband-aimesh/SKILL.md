---
name: warband-aimesh
description: Build, fix or check AI meshes (navmeshes) of Mount & Blade Warband scenes automatically from the terrain code and the props' collision bodies, replace props in .sco scene files, and read the scene terrain. Use whenever a scene's AI mesh is missing, broken, outdated after props were moved or replaced, has too many tiny faces or wrong connections, or when the user asks about soldiers walking through walls, getting stuck, not using stairs, ladders or walkways, or about .sco files, scene terrain heights or terrain codes.
---

# AI meshes for scenes

All tools are in `tools/aimesh/` (see its `README.md`). `<export>` is the export folder from
`module_system/compile_config.ini` (dev branch: the `dev` module). Scene files are binary assets: work
on `<export>/SceneObj/*.sco`, then `python tools/sync_assets.py pull` (see AGENTS.md). The game
reads the Steam copy of the module, which only changes when a compile syncs it (or the file is copied).

| Task | Command |
|------|---------|
| New AI mesh, vector method | `python tools/aimesh/sco_aivec.py <export> <scene id> --dry-run --png <tmp>/p.png`, check, then without `--dry-run` |
| New AI mesh, column method | `python tools/aimesh/sco_aibuild.py <export> <scene id> --dry-run --png <tmp>/p.png`, same |
| Replace props, keep their size | `python tools/aimesh/sco_replace.py <export> <file.sco> old=new ... --dry-run` |
| Quick fit of an existing mesh to new wall props | `python tools/aimesh/sco_aimesh.py <export> <file.sco> "<prop regex>" --dry-run --png <tmp>/p.png` |
| Terrain heights of a scene | `python tools/aimesh/terraingen.py <terrain code> --sco <file.sco>` (API: `Terrain(code)`, `.apply_sco()`, `.height(x, y)`) |

Both builders share the options `--dry-run`, `--force` (write despite failed checks), `--png`, `--zoom
x0,x1,y0,y1` (close-ups); they back up to `<export>/sco_backups/<scene>/<date_time>_before_aivec.sco`
(column method: `_before_aibuild.sco`; backups made before 17.12.2026 are all `_before_aibuild`) and
refuse to write when a check fails. `AIDEBUG=1` prints debug output (vector method: phase times); the
column method's other switches (`--dump`, `AIDUMPLOW`, `AINOGEO`, `AINOWALLS`, `AIKEEP`) are in its
docstring.

**Code layout:** `aimesh_common.py` holds what both builders share: the constants (step, clearance,
water, clutter sizes), `scene_info`, `prop_table`, `load_props` (props with collision, clutter filter,
siege ladders), the AI block writer (`ai_edges`, `with_ai_mesh`) and the command line `main(build, tag)`.
A builder is `build(module, info, opts)`; `info["water"]` overrides the water level (the scene generator
passes it). `aimesh_geom.py` holds the mesh operations, `sco_aimesh.py` / `sco_replace.py` the file
readers. `tools/scene_gen/navmesh.py` builds the minimal AI mesh of generated scenes with
`sco_aivec.build`; a builder change changes those scenes too.

**Which builder for which scene:** the vector method (`sco_aivec.py`) is used for `gerrha_town_1`,
`berenike_castle_ex` and `ma_in_town_1` (written 12.12.2026, chosen by the user). Do not apply it to
other scenes unless the user asks; they stay on `sco_aibuild.py` until then.
**`gerrha_town_1` is final** (user, 12.12.2026: "do not change it anymore"; file of 16:16): never
rebuild or rewrite it, even after builder changes, unless the user asks.

## What the user wants from an AI mesh
These came from reviews of real results in the game; keep them when changing a builder.
- **Little detail.** Big quads on open ground (6 m next to outlines, 12-24 m on open flat ground, user 22.12.2026); fine detail only where it is tight (towers, gates, walkways, stairs). Hundreds of tiny triangles along walls or around thin obstacles were rejected.
- **Faces: triangles or quads, never more than 4 vertices, convex.** **Good angles and sizes come before quads** (user, 12.12.2026): a face with a bad angle or a tiny face is worse than splitting a quad into two triangles if that avoids it. Quads only where they are well shaped (angles 25-155 degrees).
- **No wrong connections.** No face may span from a walkway or podium down to the ground. At every drop the AI cannot step (more than 0.6 m) a 1 m gap on the lower side is fine.
- **No edge in the air.** A vertex or edge must never hang over nothing (beyond a podium or walkway edge). Cutting into the area is fine; going a little into a wall is harmless.
- **No nearly straight quad corners** (user, 12.12.2026): a quad corner over 160 degrees whose two sides are short together (under 2.5 m, or one under 1 m) is merged away (the two sides become one); if they are long, the opposite side is split straight across from that corner (or the quad along the diagonal from it). A merge that would make an angle worse is not done.
- **Few vertices, square faces.** Walkways are long quads across their width with vertices only where the wall bends. Vertices closer than ~0.75 m are merged. On open ground the 6 m grid stays square up to the outlines.
- **Everything reachable is meshed** (walls, stairs, courtyards); unreachable roofs are not. **Tents and heaps never get a mesh on top.** **The ground under market stand roofs is walkable.** **Tiny obstacles are ignored** (poles, posts, slanted braces: under 0.4 m2 and 2 m long; they made fans of thin triangles). (Decisions of 12.12.2026.)
- **The mesh must be readable in the game's editor**: at most 10,922 edges (see Facts). No disjoined faces where a walkway continues, no small triangles where surfaces join (user, 22.12.2026).
- **Automatic for any scene**, no manual cleanup. Problems are reported, not silently accepted.
- Backups go to `<export>/sco_backups/`, never into `SceneObj`.

## Vector method: sco_aivec.py (current)
No raster; everything is polygons (shapely). Details in its docstring.
1. **Props** with collision (minor clutter ignored, AI limiters and barriers block, player limiters
   not); flat props lying on the terrain (`COVER`: crop fields, mats, parterres) are left to the
   ground; siege ladders get a ramp from their mesh.
2. **Surfaces.** Ground = terrain area (8 m border, water under 1 m deep, slope up to 45 degrees;
   rasterised mask, vectorised). Prop floors = upward collision faces grouped by plane and touching,
   also across props (wall pieces -> one walkway); uneven tops of ONE prop (rocks, `BUMPY`) -> one
   floor; small rising step tops -> one stair; small floors on the ground are left to it; floor parts
   under the terrain cut off. A rough neighbour search (`NEAR`) skips roofs before the slow cuts.
3. **Obstacles per surface** (`band_cut`): each collision body cut exactly 0.45-1.8 m above the
   surface plane (for the ground: terrain planes at most 0.2 m off, `terr_planes` quarters big rocks on slopes) at three heights, closed
   cuts filled (gates, arches, rooms stay open), plus sloped and flat faces clipped to the band;
   merged over gaps under 0.8 m, tiny ones dropped (`TINY_AREA`, `TINY_LEN`), simplified, grown
   0.3 m, subtracted; notches in the walkable area under 0.4 m closed (`NOTCH`). Outlines get no
   edge under 0.75 m (`sparsify`).
4. **Borders**: flat floors, then sloped floors, then ground; a later surface gives way where an
   earlier one is within 0.6 m and fills gaps under 0.9 m up to it (`close_heights`, in a window
   around the neighbour), never across an obstacle (`block`, a barrier leaves such a gap); hairline gaps inside a surface closed.
5. **Graph** of surface pieces: joined where they share >= 0.3 m of border at heights within 0.6 m
   (also two pieces of one surface), or by a siege ladder (end within 1.5 m and 2.5 m below the
   surface). Kept: what is reachable from the largest ground piece, minus slopes that lead nowhere
   (no flat floor of 8 m2 beyond them, ground contact at one level) and tiny dead ends. The larger
   left-out pieces are listed.
6. **Meshing**: ground with `quadtree_pieces` (cells of 6 m at outlines and bumps, 12 and 24 m on open
   flat ground, one level between neighbours; `OPEN_STEPS` gets coarser until `EDGE_BUDGET` is met),
   wide prop floors with `grid_pieces` (6 m grid turned to the prop); grid points within 1.4 m of an
   outline move onto it, then the grid cuts the surface;
   walkways and stairs with `cross_cuts`; pieces -> convex quads (triangles only where needed);
   ladders attached at outline points.
7. **Cleanup and checks**: weld, merge short edges where faces stay on a kept surface, T-junctions,
   then quality before quads: all faces split into triangles (`Mesh.triangulate`), diagonals
   flipped and inner points moved for the larger smallest angle, slivers removed, and triangles
   joined into quads only where the quad has angles of 25-155 degrees (`merge_pairs(min_ang=...)`,
   flat within 0.5 m for grid quads on hills); then `Mesh.straighten` applies the straight-corner
   rules, and the last joining allows no quad corner over 160 degrees. Before that: triangle pairs, inner points moved towards their neighbours where that improves the worst angle
   (`Mesh.smooth`: grid points beside slanted walls), slivers removed (`Mesh.remove_slivers`: a
   triangle thinner than 0.25 m goes and its corner is put into the neighbour across its long side;
   thin quads are split first; a sliver on the border goes only if the mesh stays in one piece), long quads
   split; duplicate and stacked faces removed (`G.remove_overlaps`). A face thinner than 0.1 m
   (twice the area over the longest side) is an error: a 6 m x 2 cm sliver in gerrha had passed the
   0.05 m2 area check.
   Good quads (angles 50-130) are not taken apart. Points of narrow links (`NARROW`) are protected
   from merging; at the end `Mesh.thin_out` removes crowded points and triangulates their
   surroundings again (it cannot cut the mesh). Merges may cut off at most `MERGE_LOSS` m2.
   Errors: separate pieces, **kept surfaces without faces** (`UNCOVERED`), faces with > 4 vertices or concave, faces < 0.05 m2, T-junctions,
   **edges with more than two faces** (a ladder face may be the third where it starts). Face quality
   (angles, close vertices) is reported.

Results 22.12.2026 (all checks OK): **ma_in_town_1 (written) 3060 faces, 6209 edges** (before 6933 and
14109), whole wall circuit with its towers connected, 40 s; dry runs only: gerrha 2895 faces / 5938
edges, berenike 1549 / 3201 (3 of 4 ladders, as with the old builder on the current scene). petra_ex
fails (theatre steps cut off), theben_castle (no terrain) takes the roof as its main area.

Results 12.12.2026, older builder (all checks OK): gerrha 3701 faces, 45 s (angles under 15 deg 49 vs 107 with
`sco_aibuild`, vertex pairs closer than 0.75 m 24 vs 136, faces under 0.5 m2 19 vs 67; castle
courtyard, both stairs and wall walk connected, tents empty); berenike 2503 faces, 4/4 ladders, 40 s;
ma_in_town_1 5315 faces, upper town at z 16 connected (the column method cut it off), 66 s.

## Column method: sco_aibuild.py (older)
Terrain + props' collision sampled into 0.5 m columns; walkable = floor with 1.8 m headroom;
neighbours connect within 0.6 m; gaps below drops; layers; prop floors split into plane patches
(tiny ones, under 16 columns, join a neighbour); outlines traced and straightened (one-sided
tolerances), or taken from the upward collision faces where they explain a patch; ground edges
along walls from the exact band cuts of the bodies (as in the vector method); slopes leading nowhere
dropped; 6 m grid on terrain and wide floors, `cross_cuts` on walkways; heavy cleanup against the
columns. A mesh piece cut off from the main mesh is an error (all kept columns are reachable).
12.12.2026 dry runs: gerrha, berenike, village_arabian_2 OK; ma_in_town_1, theben_castle, petra_ex
fail with areas cut off in meshing (narrow connections lost; before they were deleted silently).

## Facts worth knowing
- **.sco layout** (Swyter's `mab-tools`, public domain, has a 010 template): header `0xFFFFFD33`, version 4, objects (type, id, garbage, 3x3 rotation rows = local x/y/z axes in world, pos, string tag, entry_no, menu_item_no, scale), then the AI mesh block (byte size, vertices xyz, edges `(-1, a, b, -1, -1)` - the engine recomputes the face links and keeps **two faces per edge**, faces `n, verts[n], edges[n], 1, 0` with edge k = vertex k to k+1, counter-clockwise), then ground paint (`0xFF4AD1A6`, layers with RLE; `ground_elevation` = floats per terrain vertex, rows in y). `sco_replace.read_sco/write_sco` and `sco_aimesh.read_ai/write_ai` read and write these losslessly. The builders and `sco_aimesh.py` write edges as `(-1, a, b, -1, -1)`; the scene generator writes face counts and links instead (`ai_edges(links=True)`, as its test scenes were made).
- **Terrain** = generated heights (`terraingen.py`, port of cmpxchg8b's TerrainGen via `Swyter/warband-terraingen`, credited in the file header) **plus** the `ground_elevation` layer. Verified: 79 % of the vertices of a hand-made mesh lie exactly 0.25 m above it (within 2 cm).
- **The editor's AI mesh view shows 10,922 edges** (65,536 / 6: each edge is a prism of 6 vertices with 16 bit indices). Later edges have no green ribbon and long stray strips appear. Found 22.12.2026 by wrapping the indices of ma_in_town_1 (14,109 edges): the simulated strips look like the user's screenshot. `C.EDITOR_EDGES`, `C.EDGE_BUDGET`; `main` prints the count for both builders. The game itself is not affected.
- **AI vertices lie 0.25 m above the surface** in meshes made in the game's editor; both builders use the same.
- Terrain code, flags (`sf_generate` 0x100, `sf_indoors` 0x1) and the indoor body come from `<export>/scenes.txt`. The scene bounds there (0,0)-(100,100) are not the walkable area; use the terrain size minus 8 m and water (level 0) less than 1 m deep.
- **Prop types** (`scene_props.txt`, flags & 0xFF): AI limiters (8) and barriers (9) are obstacles; player limiters (0xD) are ignored. Type ladder (0xB) is used for **stairs too** (`castle_stairs_a`, `castle_f_stairs_a`, `stone_stairs_b`, `arabian_castle_stairs_c`): a ladder prop whose collision has a walkable slope is a staircase, one without is a ladder (ramp built from its mesh). Many stairs are plain props (`castle_e_stairs_a`: one ramp face in one manifold).
- **Collision bodies**: `sco_aimesh.body_polys(module, names, parts)` reads the module's `Resource` first, then the game's `CommonRes`; `parts[body]` = `("manifold", points, polygons)` or `("face", polygon, [polygon])`. Manifolds are often **non-convex** (a whole wall with a gate, a keep with rooms, a market stand): never use their convex hull.
- Closed gates: doors count as obstacles, so inside and outside of a castle connect through ladders and stairs, as in the hand-made meshes.
- Python deps: numpy, scipy, shapely (2.x, installed with pip).

## Pitfalls already met (do not repeat)
- Convex hulls of collision manifolds closed the gate of gerrha's castle and cut off courtyard, stairs and wall walk (169 faces deleted with only a warning while "checks: OK"). Use exact band cuts.
- Duplicate faces and faces stacked on another one (two surfaces at nearly the same height meshed over the same spot) gave edges with 3-4 faces. Both builders now remove them / refuse to write.
- Comparing every roof piece with every other and with the whole ground made a 26 min build: use STRtree candidates and windows around the neighbour.
- A ground strip at a ramp foot touched the rest of the ground only along a hairline: pieces of one surface must be joined in the graph too.
- Ladder tops stand up to 2.5 m above the wall walk (`LADDER_DZ`).
- A link between two surfaces was tested at the middle of the longest shared border piece only: a stair meets the ground at its foot while its sides (the longer border) rise above it, so the stairs to Berenike's temple level were never linked. The shared border is sampled every 0.25 m; 0.3 m within a step makes the link.
- **Stair foot (user rule: the ground is the lowest height):** a floor going below the terrain (stairs placed far too low) starts only where it rises 0.05 m above the terrain (`FOOT`, terrain fitted per 3 m tile, line straightened); below, the ground takes over. The old cut at 0.1 m below one plane fitted over the whole stair left clusters of tiny faces at stair feet (`castle_stairs_a` in Berenike).
- Steps that move or add points late (straight-corner splits, sliver repair) put points next to each other: weld once more after them; a sliver whose corner lies next to its long side gets that corner moved exactly onto the side before it is removed.
- One terrain plane fitted over a long gap strip (17 m along a ramp on a hill) was up to 1.9 m off, so no part of the gap counted as "within a step": `close_heights` compares against the terrain per 3 m tile (`TILE`).
- Pieces of one surface joined in the graph only along a hairline did not share mesh vertices: they are snapped together and united before meshing.
- Small links in the graph (1 m2 pieces, 0.3-0.8 m of shared border) can vanish in the mesh; the "separate area" check catches it.
- Removing a sliver and re-splitting its neighbour with the usual fan rebuilt the same sliver every round: the neighbour is split into triangles from the inserted corner. A sliver whose corner is already in the neighbour lies on top of it and simply goes. `split_caps` and `remove_overlaps` must not cut the mesh apart either (both check the pieces).
- Splitting quads only pays where the triangles are better: two triangles are joined again when the quad is no worse (smallest angle not smaller, no corner over 178 degrees); otherwise the count of bad faces only grows.
- On 12.12.2026 an edit reported as done was missing on disk (the sliver fix): grep for a marker after important edits.
- Tent roofs and heaps are slopes from the ground: drop sloped groups without a flat floor of 8 m2 (a tent ridge has 4 m2).
- Patches smaller than the island size lost their outline and the only connection between two floors (theben, column method).
- A plane fit on points in one row is undetermined: start a patch with the local slope and refit only when the points span an area.
- Heights for a piece come only from its own surface (plane or terrain), never from the nearest column.
- Douglas-Peucker with a large tolerance flattens thin obstacles to a line; symmetric tolerance lets outlines bulge over drops: use the one-sided tolerance.
- Points 1 cm beside a grid line make sliver faces; outline points snapped onto a grid line on one side only are T-junctions (`fix_t_junctions`).
- `shapely.make_valid` can return a MultiPolygon inside a GeometryCollection: flatten it (`polygons_in`).
- Deciding "same height" from one sample point disconnected stairs from the ground: cut the exact strip where the two planes are within a step (`close_heights`).
- A ladder top lying along a walkway made `attach_edge` cut a chord through the walkway quad: put ladder ends on the outline before meshing and use `border_pair`.
- `pull` copies everything new in the export folder (also unrelated work of the user): check `status` first; keep backups outside `SceneObj`.
- Running a long command in the background and editing the scripts meanwhile mixes old and new code between scenes: rerun comparisons from a clean copy (`git archive HEAD`).
- The file view of the edit tool went stale once and an edit overwrote earlier changes: verify markers on disk after edits.
- `sco_aimesh.py` crashed on every write until 17.12.2026 (`compact()` used an undefined name); only its `--dry-run` had been used. Run a tool's write path on a copy of a scene before relying on it.
- **`half_plane` built a clip rectangle of limited size** at the line where two planes are a step apart; for nearly level walkways that line is hundreds of metres away, the rectangle missed the area, overlaps were not cut and walkways crossed each other without a shared edge. All or nothing is decided from the corner heights now. This was why ma_in's wall walks were missing.
- Never drop a gap polygon because it touches the edge of the search window: a hairline connected the real gap with the window edge (disjoined faces at a tower). Clip it instead.
- A "removed as tiny / separate" note hides real losses: the coverage check compares every kept surface with the faces above it.
- Welding both ends of the only shared edge (0.3 m) cuts a stair off: protect the points of narrow links.
- `sparsify` must prefer cutting corners off to filling inner corners in (outlines hung over tower edges).
- Refactoring the builders: compare before and after with a build-only run (call `build()` and hash `mesh.verts` and `mesh.faces`) on `gerrha_town_1`, `berenike_castle_ex`, `ma_in_town_1` and a column-method scene; the output must stay identical.

## Open points
- **The list of what does not work yet is in `tools/aimesh/README.md`** (open points of the vector method). Most important: in scenes without generated terrain `checks: OK` can be wrong (theben_castle: roof meshed, ground floor left out).
- A gerrha crash on 12.12.2026 happened with the `sco_aibuild` mesh of 11:17 (synced to the Steam folder; no duplicate or overused edges found; the same sync also brought the user's `mod_helms.brf` and lamellar textures). The `sco_aivec` mesh (3701 faces, no overused edges) loads without a crash. The 11:17 mesh was not tested again, so its cause stays unknown; if a column-method mesh crashes again, look at it first.
- Vector method: small round pillars in open ground give fans of thin triangles (ma_in_town_1: 70 faces under 15 deg, most at the colonnades); big cells may lie up to 0.6 m off the ground (more only if the edge budget needs it).
- Unreachable as before (correct as far as known): the walled compound west of gerrha's castle, keep and house roofs without stairs.
- Berenike's raised temple level (terrain at z 6.0 and `small_wall_e` tops at 6.1, reached by the three `stone_stairs_b` at (157.4, 58-61) going from z -2.6 to 6.04) is connected since 12.12.2026 (link fix and stair foot below).
- **Berenike inner court behind the roman walls (scene problem, not the builder):** the court behind the roman walls is entered only through `roman_wall_a_gate` with a closed `door_a` (an obstacle), and the stair `arabian_castle_stairs_c` at (173.5, 108.1) ends at a landing at z 5.10 while the temple court floor (`egy_temple_1`) is at z 3.63: a 1.5 m drop no AI mesh can link (steps up to 0.6 m). Reported to the user on 12.12.2026; it needs a scene change (open the gate or remove the door, lower the stair by ~1.5 m or raise the court).
- Not yet tested: indoor scenes (`sf_indoors` with a scene body), scenes with a river in the terrain code. Trees and plants (`flora_kinds.txt` bodies) are ignored. Siege towers are not handled.
- Verify in the game after building; the user reviews in the editor's AI mesh view.

## Commits
Tooling: `Changelog: none`. Scenes with a new AI mesh change what players see, e.g.
`Changelog: Changed: Soldiers in Berenike's castle find their way along the walls, stairs and siege ladders.`
