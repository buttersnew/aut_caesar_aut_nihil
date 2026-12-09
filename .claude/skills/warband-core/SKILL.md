---
name: warband-core
description: Core Mount & Blade Warband Module System development rules, tuple DSL syntax, VM registers, variable scoping, control flow, and compiler verification. Use whenever creating, editing, or debugging module_*.py files, scripts, triggers, dialogs, game menus, mission templates, slots, compile errors, in-game script errors, or crash logs in a Warband module.
---

# Warband Module System — Core Skill

Use this skill for all Warband Module System (`module_*.py`) tasks. Keep every solution grounded in the actual `header_*.py` and `module_*.py` files inside the current workspace.

## 1. Mental Model: Compile-Time Python vs. Runtime DSL

- `module_*.py` files are **Python data declarations** evaluated once at compile time by the compiler.
- Inside an operation block `[ ... ]`, every instruction is a **Python tuple** whose first element is an integer opcode imported from `header_operations.py` (e.g., `(assign, ":x", 1),`).
- Standard Python control flow (`if`, `for`, `while`, `def`, `class`) **does not execute at game runtime**. Use Warband opcodes (`try_begin`, `try_for_range`, `call_script`, etc.).
- Missing trailing commas between tuples inside `[ ... ]` are one of the most common `TypeError`/`SyntaxError` causes. Always verify commas carefully.

## 2. Variable Scopes & Registers

| Type | Syntax | Lifetime / Scope | Critical Rules |
| :--- | :--- | :--- | :--- |
| **Local var** | `":name"` | Current operation block only (script, trigger, dialog line, menu option) | **Must be assigned before reading** (e.g. `(assign, ":x", 0),`), or the compiler reports the error `unassigned local variable`. |
| **Global var** | `"$name"` | Global, **saved in savegames** | Must be assigned somewhere in the module. Avoid polluting globals when a slot or local works. |
| **Numeric reg** | `reg0`, `reg1`, ... | **Global volatile scratchpad** (not saved, not scoped!) | Overwritten by `call_script` and engine callbacks. Copy needed values to `:local` vars immediately. |
| **String reg** | `s0`, `s1`, ... | Global volatile string buffer | Populated via `str_store_*` operations; referenced in text as `{s0}`, `{s1}`, etc. |
| **Position reg** | `pos0`, `pos1`, ... | Global volatile 3D transform matrix | Populated via `agent_get_position`, `party_get_position`, etc. |
| **Quick string** | `"@text"` | Compiled inline to `quick_strings.txt` | Good for one-off text without adding entries to `module_strings.py`. |
| **Slots** | Constants in `module_constants.py` | Persistent per-object integer storage (`troop_get_slot`, `party_set_slot`, etc.) | **Always inspect `module_constants.py`** to find unused numeric IDs so slots never collide. |

**`header_common.py` is always the source of truth for registers** (`reg*`, `s*`, `pos*`). Use only registers defined there; do not assume a range.

## 3. Script Arguments & Return Values

- Scripts in `module_scripts.py` receive arguments via 1-based indices:
  - `(store_script_param_1, ":arg1"),` / `(store_script_param_2, ":arg2"),` or `(store_script_param, ":arg_n", N),`.
- **Standard script returns:** Return values through registers (commonly `reg0`, `reg1`, `s0`)—document clearly which registers a script writes.
- **Can-Fail (`cf_`) scripts:** Prefix scripts intended to act as conditions with `cf_`. If any top-level condition operation inside a `cf_` script fails (e.g., `(eq, ":ok", 1),` is false), execution aborts immediately and the caller's `(call_script, "script_cf_...")` evaluates as failed.
- **`set_trigger_result` / `set_result_string`:** Return an integer / a string **to the engine** from engine-called `game_*` scripts and from triggers that expect a result. Do **not** use them for normal script-to-script calls.

## 4. Control Flow & Condition Modifiers

- All operations inside a block are evaluated sequentially with an implicit **AND** until an operation fails.
- **Condition blocks vs. Consequence blocks:**
  - In **triggers**, **mission template triggers**, and **dialogs**, the condition block `[ ... ]` only runs the consequence block `[ ... ]` if every operation in the condition block succeeds.
  - Inside a **script** or **consequence block**, a failing condition outside any `try_` block **aborts the rest of that block**, with or without a `cf_` prefix. Wrap conditional logic in `try_begin` / `else_try` / `try_end` unless aborting is intended.
  - Inside a `try_begin` branch, a failing condition only skips to the next `else_try` or `try_end`. Inside a `try_for_*` loop, it only skips to the next iteration.
  - `cf_` is a naming convention, not a behavior switch: the compiler warns when a script that can fail lacks it (`game_*` scripts are exempt).
