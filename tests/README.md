# Tests for the module system

`python tests/check.py` is the test runner for this mod. It is meant for AI agents (short output, exit
codes, file:line everywhere) and works the same for people. The agent instructions are in
`.claude/skills/warband-testing/SKILL.md`; this file explains how it works.

## Commands

| Command | Purpose |
|---------|---------|
| `python tests/check.py` | Sandbox compile + static checks, compared with the last commit |
| `python tests/check.py compile` | Sandbox compile only |
| `python tests/check.py explain <block>` | Chance of every condition in one block |
| `python tests/check.py findings` | All current findings, for cleaning up existing code |
| `python tests/check.py engine campaign` | Headless campaign run in the real engine (WSE2) |
| `python tests/check.py engine battle` | Automatic quick battle in the game client |
| `python tests/check.py engine campaign --diff <scripts>` | Old and new version of scripts compared on every call |
| `python tests/check.py record` | Play normally with the WSE profiler on, then read the recording |
| `python tests/check.py profile <file>` | Read any `.wseprfb` recording (formats 1 and 2) |
| `python tests/check.py selftest` | Tests of the framework (`ACAN_SLOW_TESTS=1` adds end-to-end tests) |

`--json <file>` writes the complete result of any command.

## How it works

**Sandbox compile.** `module_system/` is mirrored to `%LOCALAPPDATA%\acan_test\sandbox\` and compiled with
`compile.py`; only the sandbox copy of `module_info.py` points `export_dir` into the sandbox and disables
the post-compile sync. The run is successful only if W.R.E.C.K. finished the export, regardless of its exit
code. When the ID files change, it compiles again until they are stable. Error messages that name an
operation index are mapped to the source line. Seeded with the dev module's `variables.txt` and
`quick_strings.txt`, the sandbox export is byte-identical to a real compile.

**Source locations.** The module files are imported with an import hook that wraps every operation tuple
in a subclass carrying file and line. The data is otherwise unchanged; the compiled code is cached per file.

**Static checks.** An abstract interpreter follows every path through every block. For each variable it
keeps the set of possible values (unions of integer ranges) and, for random rolls with constant bounds,
their exact distribution. It understands `try_begin`/`else_try` fall-through, loops (iterated until the
values settle), `this_or_next` groups, relations between variables, slot values and engine predicates
established earlier on the path, and what called scripts may change. Unset variables, slots and missing
operands are 0, as in the engine.

It runs twice: once with only what each block shows ("proven"), once with the values the whole module
assigns to each global, slot and script parameter ("module-wide"). Findings are compared with the base
commit by a fingerprint of check, file, block and operation text, so moved code is not reported as new.

**Computed indexes.** During the module-wide pass the interpreter tags a variable that holds an offset into
an entity list (`(store_sub, ":offset", ":center", "p_town_1")`) and records every addition of a base constant
and an offset. `indexing.py` then checks that slot arrays (`slot_x_begin + faction`) do not reach named slots
of the same object type, that `"trp_x" + offset` stays inside its list and its block of matching names, and
that two lists indexed by the same offset line up by name. `layout.py` checks the begin/end groups of
`module_constants.py`. After the sandbox compile, `compiling.stale_id_uses` lists module files that use moved
IDs as bare names.

**Cost.** A coarse worst-case count of operations per game day or battle second per block; `check` reports
only blocks whose cost grew a lot. The real numbers come from the engine runs.

**Engine runs.** An isolated game folder is built in the scratch directory: copies of the executables and
small files, directory junctions to the asset folders, and a module called `acan_test` with the test
build. A Lua script (`lua/main.lua`, WSE2) drives the run, starts and stops the WSE profiler and writes
results.

- *campaign*: `mb_warband_wse2_dedicated_campaign_x64.exe --load-game` on a copy of the newest dev savegame.
  The server is loopback-only and is never started for players. Game time runs at about one hour per second
  (`fTimeMultiplier=100`, 10,000 frames per second). The engine advances time by the real length of a frame,
  so Lua caps every step at the shortest simple trigger interval (0.008 h): timed triggers fire as often as
  in play, triggers that run every frame fire once per step (roughly half as often as at 60 fps).
- *battle*: the client with its own config file (`--config-path`: small window, no sound, no intro). A
  plugin in the test build adds `script_wse_initial_window_start`, which starts the mod's quick battle;
  Lua hooks `tutorial_box`/`dialog_box`/`question_box` away and orders both sides to charge.
- *--count*: a W.R.E.C.K. plugin in the test build adds two counters (global variables, appended after the
  existing ones) around every condition group of the selected blocks.
- *--diff*: differential test (`mstest/difftest.py`). The worker analyses both versions (what they can write,
  the call graph); a plugin appends `<name>_old` (source text from the base commit, evaluated in the new
  module's namespace), `<name>_new`, and copies of called scripts in which state-changing operations report to
  Lua (`_acanrec` for the old run: report only, `_acanrun` for the new run: report and run), and turns
  `<name>` into a wrapper. Lua (`lua_call`) takes snapshots of registers, string registers, globals, slots
  (`*_set_slot` hooks) and troop inventories, restores them between the runs and compares.

The engine creates `Documents\Mount&Blade Warband WSE2\acan_test\` for module settings and the savegame
copy; it is deleted after each run. Your `rgl_config.ini` and `controls.ini` are checked before and after.

## Scratch folder

`%LOCALAPPDATA%\acan_test` (or `ACAN_TEST_DIR`) holds sandboxes, caches, the isolated game folder
(`engine\`) and profiler recordings (`profiles\`). Delete it at any time; it is rebuilt when needed.
The game folder is found through the `[dev]` export folder in `module_info.py` / `compile_config.ini` (override with `ACAN_GAME_MODULE`).

## Layout

| File | Purpose |
|------|---------|
| `check.py` | Entry point |
| `mstest/cli.py` | Commands and output |
| `mstest/sandbox.py`, `compile_driver.py`, `compiling.py` | Sandbox compile |
| `mstest/loader.py`, `blocks.py`, `opinfo.py` | Loading the module with source lines; operation metadata |
| `mstest/values.py`, `analysis.py`, `checks.py`, `explain.py`, `cost.py` | Static analysis |
| `mstest/indexing.py`, `layout.py` | Computed slot and entity indexes; begin/end groups of the constants |
| `mstest/runner.py`, `worker.py`, `tasks.py` | Working tree vs. base, analysis process |
| `mstest/engine.py`, `counters.py`, `profile.py` | Engine runs, condition counters, profiler reader |
| `mstest/difftest.py` | Differential test: old and new version of scripts compared on every call |
| `selftest/` | Tests of the framework |
