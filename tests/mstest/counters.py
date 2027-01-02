"""Measured condition frequencies: counters compiled into a test build.

For every condition (or this_or_next group) in the selected blocks the test build counts how often the
condition is reached and how often it holds. The counters are global variables appended after the existing
ones, so a savegame of the live module still loads. The plan is made by the worker (which knows source
lines) and applied by a W.R.E.C.K. plugin inside the compiler.
"""
from .analysis import CALL_SCRIPT

PREFIX = "acan_c"


def select(program, selection):
    """selection: "campaign", "battle", a template name (mt_...), or block names / file names, comma separated."""
    chosen = []
    parts = [p.strip() for p in (selection or "campaign").split(",") if p.strip()]
    for block in program.blocks:
        if not block.ops:
            continue
        for part in parts:
            if part == "campaign" and block.kind in ("script", "simple_trigger", "trigger"):
                chosen.append(block)
                break
            # A trigger shared by several templates is one block; block.users lists all of them.
            if part == "battle" and (block.kind == "script" or block.kind == "mission" and any(
                    user.startswith("mt_quick_battle_battle ") for user in block.users)):
                chosen.append(block)
                break
            if part.startswith("mt_") and block.kind == "mission" and any(
                    user.startswith(part + " ") for user in block.users):
                chosen.append(block)
                break
            if part.endswith(".py") and block.file == part or part == block.name:
                chosen.append(block)
                break
    return chosen


def plan(program, selection):
    """Where to put counters. Returns entries the compiler plugin understands plus the matching source lines."""
    operations = program.operations
    entries, counters, done = [], [], set()
    for block in select(program, selection):
        if id(block.ops) in done:
            continue
        done.add(id(block.ops))
        groups, i, ops = [], 0, block.ops
        while i < len(ops):
            info = operations.get(ops[i].code)
            if info is not None and info.can_fail:
                first = i
                while ops[i].ton and i + 1 < len(ops):
                    following = operations.get(ops[i + 1].code)
                    if following is None or not (following.can_fail or ops[i + 1].code == CALL_SCRIPT):
                        break
                    i += 1
                groups.append((first, i))
            i += 1
        if not groups:
            continue
        locator = _locator(block)
        if locator is None:
            continue
        places = []
        for first, last in groups:
            number = len(counters) + 1
            counters.append({"n": number, "block": block.name, "file": ops[last].file, "line": ops[last].line,
                             "op": program.show(ops[last]), "group": last - first + 1})
            places.append([ops[first].index, ops[last].index, number])
        entries.append({"where": locator, "places": places})
    return {"entries": entries, "counters": counters}


def _locator(block):
    extra = block.extra or {}
    if block.kind == "script":
        return ["script", block.name[len("script_"):]]
    if block.kind == "simple_trigger":
        return ["simple_triggers", block.owner, 1]
    if block.kind == "trigger":
        return ["triggers", block.owner, 3 if block.role == "condition" else 4]
    if block.kind == "mission":
        return ["mission_templates", block.owner, extra.get("number"), 3 if block.role == "condition" else 4]
    if block.kind == "dialog":
        return ["dialogs", block.owner, 2 if block.role == "condition" else 5]
    if block.kind == "presentation":
        return ["presentations", block.owner, extra.get("number")]
    return None


PLUGIN = '''"""Test build only: condition counters (written by tests/mstest/counters.py)."""
import json
import os
from compiler import *
register_plugin()

_PLAN = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "acan_counters.json")))


def _ops(glob, where):
    kind = where[0]
    if kind == "script":
        for entity in glob["scripts"]:
            if entity[0] == where[1]:
                return entity[1]
        return None
    if kind == "simple_triggers":
        return glob["simple_triggers"][where[1]][where[2]]
    if kind == "triggers":
        return glob["triggers"][where[1]][where[2]]
    if kind == "mission_templates":
        return glob["mission_templates"][where[1]][5][where[2]][where[3]]
    if kind == "dialogs":
        return glob["dialogs"][where[1]][where[2]]
    if kind == "presentations":
        return glob["presentations"][where[1]][3][where[2]][1]
    return None


def preprocess_entities(glob):
    seen = set()
    for entry in _PLAN["entries"]:
        ops = _ops(glob, entry["where"])
        if ops is None or id(ops) in seen:
            continue
        seen.add(id(ops))
        for first, last, number in sorted(entry["places"], key=lambda p: -p[0]):
            ops.insert(last + 1, (val_add, "$acan_c%d_pass" % number, 1))
            ops.insert(first, (val_add, "$acan_c%d_seen" % number, 1))
'''


def lua_dump(count):
    """Lua code that writes all counters to a file (the variables are looked up by name)."""
    return '''
function acan_dump_counters(path)
  local f = io.open(path, "w")
  for i = 1, %d do
    local ok1, seen = pcall(function() return game.gvar["acan_c" .. i .. "_seen"] end)
    local ok2, pass = pcall(function() return game.gvar["acan_c" .. i .. "_pass"] end)
    f:write(i .. " " .. tostring(ok1 and seen or -1) .. " " .. tostring(ok2 and pass or -1) .. "\\n")
  end
  f:close()
end
''' % count


def results(plan_data, text):
    """Counter file -> rows with measured rates."""
    values = {}
    for line in text.splitlines():
        parts = line.split()
        if len(parts) == 3 and parts[0].isdigit():
            values[int(parts[0])] = (int(float(parts[1])), int(float(parts[2])))
    rows = []
    for counter in plan_data["counters"]:
        seen, passed = values.get(counter["n"], (-1, -1))
        rows.append(dict(counter, seen=seen, passed=passed,
                         rate=(passed / seen) if seen > 0 else None))
    return rows