- **Modifiers (bitwise OR with `|`):**
  - `neg|<op>`: Inverts truth value (`(neg|eq, ":a", 0),`).
  - `this_or_next|<op>`: Logical OR with the **next** operation. Chain `this_or_next|` on every item in the OR group *except the last one*.
  - Combined: `(this_or_next|neg|eq, ":a", 1),` followed by `(eq, ":b", 2),`.
  - **Never put `neg|` or `this_or_next|` on `call_script`.** The engine ignores `neg` there (the line still fails when the script fails), and the compiler rejects `this_or_next`. To negate a `cf_` script, set a flag inside a `try_begin` block and test the flag. `tests/check.py` reports `neg-call-script`.
- **Loop bounds:** `(try_for_range, ":i", ":start", ":end"),` iterates `start <= i < end` (**upper bound is exclusive**). Never mutate an entity list you are iterating over unless using `try_for_range_backwards` where appropriate.

## 5. Standard ID Prefixes

Always quote entity references with their engine prefix (except integer constants/registers):
- Troops: `"trp_..."` | Factions: `"fac_..."` | Items: `"itm_..."` | Parties: `"p_..."` | Party Templates: `"pt_..."`
- Scripts: `"script_..."` | Menus: `"mnu_..."` | Presentations: `"prsnt_..."` | Mission Templates: `"mt_..."`
- Scenes: `"scn_..."` | Scene Props: `"spr_..."` | Quests: `"qst_..."` | Strings: `"str_..."`
- Sounds: `"snd_..."` | Meshes: `"mesh_..."` | Map Icons: `"icon_..."` | Animations: `"anim_..."`
- Skills: `"skl_..."` | Particle Systems: `"psys_..."` | Tableau Materials: `"tableau_..."` | Info Pages: `"ip_..."`

## 6. Mandatory Workflow

1. **Inspect before writing:**
   - Search `header_operations.py` to confirm exact opcode spelling and argument order. WSE2 operations and parameters need a `(neg|is_vanilla_warband)` guard (Module System Rule 3 in `AGENTS.md`).
   - Search `header_triggers.py` for valid `ti_*` trigger constants and parameters.
   - Search `module_constants.py` before allocating any slot index.
   - Read surrounding entries in the target `module_*.py` file to match the existing module's conventions.
2. **Edit conservatively:**
   - Keep changes minimal and modular (add new helper scripts rather than bloating `game_start` or existing dialogs unnecessarily).
   - Never rename or alter the contract of engine-invoked `game_*` scripts.
3. **Format:** run `python aux_functions/format_module.py --write` (or with file names). Code style is in the "Code Style" section of `AGENTS.md` and section 0 of [references/dsl-syntax.md](references/dsl-syntax.md): 4 spaces, entries in column 0, compact `("name", [` openers, one level of indent per `try_begin`. Write new code in that style; the formatter only changes whitespace.
4. **Verify:**
   - Run `python tests/check.py` from the repository root (skill `warband-testing`). It compiles a sandbox copy, compiles twice when IDs change, reports compiler errors with file and line, and finds what the compiler does not: conditions that can never or always hold, dead branches, missing operands, wrong parameter counts, unguarded WSE2 operations, globals that are never set. Fix every new error; exit code 1 means there are some.
   - For runtime behaviour (script errors, performance, how often conditions hold in play) use `python tests/check.py engine campaign` or `engine battle`.
   - Compile for real only when the user wants to play the result: follow "Build & Verification" in `AGENTS.md`. Do not run `compile.bat` (it loops forever) or the deprecated `build_module.bat`.

## Additional References
Load these only when needed:
- [Canonical DSL syntax examples](references/dsl-syntax.md) — exact tuple layouts for scripts, triggers, menus, dialogs, and mission templates.
- [Module file map](references/module-files-map.md) — what lives in each `module_*.py` and `header_*.py` file.
- [Compiler error guide](references/compiler-errors.md) — fast fixes for build errors.
- [Debugging guide](references/debugging.md) — in-game script errors, error logs, and crashes.