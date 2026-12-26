# Warband `.sav` binary format (game version 1174 / WRDR)

Reference for `.claude/skills/warband-savegame/scripts/sav_tool.py`. Endianness is little-endian. Offsets below are not stable across saves: always derive them by parsing. The original format documentation is the Mount & Blade Modding Wiki's *Savegame* page (Warband 1.143), extended with the fields present in 1.174/WSE2 saves.

## Conventions

| Type | Encoding |
|---|---|
| `string` | `u32` byte length, then that many raw UTF-8/byte characters |
| `bool` | 1 byte, `0` or `1` |
| `note` | `string` text, `u32` value, `i32` tableau/material id, `bool` available |
| `slots` | `i32` count, then count × `i64` |
| `party_stack` | 4 × `i32`: `troop_id`, `num_troops`, `num_wounded_troops`, `flags` |

Strings are stored inline. Changing any string length or stack count changes the size of the save, so every later field moves. Never patch offsets that were calculated from already-edited bytes.

## Top-level layout

1. **Header**
   - `magic` = `WRDR` (bytes `57 52 44 52` / little-endian `0x52445257`)
   - `i32 game_version` (`1174` = Warband 1.174)
   - `i32 module_version` (mod-specific; ACAN saves in this repo use `1605`)
   - `string save_name`, `string player_name`, `i32 player_level`, `f32 date`
2. **Game state** (fixed sequence for 1.174; see the wiki for field names)
   - `u64 game_time`, `i32 random_seed`, `i32 save_mode`
   - if `game_version > 1136`: five `i32` combat-difficulty settings
   - `i64 date_timer`, six `i32` date fields, four `f32` cloud/haze/difficulty values
   - `string` + `bool`, ten `i32` menu/tutorial/encounter fields, `string game_log`
   - six `i32`, one `i64`, one `f32`, three `i32`, nine `string` class names
3. **Global variables / triggers / quests / info pages / sites / factions / map tracks / party templates**
   - globals: count + `i64` values
   - triggers: count × (`i32` status + 3 × `i64` timers)
   - simple triggers: count × `i64`
   - quests: 3 × `i32`, `f32`, 3 strings, 16 notes, slots
   - info pages: 16 notes each
   - sites: slots each
   - factions: slots, `num_factions` relation floats each, name string, bool, color `u32`, `i32`, 16 notes
   - map tracks: 5 floats + `i32` each
   - party templates: 3 × `i32`, slots
