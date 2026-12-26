# Minor faction and bandit faction checklists

⚠ = selected by offset or range. Templates: Nasamones/Baquates (minor) and Autololes (bandits), commit `6d28b06`, with fixes in `bb53d4b`, `9d7b670`, `b70dde0` (`git log --oneline -S autololes -- module_system`).

## Order-sensitive ranges
| Range | Rule |
|-------|------|
| bandit factions: hardcoded `is_between ... "fac_roman_rebells", "fac_nasamones"` (`module_simple_triggers.py`) | new bandit faction after `autololes`, before `nasamones` |
| `minor_kingdoms_begin/end` = `fac_nasamones` .. `fac_minor_kingdoms_end` | new minor faction after the last one (`dahae`) |
| minor arms: `mesh_pic_arms_nasamones + (faction - minor_kingdoms_begin)` (`module_tableau_materials.py`) | `pic_arms_<faction id>` after the last minor arms mesh; mesh names follow the faction ids and order |
| minor descriptions: `str_minor_faction_description_nasamones + offset` (`module_scripts_hardcoded.py`) | `minor_faction_description_<name>` after the last one |
| `minor_kings_begin/end` = `trp_slavic_king` .. `trp_baquates_queen` | king before `baquates_queen` |
| `minor_queens_begin/end` = `trp_baquates_queen` .. `trp_arabian_richmerchant` | queen/princess before `arabian_richmerchant`; kings and queens stay contiguous |
| `minor_towns_begin/end` = `p_baquates_town_1` .. `p_hanging_gardens` | town before `hanging_gardens` |
| minor town scenes `scn_baquates_town_1` .. `scn_slavemarket` (`module_dialogs.py`) | scene before `slavemarket` |
| spawn points .. `p_spawn_points_end` | before `spawn_points_end` |
| `bandit_party_templates` = `pt_steppe_bandits` .. `pt_deserters` | raider template inside |
| lairs `pt_steppe_bandit_lair` .. `pt_bandit_lair_templates_end`; some checks stop at `pt_looter_lair` | lair before `looter_lair` |
| `bandit_leaders` = `trp_bandit_autololes_leader` .. `trp_senator_trump` | leader inside |
| slave traders .. `trp_slave_trader_bandit + 1` | before `slave_trader_bandit` |

`faction_inventory.py --check` verifies the minor arms and descriptions counts.

## A. Minor faction
A minor faction has one town, a ruler (optionally queen/princess), its own or borrowed troops, and usually raiders. It is not a kingdom: no lords, no wars in the diplomacy system, no `kingdom_N` strings.

### Entries
- [ ] Faction in `module_factions.py` after the last minor faction. Relations like the others: `merchants`, `outlaws`, `judean_rebels`, `roman_rebells`, `deserters`, plus rivals (e.g. `("kingdom_29", -0.5)`).
- [ ] King (and queen/princess) troops in the ranges above.
- [ ] Own soldiers if any (see other minor troops such as the irish or georgian ones); walkers, merchants and tavern keeper can be reused from the culture.
- [ ] Town in `module_parties.py` with the minor faction in the faction field and its own icon.
- [ ] Town scene in `module_scenes.py` (before `slavemarket`) with a `.sco`, or reuse a scene id.
- [ ] Garrison/raider template in `module_party_templates.py`.
- [ ] `pic_arms_<name>` mesh and `minor_faction_description_<name>` string, both in faction order.

### Setup: script `init_desert_cities` (`module_scripts.py`)
It is only called from `game_start`, so old savegames never get it. Add the faction's entries in each block, following the existing ones:
- [ ] `slot_faction_leader`, ruler ages, spouse/parent slots, `party_add_leader` / `party_add_members`
- [ ] town slots: province, prosperity, barracks, capital money (`slot_center_capital` is money, not a capital), scene, lord
- [ ] economy slots and `slot_center_culture`
- [ ] `slot_faction_reinforcements_a`, tier 1–3, walker, messenger, prison guard, castle guard troops
- [ ] `slot_faction_culture` (also enables formations)
- [ ] garrison `party_add_template`

### Branches to extend by hand
| Where | What |
|-------|------|
| `cf_can_hire_cohort` | which mercenary cohorts the town sells |
| `troop_to_slave_mapping` | slave type |
| `mcc_generate_skill_set` | starting relation by player culture (O) |
| menus `attack_desert_town`, `desert_town` | background picture |
| queen/princess visitor special cases in the desert town menu | if the faction has them |
| palace diplomat (some factions only) | O |
| elephant hunt dialog (desert towns) | O |

Generic minor king and queen dialogs work through the ranges. Many other places use the ranges and adapt automatically; search `minor_kingdoms_begin`, `minor_kings_begin`, `minor_towns_begin` to review them.

### If it sends raiders
- [ ] `spawn_bandits`: one block with `spt_minor_faction_raiders`, plus the lair-spawn flag list after it
- [ ] lair type and spawn point slots in `game_start`
- [ ] raider slot window in `module_constants.py` (`s_<name>_parties_begin/end` after `s_saka_parties_end`, 5 slots; these are slot indices, not parties). Move `p_port_centers_begin` to the new end, add a branch in `store_party`, and check the loops over these windows
- [ ] `bandits_go_to_lairs` exclusions, `update_party_icon`, `get_background_pic_for_battle`
- [ ] nomad faction by province and raider village targets (`module_simple_triggers.py`)
- [ ] greeting dialogs `[party_tpl|pt_<raiders>, "start", ...]` leading into the shared talk state (see the Nasamones/Baquates greetings)

## B. Bandit / rebel faction
### Entries
- [ ] Faction after `autololes`, before `nasamones` (`##minor factions begin`). ⚠
- [ ] Relations: add `("<bandit>", -0.2)` (or similar) to `outlaws`, `player_supporters_faction` and **every** `kingdom_N` entry, or put the relations on the bandit faction itself (the compiler mirrors them and reports conflicting values).
- [ ] Troops, if new, inside `bandits_begin/end` (`trp_looter` .. `trp_follower_woman`); optional leader in `bandit_leaders`; optional slave trader.
- [ ] Raider template inside `bandit_party_templates`; lair template before `looter_lair`.
- [ ] Spawn point(s) in `module_parties.py` before `spawn_points_end`; counts in `module_constants.py` next to the other spawn point counts.

### Wiring
- [ ] `slot_faction_culture` in `initialize_factions` (Autololes lack it; do not copy that)
- [ ] lair type and spawn point slots in `game_start`
- [ ] `spawn_bandits` block and the lair visibility flags
- [ ] `update_party_icon`, `get_background_pic_for_battle`, `get_default_formation`, `get_culture_with_faction_for_music`, `troop_to_slave_mapping`, `get_slave_merchant_troop`
- [ ] lair helpers `get_bandit_lair_reinforcement_troop`, `get_bandit_lair_scene`, `get_bandit_lair_troop`, `setup_bandit_lair_common_visitors`, `get_bandit_leader` (menus and mission templates call these, so no per-faction menu code is needed)
- [ ] encounter dialogs `[party_tpl|pt_<raiders>, "start", ...]` and the `destroy_bandit_lair` quest text
- [ ] looter/bandit troop → culture mapping in `module_scripts_dplmc.py` (by troop id)

Generic bandit and bandit leader dialogs work through the ranges.
