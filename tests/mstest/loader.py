"""Imports module_*.py from a sandbox with every operation tagged with its source file and line.

Operations are plain tuples (or bare integers such as try_begin), so Python keeps no trace of where they
came from. An import hook rewrites the syntax tree before execution and wraps them in subclasses that
carry a location. The data itself is unchanged.
"""
import ast
import hashlib
import importlib.abc
import importlib.util
import marshal
import os
import sys
from pathlib import Path

from . import paths

CACHE_VERSION = b"3"

MODULES = [
    "skills", "animations", "factions", "game_menus", "info_pages", "meshes", "mission_templates", "music",
    "particle_systems", "postfx", "quests", "scene_props", "scenes", "scripts", "simple_triggers", "sounds",
    "strings", "tableau_materials", "triggers", "items", "map_icons", "skins", "presentations", "troops",
    "party_templates", "parties", "dialogs",
]


class LocTuple(tuple):
    """An operation tuple that knows its source location."""


class LocInt(int):
    """A bare operation (no operands) that knows its source location."""


def _tag_tuple(value, file, line):
    op = LocTuple(value)
    op.file, op.line = file, line
    return op


def _tag_int(value, file, line):
    if not isinstance(value, int):
        return value
    op = LocInt(value)
    op.file, op.line = file, line
    return op


def _base_name(node):
    while isinstance(node, ast.BinOp) and isinstance(node.op, ast.BitOr):
        node = node.right
    return node.id if isinstance(node, ast.Name) else None


class _Tagger(ast.NodeTransformer):
    def __init__(self, file, names):
        self.file, self.names = file, names

    def _call(self, func, node):
        call = ast.Call(ast.Name(func, ast.Load()), [node, ast.Constant(self.file), ast.Constant(node.lineno)], [])
        return ast.copy_location(call, node)

    def visit_Tuple(self, node):
        self.generic_visit(node)
        if isinstance(node.ctx, ast.Load) and node.elts and _base_name(node.elts[0]) in self.names:
            return self._call("__ms_tag_tuple", node)
        return node

    def visit_List(self, node):
        self.generic_visit(node)
        if isinstance(node.ctx, ast.Load):
            for i, item in enumerate(node.elts):
                if isinstance(item, ast.Name) and item.id in self.names:
                    node.elts[i] = self._call("__ms_tag_int", item)
        return node


class _Loader(importlib.abc.Loader):
    def __init__(self, path: Path, names, names_key: bytes):
        self.path, self.names, self.names_key = path, names, names_key

    def create_module(self, spec):
        return None

    def _code(self):
        source = self.path.read_bytes()
        key = hashlib.sha1(b"|".join([CACHE_VERSION, sys.version.encode(), self.names_key,
                                      self.path.name.encode(), source])).hexdigest()
        cache = paths.work_root() / "cache" / "code" / (key + ".bin")
        if cache.exists():
            try:
                with open(cache, "rb") as f:
                    return marshal.load(f)
            except (EOFError, ValueError, TypeError):
                pass
        tree = ast.parse(source, str(self.path))
        tree = ast.fix_missing_locations(_Tagger(self.path.name, self.names).visit(tree))
        code = compile(tree, str(self.path), "exec")
        cache.parent.mkdir(parents=True, exist_ok=True)
        temp = cache.with_suffix(".%d.tmp" % os.getpid())
        with open(temp, "wb") as f:
            marshal.dump(code, f)
        os.replace(temp, cache)
        return code

    def exec_module(self, module):
        module.__file__ = str(self.path)
        module.__dict__["__ms_tag_tuple"] = _tag_tuple
        module.__dict__["__ms_tag_int"] = _tag_int
        exec(self._code(), module.__dict__)


class _Finder(importlib.abc.MetaPathFinder):
    def __init__(self, ms: Path, names):
        self.ms, self.names = ms, names
        self.names_key = hashlib.sha1("|".join(sorted(names)).encode()).digest()

    def find_spec(self, name, path, target=None):
        if name.startswith("module_") and "." not in name and name != "module_info":
            file = self.ms / (name + ".py")
            if file.exists():
                return importlib.util.spec_from_loader(name, _Loader(file, self.names, self.names_key), origin=str(file))
        return None


class LoadError(Exception):
    """A module file could not be imported. Carries the file and line when known."""

    def __init__(self, message, file=None, line=None):
        super().__init__(message)
        self.file, self.line = file, line


class ModuleSystem:
    """All module lists plus the header namespaces. Can be created once per process."""

    def __init__(self, ms):
        ms = Path(ms)
        self.ms = ms
        sys.dont_write_bytecode = True
        os.chdir(ms)
        sys.path.insert(0, str(ms))
        # module_mission_templates.py appends its common triggers only when compile.py is running.
        sys.modules["__main__"].__file__ = str(ms / "compile.py")
        import header_operations
        import header_triggers
        import header_common
        self.header_operations = header_operations
        self.header_triggers = header_triggers
        self.header_common = header_common
        names = {k for k, v in vars(header_operations).items()
                 if isinstance(v, int) and not k.startswith("_") and k not in ("neg", "this_or_next")}
        sys.meta_path.insert(0, _Finder(ms, names))
        self.modules = {}
        for name in MODULES:
            try:
                self.modules[name] = importlib.import_module("module_" + name)
            except SyntaxError as e:
                raise LoadError("%s: %s" % (type(e).__name__, e.msg), e.filename, e.lineno) from e
            except Exception as e:
                import traceback
                frame = next((f for f in reversed(traceback.extract_tb(e.__traceback__))
                              if os.path.basename(f.filename).startswith(("module_", "header_"))), None)
                raise LoadError("%s: %s" % (type(e).__name__, e),
                                frame.filename if frame else None, frame.lineno if frame else None) from e
        self.constants = importlib.import_module("module_constants")

    def list(self, module, attr=None):
        return getattr(self.modules[module], attr or module)
