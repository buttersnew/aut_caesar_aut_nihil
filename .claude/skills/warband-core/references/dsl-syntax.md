# Warband DSL — Canonical Tuple Patterns

Always cross-check exact opcodes and flags against the local `header_operations.py` and `header_*.py` files.

All examples use the repository's code style (enforced by `tools/format_module.py`, see section 0). Entries
of the top-level list start in column 0. Everything else is indented 4 spaces per level.

## 0. Code Style (enforced)

- **4 spaces, never tabs.** No trailing whitespace. Line endings stay CRLF, files stay UTF-8 without BOM.
- **Top-level list:** `scripts = [` and its entries start in column 0, the closing `]` is in column 0.
  Continuation lines of an entry are indented 4 (see the game menu example). Exception: when a block opened on
  the entry's first line closes at the start of a line (dialogs `], "text",`, triggers `], [`), the rest of the
  entry stays in column 0.
- **Blank line between entries** in scripts, game menus and presentations (the formatter inserts it).
- **Compact entry opener:** the entry and its first block open on the same line, `("name", [` (scripts, triggers,
  menus) or `[anyone, "state", [` (dialogs). The block content is indented 4, the closing `]` is back at the indent
  of the line that opened it.
- **Inside any bracket:** continuation lines are indented 4 more than the line that opened the bracket.
- **Try blocks:** `(try_begin)` / `(try_for_*)` indent the following operations one level (4 spaces). `(else_try)`
  and `(try_end)` sit at the level of their `(try_begin)`.
- **One operation per line** in operation blocks (not enforced by the formatter, follow it by hand).
- **Spacing:** `, ` after commas, no space before commas or inside brackets, one space before a trailing
  comment (`(op), # note`). Spacing around operators such as `|` and `*` is left as written.
- **Comments:** commented-out code keeps its text and is indented like the code around it.
- **Format after editing:** `python tools/format_module.py --write` (all files) or with file names. Always
  safe: it only changes whitespace and checks that the code stays identical. `python tests/check.py` reports files
  that are not formatted.

## 1. Script (`module_scripts.py`)
```python
# script_example_reward_troop
# Input: arg1 = troop_id, arg2 = gold_amount
# Output: reg0 = 1 if rewarded, 0 if skipped
("example_reward_troop", [
    (store_script_param_1, ":troop_id"),
    (store_script_param_2, ":gold_amount"),

    (assign, reg0, 0),
    (try_begin),
        (ge, ":troop_id", 0),
        (gt, ":gold_amount", 0),
        (troop_add_gold, ":troop_id", ":gold_amount"),
        (assign, reg0, 1),
    (try_end),
]),
```

## 2. Can-Fail Script (`module_scripts.py`)
```python
# script_cf_troop_can_afford
# Input: arg1 = troop_id, arg2 = cost
# Fails if troop has less gold than cost.
("cf_troop_can_afford", [
    (store_script_param_1, ":troop_id"),
    (store_script_param_2, ":cost"),
    (store_troop_gold, ":current_gold", ":troop_id"),
    (ge, ":current_gold", ":cost"),
]),
```

## 3. OR Conditions (`this_or_next|`) and `else_try`
```python
    (try_begin),
        (this_or_next|eq, ":state", 1),
        (eq, ":state", 2),
        (assign, ":active", 1),
    (else_try),
        (neg|eq, ":state", 0),
        (assign, ":active", 2),
    (else_try),
        (assign, ":active", 0),
    (try_end),
```

## 4. Simple Trigger (`module_simple_triggers.py`)
Tuple: `(check_interval_in_hours, [operations])`
```python
(24, [
    # Runs once every 24 in-game hours
    (call_script, "script_example_reward_troop", "trp_player", 10),
]),
```

## 5. Full Trigger (`module_triggers.py`)
Tuple: `(check_interval, delay_interval, rearm_interval, [conditions], [consequences])`
- Check intervals can be hours (float/int) or `ti_*` constants from `header_triggers.py`.
```python
(1.0, 0.0, 24.0, [
    (store_troop_gold, ":gold", "trp_player"),
    (ge, ":gold", 500),
], [
    (display_message, "@You have at least 500 denars."),
]),
```

## 6. Dialog Tuple (`module_dialogs.py`)
Standard 6-element tuple:
`[partner_flags, "start_state", [conditions], "dialog_text", "next_state", [consequences]]`
```python
[anyone|plyr, "talk_ask", [
    (store_troop_gold, ":gold", "trp_player"),
    (ge, ":gold", 100),
], "Here is 100 denars.",
"close_window", [
    (troop_remove_gold, "trp_player", 100),
]],
```

**Player options (`plyr`) share a small selection box.** When a state has more than one `plyr` line, the engine lists them as choices in a box with little room:
- No line breaks (`^`) in their text. Put stage directions inline in brackets: `"[Grin] Off you go!"`, not `"-- You grin. --^^Off you go!"`.
- Keep each option short, about one line. Move narration or long speech into the next NPC line.
- `^` and long text are fine in NPC lines, and in a `plyr` line that is the only option for its state.

## 7. Game Menu (`module_game_menus.py`)
```python
("example_menu", 0,
    "Choose an action.",
    "none", [], [
        ("option_do_thing", [
            (ge, "$example_unlocked", 1),
        ], "Proceed.", [
            (jump_to_menu, "mnu_example_menu"),
        ]),
        ("option_leave", [], "Leave.", [
            (change_screen_return),
        ]),
    ]),
```

## 8. Mission Template Trigger (`module_mission_templates.py`)
Defined as a reusable trigger variable or inline inside a mission template's trigger list:
`(ti_event_or_interval, delay_interval, rearm_interval, [conditions], [consequences])`
```python
example_agent_spawn_trigger = (
    ti_on_agent_spawn, 0, 0, [], [
        (store_trigger_param_1, ":agent_no"),
        (agent_is_human, ":agent_no"),
        # ...
    ])
```
