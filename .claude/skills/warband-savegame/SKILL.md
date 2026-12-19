---
name: warband-savegame
description: Read and repair Mount & Blade Warband savegames (.sav) with a script, including header/module versions, party records, troops, slots, stacks and map events. Use for stuck or ghost campaign state (stale hero slots, wrong parties, broken banners/cohorts), reading values from a .sav, or verifying a save edit changed only the intended records.
---

# Warband savegames

`sav_tool.py` parses the binary `WRDR` layout (verified on game version 1.174, the saves used by Aut Caesar Aut Nihil) through parties, player-party stack extras, map events and troops. The rest of the file is kept as an opaque tail. It writes by splicing byte-range edits into the original file; it never re-serialises the parsed structures.

Run from the repository root with the path `.claude/skills/warband-savegame/scripts/sav_tool.py`. Format details, version gates and a worked repair example: `references/format.md`.

## Commands

| Task | Command |
|---|---|
| Header, section counts and offsets | `info <save.sav>` |
| Show a troop (name, flags, slots) | `show troop <save.sav> <troop_id> [--slots 13,99,179] [--all-slots]` |
| Show a party (fields, stacks, slots) | `show party <save.sav> <party_id> [--slots 10,189,192] [--all-slots]` |
| Search names/text | `find <save.sav> <regex>` |
| List all troops (stored name or `-`) / live parties | `list troops <save.sav>` / `list parties <save.sav>` |
| Dry-run a patch script | `patch <save.sav> <patch.py>` |
| Apply a patch script (creates `.bak`) | `patch <save.sav> <patch.py> --apply` |
| Compare backup and patched save | `verify <backup> <patched> [--troops 1,2] [--parties 3,4]` |

`info` reports the header (`WRDR`, game/module version, save name, player), party record/live/created counts, map events, troop count and section offsets. `verify` parses both files, checks the header, party IDs, party record order and troop count, lists the changed party/troop records, and requires **every byte outside the party and troop records** to be identical (game state, globals, quests, factions, party templates, empty party records, player-party stack extras, map events and the tail after the troops). With `--troops` and/or `--parties`, it also asserts that exactly those records changed (`--troops ""` means none).

`list troops` prints every troop; only renamed heroes have a name stored in the save, all others show `-`. `find` searches only these stored troop names and the party ids, names and extra texts, so it cannot find a troop by its name in the mod: look the ID up instead (see step 3 below).

By default `show` hides slots equal to `0`; use `--slots` to inspect selected slot indices or `--all-slots` for every slot. Use `--allow-other-versions` before the subcommand only to try the same layout on an unverified game version.

## Patch scripts

`patch <save> <patch.py>` executes the patch file with two injected globals:

- `save` — parsed save: `save.troops` (list by troop id), `save.parties` (dict by live party id; `save.parties[0]` is the player party), `save.num_troops`, `save.parties_end`, `save.troops_count_offset`, `save.troops_start`, `save.troops_end`, `save.tail_size`.
- `patch` — edit collector with methods below.

Every record exposes its original byte spans (use these, never hardcode offsets from another save):

- **Troop:** `slots_off`, `slots`, `flags_off`, `flags`, `name`, `name_off`, `name_end`, `plural`, `plural_off`, `plural_end`, `renamed`, `start`, `end`.
- **Party:** `pname` + `pname_off`/`pname_end`, `extra` + `extra_off`/`extra_end`, `banner` + `banner_off`, `nstacks_off`, `stacks_off`, `stacks`, `stacks_end`, `slots_off`, `slots`, `start`, `end`.

Patcher methods:

| Method | Use |
|---|---|
| `patch.set_slot(record, index, value, desc)` | one slot of a troop or party; refuses an index outside the record's slot array |
| `patch.set_i32(off, value, desc)` | 4-byte `i32` at its original offset |
| `patch.set_u32(off, value, desc)` | 4-byte `u32` |
| `patch.set_i64(off, value, desc)` | 8-byte slot or `i64` |
| `patch.set_u64(off, value, desc)` | 8-byte `u64` |
| `patch.set_string(off, end, raw_or_str, desc)` | replace a length-prefixed string field (offsets from the record) |
| `patch.set_stacks(nstacks_off, stacks_end, stacks, desc)` | rewrite count + 4-int stack tuples |
| `patch.add(start, end, bytes, desc)` | raw replacement range |

