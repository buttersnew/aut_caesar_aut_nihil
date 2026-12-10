"""The module as a list of code blocks, with resolved operands and source locations."""
from .opinfo import CODE_MASK, NEG, THIS_OR_NEXT

VALUE_BITS = 56
TAG_REGISTER = 1

# quoted prefix -> (module file, list name, short type)
ENTITY_LISTS = {
    "trp": ("troops", "troops"), "fac": ("factions", "factions"), "p": ("parties", "parties"),
    "pt": ("party_templates", "party_templates"), "itm": ("items", "items"), "qst": ("quests", "quests"),
    "scn": ("scenes", "scenes"), "mt": ("mission_templates", "mission_templates"), "mnu": ("game_menus", "game_menus"),
    "script": ("scripts", "scripts"), "psys": ("particle_systems", "particle_systems"),
    "spr": ("scene_props", "scene_props"), "snd": ("sounds", "sounds"), "icon": ("map_icons", "map_icons"),
    "skl": ("skills", "skills"), "mesh": ("meshes", "meshes"), "prsnt": ("presentations", "presentations"),
    "track": ("music", "tracks"), "tableau": ("tableau_materials", "tableaus"), "anim": ("animations", "animations"),
    "str": ("strings", "strings"), "ip": ("info_pages", "info_pages"), "pfx": ("postfx", "postfx_params"),
}


def identifier(name):
    """Same normalisation as the compiler (external_identifier + internal_identifier)."""
    for a, b in ((" ", "_"), ("'", "_"), ("`", "_"), ("(", "_"), (")", "_"), ("-", "_"), (",", ""), ("|", ""),
                 ("\t", "_")):
        name = name.replace(a, b)
    return name.lower().replace("=", "_")


class Const:
    """A compile-time constant, optionally with the entity type it refers to."""
    __slots__ = ("value", "kind", "text")

    def __init__(self, value, kind=None, text=None):
        self.value, self.kind, self.text = value, kind, text

    def __repr__(self):
        return self.text if self.text is not None else str(self.value)


class Local:
    __slots__ = ("name",)

    def __init__(self, name):
        self.name = name

    def __repr__(self):
        return ":" + self.name


class Global:
    __slots__ = ("name",)

    def __init__(self, name):
        self.name = name

    def __repr__(self):
        return "$" + self.name


class Reg:
    __slots__ = ("index",)

    def __init__(self, index):
        self.index = index

    def __repr__(self):
        return "reg%d" % self.index


class Text:
    """A quick string."""
    __slots__ = ("text",)

    def __init__(self, text):
        self.text = text

    def __repr__(self):
        return '"@%s"' % (self.text if len(self.text) <= 40 else self.text[:37] + "...")


class Unknown:
    __slots__ = ("raw",)

    def __init__(self, raw):
        self.raw = raw

    def __repr__(self):
        return repr(self.raw)


class Op:
    __slots__ = ("opcode", "code", "neg", "ton", "args", "file", "line", "index")

    def __init__(self, opcode, args, file, line, index):
        self.opcode = opcode
        self.code = opcode & CODE_MASK
        self.neg = bool(opcode & NEG)
        self.ton = bool(opcode & THIS_OR_NEXT)
        self.args, self.file, self.line, self.index = args, file, line, index


class Block:
    """One operation list. kind groups blocks, name is stable across edits, compiler_name is W.R.E.C.K.'s name."""
    __slots__ = ("kind", "name", "compiler_name", "ops", "role", "event", "rate", "users", "owner", "extra")

    def __init__(self, kind, name, compiler_name, ops, role="body", event=None, owner=None, extra=None):
        self.kind, self.name, self.compiler_name, self.ops = kind, name, compiler_name, ops
        self.role, self.event, self.owner, self.extra = role, event, owner, extra
        self.users = [name]

    @property
    def file(self):
        return self.ops[0].file if self.ops else None

    @property
    def line(self):
        return self.ops[0].line if self.ops else None


