"""Checks on computed indexes: a base constant plus an offset that the analyzer worked out.

slot-overlap      (store_add, ":slot", slot_faction_neighbors_begin, ":faction") reaches slots that have
                  their own name (the neighbor array ran into slot_faction_government_type).
id-out-of-block   "trp_town_1_slave_trader" + offset reaches past the end of the troop list.
parallel-order    an offset taken from one list is used in another (party -> troop, party template ->
                  string), and the entries of the two lists do not line up (the Batavian town watch string
                  sat before the Egyptian one, the slave traders stopped at town 49).

The analyzer records the additions during its module-wide pass (analysis.Analyzer._offset).
"""
import re

from . import values as V

SLOT_NAME = re.compile(r"\b((?:dplmc_)?slot_[a-z0-9_]+)\b")
MAX_POINTS = 4000
SHOWN = 4


def slot_prefixes():
    """[(prefix, object type)], longest first, from aux_functions/check_slot_operations.py."""
    from . import paths
    import importlib.util
    script = paths.REPO / "aux_functions" / "check_slot_operations.py"
    spec = importlib.util.spec_from_file_location("check_slot_operations", script)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return list(module.PREFIX_TO_ENTITY)


def slot_owner(name, prefixes):
    for prefix, owner in prefixes:
        if name.startswith(prefix):
            return owner
    return None


def siblings(a, b):
    """Named elements of the same array differ in one word (slot_center_walker_0_type / _3_type,
    slot_faction_town_walker_male_troop / _female_troop) or extend the array name (slot_troop_slave_female /
    slot_troop_slave_female_roman)."""
    x, y = a.split("_"), b.split("_")
    if len(x) == len(y):
        return sum(1 for p, q in zip(x, y) if p != q) == 1
    return a.startswith(b + "_") or b.startswith(a + "_")


