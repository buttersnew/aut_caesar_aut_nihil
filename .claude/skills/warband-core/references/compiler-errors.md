# Warband Compiler Errors — Quick Triage

When `compile.py` fails or warns, diagnose with these common causes:

1. **`SyntaxError: invalid syntax` / `TypeError: 'tuple' object is not callable`**
   - Almost always a **missing comma** between two operation tuples inside `[ ... ]`, or an unmatched `(`, `[`, or `"`.
   - Note: Python evaluates `(...)(...)` as calling the first tuple when a comma is omitted.

2. **`NameError: name '...' is not defined`**
   - Hallucinated or misspelled opcode/flag not present in `header_operations.py` or `header_*.py`.
   - Or missing quotes around an entity ID (`trp_player` instead of `"trp_player"`).
   - Or missing constant in `module_constants.py` / missing `from header_* import *` at the top of the file.

3. **`undeclared identifiers found in module source: ...` / `illegal string parameter ...: no matching variable or identifier`**
   - Referenced entity ID (e.g., `"trp_my_troop"`) does not exist in the corresponding `module_*.py`, or has the wrong prefix (`p_` vs `pt_`, `mnu_` vs `str_`).
   - Verify the spelling and that the entry exists.
   - Quoted identifiers (`"trp_example"`) resolve from the `module_*.py` files in a single run. **Unquoted** ones (`trp_example`, e.g. in `module_constants.py`) come from `IDs/ID_*.py`, written by the **previous** compile. After adding, removing, or reordering entries, compile twice, or constants such as `number_of_companions` are exported with stale values. A new unquoted identifier raises `NameError` until a compile has written its ID.

4. **Error: `unassigned local variable ... used by operation ...`**
   - The variable is read before any operation assigns to it in the current block. Initialize `(assign, ":foo", 0),` near the top of the block or before the `try_begin` branch.
   - Listed as an error, but the build still reports `COMPILATION SUCCESSFUL`. The same applies to `try/end operations do not match` and `<this_or_next> doesn't have closing condition`.

5. **Unassigned global variable (no message)**
   - W.R.E.C.K. does not report globals that are read but never written. Search the module for `"$bar"` to check that it is assigned, and watch for typos.

6. **Notification: `local l.foo declared but never used in ...`**
   - Assigned but never read—clean up dead code or fix a typo where you read `:fooo`.

7. **`not enough elements in module ...` / `too many elements in module ...`**
   - A top-level tuple in `module_*.py` (troop, item, dialog, trigger, menu, mission template) has too few or too many elements. Compare against neighboring entries in that exact `module_*.py` file.
   - `too many elements` is listed as an error while the build still reports success; `not enough elements` fails the build.

8. **Silent in-game logic bug (compiles cleanly, breaks at runtime)**
   - Forgot `try_begin` / `try_end` around conditional logic in a consequence block.
   - Clobbered a `reg*`, `s*`, or `pos*` register by calling another script before saving values into `:local` variables.
   - Put `this_or_next|` on the *last* condition of an OR group (making it OR with the next unrelated line!).
   - Used a `slot_*` number that collides with another constant in `module_constants.py`.