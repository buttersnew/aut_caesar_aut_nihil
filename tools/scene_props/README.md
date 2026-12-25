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
| `nabatean.py` | Nabataean castle props (`nabatean_palace`, `_gateway`, `_shrine`, `_column_a`/`_b`, `_tomb_facade_a`/`_b`): retextured buildings, columns painted with vertex colours, and generated rock facades with collision bodies. `python nabatean.py <module> <module>/Resource/props_acan.brf <preview folder>` |
| `weapons.py` | Shields, blades, spears and extras per culture for the weapon stands. |

AI meshes and `.sco` scene files (prop replacement in scenes, terrain heights, AI mesh builders) are in `tools/aimesh/` (see its `README.md`).

Rules (see `.claude/skills/warband-scene-props/SKILL.md`):
- At most **5000 vertices per prop** (all submeshes together); `design.py` refuses to write a prop over the limit.
- All props go into **`Resource/props_acan.brf`**; `design.py` replaces props of the same name and keeps all other meshes.

Notes:
- Keep the frame of the base prop (e.g. `village_stand` has its origin 1.54 above the ground), so the new prop can replace it in scenes and reuse its collision body (`bovillage_stand`).
- Item meshes of trade goods are centred on their origin; use `base` to stand them on the ground or a table. Fruit heaps (`grapes_plane`, `olive_plane`, `date_fruit_plane`) go into baskets and bowls with `fruit()` / `basket_of()` in `design.py`, which fit them to the real cavity of the container (`prop.fit_heap()`); `prop.clipping()` checks the result.
- The preview ignores alpha, so alpha-tested planes (fruit, leaves) look more solid than in game.
- Every extra material is one more draw call, and trade goods are detailed meshes: watch the triangle count when a scene uses many copies.
