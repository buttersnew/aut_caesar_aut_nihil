# Pitfalls, limits and known bugs

Run `faction_inventory.py --check --quiet` before a change and keep the output as the baseline. It should report 0 errors; the warnings list known gaps (below). Fix a known bug only when the new faction depends on it, in its own commit, after telling the user.

## Silent failures `tests/check.py` does not catch
- Offset lookups: an entry missing or misordered in an offset list (adjectives, descriptions, arms meshes, culture strings, town watches, per-center troops) shows another faction's data or a wrong troop.
- Entries placed outside their range (a center appended at the end of the parties list, a lord after `legatus_1`, a lady after `gwenhwyfar`).
- Missing branches in per-culture `eq` chains: the string or scene stays unset or falls back silently.
- Unset faction slots: 0 means `trp_player`, `scn_` 0, `pt_` 0.
- Missing relations, missing `.brf` art, missing `.sco` scene files.

`faction_inventory.py --check` covers the first four in part. The rest needs the in-game test list from `SKILL.md`.

## Capacity limits
1. **29 kingdoms maximum.** Five per-faction slot ranges (truce, provocation, war damage, sum advice, neighbors) hold 30 factions including `player_supporters_faction`, and `select_kingdom` loops to 30. See `kingdom.md` section 0. The inventory prints `CAPACITY` lines.

## Per-center troop blocks
Every town needs one master craftsman, every walled center one seneschal (town seneschals first, then castle seneschals). They are complete since the fix of the craftsman and seneschal gaps; keep them complete when adding centers (`centers-and-scenes.md` section 2).

## Known bugs and gaps (do not copy, fix when touched)
2. **Slave traders:** 49 for 136 walled centers; `get_slave_merchant_troop` runs into the seneschal block for later centers. Reported as a warning, because slave markets may only exist in some towns. Check how the slave market is gated before relying on it.
3. **`default_kingdom_relations`** in `module_factions.py` is unused.
4. **`init_desert_cities`:** `(troop_set_slot, "fac_slavic", slot_troop_age, 60)` passes a faction as a troop; probably meant `trp_georgian_king`.
5. **Egyptian villages:** the Egyptian branch of the village scene fallback picks `:scene` but never sets the slot.
6. **Cultures with gaps:** `arabian`, `nubian`, `saka` have no town/castle scene branch and miss building and icon branches; `greek` has no walker slots. Never use them as templates.
7. **Face keys out of range:** 25 heroes use a hair, beard or face texture index their skin does not have (mostly ladies and female town NPCs with woman face textures 15–23, the woman skin has 0–14). List them with `python aux_functions/face_keys.py check`.

## Design choices that look like bugs
- Alans, Teutones, Piktoi and Autololes get no formation in `get_default_formation` ("riffraff don't use formations"); rebels and minor factions use the shield formation.
- Germanic kingdoms except Batava are friendly to the Teutones raiders (+0.2); everyone else is hostile.
- Kingdoms 24–27 (civil war parties) have no leader at start; Brigantes are led by `trp_kingdom_2_lady_20`.

## General rules
- Every inserted faction, troop, party, template, scene or string shifts later IDs: savegames break, and a real compile must run twice.
- Numbers in ids are not faction numbers: `knight_2_*` serve several kingdoms, Garamantes use `kingdom_11_reinforcements_*`. The faction field and the slots decide.
- Find code by script and entry names. Line numbers drift.
- Centers are declared `fac_neutral`; ownership is a `game_start` call.
- Bandit and rebel factions need a `slot_faction_culture` in `initialize_factions` (battle music and backgrounds).
