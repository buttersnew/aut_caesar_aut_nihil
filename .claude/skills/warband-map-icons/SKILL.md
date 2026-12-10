---
name: warband-map-icons
description: Create new world map icons for towns, castles and villages by rearranging parts of existing BRF meshes (houses, walls, towers, pyramids), with harbour variants, burned villages and plain retextured blocks, and assign them by culture in the module system. Use when asked for new or different settlement map icons, culture-specific icons, harbour or port icons, when icons are too small, face the wrong way, stand in water or rivers, show stretched textures, or when the game reports "missing icon".
---

# Map icons from existing mesh parts

New settlement icons are built without OpenBRF or new art: the scripts in `aux_functions/map_icons/` split existing icon meshes into their separate buildings, place copies of them (move, rotate, scale), and write the result into a BRF byte for byte. The icons of this mod are defined in `aux_functions/map_icons/design.py` and live in `Resource/icon_settlements_acan.brf`. Read `aux_functions/map_icons/README.md` for the script list; load the `warband-brf` skill for BRF basics and the export-folder rules.

`<export>` below is the export folder from `module_system/compile_config.ini` (dev branch: the `dev` module). Assets are made there and then copied into the repository (see "Binary Assets" in `AGENTS.md`).

## How an icon reaches the map
1. **Mesh** in a BRF loaded by `module.ini` (`load_mod_resource = icon_settlements_acan`; edit the export folder's and the repository's `module.ini`, the compiler copies neither).
2. **Map icon** in `module_system/module_map_icons.py`: `("arabian_town", mcn_no_shadow, "icon_arabian_town", 0.35, 0)`. The scale turns mesh units into map units.
3. **Party icon**, set at game start by scripts (the icon in `module_parties.py` is only the starting value):

| Centers | Where |
|---------|-------|
| Towns and castles | `script_set_icon_for_walled_center` (module_scripts.py): special towns by party, then by culture; port centers (`slot_town_port`) get harbour icons. Prints "Error, missing icon for X" when no case matches. Called at game start in `module_scripts_hardcoded.py` and again for ports right after `script_add_ports_jetty_and_ferry_system` (ports are not known before). |
| Villages | `script_village_get_icons` (reg0 normal, reg1 burnt, reg2 deserted; harbour icons for ports). Used by `script_process_village_raids` (every 2 game hours) and by the village loop at game start in `module_scripts_hardcoded.py`. |
| Minor faction towns | `script_init_desert_cities` (`party_set_icon`). |
| Icon rotation | Last field of the party in `module_parties.py` (degrees). |

## Facts that matter
- **Axes and rotation:** mesh z is up, x east, y north, like `map.txt` and party positions. The party direction turns the icon counter-clockwise: world bearing = mesh bearing + direction. Build harbours on the mesh's +x side and set the direction to the bearing of the water.
- **Size:** map size = mesh size x scale. This mod uses towns 0.35, castles 0.32, villages 0.30 for the new icons (Roman and Greek towns are 0.35). An icon with the same footprint as an old one still looks small when it packs more buildings, so compare the size of single houses, not only the footprint (`sizes.py`).
- **One material per mesh:** parts can be combined only when they share material and vertex format. Desert pieces (`icon_arab`, `icon_nubia`, `icon_berber_town`, `icon_desert_fortress`, `icon_garama`, `icon_village_desert`) use `steppe_fake_houses`; Roman and Greek pieces use `greektownmat`. `compose.py` refuses mixtures.
- **Part numbers** are the connected parts sorted by triangle count, as numbered on the `render.py` contact sheet. Roman meshes split into many small pieces (a temple is 10 columns + roof + pediment); group touching pieces before moving them.
- **Rotated parts:** most houses are slightly rotated in their source mesh. Scale them uniformly or only in height (`tall()`); stretching them in x or y shears them. For stretched blocks use `box()` (axis-aligned `icon_berber_town` part 13). The large pyramid `icon_nubia` part 2 is rotated 45 degrees; use part 3 for all pyramids. Nubian pyramids look right at a height of about 1.1-1.2 x the base; twice the base looked too pointy.
- **Stretched textures:** a stretched house shows stretched windows, doors and stone bases. `box()` therefore maps its faces onto plain areas of `steppe_fake_houses.dds` (`PLASTER`, `STONE`, roof tile on top). View the texture with `dds.py` (`--uv` draws where meshes sample it) to find plain areas for other materials. BRF texture coordinates count v from the bottom of the image.
- **Burned villages** are the same mesh with vertex colour `0x424242` (how the existing burned icons work); `design.py` makes them for every village.
- **Water:** `map.txt` terrain type 0 is sea, 8 is river. Red Sea shores are 1.0-1.5 map units from the ports and only 0.07-0.25 lower than the town ground. Harbour tops therefore stay near ground level (quay +0.06, mole -0.12 mesh units) and reach deep down (z -3) so they never float; deeper tops end up under water or buried, and the harbour is invisible. The mole must reach the shore: length in map units = mesh length x scale.
- **Check every icon against water, not only harbours:** a large icon can reach a river. Medewi's pyramids first stood in the Nile 0.9 map units west of the town; `mapinfo.py` shows water in every direction, then set the party direction so the dry side gets the large features.
- **New icons in module_parties.py:** the compiler resolves `icon_*` from `IDs/ID_map_icons.py` of the previous compile, so a new icon used in `module_parties.py` fails the first compile with a NameError. Set new icons by script at game start instead (or compile once with the old icon).
- **Savegames:** adding map icons before existing entries moves their indices; `tests/check.py` reports it. Changes to icons, scales and directions show only in a new game.

