"""All static checks on one module. Produces findings with a level, a location and a stable fingerprint.

error    almost certainly a bug; a new one fails the check
warning  suspicious; a new one is reported but does not fail
info     usually intended (switched-off code, exhaustive else chains); shown with --all
"""
from . import analysis, values as V
from .blocks import Const, Global, Local, Reg, Text, Unknown
from .opinfo import WSE_MARK

TEXT = {
    "never": "condition can never be true",
    "always": "condition is always true",
    "dead-else": "this else_try can never run",
    "dead-loop": "loop never runs",
    "empty-random": "random range is empty",
    "dead-alternative": "this alternative can never be true",
    "wse2-unguarded": "WSE2 operation without vanilla guard",
    "operands-missing": "operand missing (counts as 0)",
    "operands-extra": "too many operands",
    "params-missing": "call passes fewer parameters than the script reads (missing ones are 0)",
    "params-extra": "call passes parameters the script never reads",
    "wrong-entity": "operand has the wrong entity type",
    "global-never-set": "global variable is read but never set (always 0)",
    "global-never-read": "global variable is set but never read",
    "script-unused": "script is never called",
    "menu-unused": "menu is never opened",
    "presentation-unused": "presentation is never started",
    "mission-unused": "mission template is never used",
    "recursion": "script calls itself without an exit condition before the call",
    "slot-type": "slot belongs to a different kind of object",
    "maybe-unset": "local variable may be unset here",
    "neg-call-script": "neg has no effect on call_script",
    "slot-overlap": "computed slot array runs into named slots",
    "id-out-of-block": "computed reference reaches past the end of its list",
    "parallel-order": "two lists indexed by the same offset do not line up",
    "zero-sentinel": "0 is a real entity here, -1 means none",
    "range-end": "constant lies outside the begin/end range of its group",
    "stale-id-import": "a single real compile exports outdated numbers here",
}
REPEATED = 4  # this many identical findings in one block are one finding with a count

ENTITY_KINDS = {"trp", "p", "fac", "itm", "qst", "scn", "pt", "script", "mnu", "mt", "prsnt", "spr", "psys", "icon", "snd"}
PARAM_KIND = {
    "troop_id": "trp", "troop_no": "trp", "party_id": "p", "party_no": "p", "faction_id": "fac", "faction_no": "fac",
    "item_id": "itm", "item_kind_id": "itm", "item_kind_no": "itm", "item_no": "itm", "quest_id": "qst",
    "quest_no": "qst", "scene_id": "scn", "site_no": "scn", "party_template_id": "pt", "party_template_no": "pt",
    "script_id": "script", "menu_id": "mnu", "mission_template_id": "mt", "presentation_id": "prsnt",
    "scene_prop_id": "spr", "scene_prop_kind_no": "spr", "particle_system_id": "psys", "par_sys_id": "psys",
    "map_icon_id": "icon", "sound_id": "snd",
}
# Slot operations are also used on purpose with other objects' IDs (a troop as a plain array of numbers).
NOT_CHECKED = {"call_script"}


class Result:
    __slots__ = ("check", "level", "file", "line", "block", "op", "detail", "scope", "count", "source", "cause")

    def __init__(self, check, level, file, line, block, op, detail, scope="", source="", cause=""):
        self.check, self.level, self.file, self.line = check, level, file, line
        self.block, self.op, self.detail, self.scope = block, op, detail, scope
        self.source, self.cause = source, cause
        self.count = 1

    @property
    def fingerprint(self):
        return "|".join((self.check, self.file or "", self.block, self.op))

    def as_dict(self):
        return {"check": self.check, "level": self.level, "file": self.file, "line": self.line, "block": self.block,
                "op": self.op, "detail": self.detail, "scope": self.scope, "fingerprint": self.fingerprint,
                "source": self.source, "cause": self.cause,
                "text": TEXT.get(self.check, self.check)}


