"""Abstract interpreter for module system code.

Follows every path through a block and keeps, for each variable, the set of values it can hold. From that it
decides which conditions can never or must always hold, which branches and loops are dead, and how likely
each condition is. Unset variables, slots and missing operands are 0, as in the engine.

Two passes use it:
  local        only what the block itself shows (constants, random rolls, earlier conditions) -> "proven"
  module-wide  additionally the values that the whole module ever assigns to globals, slots and script
               parameters -> "module"
"""
import re

from . import values as V
from .blocks import Const, Global, Local, Reg, Text
from .opinfo import CALLBACKS, RELATIVE_HEALTH, RESULT_RANGE, WRITES_REG

TRY_BEGIN, ELSE_TRY, TRY_END, CALL_SCRIPT = 4, 5, 3, 1
ZERO = V.const(0)
MAX_LOOP_ROUNDS = 4

RESULT_KIND = {
    "store_faction_of_party": "fac", "store_troop_faction": "fac", "party_stack_get_troop_id": "trp",
    "party_prisoner_stack_get_troop_id": "trp", "agent_get_troop_id": "trp", "store_conversation_troop": "trp",
    "troop_get_upgrade_troop": "trp", "troop_get_inventory_slot": "itm", "agent_get_item_slot": "itm",
    "agent_get_wielded_item": "itm", "agent_get_item_id": "itm", "store_current_scene": "scn",
    "store_encountered_party": "p", "store_encountered_party2": "p", "agent_get_party_id": "p",
    "party_get_battle_opponent": "p", "party_get_attached_to": "p", "party_get_cur_town": "p",
    "party_get_template_id": "pt", "party_get_attached_party_with_rank": "p",
    # -1 when there is none
    "store_partner_quest": "qst", "store_partner_faction": "fac", "store_random_quest_in_range": "qst",
}
LOOP_KIND = {"try_for_parties": "p", "try_for_agents": "agent", "try_for_prop_instances": "prop",
             "try_for_players": "player"}
NAME_KIND = (
    (re.compile(r"(^|_)(faction|kingdom)(_no|_id|_?[12])?$"), "fac"),
    (re.compile(r"(^|_)(troop|lord|hero|npc)(_no|_id|_?[12])?$"), "trp"),
)
# Operations that leave engine state (quests, parties, agents, inventories...) as it is.
PURE_PREFIXES = (
    "store_", "str_", "get_", "val_", "position_", "init_position", "copy_position", "convert_", "display_",
    "tutorial_", "overlay_", "create_", "set_fixed_point", "entry_point_get", "party_get", "troop_get", "agent_get",
    "item_get", "faction_get", "quest_get", "scene_get", "team_get", "prop_instance_get", "scene_prop_get", "cur_",
    "mission_cam", "play_", "music_", "particle_", "set_trigger_result", "set_result_string", "options_get", "assign",
    "presentation_set", "set_container", "add_quest_note", "add_troop_note", "add_faction_note", "add_party_note",
    "dialog_box", "set_background_mesh", "set_game_menu_tableau", "party_set_slot", "troop_set_slot",
    "faction_set_slot", "quest_set_slot", "item_set_slot", "agent_set_slot", "scene_set_slot", "team_set_slot",
    "scene_prop_set_slot", "party_template_set_slot", "player_set_slot", "show_object_details", "shuffle_range",
)
SLOT_OPS = {}
for _type in ("troop", "party", "faction", "scene", "party_template", "agent", "quest", "item", "player", "team",
              "scene_prop"):
    SLOT_OPS[_type + "_set_slot"] = ("set", _type)
    SLOT_OPS[_type + "_get_slot"] = ("get", _type)
    SLOT_OPS[_type + "_slot_eq"] = ("eq", _type)
    SLOT_OPS[_type + "_slot_ge"] = ("ge", _type)
    SLOT_OPS[_type + "_slot_gt"] = ("gt", _type)


class Try:
    __slots__ = ("op", "branches", "heads")

    def __init__(self, op):
        self.op, self.branches, self.heads = op, [[]], [op]


class Loop(Try):
    __slots__ = ()


def parse(ops, operations):
    """Operation list -> tree of Op, Try and Loop nodes."""
    loops = {i.code for n, i in operations.by_name.items() if n.startswith("try_for_")}
    root = []
    stack = []
    current = root
    for op in ops:
        code = op.code
        if code == TRY_BEGIN or code in loops:
            node = Loop(op) if code in loops else Try(op)
            current.append(node)
            stack.append((node, current))
            current = node.branches[0]
        elif code == ELSE_TRY and stack:
            node = stack[-1][0]
            node.branches.append([])
            node.heads.append(op)
            current = node.branches[-1]
        elif code == TRY_END:
            if stack:
                _, current = stack.pop()
        elif code != ELSE_TRY:
            current.append(op)
    return root


def _merge_why(first, second):
    out = list(first)
    for item in second:
        if item not in out:
            out.append(item)
    return tuple(out[-8:])


def passed_rest(nodes, i):
    """True when only a few plain operations follow, as in (condition), (display_message, "@ERROR...")."""
    following = nodes[i + 1:]
    return 0 < len(following) <= 3 and all(n.__class__ not in (Try, Loop) for n in following)


class State:
    """assigned: locals that are set on every path to this point.
    off: variables that hold an offset into an entity list, (kind, base, values before the subtraction), from
         (store_sub, ":offset", ":center", "p_town_1")."""
    __slots__ = ("loc", "reg", "glo", "slot", "pred", "rel", "ver", "low", "high", "wse2", "assigned", "why", "off")

    def __init__(self):
        self.loc, self.reg, self.glo = {}, {}, {}
        self.slot, self.pred, self.rel, self.ver = {}, {}, {}, {}
        self.low = self.high = 1.0
        self.wse2 = None
        self.assigned = frozenset()
        self.why = {}
        self.off = {}

    def copy(self):
        new = State.__new__(State)
        new.loc, new.reg, new.glo = self.loc.copy(), self.reg.copy(), self.glo.copy()
        new.slot, new.pred = self.slot.copy(), self.pred.copy()
        new.rel, new.ver = self.rel.copy(), self.ver.copy()
        new.low, new.high, new.wse2 = self.low, self.high, self.wse2
        new.assigned = self.assigned
        new.why = self.why.copy()
        new.off = self.off.copy() if self.off else {}
        return new


