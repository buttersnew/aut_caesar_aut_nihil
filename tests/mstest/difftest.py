"""Differential test: run the old and the new version of a script on the same game state and compare.

For every script under test the test build contains
  <name>_old   the script as it is in the base commit (source text taken from that commit)
  <name>_new   the script as it is in the working tree
  <name>       a wrapper with the original script id, so every caller (and the engine) reaches it

On each call the wrapper draws a seed, lets Lua take a snapshot (acan_diff_begin), runs the old version with
that seed, draws one more random number, lets Lua record the result and restore the snapshot (acan_diff_mid),
reseeds, runs the new version, draws one more random number and lets Lua compare (acan_diff_end). The new
result is the one that stays. The extra draws are equal only if both versions used the same number of random
numbers.

Compared per call:
  success or failure of the script, the extra random draw,
  the registers, string registers and global variables the scripts can write (static analysis),
  every slot the scripts write (recorded while it happens, by hooking the *_set_slot operations in Lua,
  so slot arrays with computed indexes are covered; restored before the new run),
  inventory and gold of every troop changed by an inventory operation (restored before the new run),
  the attached parties (in rank order) of every town a party is detached from or attached to (restored),
  the sequence of the other operations that change engine state (party_detach, troop_add_merchandise,
  set_trigger_result, ...) with their operands.

Operations that change engine state are reported to Lua from copies of the scripts (<name>_acanrec for the
old run, <name>_acanrun for the new run): Lua hooks cannot skip an operation and also see operations of engine
callbacks. Inventory operations, attaching/detaching, party_add_members, filling scratch parties (p_temp_party*)
and settings that are set before each use run in both versions; everything
else (parties, quests, relations, ...) cannot be undone and does not run in the old version, so a difference
that depends on its effect is a false alarm (the report names such operations).

The build is made in the sandbox; the working tree and the live module are never touched.
"""
import ast
import json
from pathlib import Path

from .analysis import CALL_SCRIPT, ELSE_TRY, TRY_BEGIN, TRY_END, Analyzer
from .blocks import Const, Global, Reg
from .opinfo import WRITES_REG

SLOT_KINDS = ("troop", "party", "faction", "quest", "item", "scene", "party_template")
# Engine output that callbacks hand back; recorded although the analysis counts it as pure.
ALWAYS_RECORD = ("set_trigger_result", "set_result_string")
# Reading operations whose names do not follow the pure prefixes of the analysis.
READ_PREFIXES = ("store_", "party_stack_get", "party_prisoner_stack_get", "party_count_", "troop_count_",
                 "party_get", "troop_get", "faction_get", "item_get", "quest_get", "scene_get", "map_get_",
                 "get_", "str_", "dict_get", "array_get", "lua_", "is_", "cur_", "troop_inventory_slot_get")
# Recorded operations that run in both versions: Lua saves the inventory and gold of the troop (first operand)
# before the first change and restores it between the runs.
TROOP_INVENTORY_OPS = (
    "troop_ensure_inventory_space", "troop_sort_inventory", "troop_add_item", "troop_remove_item",
    "troop_clear_inventory", "troop_equip_items", "troop_inventory_slot_set_item_amount", "troop_add_items",
    "troop_remove_items", "troop_set_inventory_slot", "troop_set_inventory_slot_modifier", "troop_add_merchandise",
    "troop_add_merchandise_with_faction", "troop_add_gold", "troop_remove_gold")
# Settings that troop_add_merchandise reads; each refresh sets them before use, so they simply run twice.
RERUN_OPS = ("set_merchandise_modifier_quality", "set_merchandise_max_value", "reset_item_probabilities",
             "set_item_probability_in_merchandise", "set_trigger_result", "set_result_string")
# Attaching and detaching: Lua saves the attached parties (in rank order) of the towns involved and restores them.
PARTY_ATTACH_OPS = ("party_detach", "party_attach_to_party")
# Adding members: Lua removes the members the old run added before the new run starts.
PARTY_MEMBER_OPS = ("party_add_members",)
RUN_BOTH = TROOP_INVENTORY_OPS + RERUN_OPS + PARTY_ATTACH_OPS + PARTY_MEMBER_OPS
# These run in both versions only on scratch parties (p_temp_party*), which scripts clear before they fill them.
# The content of a scratch party is not restored between the runs.
SCRATCH_PARTY_OPS = ("party_clear", "party_add_template")
SCRATCH_PARTIES = "p_temp_party"
# Operations the wrapper and Lua use themselves.
INTERNAL = ("set_random_seed", "lua_call", "lua_push_int", "lua_set_top")
SELFTEST_MUTATIONS = ["none", "random", "slot", "reg", "sreg", "op", "fail", "global", "inventory"]
SELFTEST_SLOT = 1999
PLUGIN_JSON = "acan_difftest.json"
PLUGIN_PY = "acan_difftest.py"
RESULT_FILE = "acan_diff.txt"


class DiffError(Exception):
    pass


# -- analysis (runs in the worker process on one loaded module system) ---------------------------------------

def _closure(analyzer, name):
    seen, todo = set(), [name]
    while todo:
        current = todo.pop()
        if current in seen or current not in analyzer.summaries:
            continue
        seen.add(current)
        todo.extend(c for c in analyzer.summaries[current].calls if isinstance(c, str))
    return seen


def _is_reader(info):
    return info.can_fail or info.name.startswith(READ_PREFIXES)


def _source(ms, file, name):
    """Source text of the operation list of script `name` in `file`."""
    path = Path(ms) / file
    text = path.read_text(encoding="utf-8", errors="replace")
    tree = ast.parse(text)
    for node in ast.walk(tree):
        if (isinstance(node, ast.Tuple) and len(node.elts) >= 2 and isinstance(node.elts[0], ast.Constant)
                and node.elts[0].value == name and isinstance(node.elts[1], ast.List)):
            return ast.get_source_segment(text, node.elts[1])
    return None


