"""Tasks executed by the worker process on one loaded module system."""
import hashlib

SAVEGAME_LISTS = ["trp", "p", "fac", "qst", "itm", "pt", "scn", "icon"]
SAVEGAME_NAMES = {"trp": "troops", "p": "parties", "fac": "factions", "qst": "quests", "itm": "items",
                  "pt": "party templates", "scn": "scenes", "icon": "map icons"}


def load(ms):
    from .blocks import Program
    from .loader import ModuleSystem
    from .opinfo import Operations
    module_system = ModuleSystem(ms)
    return Program(module_system, Operations(module_system))


def run(request):
    program = load(request["ms"])
    result = {}
    if "messages" in request:
        from . import compiling
        compiling.locate(request["messages"], program)
        result["messages"] = request["messages"]
    if request.get("check"):
        result.update(check(program))
    if request.get("explain"):
        from . import explain
        result["explain"] = explain.explain(program, request["explain"], request.get("domains", True))
    if request.get("plan_counters") is not None:
        from . import counters
        result["plan"] = counters.plan(program, request["plan_counters"])
    if request.get("diff_info"):
        from . import difftest
        wanted = request["diff_info"]
        result["diff"] = difftest.info(program, wanted["names"], wanted.get("source", False))
        result["constants"] = {name: getattr(program.ms.constants, name, None) for name in wanted.get("resolve", [])}
        from .blocks import identifier
        ids = {}
        for name in wanted.get("resolve_ids", []):
            prefix, _, rest = name.lower().partition("_")
            ids[name] = program.index.get(prefix, {}).get(identifier(rest))
        result["ids"] = ids
    if request.get("blocks"):
        result["blocks"] = block_table(program)
    return result


def check(program):
    from . import checks
    from .cost import Cost
    found = checks.Checker(program).run()
    merged = {}
    for item in found:
        key = item.fingerprint
        if key in merged:
            merged[key].count += 1
        else:
            merged[key] = item
    findings = [item.as_dict() | {"count": item.count} for item in merged.values()]
    cost = {}
    for row in Cost(program).rates():
        cost["%s|%s" % (row["block"], row["role"])] = row
    return {"findings": findings, "structure": structure(program), "cost": cost}


def structure(program):
    """What existing savegames depend on: entity order and the order of triggers."""
    out = {}
    for prefix in SAVEGAME_LISTS:
        table = program.index[prefix]
        out[prefix] = [name for name, _ in sorted(table.items(), key=lambda x: x[1])]
    for kind in ("simple_trigger", "trigger"):
        seen, order = set(), []
        for block in program.blocks:
            if block.kind == kind and block.owner not in seen:
                seen.add(block.owner)
                text = "\n".join(program.show(op) for op in block.ops[:12])
                order.append("%s %s" % (block.event, hashlib.sha1(text.encode()).hexdigest()[:10]))
        out[kind] = order
    return out


def block_table(program):
    """file:line ranges of blocks, used to map engine messages (profile names, script errors) to the source."""
    import re
    shared = re.compile(r"^mt\.[^(]*\(#(\d+)\)\..*\(#(\d+)\)\.(condition|consequence)$")
    rows = []
    for block in program.blocks:
        for alias in (block.extra or {}).get("aliases", []):  # trigger lists shared by several templates
            m = shared.match(alias)
            if m:
                rows.append({"kind": "mission", "name": block.name, "owner": int(m.group(1)), "role": m.group(3),
                             "event": None, "compiler_name": alias, "file": block.file, "line": block.line,
                             "extra": {"number": int(m.group(2))}, "lines": [op.line for op in block.ops]})
        rows.append({"kind": block.kind, "name": block.name, "owner": block.owner, "role": block.role,
                     "event": block.event if isinstance(block.event, (int, float, str)) else None,
                     "compiler_name": block.compiler_name, "file": block.file, "line": block.line,
                     "extra": {k: v for k, v in (block.extra or {}).items() if k in ("number", "template")},
                     "lines": [op.line for op in block.ops]})
    return rows
