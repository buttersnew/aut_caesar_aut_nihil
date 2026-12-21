# Troops used as arrays and storage

Warband has no arrays or global data structures. The module system therefore uses **troops** as
containers: a troop has an unlimited number of slots (`troop_set_slot` / `troop_get_slot`), gold and an
item inventory. This file maps every troop that code uses this way, what it holds, and who writes it.

Before using one of these troops for something new, check this list:

- **Temporary** arrays are only valid inside one script call, one presentation or one menu sequence.
  Anything else can overwrite them as soon as control leaves your code.
- **Permanent** stores live in the savegame. Never use them as scratch space.
- Some arrays sit on **range marker troops** (`*_end`) or on **real characters**. Their slot numbers
  overlap the normal `slot_troop_*` constants, so a script that loops over a troop range and
  writes `slot_troop_*` (for example `initialize_banner_info`, `troop_set_title_according_to_faction`)
  can destroy the data. These are listed separately below.

Line numbers refer to `module_system/module_troops.py` at the time of writing.

---

## 1. Dedicated temporary arrays

Free scratch space. Fill them and read them back in the same piece of code; do not expect them to keep
their contents between frames, menus or triggers.

| Troop | Line | Used by | Notes |
|-------|------|---------|-------|
| `trp_temp_array_a` | 6895 | Most presentations (fief selection, legion management, household, barracks, diplomacy preferences, item selection, world map...), `form_infantry`, `troop_tree_*`, several adventure menus and cutscenes | General purpose. Typical layout: option index → object id / overlay id. |
| `trp_temp_array_b` | 6896 | Same presentations as `a`, plus `change_color`, `adv_diplomacy_preferences`, `troop_detail_inventory*`, cohort presentations, slave trade dialogs | Second column of the same tables. Passed to `script_shuffle_troop_slots`. |
| `trp_temp_array_c` | 6897 | `troop_detail_inventory`, `search_fiefs_tmp` / `search_lords_tmp` (result list in slot 0..n), `process_alarms`, `check_chariots_crashed`, `the_final_speech`, `total_victory`, `simple_encounter` | Third column. `search_*_tmp` returns its result count in slot 0. |

`a`, `b` and `c` are adjacent troops. Some code loops over them as a range
(`try_for_range, ":cur_array", "trp_temp_array_a", ":arrays_end"` with `:arrays_end = trp_temp_array_c + 1`),
so do not insert troops between them.

### Olympic games and races

| Troop | Line | Holds |
|-------|------|-------|
| `trp_temp_array_olympia_a` | 6902 | Competitors / results of the current race or contest (`horse_racing` mission, `competition_*` menus, `olympia_over`) |
| `trp_temp_array_olympia_b` | 6903 | Opponent table, slots 0..8 reset per contest; race dialogs and `chariot_race` / `horse_race` menus |
| `trp_temp_array_olympia_c` | 6904 | Remaining participant list of the current discipline (`competition_*`, `get_random_winer`, `olympia_remainging_opponents`) |
| `trp_olympia_participants` | 6905 | Full participant list built by `script_fill_participants_list`; slot 0 is read as the winner |

Warning: `temp_array_olympia_a/b/c` are also borrowed outside the games by the
`custom_troop_weapon_selection`, `world_map` and `character_report` presentations. Do not open those while
a contest is in progress if you change either side.

### Other short-lived lists

| Troop | Line | Holds | Code |
|-------|------|-------|------|
| `trp_tournament_participants` | 1033 | Tournament participant list, slot 0 = winner | `fill_tournament_participants_troop`, `sort_tournament_participant_troops`, `get_random_tournament_participant`, `arena_duel_fight` (vanilla) |
| `trp_stack_selection_amounts` | 6908 | Slot 0 = number of entries, slot 1 = number of fit men, then amount per party stack | Training ground (`write_fit_party_members_to_stack_selection` and friends) |
| `trp_stack_selection_ids` | 6909 | Troop id per stack (parallel to the amounts) | Training ground, `dplmc_autoloot_upgrade_management`, `create_wpn_slot_overlay` |
| `trp_tutorial_chest_1` | 6865 | List of candidate centers, then a random pick | `cf_get_random_town_of_culture`, `cf_get_random_village_of_culture` (comment: "abuse trp_tutorial_chest_1 as temp array") |
| `trp_zendar_chest` | 6864 | Overlay id per action / decree / building in the center management screen; cleared (slots 0..499) by menu `center_manage_2` | `center_management` presentation |
| `trp_heroes_end` | 5768 | Score of the currently equipped item per `dplmc_slot_upgrade_wpn_*` slot while auto-looting | `dplmc_auto_loot_troop` in `module_scripts_dplmc.py` |
| `trp_temp_troop` | 1024 | Inventory used as loot/merchandise pool (loot screens, hunting, plunder, tournament prize, cattle), lady list in slots (`:entry`), custom banner tableau | Many menus; always `troop_clear_inventory` first. Hardwired vanilla troop, order must not change. |