class Summary:
    """What calling a script can do."""
    __slots__ = ("globals", "regs", "slots", "impure", "can_fail", "unknown", "calls", "params")

    def __init__(self):
        self.globals, self.regs, self.slots, self.calls = set(), set(), set(), set()
        self.impure = self.can_fail = self.unknown = False
        self.params = 0


class Note:
    """Result for one condition (or the last one of an OR group)."""
    __slots__ = ("op", "verdict", "low", "high", "reach_low", "reach_high", "left", "right", "group", "where")

    def __init__(self, op, verdict, low, high, reach_low, reach_high, left=None, right=None, group=1, where=0):
        self.op, self.verdict, self.low, self.high = op, verdict, low, high
        self.reach_low, self.reach_high, self.left, self.right = reach_low, reach_high, left, right
        self.group, self.where = group, where


class Finding:
    """excuse: why the result is probably intended ("switch", "exhaustive", "assertion"), or None."""
    __slots__ = ("check", "op", "detail", "excuse", "cause")

    def __init__(self, check, op, detail, excuse=None, cause=None):
        self.check, self.op, self.detail, self.excuse, self.cause = check, op, detail, excuse, cause


class Domains:
    """Values the module assigns anywhere, collected by a previous pass."""

    def __init__(self):
        self.globals, self.slots, self.params = {}, {}, {}
        self.wild_entity, self.wild_types = {}, {}
        self.free_scripts = set()
        self.started_quests = None

    def add_global(self, name, value):
        known = self.globals.get(name)
        self.globals[name] = V.join(known, value) if known is not None else V.join(ZERO, value)

    def add_param(self, script, index, value):
        key = (script, index)
        known = self.params.get(key)
        self.params[key] = V.join(known, value) if known is not None else V.Value(value.iv, value.kind)

    def add_slot(self, kind, entity, slot, value):
        value = V.Value(value.iv, value.kind)
        if slot.single:
            known = self.slots.get((kind, slot.lo))
            self.slots[kind, slot.lo] = V.join(known, value) if known is not None else V.join(ZERO, value)
        elif entity.single:  # a list kept in the slots of one particular troop, party...
            key = (kind, entity.lo)
            known = self.wild_entity.get(key)
            self.wild_entity[key] = V.join(known, value) if known is not None else V.join(ZERO, value)
        elif slot.count() <= 400:
            for n in slot.points():
                known = self.slots.get((kind, n))
                self.slots[kind, n] = V.join(known, value) if known is not None else V.join(ZERO, value)
        else:
            # slot number not known well: remember its range, it may hit any slot in there
            lo, hi = slot.lo, slot.hi
            writes = self.wild_types.setdefault(kind, {})
            known = writes.get((lo, hi))
            writes[lo, hi] = V.join(known, value) if known is not None else value

    def slot_value(self, kind, entity, slot):
        """Writes to computed slots ("wild") are array accesses in practice. A slot that is never written by
        its own number may be part of such an array, so nothing is known about it. A slot that is written by
        its own number can still be hit by a wild write (party_set_slot, ":center", ":cur_improvement", ...),
        so those values are added."""
        if not slot.single:
            return V.TOP
        value = self.slots.get((kind, slot.lo))
        wild = [v for (lo, hi), v in self.wild_types.get(kind, {}).items() if lo <= slot.lo <= hi]
        if value is None:
            if wild:
                return V.TOP
            value = ZERO
        for v in wild:
            value = V.join(value, v)
        if entity.single:
            wild = self.wild_entity.get((kind, entity.lo))
            if wild is not None:
                value = V.join(value, wild)
        return value


