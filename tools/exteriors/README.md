# Exterior scenes

Tools to build, look at and check exterior scenes (castles, towns, villages) made of terrain, props and plants. The method,
the user's rules and the pitfalls are in `.claude/skills/warband-exterior-scenes/SKILL.md`. The module folder comes from
`module_system/compile_config.ini` (override: environment variable `ACAN_MODULE`). Run from the repository root.

| Script | Purpose |
|--------|---------|
| `exterior.py` | `Exterior`: terrain, props, stairs with limiters, stands with barrier cubes, siege ladders with their boxes, siege walls, strips without AI mesh (`cut`), fences, garden walls, date fields, wheat, flower beds, plants, ground paint; `cliff_chain`; `walkway_outline` (limiters round a wall walk). |
| `nabatean_castle.py` | Example: the scene `castle_nabatean_exterior`. Shows how the parts are used; it is not a style template. |
| `build_scene.py` | Scene script to `.sco` with AI mesh. Builds a flat variant for the mesh and puts the mesh into the real scene. About 70 s; `--no-ai` 2 s. |
| `check_exterior.py` | Floating props and ends of stairs and fences, date field edges, stands without barrier cube, clutter in the open, narrow gaps, entry points without AI mesh. |
| `check_siege.py` | Siege setup: room for the rows of troops, boxes under the ladders, siege walls, and which ladder each group of attackers takes (fewest AI mesh faces); `--png` plan. |
| `prop_heights.py` | Usual height of a prop over the ground in the hand-made scenes; `--check` compares a whole scene. |
| `render_exterior.py` | Pictures without the game: `--view`, `--top` (plan with AI mesh, limiters, entry points), `--cut` (gaps in rock and walls). |

A `.sco` with another name than `scn_<id>.sco` needs `--code <scene id>`. Finding parts, comparing and installing scenes:
`find_props.py` and `scene_file.py` in `tools/interiors/`. Needs numpy, scipy, shapely, numba, matplotlib and Pillow.