---

## 2. Permanent data stores (saved with the game)

| Troop | Line | Holds | Main code |
|-------|------|-------|-----------|
| `trp_global_variables` | 6968 | **Global variables in slots.** The `g_*` constants in `module_constants.py` (comment "new way to define global variables: use slots of trp_global_variables") are slot numbers: `g_is_dev`=0, famous battles 1..8, event flags 10..39, statistics 50..60, `g_global_player_office`=61 ... up to `g_right_to_rule_notice_day`=87. Add new ones at the end of that list. | Everywhere (`simple_triggers`, dialogs, menus, presentations) |
| `trp_province_array` | 6899 | Province and legion government. Layout from `module_constants.py`: slot `p_*` (1..61) = governor of that province; `slot_province_senatorial_begin`+p (100+) = senatorial flag / remaining term; `slot_legion_home_begin` 200..214 = home center of each legion; `slot_legion_commanders_begin` 215..229 = legion commander; `slot_aux_commander_begin` 250..269 = auxiliary cohort commander; `slot_aux_legion_begin` 300+ = auxiliary assignment. Slots 0..229 are reset to -1 at start. | `initialize_government_types`, `start_year_of_four`, `activate_main_story_civil_war`, `cf_can_hire_cohort`, legion and province presentations |
| `trp_banner_background_color_array` | 6915 | Background colour per banner, indexed by `banner_scene_prop - banner_scene_props_begin` (0..~146). Written with `slot_troop_*` names as plain numbers. | `initialize_banner_info`, `change_color` |
| `trp_log_array_entry_type` | 6946 | Player history log, indexed by log entry number (`$num_log_entries`): entry type | `add_log_entry` (vanilla), gossip and quarrel dialogs |
| `trp_log_array_entry_time` | 6947 | … time of the entry | same |
| `trp_log_array_actor` | 6948 | … actor troop | same |
| `trp_log_array_center_object` | 6949 | … center object | same |
| `trp_log_array_center_object_lord` | 6950 | … lord of that center | same |
| `trp_log_array_center_object_faction` | 6951 | … faction of that center | same |
| `trp_log_array_troop_object` | 6952 | … troop object | same |
| `trp_log_array_troop_object_faction` | 6953 | … faction of the troop object | same |
| `trp_log_array_faction_object` | 6954 | … faction object | same |
| `trp_notification_menu_types` | 6911 | Queue of pending notification menus (slot 0 = next) | `add_notification_menu`, simple trigger that shows them (vanilla) |
| `trp_notification_menu_var1` / `_var2` | 6912 / 6913 | Parameters of the queued notifications, parallel to the types | same |
| `trp_random_town_sequence` | 1032 | Slots: random center sequence (vanilla, `cf_troop_get_random_leaded_town_or_village_except_center`). Inventory and gold: the player's belongings stored while in disguise. | `game_start`, `dplmc_choose_disguise`, `dplmc_remove_disguise` |
| `trp_player_camp_chest_end` | 7468 | Documented layout in `module_constants.py`: slots `s_*_parties_begin..end` (1 .. `p_port_centers_begin-1`) = raider parties of the minor factions; `p_port_centers_begin..end` (50 slots) = port centers. "Nothing else may write troop slots on this troop." | `store_party`, `add_ports_jetty_and_ferry_system`, `get_closest_port`, `cf_is_port_party` |
| `trp_array_villa_feast` | 7550 | Villa feast: slots 1..5 guests, 6 food, 7 entertainment/music, 8 dancers, 9 timer | `villa_feast`, feast dialogs, `conspiracy*` |
| `trp_senator_dummy` | 8017 | The senate: `slot_senate_next_meeting`=18, `slot_senate_support`=19 (player's senate support), `slot_senate_topic`=20, `slot_senate_topic_opinion`=21, `slot_senate_backup1..4`=22..25. Also spawned as the "Speaker" in senate scenes. | Senate menus, `change_senate_support`, `cf_menu_condition_senate` |
| `trp_organiser` | 7541 | Olympic games progress: `won_horse`..`won_throwing_2` 30..37, `current_opponent_1`=38, `rest_olympia`=39, `olympia_progress`=40, `olympia_auto_menu`=41, `olympia_easter_egg`=42. Also the visible organiser NPC. | `olympic_games_opening`, `competition_*`, olympia missions |
| `trp_players_legion`, `trp_players_infantry`, `trp_players_cavalry`, `trp_players_skirmisher`, `trp_players_aux_inf`, `trp_players_aux_cav` | 7753..7764 | Slot 1 = this custom troop page is unlocked; `trp_players_legion` also holds the legion name and `slot_troop_banner_scene_prop` | Barracks menus and presentations |

### Inventory and gold stores

These keep items or money, not slot values.

| Troop | Line | Holds |
|-------|------|-------|
| `trp_household_possessions` | 6892 | The player's household treasury (gold) and stored goods; minister gifts, sacrifices, census, treasury dialogs |
| `trp_household_villa` | 7548 | Villa storage (loot screen) and rent gold. Slots: `slot_troop_spouse` = villa interior scene; `slot_troop_father` = bath construction (negative finish day while building, 1 when built) |
| `trp_follower_party_mules` | 8010 | Inventory of the follower party (mules): food and goods |
| `trp_pseudo_troop_end` | 8007 | The player's second (civilian) outfit; `player_is_king` / `player_is_lord` fill it with a culture-appropriate outfit |
| `trp_player_camp_chest_1..3` | 7465..7467 | Camp chest inventories (range `pcamp_chests_begin`..`pcamp_chests_end`) |
| `trp_commander_barracks` | 7748 | Copy of an inventory shown in the barracks |
| `trp_find_item_cheat` | 1031 | Cheat menu item finder |
| `trp_alexandrian_library` | 8116 | Books donated to the library |
| `trp_custom_*_equip` | 7776..7995 | Equipment pool allowed for each custom troop (filled with `troop_add_item`) |
| `trp_argentarius` | 8135 | Bank: gold = player deposits; `slot_troop_wealth` = loan amount, `slot_troop_leaded_party` = loan time, `slot_troop_prisoner_of_party` = reinvest flag |
| `trp_bonus_chest_*`, `trp_zendar_chest`, `trp_tutorial_chest_*` | 6864..6890 | Scene chests (their slots are also borrowed, see above) |
| `trp_inventory_backup` | 8001 | Defined but currently not used by any code |

---

## 3. Arrays on range markers and real characters (watch out)

These troops have another purpose, and code stores unrelated data in their slots, often under
`slot_troop_*` names that mean something else. Any generic loop that touches those slots breaks them.

| Troop | What it really is | Borrowed slots |
|-------|-------------------|----------------|
| `trp_custom_troops_end` (7999) | End marker of the custom troops | Coin-flip winnings of the day: `slot_troop_mother` = tavern goers, soldiers and camp; `slot_troop_spouse` = tavern keeper; `slot_troop_father` = inn keeper. Reset by a simple trigger; below -2999 the opponent refuses to play. |
| `trp_heroes_end` (5768) | End marker of the kingdom ladies (`kingdom_ladies_end`) | Item scores during auto-loot (see section 1). `troop_set_title_according_to_faction` refuses to rename it because "this is used to store custom titles". |
| `trp_mercenaries_end` (1531) | End marker of the mercenary troops | Group colours in the `change_color` presentation (`recolor_groups`), indexed by `$temp`. Currently write-only; the reading line is commented out. |
| `trp_tutorial_chest_1`, `trp_zendar_chest` | Scene chests | Temporary arrays (section 1) |
| `trp_avaritia` (6975) | Story character | Quest progress in `slot_troop_spouse`, `slot_troop_father`, `slot_troop_lover`, `slot_troop_mother` (values 1..5, -1) |
| `trp_diplomat_india` (7459) | Diplomat NPC | India trade route state: `slot_special_event_1/2`, `slot_india_*` (mission in progress, compass, sea caravan expanded, event shown) |
| `trp_plinius_elder` (8243) | Character | Silk expedition state: `slot_expedition_*` |
| `trp_director_akademia` (8112) | Character | Philosophy lessons: `slot_troop_spouse`, `slot_troop_cur_center`, `slot_troop_banner_scene_prop`, `slot_troop_wealth` used as flags and counters |
| `trp_witch`, `trp_groupie`, `trp_pythia`, `trp_diggus` | Characters | One-off event flags in `slot_troop_wealth`, `slot_troop_mother`, `slot_lady_last_suitor`, `slot_troop_bachus` |
| `trp_hired_assassin`, `trp_belligerent_drunk` | Tavern encounter troops | `slot_troop_cur_center` = the town they are currently in (vanilla) |
| `trp_player` | The player | Besides normal troop slots also global player data: `slot_player_embezzeled_founds`, `slot_player_battle_event`, `slot_player_office`, `slot_player_takes_money_from_treasury` |

The character list above is not exhaustive: many quest characters keep their quest state in their own
slots. It covers the cases where the slot name does not match its meaning.

---

## Adding a new array

1. Prefer an unused troop or the standard temporary arrays over a new dedicated troop, but check slot usage first.
2. Need only a few global values? Add a `g_*` constant at the end of the `trp_global_variables` list in
   `module_constants.py`.
3. For scratch data inside one script or presentation, use `trp_temp_array_a/b/c`, and make sure no
   script you call in between uses the same troop.
4. Add the new troop to this file.