## Workflow
Run from the repository root; `M = aux_functions\map_icons`.

1. **Look at the parts:** `python M\render.py <export>\Resource\icon_settlements.brf parts.png icon_berber_town icon_nubia` and read the PNG. `python M\brfmesh.py <brf>` lists meshes with material and part count.
2. **Find the site:** `python M\mapinfo.py <export>\map.txt <x> <y>` with the party positions from `module_parties.py`: ground height, shore distance and bearing, sea and river distance per 30 degrees. For harbours also note which centers are ports (`slot_town_port` in `script_add_ports_jetty_and_ferry_system`).
3. **Design** in `M\design.py`: helpers `p()` (a part at a position), `tall()`, `tower()`, `wall()`, `box()`, `stela()`, `pyramid()`, `harbour()`. Give each culture its own character (layout, height, walls, special features) and fit it to the period (c. 50-70 AD). Use a new mesh name that no loaded BRF uses (`brf_tool.py find`).
4. **Preview:** `python M\design.py <export>\Resource\icon_settlements.brf <tmp>\out.brf <tmp>\preview.png <export>\Textures\steppe_fake_houses.dds` (textured contact sheet; harbours drawn with a sea plane), or `python M\preview.py <tmp>\pv.png --tex <dds> <tmp>\out.brf -- <mesh>...` for single meshes. Show the user the preview before installing.
5. **Install:** copy the BRF to `<export>\Resource\icon_settlements_acan.brf` (only that file is generated; never overwrite other BRFs), then copy it into `Aut_Caesar_Aut_Nihil\Resource\`. `sync_assets.py pull` would also copy unrelated pending edits of the user, so copy single files when the user has such edits (`sync_assets.py status`).
6. **Module system:** add map icons with a scale, extend the scripts in the table above (harbour by `slot_town_port`), set party directions, then `python aux_functions/format_module.py --write <files>` and `python tests/check.py` (load `warband-testing`).
7. **In game:** the user compiles twice (new map icons change IDs) and starts a new game. Ask for a screenshot when something looks wrong: compare it with the textured preview, which uses the same texture and lighting-independent colours.

## Typical complaints
| Complaint | Cause and fix |
|-----------|---------------|
| Icons smaller than others | Scale too low for the house size; raise the scale and shorten harbour moles accordingly. |
| Feature in water or river | Wrong party direction or icon too large; `mapinfo.py`, then direction or layout. |
| Harbour missing | Pieces under water or buried (tops too low), mole too short, or the icon was not set at game start (village loop, port re-run). |
| Stretched windows on walls | Built from a stretched house; use `box()` with a plain texture area. |
| "Error, missing icon for X" | No case for the center's culture in `script_set_icon_for_walled_center`. |
