# Major kingdom checklist

New kingdom `kingdom_N` (N = the next number, shown by the inventory). **R** = required, **S** = required if it owns new centers, **O** = optional. ⚠ = selected by offset or range: a missing or misordered entry breaks silently.

Template: kingdoms 28 (Gaetuli) and 29 (Garamantes). Search `kingdom_29` / `trp_kingdom_29_lord` / `knight_29_` and add a matching entry after each hit.

## 0. Capacity (check first)
`faction_inventory.py` prints `CAPACITY` lines. At HEAD the mod holds exactly 29 kingdoms:
- Per-faction slot ranges in `module_constants.py` (`slot_faction_truce_days_with_factions_begin = 70`, provocation `100`, war damage `130`, sum advice `160`, neighbors `190`, then `slot_faction_has_nor_titles = 221`) hold 30 entries each: `player_supporters_faction` + `kingdom_1..29`. A 30th kingdom makes the ranges overlap silently.
- Presentation `select_kingdom` loops `1, 30` (three places), so kingdom 30 cannot be chosen at start.

To make room: move the five ranges to a free block (check every `slot_faction_*` number in `module_constants.py` first; the highest in use is about 277) with enough room for future kingdoms, for example 40 each. Keep them below 400, because `player_is_king` copies faction slots `0..400`, or raise that loop too. Raise the `select_kingdom` limits. Do this in its own commit; it breaks savegames.

## 1. `module_factions.py` (R ⚠)
- Add `("kingdom_N", "<Name>", 0, 0.9, [<relations>], [], 0xRRGGBB),` directly before `("kingdoms_end", ...)`.
- Copy the relation list of a neighbouring kingdom. It must contain every bandit faction (`roman_rebells`, `picton`, `outlaws`, `deserters`, `judean_rebels`, `forest_bandits`, `illyrian_bandits`, `arabian_bandits`, `alans`, `furor_teutonicus`, `egypt`, `autololes`). The compiler mirrors relations, so a relation set on either side counts.
- `default_kingdom_relations` at the top of the file is unused; editing it changes nothing.
- O: hostility from minor factions (`("kingdom_N", -0.5)` on e.g. `nasamones`).

## 2. `module_troops.py`
| Troop | Position | Pattern | Need |
|-------|----------|---------|------|
| King `kingdom_N_lord` | after the last `kingdom_*_lord`, before `knight_1_1` (`kings_begin..kings_end`) | `["kingdom_29_lord", "Akhamuk", "Akhamuk", tf_hero, no_scene, reserved, fac_kingdom_29, [...]]` | R |
| Lords `knight_N_M` | after the last `knight_*` of the newest kingdom, **before `legatus_1`** (`lords_begin..lords_end`) ⚠ | `["knight_29_1", "Garamantian Lord", "<name>", tf_hero, no_scene, reserved, fac_kingdom_29, ...]` | R |
| Ladies `kingdom_N_lady_M` | after the last `kingdom_*_lady_*`, **before `gwenhwyfar`** (`kingdom_ladies_begin..end`) ⚠ | `["kingdom_29_lady_1", "Garamantian Lady", "<name>", tf_hero|tf_female|tf_unmoveable_in_party_window, 0, reserved, fac_kingdom_29, [...]]` | R in practice |

