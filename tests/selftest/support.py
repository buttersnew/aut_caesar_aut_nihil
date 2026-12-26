"""Small synthetic module systems for the analysis tests, built on the real header_operations.py."""
import importlib
import sys
import types
from pathlib import Path

from mstest import paths
from mstest.blocks import Program
from mstest.opinfo import Operations

_ops = None


class FakeModuleSystem:
    """Just enough of loader.ModuleSystem for blocks.Program: lists of scripts and simple triggers.

    folder: a module_system folder with module_constants.py and source files (see module_folder);
    lists: further entity lists by module name, e.g. {"parties": ["main_party", "town_1"]}."""

    def __init__(self, scripts=(), simple_triggers=(), troops=("player",), quests=(), folder=None, lists=None):
        global _ops
        self.ms = Path(folder) if folder else paths.MODULE_SYSTEM
        if str(paths.MODULE_SYSTEM) not in sys.path:
            sys.path.insert(0, str(paths.MODULE_SYSTEM))
        self.header_operations = importlib.import_module("header_operations")
        self.header_triggers = importlib.import_module("header_triggers")
        self.header_common = importlib.import_module("header_common")
        self.lists = {
            "scripts": list(scripts), "simple_triggers": list(simple_triggers),
            "troops": [(name,) for name in troops], "quests": [(name,) for name in quests],
        }
        for module, names in (lists or {}).items():
            self.lists[module] = [(name,) for name in names]
        self.constants = types.SimpleNamespace()
        constants = self.ms / "module_constants.py"
        if folder and constants.exists():
            namespace = {}
            exec(constants.read_text(encoding="utf-8"), namespace)
            self.constants = types.SimpleNamespace(**{k: v for k, v in namespace.items() if not k.startswith("__")})

    def list(self, module, attr=None):
        return self.lists.get(module, [])


def program(scripts=(), simple_triggers=(), **kw):
    global _ops
    ms = FakeModuleSystem(scripts, simple_triggers, **kw)
    if _ops is None:
        _ops = Operations(FakeModuleSystem())  # header_operations.py of the real module system
    return Program(ms, _ops)


def module_folder(folder, constants="", code=()):
    """Write module_constants.py and module_test.py into folder. code: [(operation, source text)]; returns the
    operations tagged with their line in module_test.py, so findings show that text as their source."""
    from mstest.loader import _tag_int, _tag_tuple
    folder = Path(folder)
    (folder / "module_constants.py").write_text(constants, encoding="utf-8")
    (folder / "module_test.py").write_text("\n".join(text for _, text in code) + "\n", encoding="utf-8")
    out = []
    for line, (op, _) in enumerate(code, 1):
        out.append(_tag_tuple(op, "module_test.py", line) if isinstance(op, tuple) else _tag_int(op, "module_test.py", line))
    return out


def ops():
    """header_operations as a namespace, for writing test code like the module files do."""
    if str(paths.MODULE_SYSTEM) not in sys.path:
        sys.path.insert(0, str(paths.MODULE_SYSTEM))
    return importlib.import_module("header_operations")


def findings(prog, block_name=None, with_domains=False):
    """(check, op text) of every finding."""
    from mstest import analysis
    an = analysis.Analyzer(prog)
    if with_domains:
        record = analysis.Domains()
        an.record = record
        for block in prog.blocks:
            an.run(block, reporting=False)
        an.record = None
        an.domains = record
    out = []
    for block in prog.blocks:
        if block_name and block.name != block_name:
            continue
        an.run(block)
        out += [(f.check, prog.show(f.op), f.excuse) for f in an.findings]
    return out


def notes(prog, block_name):
    from mstest import analysis
    an = analysis.Analyzer(prog)
    block = next(b for b in prog.blocks if b.name == block_name)
    state, fails = an.run(block)
    return an.notes, state


HERE = Path(__file__).resolve().parent
