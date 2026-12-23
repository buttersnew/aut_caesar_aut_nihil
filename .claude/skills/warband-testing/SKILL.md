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
| `python tests/check.py engine shot [--at 8,12] [--camera x,y,z,pitch,yaw] [--time 6] [--scene scn_x]` | Quick battle with the armies standing still; PNG screenshots at the given seconds | 1-2 min |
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

## Differential test (a refactor must not change the game)

For optimizations and refactors that must keep the outcome identical, compare the old and the new version of a
script on every real call:

```powershell
python tests/check.py engine campaign --diff script_a,script_b [--diff-base HEAD] --hours 2880
```

The test build keeps the script id as a wrapper that, per call, draws a seed, runs `<name>_old` (source text
from `--diff-base`) with that seed, restores the state, reseeds, runs `<name>_new` (working tree) and compares.
The new result stays. Exit code 1 and `DIFF RESULT: FAILED` on any difference; details (call number, slot,
old and new value) are listed under the table.

Compared: success or failure, one extra random draw after each version (same number of random numbers used),
the registers, string registers and globals either version can write, every slot written (recorded live, so
computed slot arrays are covered), troop inventories and gold changed by inventory operations, and the sequence
of other state-changing operations with their operands.

- `--diff-ignore-slots faction:slot_x,party:45`: scratch slots that only one version uses (they always differ).
- `--diff-ignore-objects trp_temp_array_c`: every slot of these objects (scratch arrays only one version uses).
- `--diff-ignore-regs reg1,reg2`: registers that are left over from skipped work. First check that no caller reads
  them after the script.
- `--diff-ignore-sregs s14,s15`: the same for string registers.
- `--diff-ignore-ops set_trigger_result`: operations left out of the compared sequence, e.g. when the new version
  skips a script that sets a trigger result and the tested script is not an engine callback itself.
- Without a commit of the old version: `git stash create` before editing prints a commit id of the working
  tree (changes nothing, not on any branch); use it as `--diff-base`.
- `--diff-helpers a,b`: scripts the tested ones call that changed too; the old version then calls their old
  version.
- `--diff-selftest`: adds deliberate differences to the new version (random, slot, reg, sreg, global, operation,
  failure, inventory) and reports how many were detected. Run it once per new kind of script (48-72 hours).
- A note `not executed in the old run` names operations that cannot be undone (parties, quests, relations): the
  old version only records them, so a difference that depends on their effect can be a false alarm. Read the
  details before changing code.
- A reported difference can be a real behaviour change in the working tree. Diff against the commit before
  the change (`--diff-base`), and keep unrelated uncommitted changes out of the tested scripts.
- The profiler is off in diff runs (the wrappers distort timings): measure with a separate normal run.
- State-changing operations that run in both versions (inventory and gold, attaching and detaching parties,
  `party_add_members`, `party_clear`/`party_add_template` on `p_temp_party*`, merchandise settings, trigger results)
  are listed in `tests/mstest/difftest.py` (`TROOP_INVENTORY_OPS`, `PARTY_ATTACH_OPS`, `PARTY_MEMBER_OPS`,
  `SCRATCH_PARTY_OPS`, `RERUN_OPS`). If a false alarm starts right after another such operation, consider making it
  restorable there the same way. Tested December 2026: WSE2 operation hooks cannot skip an operation (every return value except
  `true` fails the block), and a hook also sees operations of engine callbacks; the tool uses script copies
  for that reason.

## Screenshots (visual checks such as shaders and lighting)

`python tests/check.py engine shot` builds the test module, starts the quick battle in the test window (tell
the user first, as for `battle`), and saves the engine's own frame as PNG. It prints the paths; the files are in
`%LOCALAPPDATA%\acan_test\screenshots\`. Read them to look at the result.

- `--camera x,y,z,pitch,yaw` (metres, degrees) fixes the mission camera; without it the shot shows the player's
  view at the edge of the field. Use the same camera, `--time`, `--scene` and `--at` for before/after
  comparisons, and `--ref <commit>` for the "before" build. Graphics settings are the user's (`rgl_config.ini`).
- `--scene` needs a scene with the quick battle entry points 0 and 16. `--resolution 1280x720` is the default.
- The shot hides the main menu, the edit-mode bar, the frame rate and `display_message` texts; script errors
  are still reported.

How it works, so it is not rediscovered (tested December 2026):

- **WSE2 bug:** `(make_screenshot, <format>, <file>)` ignores `<file>` and takes the file name from string register
  `s<format>`. Use `(str_store_string, s3, "@name"), (make_screenshot, 3, s3)` (PNG). With `s3` empty it fails with
  "invalid empty file path". Files go to `Documents\Mount&Blade Warband WSE2\Screenshots\<module>\`; the
  harness moves them away.
- A mission started from `wse_initial_window_start` is drawn under the initial window: the mod's main menu
  presentation `prsnt_game_start` (duration 999999, full screen dust mesh) and the engine's initial menu buttons
  stay on top. The shot run blocks that `presentation_set_duration` in Lua until the battle runs and moves the
  `initial_*` widgets off screen in the test module's copy of `game_variables.txt` (restored after the run).
  `presentation_activate` + `presentation_set_duration, 0` from the mission does not close it, nor does a second
  `change_screen_mission`; a presentation started in `wse_initial_window_start` never gets `ti_on_presentation_run`,
  and `finish_mission` in that mission does nothing.
- `PrintWindow` on the game window returns stale or black frames (D3D9 window).
- A screen grab of the window area (`ImageGrab`) captures whatever covers the game window, even when the
  window is set to topmost. This leaks private content: never use it.

`make_screenshot` only captures the game's frame. If a capture ever shows anything other than the game, delete it
at once without looking further, and tell the user. For views the shot run cannot reach (world map, towns, menus),
ask the user to play and send screenshots.

## Rules

- Use `tests/check.py` to test. Run `python compile.py` in `module_system/` only when the user wants to
  play the result (it exports into the live dev module and mirrors it to the Steam installation unless
  `sync = false` in `compile_config.ini`).
- Before telling the user a change works, run `python tests/check.py` and quote the RESULT line.
- Do not edit `tests/mstest/` unless asked to change the framework. After changing it, run
  `python tests/check.py selftest` (with `ACAN_SLOW_TESTS=1` also the end-to-end tests).
- `python tests/check.py findings [--level error] [--check never] [--file module_x.py]` lists all current
  findings in the module, not only new ones; use it when the user asks for a list of existing problems.
