# New culture checklist

New culture `culture_x` (lowercase, e.g. `culture_nasamonian`). **R** = required, **O** = optional or flavour. ⚠ = selected by offset or range.

First check that the people needs its own culture: `docs/cultures_and_languages.md`, section 2 (definition and test) and section 6 (cultures already proposed). If only the language differs, a name list is enough.

Best templates: `culture_garamantian` and `culture_berber`, which are complete. Do not copy `arabian`, `nubian` or `saka`: they miss scene, icon and building branches. `git grep -n fac_culture_garamantian -- module_system` lists every branch to mirror; the culture rename commit `c4f6f72` is a compact touch list.

## 0. Offset and numbering
- Add `("culture_x", "<Name>", 0, 0.9, [], [], 0xRRGGBB),` directly **after the last culture** (`culture_cushitic`) and before `player_faction`. ⚠
- The offset of a culture is its distance from `culture_dacian`. The inventory prints offset and numbered id: offsets 0, 1, 2 are numbered `1`, `2`, `2_1`, from 3 on the number equals the offset. The next culture is offset 20, numbered **`culture_20`**. If the inventory prints another number, cultures were added since: use its number, and the new last culture, everywhere below.
- All later faction ids shift; savegames break.

### Offset-indexed lists (all R ⚠), one entry per culture in culture order
| Entry | File | Position |
|-------|------|----------|
| `culture_20_title_male` | `module_strings.py` | after `culture_19_title_male` |
| `culture_20_title_male_leader` | `module_strings.py` | after `culture_19_title_male_leader` (before the civil war titles) |
| `culture_20_title_female`, `culture_20_title_female_leader` | `module_strings.py` | after the `_19_` entries |
| `culture_x` (character creation description) | `module_strings.py` | after `culture_cushitic` |
| `male_face_culture_x`, `female_face_culture_x` (face code strings) | `module_strings.py` | after the `_cushitic` entries |
| `culture_20_rized` (the culture word used for "Romanized" etc.) | `module_strings.py` | after `culture_19_rized` |
| party template `culture_20_town_watch` | `module_party_templates.py` | after `culture_19_town_watch`, **before** `culture_4_1_town_watch` |
| string `culture_20_town_watch` | `module_strings.py` | at the same position as the template (see cohort names below) |

**Cohort names:** `get_cohort_name_to_s5` uses `str_mercenary_guard + (template - pt_mercenary_guard)` for every template from `pt_mercenary_guard` to `pt_steppe_bandit_lair`: mercenaries, custom retinues, town watches and reinforcement templates. The strings must mirror that template block entry by entry, so add the `culture_20_town_watch` string after `culture_19_town_watch`, before `culture_4_1_town_watch`, exactly like the template. `faction_inventory.py --check` compares both lists.

### Range tests that depend on culture order
| Test | Meaning |
|------|---------|
| `is_between ... fac_culture_dacian, fac_culture_caucasian` | "barbarian" cultures (dacian to germanic): rebellions, holy sites, dialogs |
| `is_between ... fac_culture_roman, cultures_end` | "civilised" (latifundium dialog) |
| `neg|is_between ... fac_culture_dacian, fac_culture_arabian` | village defenders fallback |

An appended culture counts as civilised. For a barbarian culture, add explicit `this_or_next|eq` conditions at those places; never reorder the cultures. Find them with `git grep -n "fac_culture_caucasian\"\|cultures_end" -- module_system`.

## 1. Troops (`module_troops.py`)
Faction field `fac_culture_x` (slaves `fac_commoners`). Keep each troop inside its range:

| Troop | Range (insert before the end anchor) | Need |
|-------|--------------------------------------|------|
| `x_peasant`, tier troops with `_exp`/`_vet` variants | `soldiers_begin` .. `town_walker_1` | R (tiers may reuse another culture) |
| `x_horseman_merc` etc. | mercenary block | O |
| `x_standard_bearer`, `x_hornman` | next to the other standard bearers | O |
| `x_prison_guard`, `x_castle_guard` | guard block | R or reuse |
| `x_looter`, `x_bandit` | `looter` .. `follower_woman` (`bandits_begin/end`) | R in practice |
| `x_follower_woman`, `x_soldier_wife` | follower and wife blocks | O |
| `x_town_walker`, `x_town_walker_female` | `town_walker_1` .. `sarmatian_village_walker` | R |
| `x_village_walker`, `x_village_walker_female` | after `sarmatian_village_walker` (stays first) .. `spy_walker_1` | R |
| `x_deserter`, `x_priest` | deserter / priest blocks | R / O |
| `slave_x`, `slave_female_x` | slave blocks, see slave slots below | O |

- Upgrade lines (`upgrade(troops, ...)` / `upgrade2`) at the end of the file: tier chains, looter → bandit, village woman → follower → soldier wife, slaves.
- Troop names follow the mod's style: singular and plural in the culture's language, e.g. `"Ameggar", "Imeggaren"`. Use `ancient-linguist`.
- A new skin type also touches `module_skins.py`, `header_troops.py` and gender checks; avoid it unless asked (`tf_male_north_african` etc. exist).

## 2. `module_scripts.py`, script `initialize_factions` (R)
Set all of these on `fac_culture_x`. A slot left unset is 0, which is `trp_player`. The inventory `--check --culture x` lists missing ones.
- `slot_faction_tier_1_troop` .. `slot_faction_tier_5_troop`, `slot_faction_deserter_troop`, `slot_faction_guard_troop`, `slot_faction_messenger_troop`, `slot_faction_prison_guard_troop`, `slot_faction_castle_guard_troop`
- `slot_faction_reinforcements_a/b/c` (`pt_kingdom_K_reinforcements_*`)
- walker block: `slot_faction_town_walker_male_troop`, `_female_troop`, `slot_faction_village_walker_male_troop`, `_female_troop`, `slot_faction_town_spy_male_troop` / `_female_troop` (always `trp_spy_walker_1` / `_2`)
- `slot_faction_culture` of every kingdom, minor or bandit faction that uses the culture