Slot access: always use `patch.set_slot(record, i, value, desc)`, never `set_i64` on a computed slot offset. Slot arrays have different sizes per record (0, 64, 256, 1024, 2048 … slots, `len(record.slots)`); a slot index past the end would overwrite the fields after the array and still parse. `set_slot` refuses it. Growing a slot array is not supported: if the slot you need does not exist yet, stop and tell the user. Party/troop slot arrays are `i64`; a party stack is `(troop_id, num_troops, num_wounded_troops, flags)`. `set_string` takes raw bytes (e.g. `b"Caius Largennius"`) or a `str`; the tool writes the `u32` byte length prefix itself.

Patch scripts should assert the expected old state before declaring edits. The CLI prints every edit with original file range, old/new length and description, shows the total size delta, and is a dry run unless `--apply` is passed. In both modes it first builds the patched save in memory and runs the full `verify` check on it (re-parse, records changed, bytes outside the records unchanged); if that fails, nothing is written. On `--apply` it then refuses to overwrite an existing `<save>.bak`, writes via a temporary file and confirms the written file matches the checked bytes. Overlapping edits and out-of-range edits are rejected before writing.

Edits are only possible inside party and troop records. Changes to globals, faction/quest/party-template slots or map events fail the check, because their offsets are not parsed yet.

## Workflow for a save repair

1. Run `info` and check `game version`, `module version`, save name and counts. Stop if the version is not the verified layout.
2. Make sure a backup will be created (or copy the save yourself). Never point the tool at the live game save without a backup. Ask the user to close Warband (or at least return to the main menu without that save loaded) before applying: the game keeps the campaign in memory, and its next save overwrites the repaired file.
3. Resolve names to **save-era IDs**. A save's `module_version` is not the current working tree: old saves can have different troop/party IDs and counts. Check `git show <old-commit>:module_system/IDs/ID_troops.py` / `ID_parties.py` or `module_constants.py`, not current `troops.txt`. See `references/format.md`.
4. Dump the target records with `show` and compare against a known-healthy record of the same kind. Inspect party slots selectively (`--slots`) so unrelated state is visible.
5. Derive the intended end state from the matching `module_scripts.py` code paths (e.g. rank/title/banner updates and the party-rebuild script), not from guesses. Emulate what the corrected game flow would leave, including harmless ignored slots.
6. Write a patch script under a temporary path; run `sav_tool.py patch <save> <patch.py>` and review the edit list and size delta.
7. Apply with `--apply`; keep the `.bak` until the save is confirmed in game. Report exact records/fields changed, the backup path, and anything intentionally left untouched.

## Rules

- **Never** re-serialise a whole save from parsed objects. Only declare byte-range edits against original offsets; the tool preserves all unparsed bytes and the opaque tail.
- **Never** hardcode offsets or fixed lengths from one save. Derive them from parsed records. Strings and stack lists change length and shift everything after them; the splice pass handles that.
- Preserve unrelated state. Do not clear static mapping arrays (for example `trp_province_array` slots `300..318`) or unrelated party slots just because they look odd. Only change what the bug and the corrected script flow affect.
- Match the corrected game behavior rather than over-cleaning: slots the scripts ignore (for example stale party-template slots beyond the cohort limit) can remain.
- The engine/scripts may have already applied side effects before the save became stuck (e.g. relation penalties); do not undo them unless the user asks.
- Save repairs are standalone: do not commit or modify repository files as part of a save edit, and do not touch the user's existing dirty working tree. Work on the file the user names; if a repo change is also needed, treat it as a separate task.
- If parsing fails, stop before writing: a format mismatch must not be guessed around. `--allow-other-versions` is read-only exploration only; do not write an unverified version's save without adding its layout to the parser and testing it.
