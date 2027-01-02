# Interior scenes

Tools to build, look at and check interior scenes made of props. The method, the user's rules and the pitfalls are
in `.claude/skills/warband-interior-scenes/SKILL.md`. The module folder comes from `module_system/compile_config.ini`
(override: environment variable `ACAN_MODULE`). Run from the repository root.

| Script | Purpose |
|--------|---------|
| `find_props.py` | Find building parts: `sizes "<regex>"`, `material "<regex>"`, textured contact sheet (`sheet out.png name[:yaw] ...`), flat faces of a prop (`planes [n] name ...`), use in existing scenes (`used "<regex>"`). |
| `place.py` | `Scene`: places props, walls by their visible face, shadows, entry points, talking groups and the exit, and writes the `.sco`. |
| `furnish.py` | `Room` (a `Scene`): doors with frame, shelves with goods, carpets, hooks, lamps and shields on the wall, mats, benches, sitting guests; `finish()` settles heights and lays mats and shadows. |
| `zabram_rooms.py` | Example of `furnish.py`: shop, tavern, chief's hall and prison of Zabram (`python zabram_rooms.py tavern out.sco`). |
| `nabatean_hall.py` | Example: the banquet hall of `castle_nabatean_interior`. Shows how `place.py` is used; it is not a style template. |
| `render_scene.py` | Pictures of a `.sco` without the game (`--view`, plan with entry arrows `--top`). Runs `view.py` in Blender. |
| `check_scene.py` | Entry points, walkable area, holes, props cutting into each other, leaning props, collision props scaled too small. |
| `check_placing.py` | What `check_scene.py` does not see: floating props, feet over a gap, things off the wall, flickering mats, columns through mats, stretched tables with food, container props, doors the player can destroy. |
| `scene_file.py` | `dump`, `diff` and `install` (backup, module, Steam copy, repository; refuses when the game runs or the user changed the scene). |
| `common.py` | Paths and cached meshes of all loaded BRF files (`%TEMP%\acan_interiors`). |

Needs numpy, shapely, numba, Pillow and Blender (environment variable `BLENDER`, else `PATH` or the Steam folder).
