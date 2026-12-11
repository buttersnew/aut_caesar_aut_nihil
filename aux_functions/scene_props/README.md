# Scene props from existing meshes

Builds new scene prop meshes by placing copies of existing meshes (moved, rotated, scaled). A scene prop mesh `x` is drawn together with every mesh named `x.<n>` (e.g. `suspension_bridge_a`, `suspension_bridge_a.1`, `suspension_bridge_a.2` in `native_props.brf`), and each of these submeshes has its own material. `prop.build()` merges all pieces with the same material into one submesh and names them `x`, `x.1`, `x.2`, ...

| Script | Purpose |
|--------|---------|
| `brfany.py` | Reads the meshes of any BRF (also files with bodies and materials). `python brfany.py <brf>... [--grep REGEX]` lists meshes with material and bounding box. |
| `prop.py` | `build()` (pieces to submeshes), textured multi-material preview `render()`, material to texture lookup. Pieces use the keys of `map_icons/compose.py` plus `base` / `top` (min / max z). |
| `look.py` | Textured preview of existing props with all their submeshes: `python look.py <module> <out.png> village_stand table_trestle_small` |
| `info.py` | Every submesh of props/items in all BRFs of the module: BRF, material, vertices, bounding box. `python info.py <module> wooden_stand table_trunk_a` |
| `bodies.py` | Bounding boxes of collision bodies: `python bodies.py <brf>... --grep stand` |
| `counts.py` | Vertex and triangle counts of meshes: `python counts.py <brf>... [--grep REGEX]` |
| `design.py` | The props of this mod (`market_stand_cloth`, `market_stand_food`, `market_stand_spices`, `weapon_stand_<culture>`, `table_tavern_meal_*` / `tavern_table_*_meal_*`, `roman_palace_table_large_meal_*` / `roman_palace_table_small_meal_a`). `python design.py <module> <module>/Resource/props_acan.brf <preview folder> [names, "weapon_stand_*"]`; also writes `_overview_N.png` sheets. |
| `weapons.py` | Shields, blades, spears and extras per culture for the weapon stands. |
| `sco_replace.py` | Replace props in a scene and fit the new prop into the old one's bounding box: `python sco_replace.py <module> <file.sco> old=new ... [--dry-run]` |
| `sco_aimesh.py` | Move an existing AI mesh onto the walkways of wall props (quick fit after `sco_replace.py`). |
| `sco_aibuild.py` | Build a complete new AI mesh for a scene: `python sco_aibuild.py <module> <scene id or .sco> [--dry-run] [--png preview.png] [--zoom x0,x1,y0,y1] [--dump x0,x1,y0,y1] [--force]`. Refuses to write if a quality check fails. Details in its docstring. |
| `aimesh_geom.py` | Mesh part of `sco_aibuild.py`: welding, vertex merging with checks, convex pieces and quad strips, ladder edges, T-junction repair, cleanup, checks, preview. |
| `terraingen.py` | The game's terrain generator (Python port of cmpxchg8b's TerrainGen, recovered by Swyter): terrain code + painted elevation of a `.sco` -> heights. `python terraingen.py <code> [--sco file.sco]` |

Backups: every script that writes a `.sco` first copies it to `<module>/sco_backups/<scene>/<date_time>_<step>.sco` (outside `SceneObj`). AI mesh vertices lie 0.25 m above the surface, as in meshes made in the game's editor; `sco_aibuild.py` matches this.

Rules (see `.claude/skills/warband-scene-props/SKILL.md`):
- At most **5000 vertices per prop** (all submeshes together); `design.py` refuses to write a prop over the limit.
- All props go into **`Resource/props_acan.brf`**; `design.py` replaces props of the same name and keeps all other meshes.

Notes:
- Keep the frame of the base prop (e.g. `village_stand` has its origin 1.54 above the ground), so the new prop can replace it in scenes and reuse its collision body (`bovillage_stand`).
- Item meshes of trade goods are centred on their origin; use `base` to stand them on the ground or a table. Fruit heaps (`grapes_plane`, `olive_plane`, `date_fruit_plane`) go into baskets and bowls with `fruit()` / `basket_of()` in `design.py`, which fit them to the real cavity of the container (`prop.fit_heap()`); `prop.clipping()` checks the result.
- The preview ignores alpha, so alpha-tested planes (fruit, leaves) look more solid than in game.
- Every extra material is one more draw call, and trade goods are detailed meshes: watch the triangle count when a scene uses many copies.
