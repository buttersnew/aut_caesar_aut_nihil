# AI meshes and scene files

Tools to build and check the AI meshes (navmeshes) of scenes and to edit `.sco` scene files. The
agent instructions, the user's requirements, results and pitfalls are in
`.claude/skills/warband-aimesh/SKILL.md`.

| Script | Purpose |
|--------|---------|
| `sco_aivec.py` | **Vector method** (current): exact prop outlines, a 6 m grid that bends to them, a graph of the walkable surfaces. `python sco_aivec.py <module> <scene id or .sco> [--dry-run] [--force] [--png preview.png] [--zoom x0,x1,y0,y1]`. Used for `gerrha_town_1`, `berenike_castle_ex`, `ma_in_town_1`, and by `tools/scene_gen`. |
| `sco_aibuild.py` | **Column method** (older): 0.5 m columns sampled from the collision bodies, outlines traced and straightened. Same options plus `--dump x0,x1,y0,y1`. |
| `aimesh_common.py` | Shared by both builders and `scene_gen`: constants (step height, clearance, water, clutter sizes), scene and prop readers (`scene_info`, `prop_table`, `mesh_boxes`), the props with collision (`load_props`), the AI mesh block (`ai_edges`, `with_ai_mesh`) and the command line (`main(build, backup_tag)`). |
| `aimesh_geom.py` | Mesh operations of both builders: welding, vertex merging with checks, convex pieces and quad strips, ladder edges, T-junction repair, removing stacked faces, cleanup, checks, preview. |
| `sco_aimesh.py` | Collision bodies of props (`body_polys`), reading and writing the AI mesh block (`read_ai`, `write_ai`); as a script a quick fit of an existing AI mesh onto the walkways of new wall props: `python sco_aimesh.py <module> <file.sco> "<prop regex>" [--min-z 8] [--offset 0.4] [--reach 3] [--png out.png] [--dry-run]`. |
| `sco_replace.py` | Reading and writing `.sco` files (`read_sco`, `write_sco`, `backup`); as a script it replaces props in a scene and fits the new prop into the old one's bounding box: `python sco_replace.py <module> <file.sco> old=new ... [--dry-run]`. |
| `terraingen.py` | The game's terrain generator (Python port of cmpxchg8b's TerrainGen, recovered by Swyter): terrain code + painted elevation of a `.sco` -> heights. `python terraingen.py <code> [--sco file.sco] [--png out.png]`. |

## Building an AI mesh for a scene

Run from the repository root. `$m` is the module (export) folder, the scene is its id without `scn_`.

```powershell
$m = "C:\...\Modules\Aut Caesar aut nihil dev"

# 1. dry run: builds, checks and draws previews, writes nothing
python tools/aimesh/sco_aivec.py "$m" my_scene --dry-run --png "$env:TEMP\my_scene.png"

# optional close-up of an area (x0,x1,y0,y1 in scene metres), several allowed
python tools/aimesh/sco_aivec.py "$m" my_scene --dry-run --png "$env:TEMP\my_scene.png" --zoom "150,180,50,80"

# 2. write it into <module>/SceneObj/scn_my_scene.sco (old file backed up to <module>/sco_backups/)
python tools/aimesh/sco_aivec.py "$m" my_scene

# 3. into the repository, then commit with a Changelog trailer
python tools/sync_assets.py status
python tools/sync_assets.py pull
```

Read the output before writing:
- `checks: OK` — it can be written. `CHECKS FAILED` — it is not written (`--force` writes anyway; better fix the cause).
- `left out: ... not reachable` — walkable areas no stairs, ramp or ladder leads to (roofs, closed courtyards). If one should be reachable, the props there do not connect (look at their collision).
- `face quality` — thin angles, close vertices and nearly straight quad corners; the preview PNG and its
  `_zoomN` / `_problemN` close-ups (yellow marks) show where.

The game reads the module copy in the Steam folder: compile (with `sync = true`) or copy the `.sco`
there to test. In the game, the editor's AI mesh view shows the result. `sco_aibuild.py` (column method)
takes the same commands. Settings (step height 0.6 m, wall distance 0.3 m, 6 m grid, ...) are the
constants at the top of `aimesh_common.py` (shared) and of each builder.

Diagnostics: `AIDEBUG=1` prints the phase times (`sco_aivec.py`) or every patch outline and the
T-junctions (`sco_aibuild.py`). The column method has more switches, listed in its docstring
(`--dump`, `AIDUMPLOW`, `AINOGEO`, `AINOWALLS`, `AIKEEP`).

Shared helpers from other folders: `../scene_props/brfany.py` (reads meshes of any BRF; puts
`map_icons` and the `warband-brf` scripts on the path) and `../map_icons/render.py` (preview PNGs).
Each script puts the folders it needs on `sys.path` itself; another tool only adds `tools/aimesh`.

Backups: every script that writes a `.sco` first copies it to `<module>/sco_backups/<scene>/<date_time>_<step>.sco`
(outside `SceneObj`; `<step>` is `before_aivec`, `before_aibuild`, `before_aimesh` or `before_replace`).
AI mesh vertices lie 0.25 m above the surface, as in meshes made in the game's editor. Both builders
refuse to write when a check fails (`--force` overrides). The edges of the AI mesh block are written
as `(-1, a, b, -1, -1)`: the engine works out their faces when it loads the scene.

Python deps: numpy, scipy, shapely 2.x.
