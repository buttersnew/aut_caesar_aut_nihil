"""Folders the scene generator uses: puts tools/aimesh on sys.path (import this module
before the AI mesh tools) and finds the export folder like the compiler does."""
import importlib.util
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
AIMESH = os.path.join(REPO, "tools", "aimesh")
for _p in (HERE, AIMESH):
    if _p not in sys.path:
        sys.path.insert(1, _p)


def _compile_config():
    """module_system/compile_config.py, loaded by path (module_system itself is not put on sys.path)."""
    path = os.path.join(REPO, "module_system", "compile_config.py")
    spec = importlib.util.spec_from_file_location("compile_config", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def settings():
    """Profile, export folder and sync target for the current git branch (compile_config.ini)."""
    branch = subprocess.run(["git", "rev-parse", "--abbrev-ref", "HEAD"], cwd=REPO,
                            capture_output=True, text=True).stdout.strip()
    return _compile_config().configure(branch, None, verbose=False)


def export_dir():
    """The export folder of the current branch, or None if it is not configured or missing."""
    try:
        path = settings().export_dir
    except (OSError, ImportError, AttributeError):
        return None
    return path if path and os.path.isdir(path) else None


def native_textures(module):
    """Texture folders of the game, for textures the module does not have: the game folder that
    holds the module, then the one of the compiler's sync target."""
    out = []
    if module:
        out.append(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(module))), "Textures"))
    try:
        target = settings().target
    except (OSError, ImportError, AttributeError):
        target = ""
    if target:
        out.append(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(target))), "Textures"))
    return [p for p in out if os.path.isdir(p)]