## 3. Per-culture branches (R): `--check --culture x` reports missing ones
| Script | Purpose |
|--------|---------|
| `get_improvement_details` (19 chains) | building names/descriptions; also the "settle X people" culture change building |
| `get_improvement_picture` | building pictures |
| `mcc_generate_skill_set` | character creation skills and gear |
| `get_character_name_for_troop` | random names (falls back to Roman) |
| `add_item_depending_on_culture` | clothing of town NPCs |
| `add_lady_items` | ladies' dresses |
| `get_party_full_culture_string` | culture name for subcultures |
| `get_peasant_warrior_for_culture` | peasant militia |
| `get_default_formation` | AI formation |
| `deity_compatibility_with_culture` | religion |
| `get_culture_with_faction_for_music` | one of `mtf_culture_1..6` (no new music group needed) |
| `set_icon_for_walled_center`, `update_party_icon`, `process_village_raids` | map icons (see `centers-and-scenes.md`) |
| `dplmc_appoint_chamberlain`, `_chancellor`, `_constable` (`module_scripts_dplmc.py`) | minister outfits |
| `game_set_scenes_for_towns` (`module_scripts_hardcoded.py`) | **town and castle scenes, no fallback** |

Also in the same style (O): `troop_to_slave_mapping`, `get_cultural_antiparty`, `refill_slave_trader_town`, `get_generic_rumour_string_to_s4`, `refresh_village_defenders`, `update_mercenary_units_of_towns`, `get_volunteer_limits`, `set_town_picture`, `get_background_pic_for_battle`, `cf_can_hire_cohort`, `initialize_custom_troops`, `player_is_lord`, `player_is_king`, `print_culture_word` and `dplmc_init_domestic_policy` (dplmc), the looter → culture mapping in `module_scripts_dplmc.py` (looters and bandits by troop id), menus `arena_duel_fight`, `barracks`, `latifundium`, dialogs `building_details_temple2`, `member_fief_grant_3`.

Town watch and cohort icon troop: in `module_scripts.py` find `(eq, ":party_template", "pt_culture_1_town_watch")` and add a branch for `pt_culture_20_town_watch` and for new reinforcement templates.

### Subcultures (provinces)
`get_party_subculture_string_id` maps provinces to `str_subculture_*`, and `get_unit_according_to_subculture` picks walkers, peasants, villagers and looters by subculture, **overriding** the culture slots. Check the branches of every province the culture occupies; a new province needs a branch in both scripts and a `subculture_*` string.

## 4. Party templates (`module_party_templates.py`)
| Template | Position | Need |
|----------|----------|------|
| `kingdom_K_reinforcements_a/b/c` (K = next free template-set number, e.g. 12) | after `kingdom_11_reinforcements_c`, before `steppe_bandit_lair` | R, plus strings at the same position in the cohort string block |
| `culture_20_town_watch` | see section 0 | R |
| `x_looters` / bandit template | looter block | O |
| `village_x` | village farmers block | O |
| `mercenary_x` | mercenary block (strings must stay aligned) | O |

## 5. Strings
- Building names: `<building>_name_x` / `<building>_description_x` for sewers, mills, looms, smithies, roads, hospital, habour, farming, pasture, trader, firefighters, school, forum, theatre, public_baths, triumphal_arch, barracks, plus `culture_name_x` / `culture_description_x`. Selected by name in `get_improvement_details`; a culture may reuse another suffix (e.g. `_eastern`).
- Names: new file `module_system/strings_character_names/module_names_x.py` with `x_name_01 .. x_name_end` and `x_female_name_01 .. x_female_name_end`; import it at the top of `module_strings.py` and append the list at the end of the file, like `garamantian_names`. Add `male_x_names_begin/end` and `female_x_names_begin/end` to `module_constants.py` and a branch in `get_character_name_for_troop`.
- O: `mercenary_x`, `subculture_x`, rumours, emissary intro.

## 6. Constants (`module_constants.py`)
- `troop_tree_pages`: a page `(0, "@<Name>", 0, ["trp_first_of_each_chain", ...])` next to the culture pages; also extend the Bandits/Followers pages. Max 100 troops per page.
- Armoury and dress ranges (`north_african_armoury_begin` etc.): new items must be inside the intended range.
- Slave slots (only for a new slave type) ⚠: the troop is `trp_slave + (slot - slot_troop_slaves_begin)` and female slots mirror male slots by offset. Adding one renumbers the female block; check the numbers are free.

## 7. Items (`module_items.py`)
Add `fac_culture_x` to the faction list (last element) of the items the culture uses. This drives the custom troop item picker and lords' "proper clothing" checks.

## 8. Scenes and map icons
See `centers-and-scenes.md`: branches in `game_set_scenes_for_towns` (town, castle, village), `set_icon_for_walled_center`, `process_village_raids`, `update_party_icon`.

## 9. Docs
Update `docs/cultures_and_languages.md` (table of cultures, list of missing cultures) and `tools/culture_maps/data.py`, then redraw the maps with `python tools/culture_maps/draw_maps.py`. Also:
`docs/quest_summaries/troop_types/19_troop_class_cultural_summary.md` and `website_content/data/troop_translations.csv`.
