# Centers, scenes and map icons

## Two routes
| | Take over existing centers | New centers |
|---|---|---|
| Party entries, per-center troops | none | new entries + one troop per role (section 2) |
| Ownership | change the faction in existing `give_center_to_faction_aux` lines | add lines |
| Culture | follows the new owner unless a per-center override exists | same |
| Scenes, icons | per-center overrides win over the culture, check them | culture branch or override |
| Economy, trade, province | usually unchanged (check the province) | all must be added |

`faction_inventory.py centers <faction|culture>` lists centers with owner, culture, bound center, position and line.

## 1. Party entries (`module_parties.py`)
```python
("town_54", "Garama", icon_garamantian_town|pf_town, no_menu, pt_none, fac_neutral, 0, ai_bhvr_hold, 0, (-110.41, -146.35), []),
("castle_82", "Gerisa", icon_garamantian_town|pf_castle, no_menu, pt_none, fac_neutral, 0, ai_bhvr_hold, 0, (-105.691, -103.508), []),
("village_264", "Aghrom Nodharif", icon_village_desert|pf_village, no_menu, pt_none, fac_neutral, 0, ai_bhvr_hold, 0, (-125, -151), []),
```
- Fields: id, name, flags (icon + `pf_town`/`pf_castle`/`pf_village`), menu, template, **faction always `fac_neutral`** (ownership is set in `game_start`; commit `9d7b670` reverted the real factions of `6d28b06`), personality, AI behaviour, target, position `(x, y)`, empty list, optional rotation in degrees.
- Copy flags and icon style from a neighbouring entry of the same type. The icon of towns and castles is replaced at game start (section 5).
- The name is the second field. There are no per-center name strings. Use `ancient-linguist` for names attested c. 50–70 AD.
- **Position:** the user gives the coordinates (for example from the in-game position). Never invent them. The point must be on passable land; a port needs water close by. The world map (`map.txt`) does not need editing.

**Order (⚠):** ranges are `towns_begin = p_town_1 .. castles_begin = p_castle_1 .. villages_begin = p_village_1 .. villages_end = p_salt_mine`.
- New town: after the last town, before `castle_1`. New castle: before `village_1`. New village: before `salt_mine`.
- Never append a center at the end of the parties list; it would be outside every range.
- Numbering gaps (`village_116` was removed) are harmless. Use the next number shown by the inventory.
- Minor towns go between `p_baquates_town_1` and `p_hanging_gardens` and keep their minor faction in the faction field.

## 2. Per-center troops (`module_troops.py`, ⚠ selected by offset)
`game_start` assigns `trp_town_1_<role> + town offset`. For each new town add one troop **at the end of each block**, in town order:

| Block | Count must equal | Note |
|-------|------------------|------|
| `town_N_mayor`, `town_N_tavernkeeper`, `town_N_weaponsmith`, `town_N_armorer`, `town_N_merchant`, `town_N_horse_merchant`, `town_N_arena_master`, `town_N_master_craftsman` | towns | craftsmen have fixed faces: generate them with `tools/face_keys.py random --skin man --like culture_<x>` |
| `town_N_seneschal` then `castle_N_seneschal` | towns + castles | walled-center offset. Towns come first, so a new town shifts all castle seneschals: add the town seneschal after the last town seneschal |
| `town_N_slave_trader` then `castle_N_slave_trader` | towns + castles (walled-center offset in `get_slave_merchant_troop`) | like the seneschals: a new town's trader goes after the last town trader, a new castle's after the last castle trader |
| `village_N_elder` | villages | before `merchants_end` |

`faction_inventory.py --check` compares the counts. Fix shortages before adding centers (`pitfalls.md`).

**Clothing:** many of these troops are defined with boots only or no items. `initialize_npc_items` (`module_scripts.py`, game start) dresses them by center culture: town NPCs, village elders and castle slave traders. A culture without a male and a female branch in `add_item_depending_on_culture` leaves them nude.

## 3. Game start (`module_scripts_hardcoded.py`, script `game_start`)
Order inside `game_start`: village binding → government/province → ownership → culture from owner → per-center culture overrides → governors → king's seat → homes → `assign_lords_to_empty_centers` → treaties → `game_set_scenes_for_towns`.
- **Village binding:** `(call_script, "script_give_village_to_center", "p_village_X", "p_town_Y")` (or a castle). An unbound village stays neutral and gets no culture.
- **Ownership:** `(call_script, "script_give_center_to_faction_aux", "p_town_X", "fac_kingdom_N")` for every town and castle; bound villages follow.
- **Market towns** are derived at start as the nearest town of the same faction. A faction without a town has villages without a market and no villager parties.
- **Takeover:** besides the ownership line, check every override for those centers: `slot_center_culture`, province and governor, `slot_troop_home` of the old king, `slot_center_original_faction`, per-center scene and icon overrides. Make sure the old owner keeps a town and that its king's seat and home move with it.
- **Economy for new centers** (`module_scripts.py`): `initialize_trade_routes` (both directions), `initialize_economic_information` (town production; village production keyed by market town), `initialize_government_types` (`slot_center_province`). For a new province: constant in `module_constants.py` (`p_*` near `p_afrc_maur_ting`), raise `p_provinces_end`, add subculture branches (`culture.md`).
- **Ports:** `add_ports_jetty_and_ferry_system` (`slot_town_port` and custom port positions).