class Program:
    def __init__(self, module_system, operations):
        self.ms, self.operations = module_system, operations
        self.index = {}
        for prefix, (module, attr) in ENTITY_LISTS.items():
            table = {}
            for i, entity in enumerate(module_system.list(module, attr)):
                table.setdefault(identifier(entity[0]), i)
            self.index[prefix] = table
        self.counts = {prefix: len(module_system.list(*spec)) for prefix, spec in ENTITY_LISTS.items()}
        triggers = module_system.header_triggers
        self.trigger_names = [(k, v) for k, v in vars(triggers).items() if k[:3] == "ti_"]
        self.blocks = []
        self._by_list = {}
        self._build()
        self.by_compiler_name = {}
        for block in self.blocks:
            for name in [block.compiler_name] + (block.extra or {}).get("aliases", []):
                self.by_compiler_name.setdefault(name, block)
        self.scripts = {b.name[len("script_"):]: b for b in self.blocks if b.kind == "script"}

    # -- operands -----------------------------------------------------------------------------------------

    def operand(self, raw):
        if isinstance(raw, str):
            low = raw.lower()
            if not raw:
                return Const(0, None, '""')
            if raw[0] == ":":
                return Local(low[1:])
            if raw[0] == "$":
                return Global(low[1:])
            if raw[0] == "@":
                return Text(raw[1:])
            prefix, _, rest = low.partition("_")
            table = self.index.get(prefix)
            if table is not None:
                i = table.get(identifier(rest))
                if i is not None:
                    return Const(i, prefix, '"%s"' % raw)
            return Unknown(raw)
        if isinstance(raw, bool):
            return Const(int(raw))
        if isinstance(raw, int):
            tag = raw >> VALUE_BITS
            if tag == TAG_REGISTER:
                return Reg(raw & 0xFF)
            if tag > 0:
                return Const(raw & ((1 << VALUE_BITS) - 1))
            return Const(int(raw))
        if isinstance(raw, float):
            return Const(int(raw))
        if isinstance(raw, tuple) and raw:
            return self.operand(raw[0])
        return Unknown(raw)

    def ops(self, raw_ops):
        out, file, line = [], None, None
        for i, raw in enumerate(raw_ops):
            file, line = getattr(raw, "file", file), getattr(raw, "line", line)
            if isinstance(raw, (tuple, list)):
                if not raw or not isinstance(raw[0], int):
                    continue
                out.append(Op(int(raw[0]), [self.operand(x) for x in raw[1:]], file, line, i))
            elif isinstance(raw, int):
                out.append(Op(int(raw), [], file, line, i))
        # A leading bare list operation has no location of its own: use the first known one.
        first = next(((o.file, o.line) for o in out if o.file), (None, None))
        for op in out:
            if op.file:
                break
            op.file, op.line = first
        return out

    # -- blocks -------------------------------------------------------------------------------------------

    def _trigger(self, value):
        for name, number in self.trigger_names:
            if number == value:
                return name
        return None

    def _simple_name(self, value):
        return self._trigger(value) or "simple_trigger(%.01f)" % value

    def _full_name(self, t0, t1, t2):
        return self._trigger(t0) or "trigger(%.01f %.01f %.01f)" % (t0, t1, t2)

    def _add(self, kind, name, compiler_name, raw, **kw):
        """Shared lists (one trigger used by many mission templates) become one block with several users."""
        known = self._by_list.get(id(raw))
        if known is not None and raw:
            if name not in known.users:
                known.users.append(name)
            known.extra = known.extra or {}
            known.extra.setdefault("aliases", []).append(compiler_name)
            return known
        block = Block(kind, name, compiler_name, self.ops(raw), **kw)
        self.blocks.append(block)
        self._by_list[id(raw)] = block
        return block

    def _build(self):
        ms = self.ms
        for s in ms.list("scripts"):
            self._add("script", "script_" + identifier(s[0]), "script.%s" % s[0], s[1])
        for i, t in enumerate(ms.list("simple_triggers")):
            ev = self._trigger(t[0])
            self._add("simple_trigger", "simple_trigger %s" % (ev or "every %gh" % t[0]),
                      "%s(#%d)" % (self._simple_name(t[0]), i), t[1], event=ev or t[0], owner=i)
        for i, t in enumerate(ms.list("triggers")):
            ev = self._trigger(t[0])
            base = "%s(#%d)" % (self._full_name(t[0], t[1], t[2]), i)
            name = "trigger %s" % (ev or "every %gh" % t[0])
            times = {"check": t[0], "delay": t[1], "rearm": t[2]}
            self._add("trigger", name, base + ".condition", t[3], role="condition", event=ev or t[0], owner=i, extra=dict(times))
            self._add("trigger", name, base + ".consequence", t[4], role="consequence", event=ev or t[0], owner=i, extra=dict(times))
        for i, d in enumerate(ms.list("dialogs")):
            base = "dialog.%s(#%d)" % (d[1].lower().replace(" ", "_"), i)
            name = "dialog %s" % d[1].lower()
            extra = {"partner": d[0], "text": d[3], "next": d[4].lower()}
            self._add("dialog", name, base + ".condition", d[2], role="condition", owner=i, event="dialog", extra=dict(extra))
            self._add("dialog", name, base + ".result", d[5], role="consequence", owner=i, event="dialog", extra=dict(extra))
        for i, m in enumerate(ms.list("game_menus")):
            base = "mnu.%s(#%d)" % (m[0], i)
            self._add("menu", "mnu_%s" % identifier(m[0]), base, m[4], event="menu opened", owner=i)
            for o in m[5]:
                name = "mnu_%s / %s" % (identifier(m[0]), o[0])
                self._add("menu", name, "%s.mno_%s.condition" % (base, o[0]), o[1], role="condition", event="menu shown", owner=i)
                self._add("menu", name, "%s.mno_%s.choice" % (base, o[0]), o[3], role="consequence", event="option chosen", owner=i)
        for i, m in enumerate(ms.list("mission_templates")):
            for k, t in enumerate(m[5]):
                ev = self._trigger(t[0])
                base = "mt.%s(#%d).%s(#%d)" % (m[0], i, self._full_name(t[0], t[1], t[2]), k)
                name = "mt_%s %s" % (identifier(m[0]), ev or "every %gs" % t[0])
                extra = {"check": t[0], "delay": t[1], "rearm": t[2], "template": identifier(m[0]), "number": k}
                self._add("mission", name, base + ".condition", t[3], role="condition", event=ev or t[0], owner=i, extra=dict(extra))
                self._add("mission", name, base + ".consequence", t[4], role="consequence", event=ev or t[0], owner=i, extra=dict(extra))
        for i, p in enumerate(ms.list("presentations")):
            for k, t in enumerate(p[3]):
                ev = self._trigger(t[0])
                self._add("presentation", "prsnt_%s %s" % (identifier(p[0]), ev or t[0]),
                          "prsnt.%s(#%d).%s" % (p[0], i, self._simple_name(t[0])), t[1], event=ev or t[0], owner=i,
                          extra={"number": k, "template": identifier(p[0])})
        for i, e in enumerate(ms.list("items")):
            # The optional plural name shifts the trigger list by one.
            for t in next((x for x in e[8:10] if isinstance(x, list) and x and isinstance(x[0], (tuple, list))), []):
                ev = self._trigger(t[0])
                self._add("item", "itm_%s %s" % (identifier(e[0]), ev or t[0]),
                          "itm.%s(#%d).%s" % (e[0], i, self._simple_name(t[0])), t[1], event=ev or t[0], owner=i)
        for i, e in enumerate(ms.list("scene_props")):
            for t in e[4]:
                ev = self._trigger(t[0])
                self._add("scene_prop", "spr_%s %s" % (identifier(e[0]), ev or t[0]),
                          "spr.%s(#%d).%s" % (e[0], i, self._simple_name(t[0])), t[1], event=ev or t[0], owner=i)
        for i, e in enumerate(ms.list("map_icons")):
            for t in (e[-1] if isinstance(e[-1], list) else []):
                ev = self._trigger(t[0])
                self._add("map_icon", "icon_%s %s" % (identifier(e[0]), ev or t[0]),
                          "icon.%s(#%d).%s" % (identifier(e[0]), i, self._simple_name(t[0])), t[1], event=ev or t[0], owner=i)
        for i, e in enumerate(ms.list("tableau_materials", "tableaus")):
            self._add("tableau", "tableau_%s" % identifier(e[0]), "tableau.%s(#%d)" % (e[0], i), e[9], event="drawn", owner=i)

    # -- text ---------------------------------------------------------------------------------------------

    def show(self, op):
        inner = ", ".join([self.operations.name(op.opcode)] + [repr(a) for a in op.args])
        return "(%s)" % inner