class Indexing:
    def __init__(self, checker):
        self.checker = checker
        self.program = checker.program
        self.names = {kind: {i: n for n, i in table.items()} for kind, table in self.program.index.items()}

    def run(self, uses):
        slots = {}
        for use in uses:
            what = use[0]
            if what == "slot":
                self._slot_use(use, slots)
            elif what == "map":
                self._map(use)
            else:
                self._offset(use)
        self._slot_report(slots)

    # -- slot arrays --------------------------------------------------------------------------------------

    def _index_range(self, value):
        """Offsets a value can add: entity references count from 0 to the end of their list; plain numbers
        only when their range is known and small. Returns (low, high, kind) or None."""
        if value.empty:
            return None
        count = self.program.counts.get(value.kind)
        if count and value.kind != "p":
            part = V.restrict(value, 0, count - 1)
            if part.empty or part.lo <= 1 and part.hi >= count - 2:
                return None  # any reference of that kind: nothing is known about which ones are used
            return part.lo, part.hi, value.kind
        if value.lo <= V.NEG or value.hi >= V.POS:
            return None
        part = V.restrict(value, 0, V.POS)
        if part.empty or part.hi - part.lo > MAX_POINTS:
            return None
        return part.lo, part.hi, None

    def _slot_use(self, use, slots):
        _, block, op, _, base, offset = use
        source = self.checker.source(op.file, op.line)
        constants = vars(self.program.ms.constants)
        name = next((n for n in SLOT_NAME.findall(source) if constants.get(n) == base and isinstance(base, int)), None)
        if name is None:
            return
        found = self._index_range(offset)
        if found is None:
            return
        low, high, kind = found
        entry = slots.setdefault(name, {"base": base, "uses": []})
        entry["uses"].append((block, op, low, high, kind))

    def _slot_report(self, slots):
        if not slots:
            return
        prefixes = slot_prefixes()
        constants = vars(self.program.ms.constants)
        named = {}
        for name, value in constants.items():
            if isinstance(value, int) and not isinstance(value, bool) and SLOT_NAME.fullmatch(name):
                owner = slot_owner(name, prefixes)
                if owner:
                    named.setdefault(owner, []).append((value, name))
        for name, entry in sorted(slots.items()):
            owner = slot_owner(name, prefixes)
            if owner is None:
                continue
            base = entry["base"]
            # the widest use decides; entity references (fixed list length) before plain numbers
            block, op, low, high, kind = max(entry["uses"], key=lambda u: (u[4] is not None, u[3] - u[2]))
            first, last = base + low, base + high
            hits = sorted((v, n) for v, n in named.get(owner, []) if first <= v <= last and v != base
                          and n != name and not siblings(n, name))
            if not hits:
                continue
            shown = ", ".join("%s (%d)" % (n, v) for v, n in hits[:SHOWN]) + (" ..." if len(hits) > SHOWN else "")
            what = "%s_ references (%d..%d)" % (kind, low, high) if kind else "offsets %d..%d" % (low, high)
            self.checker._add("slot-overlap", "error" if kind else "warning", block, op,
                              "%s + %s reaches slots %d..%d, which include %s" % (name, what, first, last, shown))

    # -- entity lists -------------------------------------------------------------------------------------

    def _offset(self, use):
        _, block, op, kind, base, offset = use
        count = self.program.counts.get(kind)
        if not count or kind == "p" or offset.empty or offset.lo <= V.NEG or offset.hi >= V.POS:
            return
        if offset.kind is not None or offset.lo < 0:  # entity + entity, or a value the analysis knows little about
            return
        last = base + offset.hi
        if last < count or offset.hi - offset.lo > MAX_POINTS or self._guarded(block, op):
            return
        start = self.names[kind].get(base, "#%d" % base)
        self.checker._add("id-out-of-block", "warning", block, op,
                          "%s_%s + %s reaches #%d, but the list has %d entries (last %s_%s)"
                          % (kind, start, V.describe(offset), last, count, kind,
                             self.names[kind].get(count - 1, "?")))

    def _guarded(self, block, op):
        """(store_add, ":cook", ":offset", cook_slaves_begin), (is_between, ":cook", cook_slaves_begin, ...):
        the result is tested before it is used."""
        dest = op.args[0] if op.args else None
        if dest is None:
            return False
        between = self.program.operations.by_name["is_between"].code
        later = block.ops[block.ops.index(op) + 1:]
        return any(o.code == between and o.args and repr(o.args[0]) == repr(dest) for o in later)

    def _map(self, use):
        _, block, op, kind, base, tag = use
        source_kind, source_base, iv = tag
        if source_kind == kind:
            return  # a shift inside one list (wrapping around lords_end), not a second list
        source_count, count = self.program.counts.get(source_kind), self.program.counts.get(kind)
        if not source_count or not count:
            return
        values = V.restrict(V.Value(iv), source_base, source_count - 1)
        if values.empty or values.count() > MAX_POINTS:
            return
        if values.lo <= source_base and values.hi >= source_count - 1:
            return  # nothing is known about the value: it may be any entry from the base on
        pairs, beyond = [], []
        for n in values.points():
            target = base + n - source_base
            source_name = self.names[source_kind].get(n)
            if source_name is None:
                continue
            if not 0 <= target < count:
                beyond.append((source_name, target))
            else:
                pairs.append((source_name, self.names[kind].get(target, "?")))
        start = "%s_%s" % (kind, self.names[kind].get(base, "#%d" % base))
        source_start = "%s_%s" % (source_kind, self.names[source_kind].get(source_base, "#%d" % source_base))
        if beyond:
            shown = ", ".join("%s_%s -> #%d" % (source_kind, n, t) for n, t in beyond[:SHOWN])
            self.checker._add("id-out-of-block", "error", block, op,
                              "offsets from %s used on %s: %d of them reach past the end of the list (%d entries): %s"
                              % (source_start, start, len(beyond), count, shown))
        cores = self._cores(pairs)
        same = [a == b for a, b in cores]
        matched = sum(same)
        if matched < 3 or all(same):
            return
        # Entries that belong elsewhere: the target name fits another source entry, or the other way round.
        left, right = {}, {}
        for i, (a, b) in enumerate(cores):
            left.setdefault(a, []).append(i)
            right.setdefault(b, []).append(i)

        def elsewhere(table, core, i):
            places = table.get(core, [])
            return bool(core) and len(places) == 1 and places[0] != i

        displaced = [pairs[i] for i, (a, b) in enumerate(cores) if not same[i] and (
            elsewhere(left, b, i) or elsewhere(right, a, i))]
        if displaced:
            shown = ", ".join("%s_%s -> %s_%s" % (source_kind, a, kind, b) for a, b in displaced[:SHOWN])
            self.checker._add("parallel-order", "error", block, op,
                              "offsets from %s used on %s: these entries do not line up by name: %s%s"
                              % (source_start, start, shown, " ..." if len(displaced) > SHOWN else ""))
            return
        # The matching block ends and everything after it maps to unrelated entries.
        first_wrong = same.index(False)
        if not any(same[first_wrong:]) and first_wrong >= 3 and not beyond:
            last_a, last_b = pairs[first_wrong - 1]
            tail = pairs[first_wrong:]
            shown = ", ".join("%s_%s -> %s_%s" % (source_kind, a, kind, b) for a, b in tail[:SHOWN])
            self.checker._add("id-out-of-block", "error", block, op,
                              "offsets from %s used on %s: the matching entries end at %s_%s -> %s_%s, %d more map "
                              "to unrelated entries: %s%s" % (source_start, start, source_kind, last_a, kind, last_b,
                                                             len(tail), shown, " ..." if len(tail) > SHOWN else ""))

    @staticmethod
    def _cores(pairs):
        """Names without the words that a quarter or more of the names on the same side contain (numbers are
        never removed): p_town_7 and trp_town_7_slave_trader both leave 7, pt_culture_4_1_town_watch leaves
        4 1 and str_culture_16_town_watch leaves 16. Entries line up when their cores are equal."""
        def frequent(names):
            counts = {}
            for name in names:
                for word in set(name.split("_")):
                    counts[word] = counts.get(word, 0) + 1
            return {w for w, c in counts.items() if c >= 0.25 * len(names) and not w.isdigit()}

        left, right = frequent([a for a, _ in pairs]), frequent([b for _, b in pairs])
        return [("_".join(w for w in a.split("_") if w not in left), "_".join(w for w in b.split("_") if w not in right))
                for a, b in pairs]
