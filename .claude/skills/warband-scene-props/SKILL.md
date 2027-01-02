---
name: warband-scene-props
description: Create new scene props (market stands, decorated variants, clutter groups) by combining existing meshes as submeshes with their own materials, and register them in module_scene_props.py. Use when asked for new scene props built from existing props or trade goods, prop variations, or props that are too heavy (vertex count).
---

# Scene props from existing meshes

New props are built without OpenBRF: the scripts in `tools/scene_props/` place copies of existing meshes (move, rotate, scale) and write the result into a BRF. Read `tools/scene_props/README.md` for the script list; load `warband-brf` for BRF basics and `warband-map-icons` for the shared mesh helpers (`tools/map_icons/compose.py`).

`<export>` is the export folder from `module_system/compile_config.ini` (dev branch: the `dev` module).

## Rules
1. **At most 5000 vertices per prop**, all submeshes together (render vertices, `len(mesh["verts"])`). `design.py` stops before writing when a prop is over the limit. Check source meshes with `counts.py`; prefer `.lod1` / `.lod2` meshes of trade goods, and use at most one fruit heap (`grapes_plane` 1465, `olive_plane` 1345, `date_fruit_plane` 965 vertices).
2. **All new props go into `Resource/props_acan.brf`** (loaded in `module.ini` as `load_mod_resource = props_acan`). `design.py` appends: a prop with the same name is replaced, every other mesh in the file stays. Never create another BRF for these props and never write into other BRFs.

## How it works
- A prop mesh `x` is drawn together with all meshes `x.<n>` (`suspension_bridge_a`, `.1`, `.2` in `native_props.brf`). Each submesh has its own material; `prop.build()` merges pieces with the same material into one submesh. Every material is one more draw call, so reuse shared materials (`objects`) where possible.
- Keep the frame of the base prop so the new prop can replace it in scenes and reuse its collision body (`village_stand`: origin 1.54 above the ground, collision `bovillage_stand` from the base game).
- Stand frames used so far (ground = where tables and goods stand; collision body):

  | Frame | Ground | Layout | Body |
  |-------|--------|--------|------|
  | `village_stand` | -1.54 | 2.7 x 2.4, plank wall +y, open -y, awning ~0.9 | `bovillage_stand` |
  | `wooden_stand` | -1.54 | walls back/sides (top -0.58), crate counter front left (top -0.66), entrance front right | `bowooden_stand` |
  | `stand_thatched` | 0 (posts reach 1.4 below) | 5 x 3.7 between posts, eaves 2.5, front beam y -1.8 z ~2.6 | `bo_stand_thatched` |

  Tables with food (`*_meal_*`): `table_tavern` (top 0.42, ground -0.45), `tavern_table_a`/`_b` (4 x 0.6, top 0.89, ground 0); `setting()` in `design.py` lays one place (plate or stew bowl, food, cup). Food and tableware in `native_props.brf` mostly share the `objects` material, so a whole table stays at 1-3 submeshes. `dish_metal` stands on its edge; `plate_b` is a stew bowl.

  `stand_cloth` and the `awning_*` props are lean-tos fixed to a wall; they float on their own. Find the ground from proportions (eaves ~2.5 m above it); `bodies.py` gives collision boxes, `info.py` mesh sizes.
- Trade goods are centred on their origin: place them with `base` (min z) or `top` (max z, for hanging goods). Fruit heaps go into their basket or bowl with `fruit()` / `basket_of()` in `design.py`; never set a heap's lift or scale by hand. Heaps are open shells with uneven edges: never put one on a flat plate, it hovers. Bowls should look full: use `filled()` (`prop.fill_cavity`), which shapes the heap to the inner wall; `fruit()` / `basket_of()` only scale it and leave gaps. Before replacing an existing prop, compare it with the BRF: food on `roman_palace_table_large_meal_b` sits 5 cm lower there than in `design.py`; keep such differences. Preview low plates from a low angle as well. Many containers have a solid base and a small cavity high up (`roman_palace_plate_1`: floor 0.24 above its base, 0.2 across; `x_amphorae_9`: a cup on a stem), so the bounding box says nothing about where the floor is.
- Period: c. 50-70 AD. Prefer amphorae, sacks, baskets, cloth bolts, dyes, amber, ivory over barrels or medieval goods.

## Props that change with the culture
One placeable prop swaps itself at mission start for a culture variant (example: the weapon stand).
- Build one variant per culture, named `<prop>_<culture>` (`weapon_stand_*`, items per culture in `tools/scene_props/weapons.py`, chosen from what that culture's troops carry).
- In `module_scene_props.py`: the placeable prop (`weapon_stand`, mesh of one variant for the editor), then the variants **in the order of the cultures in `module_factions.py`** (`cultures_begin` ... `cultures_end`), so `variant = spr_<prop>_dacian + culture - cultures_begin`.
- `script_set_weapon_stands` does the `replace_scene_props`: culture of `$g_encountered_party` if it is a center, otherwise the player's culture (`slot_troop_culture` of `trp_player`), otherwise Roman. It runs from `script_change_banners_and_chest` (town, castle, village and most center missions) and `script_remove_siege_objects` (sieges). A mission that calls neither shows the editor variant.
- Item meshes lie along +y with the grip at the origin; shields face +z with their upright axis along x. `place_item()` moves all submeshes of an item together (`rz0`, `rx`, `rz`).

## Workflow
Run from the repository root.
1. **Look:** `python tools/scene_props/look.py <export> <tmp>\a.png village_stand table_trestle_small` (textured, all submeshes). `brfany.py <brf> --grep X` lists meshes with bounding boxes; `counts.py` lists vertex counts.
2. **Design** in `tools/scene_props/design.py` (add to `PROPS`).
3. **No items stuck in each other:** `design.py` prints `OVERLAP a and b` for placed items whose bounding boxes intersect (apple in a cup, jug in a bowl, bolts in a counter). Fix every one before installing. Pieces that belong together get the same `group` (food on its plate, a heap in its bowl, bolts on their counter with the drape, spears in the rack); `setting()`, `basket_of()` and `bolts()` set it. A heap marked `inside` (set by `fruit()` / `basket_of()`) is checked against the real surface of its container: every heap vertex must lie in the open cavity, with nothing of the container above it, or `design.py` reports `x clips through y: n of m vertices`. `fit_heaps()` gets there automatically: `prop.fit_heap()` picks the largest scale and lowest lift at which the heap lies in the cavity and rises at most `ABOVE_RIM` (0.03) over the rim. Bounding boxes are conservative: for tilted or diagonal items, reason about the real shape before grouping them.
4. **Preview:** `python tools/scene_props/design.py <export> <tmp>\props_acan.brf <tmp>\pv [names]` and read the PNGs (views from the open side, front, top, back). Show the user before installing.
5. **Install:** run the same command with `<export>\Resource\props_acan.brf`, then copy that file to `Aut_Caesar_Aut_Nihil\Resource\` (or `sync_assets.py pull` when nothing else is pending).
6. **Module system:** append `("name", 0, "name", "<collision body>", [])` at the end of `module_scene_props.py` (never in the middle: scene files refer to props by index), run `python tools/format_module.py --write module_system/module_scene_props.py` and `python tests/check.py`.
7. The user compiles and places the props in the scene editor.

The preview ignores alpha, so alpha-tested planes (fruit, leaves) look more solid than in game.
