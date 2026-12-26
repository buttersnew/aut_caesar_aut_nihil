"""Locations used by the framework. Nothing is ever written into the repository or the game folder."""
import os
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
MODULE_SYSTEM = REPO / "module_system"
PACKAGE = Path(__file__).resolve().parent
CASES = REPO / "tests" / "cases"


def work_root() -> Path:
    """Scratch folder outside the repository and outside Dropbox."""
    override = os.environ.get("ACAN_TEST_DIR")
    if override:
        root = Path(override)
    elif os.environ.get("LOCALAPPDATA"):
        root = Path(os.environ["LOCALAPPDATA"]) / "acan_test"
    else:
        root = Path.home() / ".cache" / "acan_test"
    root.mkdir(parents=True, exist_ok=True)
    return root


def git(*args: str, check: bool = True) -> str:
    """Run git in the repository and return its stdout without the trailing newline."""
    proc = subprocess.run(["git", *args], cwd=REPO, capture_output=True, text=True,
                          encoding="utf-8", errors="replace")
    if check and proc.returncode != 0:
        raise RuntimeError("git %s failed: %s" % (" ".join(args), proc.stderr.strip()))
    return proc.stdout.rstrip("\r\n")


def git_dir() -> Path:
    path = Path(git("rev-parse", "--git-dir"))
    return path if path.is_absolute() else (REPO / path).resolve()
