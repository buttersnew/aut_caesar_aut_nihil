---
name: warband-factions
description: Create a new faction (major kingdom, minor faction, or bandit/rebel faction) in Aut Caesar Aut Nihil, optionally with a new culture, including troops, lords, centers, scenes, map icons, party templates, strings, and game start setup. Use when asked to add, split off, or rework a faction or culture.
---

# Factions and Cultures

Add a faction to *Aut Caesar Aut Nihil* by interviewing the user, then wiring the faction through every module file. A faction touches about ten files, and many lists are selected **by offset** from a first entry: a missing or misordered entry breaks silently, and `tests/check.py` does not notice. Follow the checklists exactly.

Load `warband-core` before editing module files, `ancient-linguist` for every name, title and troop name, and `warband-testing` for verification.

## Concepts
| Kind | Range in `module_factions.py` | Example | Checklist |
|------|-------------------------------|---------|-----------|
| Culture | `culture_dacian` .. before `player_faction` (`cultures_begin/end`) | `culture_garamantian` | `references/culture.md` |
| Major kingdom | `kingdom_1` .. before `kingdoms_end` | `kingdom_29` Garamantes | `references/kingdom.md` |
| Minor faction (one town, a ruler, raiders) | `nasamones` .. before `minor_kingdoms_end` | `nasamones` | `references/minor-and-bandit.md` |
| Bandit / rebel faction | after `kingdoms_end` .. before `nasamones` | `autololes` | `references/minor-and-bandit.md` |

- What a culture is, which people belongs to which culture and language, and when a new culture is justified: `docs/cultures_and_languages.md`. In short: a culture is a way of life, the language is a separate matter.
- Technically, a culture is a faction entry that only carries troop slots, scenes, names, buildings and looks. Kingdoms, minor factions and bandits point to one via `slot_faction_culture`; centers via `slot_center_culture`.
- Reusing an existing culture is far cheaper than creating one: troops, scenes, map icons, buildings and clothing come for free.
- Commit `6d28b06` added Gaetuli and Garamantes (kingdoms 28/29), Nasamones and Baquates (minor) and Autololes (bandits) in one go; `git show 6d28b06 -- module_system/module_*.py` is the worked example. Do **not** copy it blindly; see `references/pitfalls.md`.

## Inventory script
`scripts/faction_inventory.py` reads the module files (never writes). Run it from the repository root:

```powershell
python .claude/skills/warband-factions/scripts/faction_inventory.py               # cultures, kingdoms, minor/bandit factions, capacity
python .claude/skills/warband-factions/scripts/faction_inventory.py centers kingdom_7   # centers of a faction or culture, with positions
python .claude/skills/warband-factions/scripts/faction_inventory.py scenes        # scene families with .sco status, culture scene branches
python .claude/skills/warband-factions/scripts/faction_inventory.py --check --quiet
python .claude/skills/warband-factions/scripts/faction_inventory.py --check --culture <name> --kingdom <N|id>
```

`--check` verifies offset lists against faction order, per-center troop counts, center blocks, village binding, faction slot capacity and the kingdom selection screen. It also reports cultures and kingdoms that lack branches in the per-culture scripts. These are warnings by default and errors for the culture or kingdom named with `--culture` or `--kingdom`. Run it **before** the change and save the output as the baseline, because some errors already exist (see `references/pitfalls.md`). After the change, report every new error or warning.

## Workflow

### 1. Inventory
Run the script (overview, and `scenes` if centers or a culture are involved). Use its output to offer real options in the interview. Never offer IDs from memory.

### 2. Interview
Use the question tool. Ask one topic per round and offer concrete options from the inventory, with the recommended option first. Skip topics that do not apply to the faction type.

1. **Type:** major kingdom, minor faction, or bandit faction.
2. **Culture:** reuse an existing one (list them with the kingdoms that use them) or create a new one. For a new culture, also ask whether it is barbarian or civilised (see `references/culture.md`), which existing culture its troops, clothing and scenes are closest to, and whether new troops are needed or existing troops are reused.
3. **Identity:** the name in the period language, the adjective, the map color (hex), the player-facing description and its difficulty (`Easy`/`Medium`/`Hard`), and the ruler's name and age. Propose names from `ancient-linguist`; the user confirms.
4. **Territory** (kingdom and minor faction):
   - Take over existing centers: show `centers <faction>` of the likely donor and ask which ones. Then ask what the donor keeps, especially its capital and the home of its king.
   - New centers: the user gives each center's name and map coordinates. Never invent coordinates. Ask which villages are bound to which town or castle, and whether a center is a port.
   - Ask which center is the capital.