def _recordable(analyzer, info_):
    """Operations that change engine state the test cannot restore: recorded and compared, not undone."""
    if info_.name in ALWAYS_RECORD:
        return True
    return not (info_.name in INTERNAL or info_.code in analyzer.pure or _is_reader(info_)
                or info_.code in analyzer.slot_ops)


def info(program, names, with_source=False):
    """What each script (and everything it calls) can change, plus the call graph. Runs in the worker."""
    analyzer = Analyzer(program)
    ops = program.operations
    loops = {i.code for n, i in ops.by_name.items() if n.startswith("try_for_")}
    structural = {TRY_BEGIN, ELSE_TRY, TRY_END, CALL_SCRIPT} | loops
    graph, results, sreg_writes = {}, set(), {}
    for script, block in program.scripts.items():
        direct, calls, sregs, unknown = set(), set(), set(), []
        for op in block.ops:
            if op.code == CALL_SCRIPT:
                if op.args and isinstance(op.args[0], Const) and op.args[0].kind == "script":
                    calls.add(analyzer.script_name(op.args[0].value))
                else:
                    unknown.append("%s:%s" % (op.file, op.line))
                continue
            info_ = ops.by_code.get(op.code)
            if info_ is None or op.code in structural:
                continue
            if not info_.can_fail and not info_.lhs and any(
                    p.name in ("string_register", "cur_key_string_register") for p in info_.params):
                position = next(i for i, p in enumerate(info_.params)
                                if p.name in ("string_register", "cur_key_string_register"))
                arg = op.args[position] if position < len(op.args) else None
                if isinstance(arg, Const) and isinstance(arg.value, int) and 0 <= arg.value < 128:
                    sregs.add(arg.value)
                else:
                    sregs.add(-1)  # computed register: compare all
            if _recordable(analyzer, info_):
                direct.add(info_.name)
                if info_.name not in ALWAYS_RECORD and (info_.writes_first or info_.name in WRITES_REG):
                    results.add(info_.name)
        graph[script] = {"ops": sorted(direct), "calls": sorted(c for c in calls if c), "unknown": unknown[:5],
                         "file": block.file}
        sreg_writes[script] = sregs
    out = {"graph": graph, "results": sorted(results), "scripts": {}}
    for name in names:
        block = program.scripts.get(name)
        if block is None:
            out["scripts"][name] = {"exists": False}
            continue
        summary = analyzer.summaries.get(name)
        scripts = _closure(analyzer, name)
        sregs = set().union(*(sreg_writes.get(s, set()) for s in scripts))
        regs = set(summary.regs) if summary else set()
        item = {"exists": True, "file": block.file, "line": block.line,
                "params": summary.params if summary else 0, "regs": sorted(r for r in regs if 0 <= r < 128),
                "sregs": list(range(128)) if -1 in sregs else sorted(sregs),
                "globals": sorted(summary.globals) if summary else [], "closure": sorted(scripts)}
        if with_source:
            item["source"] = _source(program.ms.ms, block.file, name)
        out["scripts"][name] = item
    return out


def _reachable(start, graph_new, graph_old, helpers):
    """Scripts the old version can reach in the test build: helpers in their old version, all others new."""
    seen, todo = set(), list(start)
    while todo:
        name = todo.pop()
        if name in seen:
            continue
        seen.add(name)
        node = (graph_old if name in helpers else graph_new).get(name)
        if node:
            todo.extend(node["calls"])
    return seen


def _needs_copy(names, graph_new, graph_old, helpers, recorded):
    """Scripts (other than helpers) that contain a recorded operation, directly or through what they call."""
    def node(name):
        return (graph_old if name in helpers else graph_new).get(name) or {"ops": [], "calls": []}
    flagged = {n for n in names if set(node(n)["ops"]) & recorded}
    changed = True
    while changed:
        changed = False
        for n in names:
            if n not in flagged and any(c in flagged for c in node(n)["calls"]):
                flagged.add(n)
                changed = True
    return {n for n in flagged if n not in helpers}


# -- preparing the test build (main process) --------------------------------------------------------------------

def parse_ignored(texts):
    """["faction:slot_x", "party:45"] -> [(kind, name or number)]"""
    out = []
    for text in texts:
        kind, _, slot = text.partition(":")
        kind = kind.strip().lower()
        if kind not in SLOT_KINDS or not slot.strip():
            raise DiffError("--diff-ignore-slots needs kind:slot with kind one of %s (got %r)" % (
                ", ".join(SLOT_KINDS), text))
        slot = slot.strip()
        out.append((kind, int(slot) if slot.lstrip("-").isdigit() else slot))
    return out


OBJECT_KINDS = {"trp": "troop", "p": "party", "fac": "faction", "qst": "quest", "itm": "item", "scn": "scene",
                "pt": "party_template"}


def parse_objects(texts):
    """["trp_temp_array_c"] -> [(kind, name)]"""
    out = []
    for text in texts:
        prefix = text.strip().lower().partition("_")[0]
        if prefix not in OBJECT_KINDS or "_" not in text:
            raise DiffError("--diff-ignore-objects needs ids like trp_x, p_x, fac_x (got %r)" % text)
        out.append((OBJECT_KINDS[prefix], text.strip().lower()))
    return out


def parse_regs(texts):
    """["reg1", "2"] -> [1, 2]"""
    out = []
    for text in texts:
        number = text.strip().lower().removeprefix("reg")
        if not number.isdigit() or int(number) > 127:
            raise DiffError("--diff-ignore-regs needs registers like reg1 (got %r)" % text)
        out.append(int(number))
    return out