- The faction field decides membership, not the number in the id: old `knight_2_*` to `knight_4_*` serve several kingdoms.
- Some random-age loops use named ranges such as `knight_6_9 → knight_2_6`. Never insert inside another kingdom's block.
- The leader does not have to be `kingdom_N_lord`: Brigantes (`kingdom_10`) is led by `trp_kingdom_2_lady_20`.
- Equipment: copy the inventory list of lords of the same culture (`ancient-linguist` for names; equipment from the culture's item lists at the top of `module_troops.py`).
- Faces: one face key per hero, generated with `python aux_functions/face_keys.py random --skin <man|woman|man_north_african|...> --like culture_<x> --age <0-63>`. `--like` samples face texture and hair color from existing heroes of that culture. The skin must match the troop flags (`tf_female` → `woman`, `tf_male_north_african` → `man_north_african`, plain `tf_hero` → `man`). Age 0–63 is the face's look, not years; kings are usually 35–55, young lords and ladies 0–15. Check with `face_keys.py decode <code> --skin <skin>`.

## 3. `module_scripts.py`
| Script | What to add | Need |
|--------|-------------|------|
| `initialize_aristocracy` | `slot_troop_age` for the king, lords and ladies; families: `slot_troop_spouse` both ways, daughters `slot_troop_father`/`slot_troop_mother` (or `slot_troop_guardian`) | R |
| `initialize_factions` | `(faction_set_slot, "fac_kingdom_N", slot_faction_culture, "fac_culture_X")`, `slot_faction_leader`, `(troop_set_slot, "trp_kingdom_N_lord", slot_troop_renown, 300)` (300–400) | R |
| `initialize_factions`, banner block | `(faction_set_slot, "fac_kingdom_N", slot_faction_banner, "mesh_banner_NN")` with a banner not used by another kingdom | R |
| `initialize_faction_troop_types` | troops and reinforcements are copied from the culture; override only if this kingdom differs (as kingdoms 5, 13, 19, 21, 22 do) | O |
| `player_is_king` | `eq, ":king", "trp_kingdom_N_lord"` branch for player and civilian equipment | R if playable |
| `initialize_trade_routes`, `initialize_economic_information`, `initialize_government_types` | routes both ways, production, `slot_center_province` | S |

Kingdoms are feudal by default; an imperial one needs `slot_faction_government_type`.

## 4. `module_scripts_hardcoded.py`, script `game_start`
| What | Pattern | Need |
|------|---------|------|
| Village binding | `(call_script, "script_give_village_to_center", "p_village_X", "p_town_Y")` | S |
| Ownership | `(call_script, "script_give_center_to_faction_aux", "p_town_X", "fac_kingdom_N")` for every town and castle; villages follow their bound center | R |
| Culture override (only if a center's culture differs from the owner's) | `(party_set_slot, "p_X", slot_center_culture, "fac_culture_Y")` | O |
| King's seat | `(call_script, "script_give_center_to_lord2", "p_town_X", "trp_kingdom_N_lord", 0)` | R |
| Home | `(troop_set_slot, "trp_kingdom_N_lord", slot_troop_home, "p_town_X")` | R |
| Treaties | e.g. `(call_script, "script_dplmc_start_trade_between_kingdoms", "fac_kingdom_N", "fac_kingdom_7", 0)`; also non-aggression and tribute in the same block | O |
| Adjective | `(faction_set_slot, "fac_kingdom_N", slot_faction_adjective, "str_kingdom_N_adjective")` | R |
| Inactive start | see how kingdoms 17, 18, 19, 24–27 start without centers | O |

Set up automatically: lords' culture from the faction, fiefs for remaining centers (`assign_lords_to_empty_centers`), lords' homes, titles from the culture, love interests.

## 5. Strings and meshes (R ⚠, all in faction order)
| Entry | File | Position | Looked up as |
|-------|------|----------|--------------|
| `("kingdom_N_adjective", "Garamantian")` | `module_strings.py` | after `kingdom_{N-1}_adjective` | `str_kingdom_1_adjective + offset` |
| `("kingdom_N_description", "... ^^Difficulty: Hard")` | `module_strings.py` | after `kingdom_{N-1}_description` | `str_kingdom_1_description + offset` (start screen) |
| `("pic_arms_<name>", 0, "pic_arms_<name>", 0, 0, 0, 0, 0, 0, 1, 1, 1)` | `module_meshes.py` | after `pic_arms_garamantes` (the last of the `#large factions` block) | `mesh_pic_arms_swadian + offset`, `mesh_pic_recruits + offset` |

- The arms mesh needs the texture/material in a loaded `.brf`. Ask the user whether the art exists. If not, reuse an existing arms resource name as a placeholder and tell them.
- The description follows the existing style: geography, people, the ruler with name and age, the situation in c. 68 AD, then `^^Difficulty: X`.

## 6. Culture-level parts (only if the culture is new or not yet used by a kingdom)
Reinforcement templates `kingdom_K_reinforcements_a/b/c` and their strings, the town watch, troop tree page and so on: see `culture.md`. The `K` in the template names is a template-set number, not the faction number (Garamantes use `kingdom_11_reinforcements_*`).

## 7. No change needed
No dialog, menu, trigger or mission template mentions kingdoms 28 or 29. Special cases exist only for Rome (7), the civil war parties (24–27) and the revolts (17, 18, 19). If the new kingdom is a rebellion or starts late, review those special cases in `diplomacy_start_war_between_kingdoms`, `player_is_lord` / `player_is_king` and the revolt triggers in `module_simple_triggers.py`.
