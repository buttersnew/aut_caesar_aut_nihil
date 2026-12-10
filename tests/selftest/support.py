"""Small synthetic module systems for the analysis tests, built on the real header_operations.py."""
import importlib
import sys
from pathlib import Path

from mstest import paths
from mstest.blocks import Program
from mstest.opinfo import Operations

_ops = None


class FakeModuleSystem:
    """Just enough of loader.ModuleSystem for blocks.Program: lists of scripts and simple triggers."""

    def __init__(self, scripts=(), simple_triggers=(), troops=("player",), quests=()):
        global _ops
        self.ms = paths.MODULE_SYSTEM
        if str(self.ms) not in sys.path:
            sys.path.insert(0, str(self.ms))
        self.header_operations = importlib.import_module("header_operations")
        self.header_triggers = importlib.import_module("header_triggers")
        self.header_common = importlib.import_module("header_common")
        self.lists = {
            "scripts": list(scripts), "simple_triggers": list(simple_triggers),
            "troops": [(name,) for name in troops], "quests": [(name,) for name in quests],
        }

    def list(self, module, attr=None):
        return self.lists.get(module, [])


def program(scripts=(), simple_triggers=(), **kw):
    global _ops
    ms = FakeModuleSystem(scripts, simple_triggers, **kw)
    if _ops is None:
        _ops = Operations(ms)
    return Program(ms, _ops)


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