def parse_sregs(texts):
    """["s14", "15"] -> [14, 15]"""
    out = []
    for text in texts:
        number = text.strip().lower().removeprefix("s")
        if not number.isdigit() or int(number) > 127:
            raise DiffError("--diff-ignore-sregs needs string registers like s14 (got %r)" % text)
        out.append(int(number))
    return out


def prepare(box, base, names, helpers=(), selftest=False, ignored=(), ignored_objects=(), ignored_regs=(),
            ignored_ops=(), ignored_sregs=()):
    """Analyse old and new version, write the plugin into the sandbox. Returns the spec.
    ignored: slots that are not compared ("faction:slot_x"), for scratch slots only one version uses.
    ignored_objects: objects whose slots are not compared ("trp_temp_array_c"), for scratch arrays.
    ignored_regs: registers that are not compared ("reg1"), for leftovers that no caller reads.
    ignored_sregs: string registers that are not compared ("s14"), same reason.
    ignored_ops: operations left out of the compared sequence ("set_trigger_result")."""
    from . import runner, sandbox
    old_box = sandbox.from_commit(base)
    wanted = list(names) + [h for h in helpers if h not in names]
    ignored = parse_ignored(ignored)
    objects = parse_objects(ignored_objects)
    ignore_regs = parse_regs(ignored_regs)
    ignore_sregs = parse_sregs(ignored_sregs)
    resolve = sorted({slot for _, slot in ignored if isinstance(slot, str)})
    new = runner.worker(box, {"diff_info": {"names": wanted, "resolve": resolve,
                                            "resolve_ids": [name for _, name in objects]}})
    old = runner.worker(old_box, {"diff_info": {"names": wanted, "source": True}})
    for side, result in (("working tree", new), (base, old)):
        if not result.get("ok"):
            raise DiffError("could not analyse the %s: %s" % (side, result.get("crash") or result.get("load_error")))
    constants = new.get("constants", {})
    ignore = []
    for kind, slot in ignored:
        value = constants.get(slot) if isinstance(slot, str) else slot
        if not isinstance(value, int):
            raise DiffError("--diff-ignore-slots: %s is not a constant in module_constants.py" % slot)
        ignore.append({"kind": kind, "slot": value, "text": "%s:%s" % (kind, slot)})
    ignore_objects = []
    for kind, name in objects:
        value = new.get("ids", {}).get(name)
        if not isinstance(value, int):
            raise DiffError("--diff-ignore-objects: %s does not exist in the working tree" % name)
        ignore_objects.append({"kind": kind, "object": value, "text": name})
    new, old = new["diff"], old["diff"]
    graph_new, graph_old = new["graph"], old["graph"]
    helpers = [h for h in helpers]
    for name in helpers:
        if name in names:
            raise DiffError("%s is tested itself; do not list it as a helper as well" % name)
        if not old["scripts"].get(name, {}).get("exists") or not old["scripts"][name].get("source"):
            raise DiffError("helper script %s not found in %s" % (name, base))
    helper_set = set(helpers)
    scripts, warnings, recorded_all, starts = [], [], set(), set(helpers)
    results = set(new["results"]) | set(old["results"])
    for number, name in enumerate(names, 1):
        a, b = old["scripts"][name], new["scripts"][name]
        if not b.get("exists"):
            raise DiffError("script %s does not exist in the working tree" % name)
        if not a.get("exists"):
            raise DiffError("script %s does not exist in %s" % (name, base))
        if not a.get("source"):
            raise DiffError("source of script %s not found in %s %s" % (name, base, a["file"]))
        # Everything either version can reach: the old body runs with the new callees (old helpers).
        old_reach = _reachable(graph_old[name]["calls"], graph_new, graph_old, helper_set) | {name}
        recorded = set(graph_old[name]["ops"])
        for script in old_reach - {name}:
            recorded |= set((graph_old if script in helper_set else graph_new).get(script, {}).get("ops", []))
        for script in b["closure"]:
            recorded |= set(graph_new.get(script, {}).get("ops", []))
        recorded_all |= recorded
        starts |= set(graph_old[name]["calls"])
        missing = sorted((recorded & results) - set(RUN_BOTH))
        if missing:
            warnings.append("%s: not executed in the old run, so the values they return are missing there (a "
                            "difference right after them can be a false alarm): %s" % (name, ", ".join(missing)))
        for script in sorted(set(b["closure"]) | old_reach):
            for where in (graph_new.get(script) or {}).get("unknown", []):
                warnings.append("%s: call_script with a variable script id at %s is not followed" % (name, where))
        scripts.append({"number": number, "name": name, "file": b["file"], "old_file": a["file"],
                        "params": max(a["params"], b["params"]),
                        "regs": sorted(set(a["regs"]) | set(b["regs"])),
                        "sregs": sorted(set(a["sregs"]) | set(b["sregs"])),
                        "globals": sorted(set(a["globals"]) | set(b["globals"])),
                        "hooks": sorted(recorded), "source": a["source"]})
    unknown = sorted(set(ignored_ops) - recorded_all)
    if unknown:
        raise DiffError("--diff-ignore-ops: not recorded in these scripts: %s" % ", ".join(unknown))
    if selftest:
        recorded_all.add("troop_add_gold")
    # Copies of called scripts in which the recorded operations only report to Lua (used by the old run).
    reach = _reachable(starts, graph_new, graph_old, helper_set)
    copies = sorted(_needs_copy(reach, graph_new, graph_old, helper_set, recorded_all))
    # ... and of the scripts the new version calls, in which they report and run. A tested script called from
    # there keeps its wrapper (nested test); its new run reports to every running test.
    starts_new = set()
    for name in names:
        starts_new |= set(graph_new[name]["calls"])
    reach_new = _reachable(starts_new, graph_new, graph_old, set())
    run_copies = sorted(_needs_copy(reach_new, graph_new, graph_old, set(), recorded_all) - set(names))
    helper_specs = [{"name": h, "file": old["scripts"][h]["file"], "source": old["scripts"][h]["source"]}
                    for h in helpers]
    spec = {"base": base, "scripts": scripts, "helpers": helper_specs, "selftest": bool(selftest),
            "warnings": warnings, "ignore": ignore, "ignore_objects": ignore_objects,
            "ignore_regs": ignore_regs, "ignore_sregs": ignore_sregs, "ignore_ops": sorted(ignored_ops), "recorded": sorted(recorded_all), "copies": copies,
            "run_copies": run_copies, "run_both": [n for n in RUN_BOTH if n in recorded_all]}
    if selftest:
        for item in scripts:
            item["mutation_reg"] = next(r for r in range(99, 40, -1) if r not in item["regs"])
            item["mutation_sreg"] = next(r for r in range(99, 40, -1) if r not in item["sregs"])
            item["regs"] = sorted(item["regs"] + [item["mutation_reg"]])
            item["sregs"] = sorted(item["sregs"] + [item["mutation_sreg"]])
            item["hooks"] = sorted(set(item["hooks"]) | {"troop_add_gold"})
            item["globals"] = sorted(set(item["globals"]) | {"acan_diff_probe"})
    systems = box.ms / "systems"
    (systems / PLUGIN_JSON).write_text(json.dumps(spec), encoding="utf-8")
    (systems / PLUGIN_PY).write_text(PLUGIN, encoding="utf-8")
    return spec


