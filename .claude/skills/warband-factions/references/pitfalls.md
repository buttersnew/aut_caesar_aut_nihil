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
1. **100 factions / 49 kingdoms maximum.** Five per-faction slot ranges (truce, provocation, war damage, sum advice, neighbors) are indexed by absolute faction id and hold 100 each; `select_kingdom` loops to 50. See `kingdom.md` section 0. The inventory prints `CAPACITY` lines.

## Per-center troop blocks
Every town needs one master craftsman, and every walled center one seneschal and one slave trader (town entries first, then castle entries). All three blocks are complete; keep them complete when adding centers (`centers-and-scenes.md` section 2). Slave markets can be built in towns and castles, and castles use the town menu, so a castle without a slave trader shows "The slave trader is sick...".

## Known bugs and gaps (do not copy, fix when touched)
2. **`default_kingdom_relations`** in `module_factions.py` is unused.
3. **Cultures with gaps:** `arabian`, `nubian`, `saka` have no town/castle scene branch and miss building name, picture and icon branches. Building names follow the builder's culture, so players who choose these cultures get no building names. Their centers are covered by overrides (Petra) and by `init_desert_cities` (minor towns). Never use them as templates.
4. **Darta** (`trp_baquates_princess`) belongs to `fac_nasamones` although her parents are the Baquates rulers; possibly intended (a commented-out marriage to the Nasamones king).

New hero faces must stay inside their skin's lists: `python aux_functions/face_keys.py check` reports 0 problems.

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
