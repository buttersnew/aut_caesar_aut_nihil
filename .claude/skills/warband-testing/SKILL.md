---
name: warband-testing
description: Test module system changes with tests/check.py - sandbox compile, conditions that can never or always hold, how often conditions hold, performance, and real WSE2 engine runs (headless campaign, automatic battle) with script errors and profiles. Use after every change to module_*.py files, and for questions like "how often does this happen", "is this slow", or "does this cause script errors".
---

# Testing Module System Changes

All commands run from the repository root. Nothing is written into the repository, the live module or the
user's game settings: builds happen in a sandbox under `%LOCALAPPDATA%\acan_test`.

## After every change: `python tests/check.py`

Compiles a sandbox copy, analyses every code block, and compares with the last commit (`--base <ref>`
to compare with something else, e.g. `--base develop` after committing). Exit code 0 = OK, 1 = new errors
or a failed build. The last line is `RESULT: OK` or `RESULT: FAILED`. Takes about 30 s (the base is cached).

Output sections:
- **Compile**: errors with file:line. `IDs changed` means entries were added, removed or reordered.
- **Checks**: only findings that are new compared with the base. New *errors* fail the run; fix them.
  Look at new *warnings* and fix them unless they are intended. Known findings in old code are not
  shown (`--all` shows them); do not fix those unless asked.
- **Savegames**: existing troops, parties, factions, items, quests, templates, scenes, map icons or
  triggers moved to other indices. Existing savegames then load wrong data: tell the user.
- **Cost**: a block now does far more work in the worst case. Measure it with an engine run.

Checks (level depends on how certain the result is):

| Check | Meaning |
|-------|---------|
| `never` | Condition can never be true: the branch or block after it is dead |
| `always` | Condition is always true: redundant, or the code meant something else |
| `dead-else` | An earlier branch of the `try_begin` always succeeds |
| `dead-loop` / `empty-random` | Range is empty (often a missing operand) |
| `dead-alternative` | One alternative of a `this_or_next` group can never be true |
| `operands-missing` / `operands-extra` | Operand count does not match `header_operations.py` |
| `params-missing` | `call_script` passes fewer parameters than the script reads |
| `wse2-unguarded` | WSE2 operation without `(neg|is_vanilla_warband)` before it |
| `neg-call-script` | `(neg|call_script, ...)`: the engine ignores `neg` there, so the line still fails when the script fails. Set a flag inside a `try_begin` block and test the flag |
| `slot-type` | A `slot_party_*` constant used with `troop_*_slot` and similar |
| `global-never-set` | Global is read but never assigned anywhere (always 0) |
| `maybe-unset` | Local is read where some path has not set it (it is 0 there); the compiler only checks text order |
| `slot-overlap` | `slot_x_begin + <faction/troop/number>` reaches slots that have their own name: the array overwrites them. Error when the offset is an entity reference, warning for plain numbers |
| `id-out-of-block` | `"trp_x" + offset` runs past the end of the list, or past the block of matching names (`p_town_50` lands on an unrelated troop) |
| `parallel-order` | An offset from one list is used on another (`pt_` -> `str_`, `p_` -> `trp_`) and the names do not line up: an entry was inserted or moved in one list only |
| `zero-sentinel` | `(gt, ":quest", 0)` on a value that is -1 for none: entry 0 is a real quest/faction/template. Test with `(ge, x, 0)`. Troop 0 and party 0 are left out (excluding them is intended) |
| `range-end` | In `module_constants.py`, a numbered constant is not below the `_end` of its group (or not inside `_begin`..`_end`) |
| `stale-id-import` | IDs moved in this build and a module file uses them as bare names from `from IDs.ID_x import *`: a single real compile exports the old numbers there. Compile twice, or write them as strings |

`(module-wide)` after a finding means it relies on what the whole module assigns (all values ever stored in
a global, slot or script parameter). Everything not set is 0, as in the engine.

Each finding shows the source line as written and, after `because:`, where the tested value was set and
which earlier conditions narrowed it. Read those lines before changing anything.

Findings the user confirmed as intended are listed in `tests/accepted.txt` and no longer reported. Add one
only after the user agreed: `python tests/check.py accept module_x.py:<line> --reason "<why>"`.

A finding marked `[switch]`, `[exhaustive]` or `[assertion]` is usually intended: `(eq, 1, 0)` toggles,
a final `else` after all cases, or an `ERROR` message that should never show.

## How often does a condition hold?

`python tests/check.py explain <script_name | block name | module_x.py:line>` prints the block with, for each
condition, the chance that it holds and that it is reached, and for triggers the expected firings per game
day. Chances are exact where they depend only on random rolls (`store_random_in_range` with constant
bounds); conditions on game state give ranges (`depends on game state`, `0%..5%`). `--local` ignores the
rest of the module.

For measured rates on real game state: `python tests/check.py engine campaign --count` (or `battle --count`).
It counts, for every condition, how often it was reached and how often it held.

## Performance and runtime errors (real engine, WSE2)

| Command | What runs | Time |
|---------|-----------|------|
| `python tests/check.py engine campaign [--hours 24] [--save path]` | Headless campaign server on a copy of the newest dev savegame, ~1 game hour per second | 1-2 min |
| `python tests/check.py engine battle [--seconds 60] [--size 60]` | Game client starts a quick battle (~600 agents) by itself | 2-3 min |
| `python tests/check.py record` | The user plays normally with the profiler on | as long as the user plays |
| `python tests/check.py profile <file.wseprfb>` | Reads a recording | seconds |

Engine runs report script errors (with file:line of the failing operation), calls and milliseconds per
script and trigger, and the slowest frames. Add `--count` for condition rates and `--ref HEAD` to run the
committed version instead of the working tree, e.g. to compare before and after a change.

- The battle run opens a small game window that does not take focus. Tell the user before starting it.
- Runs vary between attempts (random events, real time). Compare large differences only, or repeat.
- The campaign run has no player: menus, dialogs and the player's own battles do not happen. The battle run
  is the quick battle mission (`mt_quick_battle_battle`) with the player standing still; it shares the
  common battle triggers with field battles. The armies barely engage (the mod's deployment AI holds them
  despite charge orders), so it measures formation and AI triggers with ~600 agents, not melee and hit
  triggers. For melee and other missions use `record`.

## Rules

- Use `tests/check.py` to test. Run `python compile.py` in `module_system/` only when the user wants to
  play the result (it exports into the live dev module and mirrors it to the Steam installation unless
  `sync = false` in `compile_config.ini`).
- Before telling the user a change works, run `python tests/check.py` and quote the RESULT line.
- Do not edit `tests/mstest/` unless asked to change the framework. After changing it, run
  `python tests/check.py selftest` (with `ACAN_SLOW_TESTS=1` also the end-to-end tests).
- `python tests/check.py findings [--level error] [--check never] [--file module_x.py]` lists all current
  findings in the module, not only new ones; use it when the user asks for a list of existing problems.