def cleanup(box):
    for name in (PLUGIN_JSON, PLUGIN_PY):
        (box.ms / "systems" / name).unlink(missing_ok=True)


# -- the compiler plugin --------------------------------------------------------------------------------------

PLUGIN = r'''"""Test build only: differential test wrappers (written by tests/mstest/difftest.py)."""
import json
import os
import sys
from compiler import *
from header_common import *
from header_operations import *
register_plugin()

_SPEC = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "acan_difftest.json"),
                       encoding="utf-8"))

scripts = ([(s["name"] + "_old", []) for s in _SPEC["scripts"]] +
           [(s["name"] + "_new", []) for s in _SPEC["scripts"]] +
           [(h["name"] + "_old", []) for h in _SPEC["helpers"]] +
           [(c + "_acanrec", []) for c in _SPEC["copies"]] +
           [(c + "_acanrun", []) for c in _SPEC["run_copies"]])


def _namespace(file):
    module = sys.modules.get(file[:-3]) or sys.modules.get("module_scripts")
    return vars(module)


def _old_ops(item):
    try:
        return list(eval(item["source"], dict(_namespace(item["old_file" if "old_file" in item else "file"]))))
    except Exception as e:
        raise Exception("old version of script %s does not compile in the new module: %s: %s" % (
            item["name"], type(e).__name__, e))


_RECORDED = {}
for _number, _name in enumerate(_SPEC["recorded"], 1):
    if isinstance(globals().get(_name), int):
        _RECORDED[globals()[_name]] = _number
_RUN_BOTH = set(globals()[n] for n in _SPEC["run_both"] if isinstance(globals().get(n), int))
_SCRATCH_OPS = set(globals()[n] for n in %(scratch_ops)r)


def _runs_in_old(code, args):
    """Recorded operations that the old run executes as well: they are restored or only touch scratch parties."""
    return code in _RUN_BOTH or (code in _SCRATCH_OPS and bool(args) and isinstance(args[0], str)
                                 and args[0].lower().startswith(%(scratch_parties)r))


def _rename(ops, mapping, record=None):
    """call_script "script_x" -> "script_<mapping[x]>".
    record="old": recorded operations only report to Lua (acan_diff_record) and do not run; the old run, whose
                  effects cannot be undone.
    record="run": they report to Lua and then run; the new run."""
    out = []
    for op in ops:
        code = op[0] if isinstance(op, tuple) and op else op
        if not isinstance(code, int):
            out.append(op)
            continue
        if (code & 0x3FFFFFFF == call_script and isinstance(op, tuple) and len(op) > 1 and isinstance(op[1], str)
                and op[1].lower().startswith("script_") and op[1][len("script_"):].lower() in mapping):
            op = (op[0], "script_" + mapping[op[1][len("script_"):].lower()]) + tuple(op[2:])
        elif record and code & 0x3FFFFFFF in _RECORDED:
            args = list(op[1:]) if isinstance(op, tuple) else []
            number = _RECORDED[code & 0x3FFFFFFF]
            out.append((lua_set_top, 0))
            out.append((lua_push_int, number if record == "old" else -number))
            out.extend((lua_push_int, arg) for arg in args)
            out.append((lua_call, "@acan_diff_record", 1 + len(args)))
            out.append((lua_set_top, 0))
            if record == "old" and not _runs_in_old(code & 0x3FFFFFFF, args):
                continue
        out.append(op)
    return out


def _params(item):
    return [":acan_p%d" % i for i in range(1, item["params"] + 1)]


def _wrapper(item):
    params = _params(item)
    ops = [(store_script_param, p, i) for i, p in enumerate(params, 1)]
    ops += [
        (store_random_in_range, ":acan_seed", 1, 1000000000),
        (lua_set_top, 0),
        (lua_push_int, item["number"]),
        (lua_call, "@acan_diff_begin", 1),
        (set_random_seed, ":acan_seed"),
        (assign, ":acan_ok", 0),
        (try_begin),
            (call_script, "script_%s_old" % item["name"]) + tuple(params),
            (assign, ":acan_ok", 1),
        (try_end),
        (store_random_in_range, ":acan_draw", 0, 1000000000),
        (lua_set_top, 0),
        (lua_push_int, ":acan_ok"),
        (lua_push_int, ":acan_draw"),
        (lua_call, "@acan_diff_mid", 2),
        (set_random_seed, ":acan_seed"),
        (assign, ":acan_ok", 0),
        (try_begin),
            (call_script, "script_%s_new" % item["name"]) + tuple(params),
            (assign, ":acan_ok", 1),
        (try_end),
        (store_random_in_range, ":acan_draw", 0, 1000000000),
        (lua_set_top, 0),
        (lua_push_int, ":acan_ok"),
        (lua_push_int, ":acan_draw"),
        (lua_call, "@acan_diff_end", 2),
        (lua_set_top, 0),
        (eq, ":acan_ok", 1),
    ]
    return ops


def _mutations(item):
    """Selftest: deliberate differences in the new version, chosen per call by Lua."""
    reg = opmask_register | item["mutation_reg"]
    return [
        (try_begin),
            (eq, "$acan_diff_mutation", 1),
            (store_random_in_range, ":acan_m", 0, 100),
        (else_try),
            (eq, "$acan_diff_mutation", 2),
            (troop_get_slot, ":acan_m", "trp_player", %(slot)d),
            (val_add, ":acan_m", 1),
            (troop_set_slot, "trp_player", %(slot)d, ":acan_m"),
        (else_try),
            (eq, "$acan_diff_mutation", 3),
            (val_add, reg, 1),
        (else_try),
            (eq, "$acan_diff_mutation", 4),
            # The new result stays after each call, so the text must change every time.
            (str_store_string, item["mutation_sreg"], "@{s%d}x" % item["mutation_sreg"]),
        (else_try),
            (eq, "$acan_diff_mutation", 5),
            (troop_add_gold, "trp_player", 0),
        (else_try),
            (eq, "$acan_diff_mutation", 7),
            (val_add, "$acan_diff_probe", 1),
        (else_try),
            (eq, "$acan_diff_mutation", 8),
            (troop_add_gold, "trp_player", 1),
        (try_end),
        (neq, "$acan_diff_mutation", 6),
    ]


def preprocess_entities(glob):
    entries = {}
    for entity in glob["scripts"]:
        entries.setdefault(entity[0].lower(), entity)
    original = dict((name, list(entries[name][1])) for name in set(_SPEC["copies"]) | set(_SPEC["run_copies"]) |
                    set(s["name"] for s in _SPEC["scripts"]))
    # The old run: old helpers, copies in which recorded operations only report, everything else as it is.
    old_map = dict((n, n + "_acanrec") for n in _SPEC["copies"])
    old_map.update((h["name"], h["name"] + "_old") for h in _SPEC["helpers"])
    for name in _SPEC["copies"]:
        entries[name + "_acanrec"][1][:] = _rename(original[name], old_map, record="old")
    for item in _SPEC["helpers"]:
        entries[item["name"] + "_old"][1][:] = _rename(_old_ops(item), old_map, record="old")
    # The new run: copies in which recorded operations report and run.
    run_map = dict((n, n + "_acanrun") for n in _SPEC["run_copies"])
    for name in _SPEC["run_copies"]:
        entries[name + "_acanrun"][1][:] = _rename(original[name], run_map, record="run")
    for item in _SPEC["scripts"]:
        name = item["name"]
        own_old = dict(old_map)
        own_old[name] = name + "_old"
        entries[name + "_old"][1][:] = _rename(_old_ops(item), own_old, record="old")
        own_new = dict(run_map)
        own_new[name] = name + "_new"
        entries[name + "_new"][1][:] = _rename((_mutations(item) if _SPEC["selftest"] else []) + original[name],
                                               own_new, record="run")
        entries[name][1][:] = _wrapper(item)
'''.replace("%(slot)d", str(SELFTEST_SLOT)).replace("%(scratch_ops)r", repr(SCRATCH_PARTY_OPS)).replace(
    "%(scratch_parties)r", repr(SCRATCH_PARTIES))