## 4. Scenes
Slots: `slot_town_center`, `_castle`, `_prison`, `_walls`, `_tavern`, `_store`, `_arena` for towns. Castles use center (exterior, also the siege scene), castle (hall) and prison. Villages use center only.

`game_set_scenes_for_towns` (`module_scripts_hardcoded.py`) runs in this order:
1. town loop: culture branches, then per-town overrides (`eq, ":town_no", "p_town_X"`)
2. castle loop: culture branches, then per-castle overrides
3. villages: rules by market town, bound center and desert terrain, then per-village overrides, then a culture fallback (Roman by default)

**Towns and castles have no fallback.** A culture without a branch leaves the slots at 0. A new culture needs a branch in both loops, or every one of its centers needs an override.

Scene families at HEAD (`faction_inventory.py scenes` lists all, with `.sco` status):

| Culture | Town | Castle | Village |
|---------|------|--------|---------|
| roman, greek | `town_1_*` | `castle_1_*` | Roman fallback |
| dacian | `town_15_*` | `castle_2_*` | random range |
| sarmatian | `town_22_*` | `castle_3_*` | random range |
| bosporan | `town_bosporan_*` | `castle_bosporan_ex/in/prison` | random range |
| celtic, caledonian | `town_3_*` | `castle_4_*` | random range |
| germanic | `town_4_*` | `castle_5_*` | random range |
| caucasian, parthian, judean, syrian, egyptian | `town_2_*` | `castle_6_*` | various |
| berber | `town_berber_*` | `castle_berber_*` | `village_berber` |
| garamantian | `town_garamantian_*` | `castle_garamantian_*` | `village_garamantian_2` |
| arabian | `town_berber_*` (Zabram: `town_zabram_*`) | `castle_berber_*` (Hegra, Dumatha: `castle_nabatean_*`; Petra: `petra_*`) | `arabian_town_1`, next scene |
| south_semitic | `town_south_arabian_*` (Axum: `town_axum_*`) | `castle_south_arabian_*` | `village_south_semitic_1` / `_2` |
| nubian | `town_medewi_*` | `castle_medewi_*` | `nubian_town_1`, next scene |
| cushitic | `town_garamantian_*` | `castle_garamantian_*` | `nubian_town_1`, next scene |
| saka | **none** | **none** | Roman fallback |

**Empty scenes** (since 2026-12-25): `castle_hibis`, `castle_nabatean`, `town_zabram`, `castle_south_arabian`, `town_south_arabian`, `town_axum`, `town_medewi` and `castle_medewi` have only terrain or a room. Props, entry points and AI meshes are still to be made in the scene editor; remove this note when they are.

Other complete town sets can be reused per center (e.g. `town_7`, `town_26`, `town_34`, `town_germanic_east`); castle sets such as `castle_caledonian`, `castle_parthian`, `castle_africa_roman`. Check them with the `scenes` view.

**New scenes:**
- Entry in `module_scenes.py`: outdoor scenes `sf_generate` with a terrain code and an `outer_terrain_*` mesh; indoor scenes `sf_indoors` with an interior mesh and its `bo_` collision mesh. Copy an existing family's entries and rename them.
- Each needs `SceneObj/scn_<id>.sco` in the export module folder (the source of truth for binary assets, see `AGENTS.md`; copy it into the repository with `python tools/sync_assets.py pull`) (entry points, props, AI mesh), made in the in-game scene editor, or copied from an existing scene with the same terrain code as a starting point. Without it the scene is bare terrain with no entry points.
- Order: village random ranges are index ranges between two scene ids; never insert inside one. A village counts as unassigned if its scene is before `scn_training_ground_ranged_melee_5`, so village scenes must come after it. Add new scenes next to their culture family or at the end.

## 5. Map icons
| Where | Selects |
|-------|---------|
| `set_icon_for_walled_center` (`module_scripts.py`, called in `game_start`) | town and castle icons by culture; some towns are hardcoded by id first. A missing culture prints "Error, missing icon" |
| `process_village_raids` | village icons by culture (default Roman) |
| `update_party_icon` | icons of moving lord parties by faction culture |
| the village icon block in `game_start` | initial village icons |
| party tuple | only minor towns keep it |

| Culture | Town | Castle | Village |
|---------|------|--------|---------|
| dacian | `opidumn_rock_Reduced` | `opidumn_rock1_Reduced` | barbarian |
| celtic, caledonian | `opidumn_wood_br1_Reduced` | `opidumn_wood_br_Reduced` | barbarian |
| sarmatian | `opidumn_wood_dc1_Reduced` | `opidumn_wood_dc_Reduced` | barbarian |
| germanic | `opidumn_wood_gl1_Reduced` | `opidumn_wood_gl_Reduced` | barbarian |
| syrian, egyptian, greek, caucasian, judean, bosporan | `town_greek` | `fort_greek` | greek |
| parthian | `town_persian` | `fort_persian` | greek |
| roman | `town_roman` | `fort_roman` | roman |
| berber | `berber_town` | `desert_fortress` | desert |
| garamantian | `garamantian_town` | `desert_fortress` | desert |

Map icon definitions are in `module_map_icons.py`. A new icon needs its mesh in a loaded `.brf`. Adding one changes icon ids but is otherwise safe if appended.

## 6. Party templates for centers
Shared templates need nothing new: `village_farmers` (contents by subculture), `kingdom_caravan_party`, `kingdom_hero_party`, `patrol_party`, `messenger_party`. Village defenders are chosen by culture in `refresh_village_defenders`; new cultures fall back to a generic template unless a branch is added.