class Checker:
    def __init__(self, program):
        self.program = program
        self.operations = program.operations
        self.analyzer = analysis.Analyzer(program)
        self.results = []
        self.domains = None

    def run(self):
        self.flow()
        self.operands()
        self.globals()
        self.unused()
        self.slot_types()
        self.indexing()
        self.layout()
        return self.results

    # -- computed indexes and constant layout -------------------------------------------------------------

    def indexing(self):
        from .indexing import Indexing
        Indexing(self).run(self.analyzer.index_uses)

    def layout(self):
        from . import layout
        for line, end, member, detail in layout.check(self.program):
            self.results.append(Result("range-end", "error", "module_constants.py", line, "", "%s / %s" % (end, member),
                                       detail, source=self.source("module_constants.py", line)))

    # -- paths, conditions, loops ---------------------------------------------------------------------------

    def _sweep(self, record, collect):
        an = self.analyzer
        an.record = record
        found = []
        previous = None
        for block in self.program.blocks:
            wse2 = None
            if block.role == "consequence" and previous is not None and previous[0].role == "condition" \
                    and previous[0].kind == block.kind and previous[0].owner == block.owner:
                wse2 = previous[1]
            state, _ = an.run(block, reporting=collect, wse2=wse2)
            previous = (block, state.wse2 if state is not None else None)
            if collect:
                found += [(block, f) for f in an.findings]
        an.record = None
        return found

    def flow(self):
        an = self.analyzer
        an.domains = None
        first = analysis.Domains()
        local = self._sweep(first, True)
        # second collection pass: script parameters (e.g. a slot number passed to a script) are known now
        an.domains = first
        second = analysis.Domains()
        self._sweep(second, False)
        an.domains = self.domains = second
        an.collect = True
        module = self._sweep(None, True)
        an.collect = False
        proven = set()
        for block, f in local:
            proven.add((id(f.op), f.check))
            self._flow_result(block, f, "proven")
        for block, f in module:
            if (id(f.op), f.check) not in proven:
                self._flow_result(block, f, "module")

    def _flow_result(self, block, f, scope):
        proven = scope == "proven"
        if f.excuse:
            level = "info"
        elif f.check in ("never", "dead-loop", "empty-random", "wse2-unguarded"):
            level = "error" if proven else "warning"
        elif f.check == "dead-else":
            level = "error" if proven and self._unconditional(block, f.op) else "warning" if proven else "info"
        elif f.check in ("always", "dead-alternative"):
            level = "warning" if proven else "info"
        elif f.check == "maybe-unset":
            if not proven:
                return
            level = "warning"
        else:
            level = "warning"
        source = self.source(f.op.file, f.op.line)
        detail = self.name_values(f.detail, source) + (" [%s]" % f.excuse if f.excuse else "")
        self._add(f.check, level, block, f.op, detail, scope, self._cause_text(f.cause, f.op, scope))

    def _unconditional(self, block, head):
        """Does a branch without any condition precede this else_try?"""
        for node in self._nodes(self.analyzer.tree(block)):
            if head in node.heads:
                for branch, branch_head in zip(node.branches, node.heads):
                    if branch_head is head:
                        return False
                    if not self._can_fail(branch):
                        return True
        return False

    def _can_fail(self, branch):
        for node in branch:
            if isinstance(node, analysis.Try):
                continue
            info = self.operations.get(node.code)
            if info is not None and info.can_fail or node.code == analysis.CALL_SCRIPT:
                return True
        return False

    def _nodes(self, tree):
        for node in tree:
            if isinstance(node, analysis.Try):
                yield node
                for branch in node.branches:
                    yield from self._nodes(branch)

    def _add(self, check, level, block, op, detail, scope="", cause=""):
        self.results.append(Result(check, level, op.file, op.line, block.name, self.program.show(op), detail, scope,
                                   self.source(op.file, op.line), cause))

    # -- readable output --------------------------------------------------------------------------------------

    def source(self, file, line):
        """The source line as written (constants by name)."""
        if not file or not line:
            return ""
        cache = self.__dict__.setdefault("_sources", {})
        if file not in cache:
            path = self.program.ms.ms / file
            cache[file] = path.read_text(encoding="utf-8", errors="replace").splitlines() if path.exists() else []
        lines = cache[file]
        return lines[line - 1].strip() if 0 < line <= len(lines) else ""

    def _cause_text(self, cause, op, scope):
        if not cause:
            return "values that the whole module assigns" if scope == "module" else ""
        parts, tests = [], []
        for file, line, kind in cause:
            if line == op.line and file == op.file:
                continue
            where = "%s:%d" % (file, line) if file != op.file else "line %d" % line
            if kind == "set":
                parts.append("set at " + where)
            else:
                tests.append(str(line) if file == op.file else where)
        if tests:
            parts.append("narrowed by the condition%s at line%s %s" % (
                "s" if len(tests) > 1 else "", "s" if len(tests) > 1 else "", ", ".join(tests[-5:])))
        return "; ".join(parts)

    def name_values(self, detail, source):
        """Replace numbers in the value description by the constants used in the source line."""
        import re
        names = self._names_for(source)
        if not names or "can only be" not in detail and "compares" not in detail:
            return detail

        def swap(m):
            return names.get(int(m.group(0)), m.group(0))
        head, sep, tail = detail.partition("can only be ") if "can only be" in detail else ("", "", detail)
        return head + sep + re.sub(r"(?<![\w.@])-?\d+(?![\w])|(?<=\.\.)-?\d+(?![\w])", swap, tail)

    def _names_for(self, source):
        """{value: constant name} for the constant families (lrep_, spt_, trp_...) used on the line."""
        import re
        tables = self.__dict__.setdefault("_families", {})
        out = {}
        constants = vars(self.program.ms.constants)
        for word in re.findall(r"(?<![\w$:])([a-z][a-z0-9]*_)[a-z0-9_]+\b", source):
            if word in ("slot_", "script_", "dplmc_", "str_") or word in tables and tables[word] is None:
                continue
            if word not in tables:
                quoted = word[:-1]
                if quoted in self.program.index and ('"%s' % word) in source:
                    table = {i: '%s%s' % (word, n) for n, i in self.program.index[quoted].items()}
                else:
                    table = {}
                    for name, value in constants.items():
                        if name.startswith(word) and isinstance(value, int) and not isinstance(value, bool):
                            table.setdefault(value, []).append(name)
                    table = {v: n[0] for v, n in table.items() if len(n) == 1}
                tables[word] = table or None
            if tables[word]:
                out.update(tables[word])
        return out

    # -- operands -----------------------------------------------------------------------------------------

    def operands(self):
        for block in self.program.blocks:
            for op in block.ops:
                info = self.operations.get(op.code)
                if info is None:
                    self._add("operands-extra", "error", block, op, "unknown operation code %d" % op.code)
                    continue
                if op.code == analysis.CALL_SCRIPT:
                    if op.neg:
                        # The engine ignores the neg flag on call_script: the line fails when the script fails,
                        # so (neg|call_script, "script_cf_x") does the opposite of what it says.
                        self._add("neg-call-script", "error", block, op,
                                  "the engine ignores neg here; set a flag in a try_begin block and test the flag")
                    self._call(block, op)
                    continue
                count, need = len(op.args), info.required_core
                if count < need:
                    missing = ", ".join("<%s>" % p.name for p in info.params[count:info.required])
                    self._add("operands-missing", "error" if info.is_core else "warning", block, op,
                              "%s needs %d operands, missing %s" % (info.name, info.required, missing))
                elif count > len(info.params) and not info.variadic:
                    # The engine ignores surplus operands; on core operations they show a misunderstanding,
                    # e.g. (eq, ":x", 1, 5) written for is_between.
                    harmful = info.name in ("eq", "ge", "gt", "is_between", "store_random") or (
                        info.name.startswith(("val_", "store_")) and info.lhs and not info.can_fail)
                    self._add("operands-extra", "error" if harmful else "info", block, op,
                              "%s takes %d operands, has %d" % (info.name, len(info.params), count))
                if info.name in NOT_CHECKED or "_slot" in info.name:
                    continue
                for arg, param in zip(op.args, info.params):
                    if arg.__class__ is Const and arg.kind in ENTITY_KINDS:
                        wanted = PARAM_KIND.get(param.name)
                        if wanted and wanted != arg.kind:
                            self._add("wrong-entity", "error", block, op,
                                      "<%s> is %r, expected %s_..." % (param.name, arg, wanted))
                if info.name in ("eq",) and len(op.args) == 2 and all(a.__class__ is Const and a.kind in ENTITY_KINDS
                                                                      for a in op.args):
                    if op.args[0].kind != op.args[1].kind:
                        self._add("wrong-entity", "error", block, op, "compares different entity types")

    def _call(self, block, op):
        target = op.args[0] if op.args else None
        if not (isinstance(target, Const) and target.kind == "script"):
            if isinstance(target, Unknown) or target is None:
                self._add("operands-missing", "error", block, op, "script cannot be resolved")
            return
        name = self.analyzer.script_name(target.value)
        summary = self.analyzer.summaries.get(name)
        if summary is None or name.startswith(("game_", "wse_")):
            return
        given = len(op.args) - 1
        if given < summary.params:
            self._add("params-missing", "error", block, op, "script_%s reads %d parameters, gets %d"
                      % (name, summary.params, given))
        elif given > summary.params:
            self._add("params-extra", "info", block, op, "script_%s reads %d parameters, gets %d"
                      % (name, summary.params, given))

    # -- globals ------------------------------------------------------------------------------------------

    def globals(self):
        reads, writes = {}, {}
        for block in self.program.blocks:
            for op in block.ops:
                info = self.operations.get(op.code)
                for i, arg in enumerate(op.args):
                    if arg.__class__ is Global:
                        written = i == 0 and info is not None and info.writes_first
                        (writes if written else reads).setdefault(arg.name, []).append((block, op))
                        if written and info.name.startswith("val_"):
                            pass
        for name in sorted(reads.keys() - writes.keys()):
            block, op = reads[name][0]
            self._add("global-never-set", "warning", block, op, "$%s, %d reads" % (name, len(reads[name])))
            self.results[-1].block, self.results[-1].op = "", "$" + name
        texts = self._texts()
        for name in sorted(writes.keys() - reads.keys()):
            if "$" + name in texts:
                continue
            block, op = writes[name][0]
            self._add("global-never-read", "info", block, op, "$%s" % name)
            self.results[-1].block, self.results[-1].op = "", "$" + name

    def _texts(self):
        return ""

    # -- unused entities ----------------------------------------------------------------------------------

    def unused(self):
        used = {kind: set() for kind in ("script", "mnu", "prsnt", "mt")}
        own = {}
        for block in self.program.blocks:
            for op in block.ops:
                for arg in op.args:
                    if arg.__class__ is Const and arg.kind in used:
                        if arg.kind == "script" and block.name == "script_" + (self.analyzer.script_name(arg.value) or ""):
                            own.setdefault(arg.value, 0)
                            continue
                        used[arg.kind].add(arg.value)
        source = {}
        for kind, module in (("mnu", "game_menus"), ("prsnt", "presentations"), ("mt", "mission_templates")):
            for prefix in ("%s_" % kind,):
                source[kind] = prefix
        used["mnu"] |= self._party_menus()
        texts = self._constants_text()
        for name, block in self.program.scripts.items():
            index = self.program.index["script"][name]
            if index in used["script"] or name.startswith(("game_", "wse_")) or '"script_%s"' % name in texts or not block.ops:
                continue
            self._add("script-unused", "info", block, block.ops[0], "script_" + name)
            self.results[-1].op = ""
        for kind, check, module in (("mnu", "menu-unused", "menu"), ("prsnt", "presentation-unused", "presentation"),
                                    ("mt", "mission-unused", "mission")):
            blocks = {}
            for block in self.program.blocks:
                if block.kind == module and block.ops:
                    blocks.setdefault(block.owner, block)
            for name, index in self.program.index[kind].items():
                if index in used[kind] or name.startswith(("game_", "start_")) or '"%s_%s"' % (kind, name) in texts:
                    continue
                block = blocks.get(index)
                if block is None:
                    continue
                self.results.append(Result(check, "info", block.file, block.line, "%s_%s" % (kind, name), "", ""))

    def _party_menus(self):
        out = set()
        for module, position in (("parties", 3), ("party_templates", 3)):
            for entry in self.program.ms.list(module):
                value = entry[position]
                operand = self.program.operand(value) if isinstance(value, (str, int)) else None
                if isinstance(operand, Const):
                    out.add(operand.value)
        return out

    def _constants_text(self):
        return (self.program.ms.ms / "module_constants.py").read_text(encoding="utf-8", errors="replace").lower()

    # -- slot naming (the existing helper script) ------------------------------------------------------------

    def slot_types(self):
        """aux_functions/check_slot_operations.py, cached per file content."""
        import hashlib
        import json
        from . import paths
        script = paths.REPO / "aux_functions" / "check_slot_operations.py"
        if not script.exists():
            return
        module = None
        version = hashlib.sha1(script.read_bytes()).hexdigest()[:10]
        cache_dir = paths.work_root() / "cache" / "slots"
        cache_dir.mkdir(parents=True, exist_ok=True)
        for path in sorted(self.program.ms.ms.glob("module_*.py")):
            key = hashlib.sha1(path.read_bytes()).hexdigest()
            cache = cache_dir / ("%s-%s.json" % (key, version))
            if cache.exists():
                issues = json.loads(cache.read_text())
            else:
                if module is None:
                    import importlib.util
                    spec = importlib.util.spec_from_file_location("check_slot_operations", script)
                    module = importlib.util.module_from_spec(spec)
                    spec.loader.exec_module(module)
                issues = [{k: v for k, v in i.items() if k != "file"} for i in module.check_file(path, {})]
                cache.write_text(json.dumps(issues))
            for issue in issues:
                self.results.append(Result("slot-type", "error", path.name, issue["line"], "", "%s(..., %s, ...)" % (
                    issue["op"], issue["slot"]), "expects a %s slot, %s is a %s slot" % (
                        issue["expected"], issue["slot"], issue["actual"])))


def compare(head, base):
    """Split head findings into new and known ones; also return those that disappeared."""
    remaining = {}
    for item in base:
        remaining[item["fingerprint"]] = remaining.get(item["fingerprint"], 0) + 1
    new, known = [], []
    for item in head:
        if remaining.get(item["fingerprint"], 0) > 0:
            remaining[item["fingerprint"]] -= 1
            known.append(item)
        else:
            new.append(item)
    gone = []
    for item in base:
        if remaining.get(item["fingerprint"], 0) > 0:
            remaining[item["fingerprint"]] -= 1
            gone.append(item)
    return new, known, gone