# -- Lua -----------------------------------------------------------------------------------------------------

def _lua_list(values, quote=False):
    return "{" + ", ".join(('"%s"' % v) if quote else str(v) for v in values) + "}"


def lua(spec, max_details=20):
    """Lua code for main.lua: snapshots, restore, comparison, result file."""
    rows = []
    for item in spec["scripts"]:
        rows.append('  [%d] = {name = "%s", regs = %s, sregs = %s, gvars = %s, hooks = %s},' % (
            item["number"], item["name"], _lua_list(item["regs"]), _lua_list(item["sregs"]),
            _lua_list(item["globals"], True), _lua_list(item["hooks"], True)))
    ignore = "{" + ", ".join(['["%s %d"] = true' % (i["kind"], i["slot"]) for i in spec.get("ignore", [])] +
                             ['["%s object %d"] = true' % (i["kind"], i["object"])
                              for i in spec.get("ignore_objects", [])] +
                             ['["reg %d"] = true' % r for r in spec.get("ignore_regs", [])] +
                             ['["sreg %d"] = true' % r for r in spec.get("ignore_sregs", [])] +
                             ['["op %s"] = true' % n for n in spec.get("ignore_ops", [])]) + "}"
    inventory = "{" + ", ".join('%s = true' % n for n in TROOP_INVENTORY_OPS) + "}"
    return LUA_DIFF % {"scripts": "\n".join(rows), "recorded": _lua_list(spec["recorded"], True), "ignore": ignore,
                       "inventory": inventory,
                       "kinds": _lua_list(SLOT_KINDS, True), "selftest": "true" if spec["selftest"] else "false",
                       "max_details": max_details, "mutations": _lua_list(SELFTEST_MUTATIONS, True)}