4. **Party records**
   - `i32 num_party_records`, `i32 num_parties_created`
   - For each party record: `i32 valid`. If `valid == 0`, only those 4 bytes exist. If non-zero:
     - `i32 raw_id`, `i32 id` (live party id; `0` is the player's `p_main_party`)
     - `party` record (below)
5. **Player-party stack extra info** (for `num_stacks` of party `0`)
   - For each stack, in order:
     - if the stack's troop is a hero (`troop.flags & 0x10`): **0 bytes**
     - otherwise: `f32 experience`, `i32 num_upgradeable`, plus, when the stack index is `< 32`, 32 × `i32 troop_dnas`
   - So non-hero stacks are 136 bytes while index `< 32`, otherwise 8 bytes. The player party's stack list is in party record `0`. Because troop flags are stored after this section, `sav_tool.py` tries the possible total sizes (hero/non-hero choices) and validates the map-event + troop section that follows, then confirms the size with the parsed troop flags.
6. **Map events**
   - `i32 num_map_event_records`, `i32 num_map_events_created`
   - For each record: `i32 valid`; if non-zero: `i32 id` and map event:
     - `string unused`, `i32 type`, six `f32`, `i32 attacker_party_id`, `i32 defender_party_id`, `i64 battle_simulation_timer`, `f32 next_battle_simulation`
7. **Troops**
   - `i32 num_troops`, then `num_troops` troop records (below)
8. **Opaque tail**
   - 42 unused `i32` (in observed saves mostly 10s and 5s), item kinds, player face keys and statistics, and all remaining engine data. `sav_tool.py` keeps these bytes as an opaque tail and never rewrites them.

## Party record

| Field | Type | Notes |
|---|---|---|
| `id` | string | e.g. `p_main_party` |
| `name` | string | displayed party name |
| `flags` | `u64` | party flags |
| `menu_id`, `party_template_id`, `faction_id`, `personality` | `i32` × 4 | |
| `default_behavior`, `current_behavior`, `default_behavior_object_id`, `current_behavior_object_id` | `i32` × 4 | |
| positions | `f32` × 7 | initial/target/current positions |
| `num_stacks` + stacks | `i32` + `party_stack`[] | |
| `bearing` | `f32` | |
| `renamed` | bool | |
| `extra_text` | string | no text is stored as `""` or `" "` (one space), both occur in the same save. Match what healthy parties of the same kind have |
| `morale`, `hunger`, `unused`, `patrol_radius`, `initiative`, `helpfulness` | `f32` × 6 | |
| `label_visible` | `i32` | |
| `bandit_attraction` | `f32` | |
| `marshall` | `i32` | present when `(900 <= gv < 1000) or gv >= 1020` |
| `ignore_player_timer` | `i64` | |
| `banner_map_icon_id` | `i32` | party banner |
| `extra_map_icon_id` + 4 `f32` | | present when `gv > 1136` |
| extra `i32` | | present when `gv > 1143` |
| `attached_to_party_id` | `i32` | present when `gv > 1011` |
| `is_attached` | bool | |
| `num_attached_party_ids` + ids | `i32` + `i32`[] | |
| `num_particle_system_ids` + ids | `i32` + `i32`[] | |
| `notes` | 16 × note | |
| `num_slots` + `slots` | | `i64` slot array |

## Troop record

| Field | Type | Notes |
|---|---|---|
| `num_slots` + `slots` | | `i64` slot array; heroes in ACAN saves often have 1024 slots, the province map 4096 |
| attributes | `i32` × 4 | |
| proficiencies | `f32` × 7 | |
| skills | `u32` × 6 | |
| `notes` | 16 × note | |
| `flags` | `u64` | `flags & 0x10` means hero (`tf_hero`) |
| `site_id_and_entry_no`, `skill_points`, `attribute_points`, `proficiency_points`, `level` | `i32` × 5 | always present |
| `gold`, `experience`, `health`, `faction_id` | `u32`, `i32`, `f32`, `i32` | only when `flags & 0x10` |
| inventory | 96 × 8 bytes | only when `flags & 0x10` |
| equipped items | 10 × 8 bytes | only when `flags & 0x10` |
| face keys | 4 × `u64` | only when `flags & 0x10` |
| `renamed` | bool | only when `flags & 0x10` |
| `name`, `name_plural` | string × 2 | only when `renamed` is true |
| `class_no` | `i32` | always present |

A renamed hero can have a title prefix in `name` while `name_plural` is already the plain name. Change only the fields the corrected game flow would change.

## Save-era IDs

The save's `module_version` identifies the data the save was written against, not the current working tree. Old saves can have different troop/party IDs and counts (for example `2610` troops and `304` party templates in the 1.0.0.7-era `sg08.sav`, versus `2997` troops in current `develop`). Before mapping a name to an ID, check the module source/IDs for the matching old commit, e.g.:

```powershell
git show <old-commit>:module_system/IDs/ID_troops.py
git show <old-commit>:module_system/IDs/ID_parties.py
```

Do not infer old IDs from current `Aut_Caesar_Aut_Nihil/troops.txt` or `module_system/IDs/`.

## Worked example: repairing five stuck auxiliary commanders

Symptom: an old wrong-slot dismissal left five heroes with `slot_troop_aux` (`179`) set, title/banner fields active, and parties built around auxiliary cohort templates instead of normal dismissed lord parties.

For each target hero and their party (IDs from the old save):

- Troop slots (8-byte `i64`, set with `patch.set_slot`):
  - `slot_troop_banner_scene_prop` (`13`) → `-1`
  - `slot_troop_custom_banner_map_flag_type` (`99`) → `0`
  - `slot_troop_aux` (`179`) → `-1`
- Troop `name` → plain name without `Tribunus ` (plural already plain)
- Party:
  - `name` → `<plain name>'s Party`
  - `extra_text` → `" "` (one space)
  - `banner_map_icon_id` → `109` (`icon_custom_banner_01`)
  - party slot `10` (`slot_cohort_1`) → `187` (`pt_kingdom_7_reinforcements_a`)
  - stacks → `[(hero, 1, wounded, 0), (444, 1, 0, 0), (449, 25, 0, 0)]` (hero stack preserved; 27 men total)
- Leave unrelated party slots (e.g. `189`, `192` in party `9491`) and the static `trp_province_array` slots `300..318` untouched.

Patch-script excerpt:

```python
# `save` (parsed Save) and `patch` (Patcher) are injected by sav_tool.py.
troop = save.troops[1035]
party = save.parties[9190]

if troop.slots[179] != -1:
    patch.set_slot(troop, 179, -1, "troop 1035 slot_troop_aux=-1")
if troop.name != b"Caius Largennius":
    patch.set_string(troop.name_off, troop.name_end, b"Caius Largennius", "troop 1035 name")
if party.pname != b"Caius Largennius's Party":
    patch.set_string(party.pname_off, party.pname_end, b"Caius Largennius's Party", "party 9190 name")
if party.extra != b" ":
    patch.set_string(party.extra_off, party.extra_end, b" ", "party 9190 extra")
if party.banner != 109:
    patch.set_i32(party.banner_off, 109, "party 9190 banner=109")
if party.slots[10] != 187:
    patch.set_slot(party, 10, 187, "party 9190 slot_cohort_1=187")

hero_stack = party.stacks[0]
assert hero_stack[0] == 1035
new_stacks = [hero_stack, (444, 1, 0, 0), (449, 25, 0, 0)]
if party.stacks != new_stacks:
    patch.set_stacks(party.nstacks_off, party.stacks_end, new_stacks, "party 9190 stacks")
```

`Patcher` methods: `set_slot(record, index, value, desc)` (bounds-checked; use it for all slots), `add(start, end, bytes, desc)`, `set_i32`, `set_u32`, `set_i64`, `set_u64`, `set_string(off, end, raw_or_str, desc)`, `set_stacks(nstacks_off, stacks_end, stacks, desc)`. All offsets refer to the original unmodified file. Edits are overlap-checked and spliced in one pass, which safely handles length changes.