5. **Nobility** (kingdom): how many lords (the newest kingdoms have 2, small ones 3–5), how many ladies, their names, ages and family links, and which lord holds which fief. Unassigned fiefs are handed out at game start.
6. **Scenes:** for each center type, reuse a scene family (show the `scenes` output) or author new scenes. New scenes need `.sco` files made in the in-game editor, so ask whether the user will make them. Towns and castles have no fallback scene.
7. **Map icons:** town, castle and village icon per culture (see `references/centers-and-scenes.md`).
8. **Troops and parties:** the troop tree (reuse the culture's or new troops), reinforcement templates a/b/c, mercenaries, looters/bandits, village defenders, and troop tree pages. For a bandit faction: lair, spawn points and party size.
9. **Diplomacy:** relations to other kingdoms and bandit factions, wars at start, truces, trade agreements, tribute, and whether the faction starts inactive (as rebellions do).
10. **Economy** (new centers or province): province (existing or new), production per town and village, trade routes, government type.
11. **Extras** (optional): playable as a start kingdom, culture-specific building names, rumours, emissary texts, companions from this culture (`warband-companions`).

Summarize all answers as a table and get confirmation before editing.

### 3. Prerequisites
Run `--check` and read `references/pitfalls.md`. If the change hits a known limit or bug, fix it first in its own commit, after telling the user:
- A 30th kingdom: widen the per-faction slot ranges and the kingdom selection screen.
- New towns or castles: craftsmen, seneschals and slave traders are complete and must stay so (one entry per new center in each block).

### 4. Implement
Work in this order, so that every reference already exists when it is used:
1. Culture (if new): faction entry, troops, upgrades, items, templates, culture slots, culture-numbered strings, per-culture script branches, scenes and icons. See `references/culture.md`.
2. Faction entry and relations.
3. Ruler, lords and ladies (kingdom), or ruler and family (minor faction), or troops and leaders (bandits).
4. Centers: new party entries and per-center troops, or ownership changes. See `references/centers-and-scenes.md`.
5. Game start: center ownership, village binding, culture overrides, capital, homes, adjective, treaties.
6. Faction slots in `initialize_factions` (culture, leader, renown, banner) and in `initialize_aristocracy` (ages, families).
7. Strings and meshes in faction order: adjective, description, arms.
8. Troop tree pages, and optional chains (music, formations, slaves, rumours).

Rules:
- Find places by script or entry name, never by remembered line numbers.
- Append to the end of the relevant block. Never insert inside another faction's block, and never append a center at the end of the parties list.
- Every new name follows the naming of the neighbouring entries (`kingdom_N_lord`, `knight_N_M`, `kingdom_N_lady_M`, `culture_N_title_male`).
- Guard WSE2-only operations as `warband-core` describes.

### 5. Verify
1. `python tools/format_module.py --write`
2. `python .claude/skills/warband-factions/scripts/faction_inventory.py --check --culture <c> --kingdom <k>`: compare with the baseline. No new errors.
3. `python tests/check.py`: `RESULT: OK`.
4. Faction, troop, party, scene and string IDs shifted. Tell the user that **old savegames will not work**. If they compile for real, compile **twice**, because `IDs/` feeds constants like `number_of_factions`.
5. `tests/check.py engine campaign` loads an existing savegame. It neither runs `game_start` nor fits the shifted IDs, so it cannot test a new faction. Only a **new game** in the real game tests the setup.
6. Give the user a short in-game test list:
   - start a new game; no script errors appear at start
   - the faction appears on the map with the right color, banner and arms picture
   - its centers show the right owner, culture, map icon and scenes (center, tavern, castle, prison, arena, walls)
   - lords spawn with parties; the troop tree page shows the troops
   - recruiting in its villages gives the culture's troops

### 6. Docs and commit
- New troops: rows in `website_content/data/troop_translations.csv` (id without `trp_`, name, plural, language, meaning) and an update of `docs/quest_summaries/troop_types/19_troop_class_cultural_summary.md`.
- Troop tree: a page in `troop_tree_pages` (`module_constants.py`) listing the first troop of every upgrade chain.
- One commit per faction (prerequisite fixes separate), each with a player-facing `Changelog:` trailer, e.g. `Changelog: New: The Nasamones ... appear as a new kingdom in the Libyan desert.`