LUA_DIFF = r'''
-- differential test (tests/mstest/difftest.py)
local D = {scripts = {
%(scripts)s
}, recorded = %(recorded)s, inventory = %(inventory)s, kinds = %(kinds)s, selftest = %(selftest)s, max_details = %(max_details)d,
  mutations = %(mutations)s, ignore = %(ignore)s, stack = {}, hooked = false, seed = nil}
for _, s in pairs(D.scripts) do
  s.calls, s.bad, s.shown, s.cats = 0, 0, 0, {}
  s.mut = {}
  for m = 1, #D.mutations do s.mut[m] = {calls = 0, found = 0} end
end
acan_diff = D

local function show(v)
  if type(v) == "string" then return string.format("%%q", v) end
  return tostring(v)
end

local function on_slot(kind)
  local getter = kind .. "_get_slot"
  return function(obj, slot, value)
    local key = kind .. " " .. tostring(obj) .. " " .. tostring(slot)
    for i = 1, #D.stack do
      local f = D.stack[i]
      if f.pre[key] == nil then
        f.pre[key] = game.op[getter](obj, slot)
        f.keys[#f.keys + 1] = {key = key, kind = kind, obj = obj, slot = slot}
      end
    end
    return true
  end
end

local function op_text(name, ...)
  local parts = {}
  for i = 1, select("#", ...) do parts[i] = tostring((select(i, ...))) end
  return name .. "(" .. table.concat(parts, ", ") .. ")"
end

-- Operations that change engine state the test cannot restore. The test build calls this in front of each of
-- them, in copies of the scripts: number > 0 in the old run (the operation does not run; it belongs to the
-- innermost test only), number < 0 in the new run (it runs, so every test whose new version is running sees it).
-- Operation hooks cannot do this: a hook cannot skip an operation (every return value except true makes the
-- engine treat it as a failed condition), and it also sees operations of engine callbacks (tested December 2026).
local function inv_read(t)
  local cap = game.op.troop_get_inventory_capacity(t)
  local s = {gold = game.op.store_troop_gold(t), cap = cap, item = {}, mod = {}, amount = {}}
  for i = 0, cap - 1 do
    local item = game.op.troop_get_inventory_slot(t, i)
    s.item[i] = item
    if item >= 0 then
      s.mod[i] = game.op.troop_get_inventory_slot_modifier(t, i)
      if game.op.troop_inventory_slot_get_item_max_amount(t, i) > 0 then
        s.amount[i] = game.op.troop_inventory_slot_get_item_amount(t, i)
      end
    end
  end
  return s
end

local function inv_write(t, s)
  local cap = math.max(s.cap, game.op.troop_get_inventory_capacity(t))
  for i = 0, cap - 1 do
    local item = s.item[i] or -1
    game.troop_set_inventory_slot(t, i, item)
    if item >= 0 then
      game.troop_set_inventory_slot_modifier(t, i, s.mod[i] or 0)
      if s.amount[i] then game.troop_inventory_slot_set_item_amount(t, i, s.amount[i]) end
    end
  end
  local gold = game.op.store_troop_gold(t)
  if gold < s.gold then game.troop_add_gold(t, s.gold - gold) elseif gold > s.gold then
    game.troop_remove_gold(t, gold - s.gold) end
end

local function inv_diff(t, a, b)
  if a.gold ~= b.gold then return "troop " .. t .. " gold old " .. a.gold .. " new " .. b.gold end
  for i = 0, math.max(a.cap, b.cap) - 1 do
    if (a.item[i] or -1) ~= (b.item[i] or -1) or a.mod[i] ~= b.mod[i] or a.amount[i] ~= b.amount[i] then
      return string.format("troop %%d inventory slot %%d old item %%s/%%s/%%s new item %%s/%%s/%%s", t, i,
        tostring(a.item[i]), tostring(a.mod[i]), tostring(a.amount[i]), tostring(b.item[i]), tostring(b.mod[i]),
        tostring(b.amount[i]))
    end
  end
  return nil
end

local function hosted(h)
  local list = {}
  for r = 0, game.op.party_get_num_attached_parties(h) - 1 do
    list[#list + 1] = game.op.party_get_attached_party_with_rank(h, r)
  end
  return list
end

local function save_host(h)
  if h == nil or h < 0 then return end
  for i = 1, #D.stack do
    local f = D.stack[i]
    if f.host_pre[h] == nil then
      f.host_pre[h] = hosted(h)
      f.hosts[#f.hosts + 1] = h
    end
  end
end

local function restore_hosts(f)
  for _, h in ipairs(f.hosts) do
    for _, p in ipairs(hosted(h)) do game.party_detach(p) end
  end
  for _, h in ipairs(f.hosts) do
    for _, p in ipairs(f.host_pre[h]) do game.party_attach_to_party(p, h) end
  end
end

local function same_list(a, b)
  if #a ~= #b then return false end
  for i = 1, #a do if a[i] ~= b[i] then return false end end
  return true
end

function acan_diff_record(number, ...)
  local name = D.recorded[math.abs(number)] or ("operation " .. tostring(number))
  if name == "party_detach" or name == "party_attach_to_party" then
    local p = (select(1, ...))
    save_host(game.op.party_get_attached_to(p))
    if name == "party_attach_to_party" then save_host((select(2, ...))) end
  end
  if name == "party_add_members" then
    local p, t = (select(1, ...)), (select(2, ...))
    for i = 1, #D.stack do
      local f = D.stack[i]
      if f.phase == "old" then
        f.added[#f.added + 1] = {p = p, t = t, n = game.op.party_count_members_of_type(p, t)}
      end
    end
  end
  if D.inventory[name] then
    local t = (select(1, ...))
    for i = 1, #D.stack do
      local f = D.stack[i]
      if f.inv_pre[t] == nil then
        f.inv_pre[t] = inv_read(t)
        f.troops[#f.troops + 1] = t
      end
    end
  end
  if D.ignore["op " .. name] then return end
  local text = op_text(name, ...)
  if number > 0 then
    local f = D.stack[#D.stack]
    if f then
      if f.phase == "old" then f.ops_old[#f.ops_old + 1] = text else f.ops_new[#f.ops_new + 1] = text end
    end
  else
    for i = 1, #D.stack do
      local f = D.stack[i]
      if f.phase == "new" then f.ops_new[#f.ops_new + 1] = text end
    end
  end
end

local function hook(on)
  for _, kind in ipairs(D.kinds) do
    game.hookOperation(kind .. "_set_slot", on and on_slot(kind) or nil)
  end
  D.hooked = on
end

local function seed_check()
  local seed = game.op.store_random_in_range(1, 1000000000)
  local a, b = {}, {}
  game.set_random_seed(seed)
  for i = 1, 5 do a[i] = game.op.store_random_in_range(0, 1000000000) end
  game.set_random_seed(seed)
  for i = 1, 5 do b[i] = game.op.store_random_in_range(0, 1000000000) end
  local same = true
  for i = 1, 5 do if a[i] ~= b[i] then same = false end end
  D.seed = same
  acan_log("diff seed check " .. (same and "ok" or "FAILED: reseeding does not repeat the random numbers"))
end

local function snapshot(s, into)
  for _, r in ipairs(s.regs) do into.regs[r] = game.reg[r] end
  for _, r in ipairs(s.sregs) do into.sregs[r] = game.sreg[r] end
  for _, g in ipairs(s.gvars) do into.gvars[g] = game.gvar[g] end
end

local function restore(s, from)
  for _, r in ipairs(s.regs) do game.reg[r] = from.regs[r] end
  for _, r in ipairs(s.sregs) do game.sreg[r] = from.sregs[r] end
  for _, g in ipairs(s.gvars) do game.gvar[g] = from.gvars[g] end
end

function acan_diff_begin(number)
  if D.seed == nil then seed_check() end
  local s = D.scripts[number]
  s.calls = s.calls + 1
  local f = {s = s, phase = "old", pre = {}, keys = {}, ops_old = {}, ops_new = {}, inv_pre = {}, troops = {},
             host_pre = {}, hosts = {}, added = {},
             before = {regs = {}, sregs = {}, gvars = {}}, old = {regs = {}, sregs = {}, gvars = {}}, mutation = 1}
  snapshot(s, f.before)
  if #D.stack == 0 then hook(true) end
  D.stack[#D.stack + 1] = f
end

function acan_diff_mid(ok, draw)
  local f = D.stack[#D.stack]
  f.ok_old, f.draw_old = ok, draw
  snapshot(f.s, f.old)
  for i = #f.added, 1, -1 do
    local a = f.added[i]
    local extra = game.op.party_count_members_of_type(a.p, a.t) - a.n
    if extra > 0 then game.party_remove_members(a.p, a.t, extra) end
  end
  restore(f.s, f.before)
  f.slot_old = {}
  for _, k in ipairs(f.keys) do
    f.slot_old[k.key] = game.op[k.kind .. "_get_slot"](k.obj, k.slot)
    game.op[k.kind .. "_set_slot"](k.obj, k.slot, f.pre[k.key])
  end
  f.inv_old = {}
  for _, t in ipairs(f.troops) do
    f.inv_old[t] = inv_read(t)
    inv_write(t, f.inv_pre[t])
  end
  f.host_old = {}
  for _, h in ipairs(f.hosts) do f.host_old[h] = hosted(h) end
  restore_hosts(f)
  f.phase = "new"
  if D.selftest then
    f.mutation = (f.s.calls %% #D.mutations) + 1
    game.gvar.acan_diff_mutation = f.mutation - 1
  end
end

local function compare(f)
  local s, found, cats = f.s, {}, {}
  local function add(cat, text)
    cats[cat] = true
    found[#found + 1] = cat .. ": " .. text
  end
  local ok_new, draw_new = f.ok_new, f.draw_new
  if f.ok_old ~= ok_new then add("fail", "old " .. (f.ok_old == 1 and "succeeded" or "failed") .. ", new " ..
                                 (ok_new == 1 and "succeeded" or "failed")) end
  if f.draw_old ~= draw_new then add("random", "different number of random numbers used") end
  for _, r in ipairs(s.regs) do
    local v = game.reg[r]
    if v ~= f.old.regs[r] and not D.ignore["reg " .. r] then add("reg", "reg" .. r .. " old " .. show(f.old.regs[r]) .. " new " .. show(v)) end
  end
  for _, r in ipairs(s.sregs) do
    local v = game.sreg[r]
    if v ~= f.old.sregs[r] and not D.ignore["sreg " .. r] then add("sreg", "s" .. r .. " old " .. show(f.old.sregs[r]) .. " new " .. show(v)) end
  end
  for _, g in ipairs(s.gvars) do
    local v = game.gvar[g]
    if v ~= f.old.gvars[g] then add("global", "$" .. g .. " old " .. show(f.old.gvars[g]) .. " new " .. show(v)) end
  end
  for _, k in ipairs(f.keys) do
    local v = game.op[k.kind .. "_get_slot"](k.obj, k.slot)
    local o = f.slot_old[k.key]
    if o == nil then o = f.pre[k.key] end
    if v ~= o and not D.ignore[k.kind .. " " .. k.slot] and not D.ignore[k.kind .. " object " .. k.obj] then add("slot", k.kind .. " " .. k.obj .. " slot " .. k.slot .. " old " .. show(o) .. " new " .. show(v)) end
  end
  for _, t in ipairs(f.troops) do
    local text = inv_diff(t, f.inv_old[t] or f.inv_pre[t], inv_read(t))
    if text then add("inventory", text) end
  end
  for _, h in ipairs(f.hosts) do
    local now, before = hosted(h), (f.host_old[h] or f.host_pre[h])
    if not same_list(now, before) then
      add("attached", "party " .. h .. " attached parties old {" .. table.concat(before, ", ") .. "} new {" ..
          table.concat(now, ", ") .. "}")
    end
  end
  local n = math.max(#f.ops_old, #f.ops_new)
  for i = 1, n do
    if f.ops_old[i] ~= f.ops_new[i] then
      add("op", "operation #" .. i .. " old " .. tostring(f.ops_old[i] or "(none)") .. " new " ..
          tostring(f.ops_new[i] or "(none)"))
      break
    end
  end
  if #found > 0 and #f.ops_new > 0 then
    local shown = {}
    for i = 1, math.min(#f.ops_new, 4) do shown[i] = f.ops_new[i] end
    f.context = "context: " .. #f.ops_new .. " recorded operations in the new run: " ..
      table.concat(shown, "; ") .. (#f.ops_new > 4 and "; ..." or "")
  end
  return found, cats
end

function acan_diff_end(ok, draw)
  local f = D.stack[#D.stack]
  f.ok_new, f.draw_new = ok, draw
  local found, cats = compare(f)
  D.stack[#D.stack] = nil
  if #D.stack == 0 then hook(false) end
  local s = f.s
  if D.selftest then
    game.gvar.acan_diff_mutation = 0
    local m = s.mut[f.mutation]
    m.calls = m.calls + 1
    local want = D.mutations[f.mutation]
    if (want == "none" and #found == 0) or (want ~= "none" and cats[want]) then m.found = m.found + 1 end
    if want ~= "none" then return end
  end
  if #found > 0 then
    s.bad = s.bad + 1
    for c in pairs(cats) do s.cats[c] = (s.cats[c] or 0) + 1 end
    if s.shown < D.max_details then
      s.shown = s.shown + 1
      acan_log("DIFF " .. s.name .. " call " .. s.calls .. ": " .. found[1])
      for i = 2, math.min(#found, 6) do acan_log("  " .. found[i]) end
      if #found > 6 then acan_log("  ... " .. (#found - 6) .. " more") end
      if f.context then acan_log("  " .. f.context) end
    end
  end
end

function acan_dump_diff(path)
  local out = io.open(path, "w")
  out:write("seed " .. tostring(D.seed) .. "\n")
  out:write("open " .. #D.stack .. "\n")
  for number, s in pairs(D.scripts) do
    local cats = {}
    for c, n in pairs(s.cats) do cats[#cats + 1] = c .. "=" .. n end
    out:write(string.format("script %%d %%s %%d %%d %%s\n", number, s.name, s.calls, s.bad, table.concat(cats, ",")))
    if D.selftest then
      for m = 1, #D.mutations do
        out:write(string.format("selftest %%d %%s %%d %%d\n", number, D.mutations[m], s.mut[m].calls, s.mut[m].found))
      end
    end
  end
  out:close()
end
'''


