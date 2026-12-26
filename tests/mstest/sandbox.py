"""Isolated copies of module_system.

A sandbox mirrors the repository layout (module_system/ and version.txt side by side) in the scratch
folder. Only the sandbox copy of module_info.py is changed: the export folder is redirected into the
sandbox and the post-compile sync is disabled, so neither the live module, the game installation nor
IDs/ in the repository is touched.
"""
import io
import os
import shutil
import tarfile
import time
from pathlib import Path

from . import paths

SKIP_DIRS = {"__pycache__", "Process"}
OVERRIDE_MARK = "# --- sandbox override (added by tests/mstest) ---"
KEEP_COMMIT_SANDBOXES = 4


class Sandbox:
    def __init__(self, root: Path, label: str):
        self.root = root
        self.label = label

    @property
    def ms(self) -> Path:
        return self.root / "module_system"

    @property
    def export(self) -> Path:
        return self.root / "export"

    def rel(self, filename: str) -> str:
        """Map a path inside the sandbox to the matching repository path."""
        text = str(filename).replace("\\", "/")
        prefix = str(self.ms).replace("\\", "/")
        if text.lower().startswith(prefix.lower()):
            return "module_system" + text[len(prefix):]
        return text


class Lock:
    """Directory lock, so that two checks running at once do not share a sandbox."""

    def __init__(self, target: Path, timeout: float = 600.0):
        self.path = target.with_name(target.name + ".lock")
        self.timeout = timeout

    def __enter__(self):
        deadline = time.time() + self.timeout
        while True:
            try:
                self.path.mkdir(parents=True)
                (self.path / "pid").write_text(str(os.getpid()))
                return self
            except FileExistsError:
                if self._stale():
                    shutil.rmtree(self.path, ignore_errors=True)
                    continue
                if time.time() > deadline:
                    raise RuntimeError("another check is still running (lock: %s)" % self.path)
                time.sleep(0.3)

    def __exit__(self, *exc):
        shutil.rmtree(self.path, ignore_errors=True)

    def _stale(self) -> bool:
        try:
            pid = int((self.path / "pid").read_text())
        except (OSError, ValueError):
            try:
                return time.time() - self.path.stat().st_mtime > 30
            except OSError:
                return False
        return not _process_alive(pid)


def _process_alive(pid: int) -> bool:
    if os.name == "nt":
        import ctypes
        kernel = ctypes.windll.kernel32
        handle = kernel.OpenProcess(0x1000, False, pid)
        if not handle:
            return False
        code = ctypes.c_ulong()
        kernel.GetExitCodeProcess(handle, ctypes.byref(code))
        kernel.CloseHandle(handle)
        return code.value == 259
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def _override_module_info(box: Sandbox) -> None:
    info = box.ms / "module_info.py"
    text = info.read_text(encoding="utf-8", errors="replace").split(OVERRIDE_MARK)[0].rstrip()
    target = str(box.export).replace("\\", "/") + "/"
    text += "\n\n%s\nexport_dir = %r\nwrite_id_files = \"IDs/ID_%%s.py\"\nsync_enabled = False\nsync_target = \"\"\n" % (
        OVERRIDE_MARK, target)
    info.write_text(text, encoding="utf-8")


def _mirror(source: Path, target: Path) -> None:
    """Make target identical to source, copying only files that differ in size or time."""
    target.mkdir(parents=True, exist_ok=True)
    wanted = set()
    for folder, dirs, files in os.walk(source):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        rel = Path(folder).relative_to(source)
        (target / rel).mkdir(parents=True, exist_ok=True)
        for name in files:
            if name.endswith(".pyc"):
                continue
            src, dst = Path(folder) / name, target / rel / name
            wanted.add(dst)
            stat = src.stat()
            if dst.exists():
                have = dst.stat()
                if have.st_size == stat.st_size and int(have.st_mtime) == int(stat.st_mtime):
                    continue
            shutil.copy2(src, dst)
    for folder, dirs, files in os.walk(target):
        if "__pycache__" in dirs:
            shutil.rmtree(Path(folder) / "__pycache__", ignore_errors=True)
            dirs.remove("__pycache__")
        for name in files:
            if Path(folder) / name not in wanted:
                (Path(folder) / name).unlink()


def _fresh_export(box: Sandbox, seed: Path | None) -> None:
    """Start with an empty export folder, optionally seeded with the files that fix index order."""
    if box.export.exists():
        shutil.rmtree(box.export)
    box.export.mkdir(parents=True)
    if seed is not None:
        for name in ("variables.txt", "quick_strings.txt"):
            if (seed / name).exists():
                shutil.copy2(seed / name, box.export / name)


def work_path(name: str) -> Path:
    return paths.work_root() / "sandbox" / name


def from_working_tree(name: str = "work", seed: Path | None = None, source: Path | None = None) -> Sandbox:
    """source: another module_system folder (the framework's own tests use a modified copy)."""
    box = Sandbox(work_path(name), "working tree")
    _mirror(Path(source) if source else paths.MODULE_SYSTEM, box.ms)
    shutil.copy2(paths.REPO / "version.txt", box.root / "version.txt")
    _override_module_info(box)
    _fresh_export(box, seed)
    return box


def from_commit(ref: str) -> Sandbox:
    sha = paths.git("rev-parse", "--verify", ref + "^{commit}")
    box = Sandbox(paths.work_root() / "sandbox" / ("commit-" + sha[:12]), sha[:12])
    if not (box.root / ".complete").exists():
        if box.root.exists():
            shutil.rmtree(box.root)
        box.root.mkdir(parents=True)
        import subprocess
        data = subprocess.run(["git", "archive", "--format=tar", sha, "module_system", "version.txt"],
                              cwd=paths.REPO, capture_output=True, check=True).stdout
        with tarfile.open(fileobj=io.BytesIO(data)) as tar:
            tar.extractall(box.root, filter="data")
        shutil.rmtree(box.ms / "Process", ignore_errors=True)
        (box.root / ".complete").write_text(sha)
    _override_module_info(box)
    _fresh_export(box, None)
    _prune_commit_sandboxes(keep=box.root)
    return box


def _prune_commit_sandboxes(keep: Path) -> None:
    boxes = [p for p in keep.parent.glob("commit-*") if p.is_dir() and not p.name.endswith(".lock")]
    os.utime(keep)
    boxes.sort(key=lambda p: p.stat().st_mtime, reverse=True)
    for old in boxes[KEEP_COMMIT_SANDBOXES:]:
        if old != keep:
            shutil.rmtree(old, ignore_errors=True)


def tree_fingerprint() -> str:
    """Content hash of everything the compiler reads from the working tree."""
    import hashlib
    digest = hashlib.sha1()
    for folder, dirs, files in os.walk(paths.MODULE_SYSTEM):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
        for name in sorted(files):
            if name.endswith(".pyc"):
                continue
            path = Path(folder) / name
            digest.update(str(path.relative_to(paths.REPO)).encode())
            digest.update(path.read_bytes().replace(b"\r\n", b"\n"))
    return digest.hexdigest()
