# Pitfalls, limits and known bugs

Run `faction_inventory.py --check --quiet` before a change and keep the output as the baseline. At the time of writing it reports three errors that already exist (items 2, 3 and 5 below). Fix a known bug only when the new faction depends on it, in its own commit, after telling the user.

## Silent failures `tests/check.py` does not catch
- Offset lookups: an entry missing or misordered in an offset list (adjectives, descriptions, arms meshes, culture strings, town watches, per-center troops) shows another faction's data or a wrong troop.
- Entries placed outside their range (a center appended at the end of the parties list, a lord after `legatus_1`, a lady after `gwenhwyfar`).
- Missing branches in per-culture `eq` chains: the string or scene stays unset or falls back silently.
- Unset faction slots: 0 means `trp_player`, `scn_` 0, `pt_` 0.
- Missing relations, missing `.brf` art, missing `.sco` scene files.

`faction_inventory.py --check` covers the first four in part. The rest needs the in-game test list from `SKILL.md`.

## Capacity limits
1. **29 kingdoms maximum.** Five per-faction slot ranges (truce, provocation, war damage, sum advice, neighbors) hold 30 factions including `player_supporters_faction`, and `select_kingdom` loops to 30. See `kingdom.md` section 0. The inventory prints `CAPACITY` lines.

## Known bugs at HEAD (do not copy, fix when touched)
2. **Master craftsmen:** 52 `town_N_master_craftsman` for 54 towns, so towns 53 and 54 resolve to the chest troops after the block. Add `town_53/54_master_craftsman` before adding towns.
3. **Seneschals:** 129 (towns 1–49, castles 1–80) for 136 walled centers, so seneschals shift from town 50 on and the last centers land on arena masters. Add the missing town seneschals after `town_49_seneschal` and castle seneschals after `castle_80_seneschal`.
4. **Slave traders:** 49 for 136 walled centers; `get_slave_merchant_troop` runs into the seneschal block for later centers. Reported as a warning, because slave markets may only exist in some towns. Check how the slave market is gated before relying on it.
5. **Cohort name strings rotated:** templates run `culture_15, 16, 17, 4_1` but strings run `culture_15, 4_1, 16, 17`, so Egyptian, Greek and Batavian town watches show wrong names. Move the `culture_4_1_town_watch` string after `culture_17_town_watch` before adding a culture.
6. **Swapped minor arms:** factions are ordered nasamones, baquates, but meshes are baquates, nasamones, so each faction note shows the other's arms (the count is right, so `--check` does not see it).
7. **Missing bandit relations:** `kingdom_4` has none to `furor_teutonicus` and `autololes`, `kingdom_6` none to `autololes`.
8. **`default_kingdom_relations`** in `module_factions.py` is unused.
9. **Autololes setup:** no `slot_faction_culture`, no branch in `get_default_formation`.
10. **`init_desert_cities`:** `(troop_set_slot, "fac_slavic", slot_troop_age, 60)` passes a faction as a troop; probably meant `trp_georgian_king`.
11. **Province loops:** `p_provinces_end = p_adiabene + 1` equals `p_afrc_maur_ting`, so Mauretania Tingitana (`town_53`) is skipped by province loops such as governor assignment.
12. **Egyptian villages:** the Egyptian branch of the village scene fallback picks `:scene` but never sets the slot.
13. **Cultures with gaps:** `arabian`, `nubian`, `saka` have no town/castle scene branch and miss building and icon branches; `greek` has no walker slots. Never use them as templates.
14. **Face keys out of range:** 25 heroes use a hair, beard or face texture index their skin does not have (mostly ladies and female town NPCs with woman face textures 15–23, the woman skin has 0–14). List them with `python aux_functions/face_keys.py check`.

## General rules
- Every inserted faction, troop, party, template, scene or string shifts later IDs: savegames break, and a real compile must run twice.
- Numbers in ids are not faction numbers: `knight_2_*` serve several kingdoms, Garamantes use `kingdom_11_reinforcements_*`. The faction field and the slots decide.
- Find code by script and entry names. Line numbers drift.
- Centers are declared `fac_neutral`; ownership is a `game_start` call.