# -- results ----------------------------------------------------------------------------------------------------

def results(spec, text, log):
    """acan_diff.txt + the DIFF lines of the harness log -> report dict."""
    out = {"seed_ok": None, "open": 0, "scripts": [], "selftest": [], "details": [], "warnings": spec["warnings"],
           "base": spec["base"], "selftest_run": spec["selftest"],
           "ignored": [i["text"] for i in spec.get("ignore", []) + spec.get("ignore_objects", [])] +
                      ["reg%d" % r for r in spec.get("ignore_regs", [])] +
                      ["s%d" % r for r in spec.get("ignore_sregs", [])] + spec.get("ignore_ops", [])}
    by_number = {}
    for line in (text or "").splitlines():
        parts = line.split()
        if not parts:
            continue
        if parts[0] == "seed":
            out["seed_ok"] = {"true": True, "false": False}.get(parts[1])
        elif parts[0] == "open":
            out["open"] = int(parts[1])
        elif parts[0] == "script" and len(parts) >= 5:
            cats = dict(c.split("=") for c in parts[5].split(",")) if len(parts) > 5 and parts[5] else {}
            row = {"number": int(parts[1]), "name": parts[2], "calls": int(parts[3]), "differing": int(parts[4]),
                   "categories": {k: int(v) for k, v in cats.items()}}
            by_number[row["number"]] = row
        elif parts[0] == "selftest" and len(parts) == 5:
            out["selftest"].append({"number": int(parts[1]), "mutation": parts[2], "calls": int(parts[3]),
                                    "detected": int(parts[4])})
    for item in spec["scripts"]:
        row = by_number.get(item["number"], {"number": item["number"], "name": item["name"], "calls": 0,
                                             "differing": 0, "categories": {}})
        row.update({"regs": item["regs"], "sregs": item["sregs"], "globals": item["globals"], "hooks": item["hooks"]})
        out["scripts"].append(row)
    lines = (log or "").splitlines()
    for i, line in enumerate(lines):
        if line.startswith("DIFF "):
            entry = [line[5:]]
            for following in lines[i + 1:i + 8]:
                if not following.startswith("  "):
                    break
                entry.append(following.strip())
            out["details"].append(entry)
    return out


def verdict(report):
    """(ok, problems)"""
    problems = []
    if report["seed_ok"] is not True:
        problems.append("seed check %s" % ("failed" if report["seed_ok"] is False else "did not run"))
    for row in report["scripts"]:
        if row["calls"] == 0:
            problems.append("%s was never called" % row["name"])
        if row["differing"]:
            problems.append("%s: %d of %d calls differ" % (row["name"], row["differing"], row["calls"]))
    if report["selftest_run"]:
        names = {row["number"]: row["name"] for row in report["scripts"]}
        for row in report["selftest"]:
            # Calls without a mutation are counted as real differences above.
            if row["mutation"] == "none":
                continue
            if row["calls"] == 0:
                problems.append("selftest %s %s: never tried (too few calls)" % (names.get(row["number"]),
                                                                                 row["mutation"]))
            elif row["detected"] != row["calls"]:
                problems.append("selftest %s %s: detected in %d of %d calls" % (
                    names.get(row["number"]), row["mutation"], row["detected"], row["calls"]))
    return not problems, problems