class Analyzer:
    def __init__(self, program):
        self.program = program
        self.operations = program.operations
        self.trees = {}
        self.summaries = {}
        self._version = 0
        self.domains = None
        self.record = None
        self.reporting = True
        self.notes, self.findings = [], []
        self.depth = 0
        self.alternative = 0
        self.switched = self.exhausted = False
        # collect: record additions of an entity or slot base and an offset (module-wide pass of checks.py)
        self.collect = False
        self.index_uses = []
        by_name = self.operations.by_name
        self.names = {info.code: info.name for info in self.operations.by_code.values()}
        self.eq, self.ge, self.gt = by_name["eq"].code, by_name["ge"].code, by_name["gt"].code
        self.assign_code = by_name["assign"].code
        self.adds = {by_name[n].code for n in ("store_add", "val_add") if n in by_name}
        self.subs = {by_name[n].code for n in ("store_sub", "val_sub") if n in by_name}
        self.stores = {by_name[n].code for n in ("store_add", "store_sub") if n in by_name}
        self.between = by_name["is_between"].code
        self.slot_ops = {by_name[n].code: spec for n, spec in SLOT_OPS.items() if n in by_name}
        self.vanilla = by_name["is_vanilla_warband"].code if "is_vanilla_warband" in by_name else -1
        self.pure = {info.code for info in self.operations.by_code.values()
                     if info.can_fail or info.name.startswith(PURE_PREFIXES)}
        self._build_summaries()
        self._handlers = self._make_handlers()

    def _locals_set(self, block):
        """Locals that some operation of the block assigns (others are reported by the compiler)."""
        names = set()
        for op in block.ops:
            info = self.operations.by_code.get(op.code)
            if op.args and op.args[0].__class__ is Local and info is not None and info.writes_first:
                names.add(op.args[0].name)
        return names

    def tree(self, block):
        tree = self.trees.get(id(block))
        if tree is None:
            tree = self.trees[id(block)] = parse(block.ops, self.operations)
        return tree

    # -- script summaries ---------------------------------------------------------------------------------

    def _build_summaries(self):
        ops = self.operations
        callbacks = {ops.by_name[k].code: v for k, v in CALLBACKS.items() if k in ops.by_name}
        writes_reg = {ops.by_name[k].code: v for k, v in WRITES_REG.items() if k in ops.by_name}
        self.writes_reg = writes_reg
        self.callbacks = callbacks
        loops = {i.code for n, i in ops.by_name.items() if n.startswith("try_for_")}
        shuffle = ops.by_name["shuffle_range"].code
        params = {ops.by_name["store_script_param_1"].code: 1, ops.by_name["store_script_param_2"].code: 2}
        param_n = ops.by_name["store_script_param"].code
        for name, block in self.program.scripts.items():
            s = self.summaries[name] = Summary()
            depth = 0
            for op in block.ops:
                code, info = op.code, ops.by_code.get(op.code)
                if code == TRY_BEGIN or code in loops:
                    depth += 1
                elif code == TRY_END:
                    depth -= 1
                if code == CALL_SCRIPT:
                    target = op.args[0] if op.args else None
                    if isinstance(target, Const) and target.kind == "script":
                        callee = self.script_name(target.value)
                        s.calls.add(callee)
                        if depth == 0:
                            s.calls.add(("depth0", callee))
                    else:
                        s.unknown = True
                    continue
                if info is None:
                    continue
                if info.can_fail and depth == 0:
                    s.can_fail = True
                if info.writes_first and op.args:
                    dest = op.args[0]
                    if isinstance(dest, Global):
                        s.globals.add(dest.name)
                    elif isinstance(dest, Reg):
                        s.regs.add(dest.index)
                if code in writes_reg:
                    s.regs.update(writes_reg[code])
                if code == shuffle:
                    s.regs.update(range(128))
                if code in callbacks:
                    s.calls.add(callbacks[code])
                spec = self.slot_ops.get(code)
                if spec and spec[0] == "set":
                    slot = op.args[1] if len(op.args) > 1 else None
                    s.slots.add((spec[1], slot.value if isinstance(slot, Const) else None))
                elif code not in self.pure and code not in (TRY_BEGIN, ELSE_TRY, TRY_END) and code not in loops:
                    s.impure = True
                if code in params:
                    s.params = max(s.params, params[code])
                elif code == param_n and len(op.args) > 1 and isinstance(op.args[1], Const):
                    s.params = max(s.params, op.args[1].value)
        changed = True
        while changed:
            changed = False
            for s in self.summaries.values():
                before = (len(s.globals), len(s.regs), len(s.slots), s.impure, s.can_fail, s.unknown)
                for callee in list(s.calls):
                    if isinstance(callee, tuple):
                        target = self.summaries.get(callee[1])
                        if target is not None and target.can_fail:
                            s.can_fail = True
                        continue
                    target = self.summaries.get(callee)
                    if target is None:
                        continue
                    s.globals |= target.globals
                    s.regs |= target.regs
                    s.slots |= target.slots
                    s.impure |= target.impure
                    s.unknown |= target.unknown
                if before != (len(s.globals), len(s.regs), len(s.slots), s.impure, s.can_fail, s.unknown):
                    changed = True

    def script_name(self, index):
        names = getattr(self, "_script_names", None)
        if names is None:
            names = self._script_names = {i: n for n, i in self.program.index["script"].items()}
        return names.get(index)

    # -- variables ----------------------------------------------------------------------------------------

    def fresh(self):
        self._version += 1
        return self._version

    def value(self, st, arg):
        if arg.__class__ is Const:
            return V.const(arg.value, arg.kind)
        if arg.__class__ is Local:
            return st.loc.get(arg.name, ZERO)
        if arg.__class__ is Global:
            known = st.glo.get(arg.name)
            return known if known is not None else self.global_domain(arg.name)
        if arg.__class__ is Reg:
            return st.reg.get(arg.index, V.TOP)
        return V.TOP

    def arg(self, st, op, i):
        """Operand value; a missing operand is 0."""
        return self.value(st, op.args[i]) if i < len(op.args) else ZERO

    def global_domain(self, name):
        if self.domains is None:
            return V.TOP
        return self.domains.globals.get(name, ZERO)

    def key(self, st, arg):
        if arg.__class__ is Const:
            return ("c", arg.value)
        if arg.__class__ is Local:
            return ("l", arg.name, st.ver.get(("l", arg.name), 0))
        if arg.__class__ is Global:
            return ("g", arg.name, st.ver.setdefault(("g", arg.name), 0))
        if arg.__class__ is Reg:
            return ("r", arg.index, st.ver.setdefault(("r", arg.index), 0))
        return ("t", id(arg))

    def argkey(self, st, op, i):
        return self.key(st, op.args[i]) if i < len(op.args) else ("c", 0)

    def _here(self, kind):
        op = self.cur_op
        return (op.file, op.line, kind) if op is not None and op.file else None

    @staticmethod
    def _why_key(arg):
        if arg.__class__ is Local:
            return ("l", arg.name)
        if arg.__class__ is Global:
            return ("g", arg.name)
        if arg.__class__ is Reg:
            return ("r", arg.index)
        return None

    def _note_set(self, st, key):
        here = self._here("set")
        if key is not None and here is not None:
            st.why[key] = (here,)

    def _note_test(self, st, key):
        here = self._here("test")
        if key is not None and here is not None:
            known = st.why.get(key, ())
            if here not in known:
                st.why[key] = (known + (here,))[-8:]

    def set(self, st, arg, value):
        key = self._why_key(arg)
        self._note_set(st, key)
        if st.off and key in st.off:
            del st.off[key]
        if arg.__class__ is Local:
            st.loc[arg.name] = value
            st.ver["l", arg.name] = self.fresh()
            if arg.name not in st.assigned:
                st.assigned = st.assigned | {arg.name}
        elif arg.__class__ is Global:
            st.glo[arg.name] = value
            st.ver["g", arg.name] = self.fresh()
            if self.record is not None:
                self.record.add_global(arg.name, value)
        elif arg.__class__ is Reg:
            st.reg[arg.index] = value
            st.ver["r", arg.index] = self.fresh()

    def refine(self, st, arg, value):
        """Narrow a variable after a condition; its content does not change."""
        self._note_test(st, self._why_key(arg))
        if arg.__class__ is Local:
            st.loc[arg.name] = value
        elif arg.__class__ is Global:
            st.glo[arg.name] = value
            st.ver.setdefault(("g", arg.name), 0)
        elif arg.__class__ is Reg:
            st.reg[arg.index] = value
            st.ver.setdefault(("r", arg.index), 0)

    # -- joining states -----------------------------------------------------------------------------------

    def join(self, states):
        states = [s for s in states if s is not None]
        if not states:
            return None
        out = states[0]
        for other in states[1:]:
            out = self._join2(out, other)
        return out

    def _join2(self, a, b):
        new = State.__new__(State)
        loc = {}
        for name, value in a.loc.items():
            other = b.loc.get(name)
            loc[name] = value if other is value else V.join(value, other if other is not None else ZERO)
        for name, value in b.loc.items():
            if name not in loc:
                loc[name] = V.join(value, ZERO)
        new.loc = loc
        new.reg = {i: (v if b.reg[i] is v else V.join(v, b.reg[i])) for i, v in a.reg.items() if i in b.reg}
        glo = {}
        for name in a.glo.keys() | b.glo.keys():
            x, y = a.glo.get(name), b.glo.get(name)
            if x is None:
                x = self.global_domain(name)
            if y is None:
                y = self.global_domain(name)
            glo[name] = x if x is y else V.join(x, y)
        new.glo = glo
        ver = {}
        for key in a.ver.keys() | b.ver.keys():
            x, y = a.ver.get(key, 0), b.ver.get(key, 0)
            ver[key] = x if x == y else self.fresh()
        new.ver = ver
        new.slot = {k: V.join(v, b.slot[k]) for k, v in a.slot.items() if k in b.slot}
        new.pred = {k: v for k, v in a.pred.items() if b.pred.get(k) is v}
        new.rel = {k: v | b.rel[k] for k, v in a.rel.items() if k in b.rel and v | b.rel[k] != 7}
        new.low, new.high = min(1.0, a.low + b.low), min(1.0, a.high + b.high)
        new.wse2 = a.wse2 if a.wse2 == b.wse2 else None
        new.assigned = a.assigned & b.assigned
        why = {}
        for key, first in a.why.items():
            second = b.why.get(key)
            if second is not None:
                why[key] = first if first == second else _merge_why(first, second)
        new.why = why
        new.off = {k: v for k, v in a.off.items() if b.off.get(k) == v} if a.off and b.off else {}
        return new

    @staticmethod
    def _stable(old, new):
        for a, b in ((old.loc, new.loc), (old.reg, new.reg), (old.glo, new.glo)):
            if a.keys() != b.keys():
                return False
            for k, v in a.items():
                if v.iv != b[k].iv:
                    return False
        return old.slot.keys() == new.slot.keys() and old.pred == new.pred and \
            all(v.iv == new.slot[k].iv for k, v in old.slot.items())

    @staticmethod
    def _widen(old, new):
        for a, b in ((old.loc, new.loc), (old.reg, new.reg), (old.glo, new.glo), (old.slot, new.slot)):
            for k in b:
                if k in a and a[k].iv != b[k].iv:
                    b[k] = V.widen(a[k], b[k])

    # -- execution ----------------------------------------------------------------------------------------

    def run(self, block, reporting=True, wse2=None):
        """Analyse one block. Returns (state after normal completion or None, states of early exits).

        wse2: whether an earlier condition block already established that WSE2 is running."""
        self.block = block
        self.reporting, self.notes, self.findings = reporting, [], []
        self.unset_reported = set()
        self.ever_set = self._locals_set(block)
        self.depth = self.alternative = 0
        self.switched = self.exhausted = False
        self.cur_op = None
        state = State()
        state.wse2 = wse2
        return self.sequence(self.tree(block), state)

    def _reads(self, op, st):
        """Report locals that are read where some path has not set them (they are 0 there)."""
        info = self.operations.by_code.get(op.code)
        writes_first = info is not None and info.writes_first and not info.name.startswith("val_")
        for i, arg in enumerate(op.args):
            if arg.__class__ is Local and arg.name not in st.assigned and not (i == 0 and writes_first):
                if arg.name in self.ever_set and (op, arg.name) not in self.unset_reported:
                    self.unset_reported.add((op, arg.name))
                    self.findings.append(Finding("maybe-unset", op, ":%s is not set on every path to here, "
                                                 "it is 0 then" % arg.name))

    def sequence(self, nodes, st):
        fails = []
        i, n = 0, len(nodes)
        while i < n:
            node = nodes[i]
            self.cur_op = node.op if node.__class__ is Try or node.__class__ is Loop else node
            if self.reporting and node.__class__ is not Try and node.__class__ is not Loop and node.args:
                self._reads(node, st)
            elif self.reporting and node.__class__ is Loop and node.op.args:
                self._reads(node.op, st)
            if node.__class__ is Try:
                st = self.branches(node, st)
            elif node.__class__ is Loop:
                st = self.loop(node, st)
            else:
                info = self.operations.by_code.get(node.code)
                if info is not None and info.can_fail:
                    group = [node]
                    while group[-1].ton and i + 1 < n and nodes[i + 1].__class__ not in (Try, Loop):
                        following = self.operations.by_code.get(nodes[i + 1].code)
                        if following is None or not following.can_fail and nodes[i + 1].code != CALL_SCRIPT:
                            break
                        i += 1
                        group.append(nodes[i])
                    passed, failed = self.condition(group, st, nodes[i + 1:i + 4] if passed_rest(nodes, i) else ())
                    if failed is not None:
                        fails.append(failed)
                    st = passed
                elif node.code == CALL_SCRIPT:
                    st, failed = self.call(node, st)
                    if failed is not None:
                        fails.append(failed)
                else:
                    self.execute(node, info, st)
            if st is None:
                return None, fails
            i += 1
        return st, fails

    def branches(self, node, st):
        outs = []
        outer = self.alternative, self.switched, self.exhausted
        self.switched = self.exhausted = False
        for i, branch in enumerate(node.branches):
            if st is None:
                if self.reporting and i > 0 and branch:
                    excuse = "switch" if self.switched else "exhaustive" if self.exhausted else None
                    self.findings.append(Finding("dead-else", node.heads[i],
                                                 "an earlier branch of this try block always succeeds", excuse))
                break
            self.depth += 1
            self.alternative = i
            done, fails = self.sequence(branch, st.copy() if i == 0 else st)
            self.depth -= 1
            if done is not None:
                outs.append(done)
            st = self.join(fails)
        self.alternative, self.switched, self.exhausted = outer
        if st is not None:
            outs.append(st)
        return self.join(outs)

    def loop(self, node, st):
        op = node.op
        name = self.names.get(op.code, "")
        if name in ("try_for_range", "try_for_range_backwards"):
            lo, hi = self.arg(st, op, 1), self.arg(st, op, 2)
            if not lo.empty and not hi.empty and lo.lo >= hi.hi:
                if self.reporting:
                    same = len(op.args) > 2 and all(a.__class__ is Const for a in op.args[1:3]) and lo.lo == hi.hi
                    self.findings.append(Finding("dead-loop", op, "from %s to %s is an empty range"
                                                 % (V.describe(lo), V.describe(hi)), "switch" if same else None))
                return st
            item = V.between(lo.lo, V.POS if hi.hi >= V.POS else hi.hi - 1, lo.kind or hi.kind)
        else:
            item = V.Value(((0, V.POS),), LOOP_KIND.get(name)) if name in LOOP_KIND else V.TOP
        low, high = st.low, st.high

        def enter(head):
            body = head.copy()
            body.low = body.high = 1.0
            if op.args:
                self.set(body, op.args[0], item)
            return body

        reporting, self.reporting = self.reporting, False
        recording, self.record = self.record, None
        head = st
        self.depth += 1
        for number in range(MAX_LOOP_ROUNDS):
            after = self.branches(node, enter(head))
            joined = self._join2(st, after) if after is not None else st
            if number >= 1:
                self._widen(head, joined)
            if self._stable(head, joined):
                head = joined
                break
            head = joined
        else:
            after = self.branches(node, enter(head))
            if after is not None:
                joined = self._join2(st, after)
                if not self._stable(head, joined):
                    head = self._forget(joined)
        self.reporting, self.record = reporting, recording
        after = self.branches(node, enter(head))
        self.depth -= 1
        out = self._join2(st, after) if after is not None else st.copy()
        out.low, out.high = low, high
        return out

    def _forget(self, st):
        """Last resort when a loop does not settle: keep nothing about variables that changed."""
        new = State()
        new.loc = {k: V.TOP for k in st.loc}
        new.ver = {k: self.fresh() for k in st.ver}
        new.low, new.high = st.low, st.high
        return new

    # -- conditions ---------------------------------------------------------------------------------------

    def condition(self, group, st, rest=()):
        reach_low, reach_high = st.low, st.high
        remaining = st
        passed = []
        miss_low = miss_high = 1.0
        dead = []
        last = None
        before = st
        for op in group:
            if remaining is None:
                break
            before = remaining
            if op.code == CALL_SCRIPT:
                done, failed = self.call(op, remaining.copy())
                verdict, low, high, left, right = (None if failed is not None else True), 0.0, 1.0, None, None
            else:
                verdict, done, failed, low, high, left, right = self.test(op, remaining)
            if verdict is False:
                dead.append((op, left, right))
            if done is not None:
                done.low, done.high = remaining.low * low, remaining.high * high
                passed.append(done)
            if failed is not None:
                failed.low, failed.high = remaining.low * (1.0 - high), remaining.high * (1.0 - low)
            miss_low *= 1.0 - high
            miss_high *= 1.0 - low
            remaining = failed
            last = (op, left, right)
        low, high = 1.0 - miss_high, 1.0 - miss_low
        verdict = False if not passed else True if remaining is None else None
        if self.reporting:
            op, left, right = last
            end = group[-1]
            self.notes.append(Note(end, verdict, max(0.0, low), min(1.0, high), reach_low, reach_high,
                                   left, right, len(group), self.depth))
            excuse = "switch" if all(self._literal(o) for o in group) else None
            cause = self._cause(end, before)
            if verdict is False:
                if excuse is None and rest and all(self.names.get(getattr(n, "code", 0), "").startswith(
                        ("display_", "str_store")) for n in rest):
                    excuse = "assertion"
                self.findings.append(Finding("never", end, self._explain(group, left, right), excuse, cause))
            elif verdict is True:
                if excuse is None and self.alternative > 0:
                    excuse = "exhaustive"
                self.findings.append(Finding("always", op, self._explain(group, left, right), excuse, cause))
            if len(group) > 1 and verdict is None:
                for dead_op, l, r in dead:
                    self.findings.append(Finding("dead-alternative", dead_op, self._explain([dead_op], l, r),
                                                 "switch" if self._literal(dead_op) else None))
        if verdict is True:
            if all(self._literal(o) for o in group):
                self.switched = True
            elif self.alternative > 0:
                self.exhausted = True
        out = self.join(passed)
        return out, remaining

    def _cause(self, op, st):
        """Where the value tested by op was last set and narrowed on the way here."""
        if st is None or not op.args:
            return None
        spec = self.slot_ops.get(op.code)
        if spec is not None:
            key = ("s",) + self._slot_key(st, op, spec[1], 0)[0]
        else:
            key = self._why_key(op.args[0])
        return st.why.get(key) if key is not None else None

    @staticmethod
    def _literal(op):
        return bool(op.args) and all(a.__class__ is Const and a.kind is None for a in op.args)

    def _explain(self, group, left, right):
        if len(group) > 1:
            return "group of %d alternatives" % len(group)
        if left is None:
            return ""
        op = group[0]
        shown = op.args[1] if self.names.get(op.code, "").endswith(("_slot_eq", "_slot_ge", "_slot_gt")) and \
            len(op.args) > 1 else (op.args[0] if op.args else None)
        text = "when this line is reached, %s can only be %s" % (shown, V.describe(left)) if shown is not None and not (
            shown.__class__ is Const and shown.text is None and left.single) else "compares %s" % V.describe(left)
        if right is not None:
            text += " (compared with %s)" % V.describe(right)
        return text

    def test(self, op, st):
        """Evaluate one condition. Returns (verdict, state if true, state if false, p low, p high, left, right)."""
        code = op.code
        if code == self.eq or code == self.ge or code == self.gt:
            result = self._compare(op, st)
        elif code == self.between:
            result = self._between(op, st)
        else:
            spec = self.slot_ops.get(code)
            result = self._slot_test(op, st, spec) if spec else self._predicate(op, st)
        verdict, yes, no, low, high, left, right = result
        if op.neg:
            verdict = None if verdict is None else not verdict
            yes, no, low, high = no, yes, 1.0 - high, 1.0 - low
        return verdict, yes, no, low, high, left, right

    def _sentinel(self, op, a):
        """(gt, ":quest", 0) on a value that is -1 for "none": 0 is a real quest, so the test drops it.
        Only for kinds whose entry 0 is a real entity; ge/gt/eq with 0 or 1 as the other operand."""
        right = op.args[1] if len(op.args) > 1 else None
        if right is None or right.__class__ is not Const or right.kind is not None or a.kind is None:
            return
        limit = 1 if op.code == self.ge else 0
        if right.value != limit or a.empty or a.lo > -1 or not a.contains(0) or not a.contains(-1):
            return
        first = self.zero_entity(a.kind)
        if first is None:
            return
        text = {self.eq: ("neq" if op.neg else "eq"), self.ge: ("lt" if op.neg else "ge"),
                self.gt: ("le" if op.neg else "gt")}[op.code]
        self.findings.append(Finding("zero-sentinel", op, "%s can be -1 (none) or 0 (%s_%s, a real one); (%s, ..., %d) "
                                     "treats %s_%s like none, test with -1 instead (ge 0 / lt 0)"
                                     % (op.args[0], a.kind, first, text, limit, a.kind, first)))

    def zero_entity(self, kind):
        """Name of entry 0 of an entity list, or None when it is a placeholder (no_item, none...). Troop 0 (the
        player) and party 0 (the main party) are left out: (gt, ":troop", 0) excludes them on purpose, and
        troop_get_upgrade_troop returns 0 for "no upgrade"."""
        table = getattr(self, "_zero_names", None)
        if table is None:
            table = self._zero_names = {}
            for prefix, names in self.program.index.items():
                zero = next((n for n, i in names.items() if i == 0), None)
                if zero is not None and prefix not in ("trp", "p") and not (
                        zero in ("none", "invalid", "dummy") or zero.startswith(("no_", "none_"))):
                    table[prefix] = zero
        return table.get(kind)

    def _compare(self, op, st):
        a, b = self.arg(st, op, 0), self.arg(st, op, 1)
        if self.collect and self.reporting:
            self._sentinel(op, a)
        func = V.compare_eq if op.code == self.eq else V.compare_ge if op.code == self.ge else V.compare_gt
        verdict, ta, tb, fa, fb, low, high = func(a, b)
        wanted = 2 if op.code == self.eq else 6 if op.code == self.ge else 4  # 1: a<b, 2: a==b, 4: a>b
        pair = mirrored = None
        allowed = 7
        ka, kb = self.argkey(st, op, 0), self.argkey(st, op, 1)
        if ka[0] != "c" and kb[0] != "c":
            if ka == kb:
                allowed = 2
            else:
                mirrored = ka > kb
                pair = (kb, ka) if mirrored else (ka, kb)
                allowed = st.rel.get(pair, 7)
                if mirrored:
                    allowed = (allowed & 2) | ((allowed & 1) << 2) | ((allowed & 4) >> 2)
            if verdict is None:
                if not allowed & wanted:
                    verdict, low, high = False, 0.0, 0.0
                elif not allowed & ~wanted & 7:
                    verdict, low, high = True, 1.0, 1.0
        yes = no = None
        if verdict is not False:
            yes = st.copy()
            if op.args:
                self.refine(yes, op.args[0], ta)
            if len(op.args) > 1:
                self.refine(yes, op.args[1], tb)
            if pair:
                self._relate(yes, pair, mirrored, allowed & wanted)
        if verdict is not True:
            no = st.copy()
            if op.args:
                self.refine(no, op.args[0], fa)
            if len(op.args) > 1:
                self.refine(no, op.args[1], fb)
            if pair:
                self._relate(no, pair, mirrored, allowed & ~wanted & 7)
        return verdict, yes, no, low, high, a, b

    @staticmethod
    def _relate(st, pair, mirrored, mask):
        if mirrored:
            mask = (mask & 2) | ((mask & 1) << 2) | ((mask & 4) >> 2)
        st.rel[pair] = mask

    def _between(self, op, st):
        x, lo, hi = self.arg(st, op, 0), self.arg(st, op, 1), self.arg(st, op, 2)
        verdict, true_x, false_x, low, high = V.compare_between(x, lo, hi)
        yes = no = None
        if verdict is not False:
            yes = st.copy()
            self.refine(yes, op.args[0], true_x)
        if verdict is not True:
            no = st.copy()
            if op.args:
                self.refine(no, op.args[0], false_x)
        return verdict, yes, no, low, high, x, V.Value(V.normalise([(lo.lo, max(lo.lo, hi.hi - 1))])) \
            if not lo.empty and not hi.empty else None

    def _slot_key(self, st, op, kind, first):
        slot = self.arg(st, op, first + 1)
        entity = self.arg(st, op, first)
        if entity.single:
            who = ("c", entity.lo)
        else:
            who = self.argkey(st, op, first)
        which = ("c", slot.lo) if slot.single else self.argkey(st, op, first + 1)
        return (kind, who, which), entity, slot

    def _slot_value(self, st, key, kind, entity, slot):
        known = st.slot.get(key)
        if known is not None:
            return known
        if self.domains is None:
            return V.TOP
        return self.domains.slot_value(kind, entity, slot)

    def _slot_test(self, op, st, spec):
        kind = spec[1]
        key, entity, slot = self._slot_key(st, op, kind, 0)
        current = self._slot_value(st, key, kind, entity, slot)
        other = self.arg(st, op, 2)
        func = {"eq": V.compare_eq, "ge": V.compare_ge, "gt": V.compare_gt}[spec[0]]
        verdict, ta, tb, fa, fb, low, high = func(current, other)
        # A chain of conditions on the same slot and the same unknown value.
        fact = (spec[0], key, self.argkey(st, op, 2))
        known = st.pred.get(fact)
        if verdict is None and known is not None:
            verdict = known
            low = high = 1.0 if known else 0.0
        yes = no = None
        if verdict is not False:
            yes = st.copy()
            yes.slot[key] = ta if not ta.empty else current
            self._note_test(yes, ("s",) + key)
            yes.pred[fact] = True
            if len(op.args) > 2:
                self.refine(yes, op.args[2], tb if not tb.empty else other)
        if verdict is not True:
            no = st.copy()
            no.slot[key] = fa if not fa.empty else current
            self._note_test(no, ("s",) + key)
            no.pred[fact] = False
            if len(op.args) > 2:
                self.refine(no, op.args[2], fb if not fb.empty else other)
        return verdict, yes, no, low, high, current, other

    def _predicate(self, op, st):
        info = self.operations.by_code[op.code]
        yes, no = st.copy(), st.copy()
        if op.code == self.vanilla:
            verdict = None if st.wse2 is None else not st.wse2
            yes.wse2, no.wse2 = False, True
            return verdict, (yes if verdict is not False else None), (no if verdict is not True else None), \
                0.0 if verdict is not True else 1.0, 1.0 if verdict is not False else 0.0, None, None
        if info.writes_first:  # e.g. store_random_party_of_template: can fail and assigns
            if op.args:
                self.set(yes, op.args[0], self.result_of(info, yes, op))
                self.set(no, op.args[0], V.TOP)
            return None, yes, no, 0.0, 1.0, None, None
        fact = (op.code,) + tuple(self.argkey(st, op, i) for i in range(len(op.args)))
        known = st.pred.get(fact)
        if known is None and self.domains is not None and self.domains.started_quests is not None and \
                info.name in ("check_quest_active", "check_quest_succeeded", "check_quest_concluded",
                              "check_quest_failed", "check_quest_finished"):
            quest = self.arg(st, op, 0)
            if quest.single and not self.domains.started_quests.contains(quest.lo):
                known = False
        if known is not None:
            return known, (yes if known else None), (None if known else no), \
                1.0 if known else 0.0, 1.0 if known else 0.0, None, None
        yes.pred[fact], no.pred[fact] = True, False
        return None, yes, no, 0.0, 1.0, None, None

    # -- calls and plain operations -------------------------------------------------------------------------

    def call(self, op, st):
        target = op.args[0] if op.args else None
        summary = name = None
        if isinstance(target, Const) and target.kind == "script":
            name = self.script_name(target.value)
            summary = self.summaries.get(name)
        if self.record is not None:
            if name is not None:
                for i in range(1, max(len(op.args), (summary.params if summary else 0) + 1)):
                    self.record.add_param(name, i, self.arg(st, op, i))
            else:
                self.record.free_scripts.add("*")
        if summary is None or summary.unknown:
            self._havoc(st)
            return st, st.copy()
        self._apply(st, summary)
        return st, (st.copy() if summary.can_fail else None)

    def _apply(self, st, summary):
        for key in [k for k in st.ver if k[0] == "g" and k[1] in summary.globals]:
            st.ver[key] = self.fresh()
            st.glo.pop(key[1], None)
        for name in [n for n in st.glo if n in summary.globals]:
            del st.glo[name]
        for index in summary.regs:
            if index in st.reg:
                del st.reg[index]
            if ("r", index) in st.ver:
                st.ver["r", index] = self.fresh()
        if summary.slots and st.slot:
            for key in [k for k in st.slot if self._slot_hit(k, summary.slots)]:
                del st.slot[key]
        if summary.slots:
            for fact in [f for f in st.pred if f[0] in ("eq", "ge", "gt") and self._slot_hit(f[1], summary.slots)]:
                del st.pred[fact]
        if summary.impure:
            self._drop_predicates(st)

    @staticmethod
    def _slot_hit(key, slots):
        kind, _, which = key
        for other_kind, number in slots:
            if other_kind == kind and (number is None or which[0] != "c" or which[1] == number):
                return True
        return False

    @staticmethod
    def _drop_predicates(st):
        if st.pred:
            st.pred = {k: v for k, v in st.pred.items() if k[0] in ("eq", "ge", "gt")}

    def _havoc(self, st):
        st.reg.clear()
        st.glo.clear()
        st.slot.clear()
        st.pred.clear()
        for key in list(st.ver):
            if key[0] != "l":
                st.ver[key] = self.fresh()

    def result_of(self, info, st, op):
        name = info.name
        bounds = RESULT_RANGE.get(name)
        if bounds is None and name in RELATIVE_HEALTH and (len(op.args) < 3 or self.arg(st, op, 2).same(ZERO)):
            bounds = RELATIVE_HEALTH[name]
        kind = RESULT_KIND.get(name)
        if bounds is None:
            return self.entity(kind) if kind else V.TOP
        lo, hi = bounds
        return V.Value(((V.NEG if lo is None else lo, V.POS if hi is None else hi),), kind)

    def entity(self, kind):
        """Any reference of an entity type, including -1 for "none". Parties can be spawned without limit."""
        top = self.program.counts.get(kind)
        if kind == "p" or top is None:
            return V.Value(V.TOP.iv, kind)
        return V.Value(((-1, top - 1),), kind)

    def _make_handlers(self):
        by_name = self.operations.by_name
        out = {}

        def on(name, func):
            if name in by_name:
                out[by_name[name].code] = func

        for name, op in (("store_add", "add"), ("store_sub", "sub"), ("store_mul", "mul"), ("store_div", "div"),
                         ("store_mod", "mod"), ("store_and", "and"), ("store_or", "or")):
            on(name, lambda st, o, op=op: V.binary(op, self.arg(st, o, 1), self.arg(st, o, 2)))
        for name, op in (("val_add", "add"), ("val_sub", "sub"), ("val_mul", "mul"), ("val_div", "div"),
                         ("val_mod", "mod"), ("val_min", "min"), ("val_max", "max"), ("val_and", "and"),
                         ("val_or", "or")):
            on(name, lambda st, o, op=op: V.binary(op, self.arg(st, o, 0), self.arg(st, o, 1)))
        on("assign", lambda st, o: self.arg(st, o, 1))
        on("val_abs", lambda st, o: V.absolute(self.arg(st, o, 0)))
        on("val_clamp", self._clamp)
        on("store_random_in_range", self._random_range)
        on("store_random", lambda st, o: self._random(ZERO, self.arg(st, o, 1)))
        on("store_script_param", lambda st, o: self._param(self.arg(st, o, 1).lo if self.arg(st, o, 1).single else None, o))
        on("store_script_param_1", lambda st, o: self._param(1, o))
        on("store_script_param_2", lambda st, o: self._param(2, o))
        return out

    def _clamp(self, st, op):
        lo, hi = self.arg(st, op, 1), self.arg(st, op, 2)
        value = V.binary("max", self.arg(st, op, 0), lo)
        return V.binary("min", value, V.binary("sub", hi, V.const(1)))

    def _random_range(self, st, op):
        return self._random(self.arg(st, op, 1), self.arg(st, op, 2), op)

    def _random(self, lo, hi, op=None):
        if lo.empty or hi.empty:
            return V.TOP
        if op is not None and lo.lo >= hi.hi and self.reporting:
            self.findings.append(Finding("empty-random", op, "from %s to %s is an empty range"
                                         % (V.describe(lo), V.describe(hi))))
        if lo.single and hi.single:
            return V.uniform(lo.lo, hi.lo - 1, lo.kind) if lo.lo < hi.lo else V.between(min(lo.lo, hi.lo), max(lo.lo, hi.lo))
        top = hi.hi - 1 if hi.hi < V.POS else V.POS
        return V.between(min(lo.lo, hi.lo), max(top, lo.lo, lo.hi if lo.hi < V.POS else top), lo.kind)

    def _param(self, index, op):
        if self.domains is None or index is None or self.block.kind != "script":
            return V.TOP
        name = self.block.name[len("script_"):]
        value = V.TOP
        if not name.startswith(("game_", "wse_")) and name not in self.domains.free_scripts:
            value = self.domains.params.get((name, index), V.TOP)
        if value.iv == V.TOP.iv and op.args and op.args[0].__class__ is Local:
            # Module-wide pass only: a parameter called :faction_no is taken to be a faction.
            for pattern, kind in NAME_KIND:
                if pattern.search(op.args[0].name):
                    return V.Value(((-16, self.entity(kind).hi),), kind)  # small negative numbers: special codes
        return value

    def execute(self, op, info, st):
        code = op.code
        handler = self._handlers.get(code)
        if handler is not None:
            value = handler(st, op)
            if op.args:
                if code == self.assign_code and len(op.args) > 1:
                    source = self.argkey(st, op, 1)
                    tag = st.off.get(self._why_key(op.args[1])) if st.off else None
                    self.set(st, op.args[0], value)
                    if tag is not None and self._why_key(op.args[0]) is not None:
                        st.off[self._why_key(op.args[0])] = tag
                    if source[0] in "lgr":
                        mine = self.key(st, op.args[0])
                        if mine != source:
                            st.rel[(source, mine) if source < mine else (mine, source)] = 2
                elif code in self.adds or code in self.subs:
                    operands = self._offset_operands(op, st, code)
                    self.set(st, op.args[0], value)
                    if operands is not None:
                        self._offset(op, st, code, operands)
                else:
                    self.set(st, op.args[0], value)
            return
        spec = self.slot_ops.get(code)
        if spec is not None:
            self._slot_access(op, st, spec)
            return
        if info is None:
            self._havoc(st)
            return
        if code in self.callbacks:
            summary = self.summaries.get(self.callbacks[code])
            if summary is not None:
                self._apply(st, summary)
        if info.writes_first and op.args:
            self.set(st, op.args[0], self.result_of(info, st, op))
        for index in self.writes_reg.get(code, ()):
            st.reg[index] = V.TOP
            st.ver["r", index] = self.fresh()
        if info.name == "shuffle_range":
            st.reg.clear()
            for key in list(st.ver):
                if key[0] == "r":
                    st.ver[key] = self.fresh()
        if self.record is not None and info.name in ("start_quest", "setup_quest_giver", "succeed_quest",
                                                     "conclude_quest", "complete_quest", "fail_quest"):
            value = self.arg(st, op, 0)
            known = self.record.started_quests
            self.record.started_quests = V.Value(value.iv) if known is None else V.join(known, V.Value(value.iv))
        if code not in self.pure:
            self._drop_predicates(st)
        if info.wse_only and st.wse2 is not True and self.reporting:
            self.findings.append(Finding("wse2-unguarded", op, "needs (neg|is_vanilla_warband) before it"))

    # -- offsets into entity lists and slot arrays ----------------------------------------------------------

    def _offset_operands(self, op, st, code):
        """The two operands of an addition or subtraction with their values and offset tags, read before the
        destination changes. None when an operand is missing."""
        args = op.args[1:3] if code in self.stores else op.args[0:2]
        if len(args) < 2:
            return None
        out = []
        for arg in args:
            key = self._why_key(arg)
            out.append((arg, self.value(st, arg), st.off.get(key) if st.off and key is not None else None))
        return out

    def _offset(self, op, st, code, operands):
        """(store_sub, ":offset", ":center", "p_town_1") tags :offset; (store_add, ":trader", "trp_x", ":offset")
        is recorded for the indexing checks, and so is (store_add, ":slot", slot_x_begin, ":faction")."""
        (a, va, ta), (b, vb, tb) = operands
        dest = self._why_key(op.args[0])
        if code in self.subs:
            if dest is not None and b.__class__ is Const and b.kind is not None and a.__class__ is not Const:
                st.off[dest] = (b.kind, b.value, va.iv)
            return
        if not (self.collect and self.reporting):
            return
        for (x, vx, tx), (base, _, _) in (((a, va, ta), (b, vb, tb)), ((b, vb, tb), (a, va, ta))):
            if base.__class__ is not Const or x.__class__ is Const:
                continue
            if base.kind is not None:
                self.index_uses.append(("map" if tx is not None else "offset", self.block, op, base.kind,
                                        base.value, tx if tx is not None else vx))
            else:
                self.index_uses.append(("slot", self.block, op, None, base.value, vx))
            return

    def _slot_access(self, op, st, spec):
        action, kind = spec
        if action == "get":
            key, entity, slot = self._slot_key(st, op, kind, 1)
            if op.args:
                self.set(st, op.args[0], self._slot_value(st, key, kind, entity, slot))
            return
        if action != "set":
            return
        key, entity, slot = self._slot_key(st, op, kind, 0)
        value = self.arg(st, op, 2)
        if self.record is not None:
            self.record.add_slot(kind, entity, slot, value)
        for other in [k for k in st.slot if k[0] == kind and self._may_alias(k, key)]:
            del st.slot[other]
        for fact in [f for f in st.pred if f[0] in ("eq", "ge", "gt") and f[1][0] == kind and self._may_alias(f[1], key)]:
            del st.pred[fact]
        st.slot[key] = V.Value(value.iv, value.kind, value.dist)
        self._note_set(st, ("s",) + key)

    @staticmethod
    def _may_alias(a, b):
        if a[2][0] == "c" and b[2][0] == "c" and a[2] != b[2]:
            return False
        return not (a[1][0] == "c" and b[1][0] == "c" and a[1] != b[1])
