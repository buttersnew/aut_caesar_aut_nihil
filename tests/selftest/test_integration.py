"""End to end: plant bugs in a copy of module_system and check that check.py reports exactly those.

Slow (two compiles and analyses, about a minute). Skipped unless ACAN_SLOW_TESTS=1 or run with -k integration.
"""
import os
import re
import shutil
import tempfile
import unittest
from pathlib import Path

from mstest import paths, runner

SLOW = os.environ.get("ACAN_SLOW_TESTS") == "1"


def _copy():
    folder = Path(tempfile.mkdtemp(prefix="acan_selftest_"))
    target = folder / "module_system"
    shutil.copytree(paths.MODULE_SYSTEM, target, ignore=shutil.ignore_patterns("__pycache__", "Process"))
    return folder, target


def _plant(path, anchor, extra):
    """Insert lines after the first line that contains anchor; returns the line number of the first new line."""
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines(keepends=True)
    for i, line in enumerate(lines):
        if anchor in line:
            lines[i + 1:i + 1] = [x + "\n" for x in extra]
            path.write_text("".join(lines), encoding="utf-8")
            return i + 2
    raise AssertionError("anchor not found: %s" % anchor)


@unittest.skipUnless(SLOW, "set ACAN_SLOW_TESTS=1 to run the end-to-end tests")
class Integration(unittest.TestCase):
    def test_planted_bugs_are_new_findings(self):
        folder, ms = _copy()
        try:
            script = ms / "module_scripts.py"
            line = _plant(script, '("spawn_quick_battle_army", [', [
                "    (store_random_in_range, \":acan_t\", 0, 10),",
                "    (try_begin),",
                "      (eq, \":acan_t\", 3),",
                "    (else_try),",
                "      (eq, \":acan_t\", 3),",
                "    (try_end),",
                "    (is_between, \":acan_t\", 20),",
            ])
            report = runner.run_check("HEAD", source=ms, name="selftest")
            self.assertTrue(report["head"]["compile"]["successful"])
            new = {(i["check"], i["file"], i["line"]) for i in report["new"] if i["level"] == "error"}
            self.assertIn(("never", "module_scripts.py", line + 4), new)
            self.assertIn(("operands-missing", "module_scripts.py", line + 6), new)
            self.assertEqual(len([i for i in report["new"] if i["level"] == "error"]), 3, report["new"])
        finally:
            shutil.rmtree(folder, ignore_errors=True)

    def test_compile_errors_point_to_the_line(self):
        folder, ms = _copy()
        try:
            line = _plant(ms / "module_scripts.py", '("spawn_quick_battle_army", [', [
                "    (assign, \":acan_x\", \"trp_does_not_exist_acan\"),",
            ])
            report = runner.run_check("HEAD", with_base=False, source=ms, name="selftest")
            head = report["head"]
            self.assertFalse(head["compile"]["successful"])
            first = head["messages"][0]
            self.assertIn("trp_does_not_exist_acan", first["text"].lower())
            self.assertEqual((first["file"], first["line"]), ("module_scripts.py", line))
        finally:
            shutil.rmtree(folder, ignore_errors=True)

    def test_python_syntax_error(self):
        folder, ms = _copy()
        try:
            line = _plant(ms / "module_scripts.py", '("spawn_quick_battle_army", [', [
                "    (assign, \":a\", 1)",
                "    (assign, \":b\", 2),",
            ])
            head = runner.run_check("HEAD", with_base=False, source=ms, name="selftest")["head"]
            self.assertFalse(head["compile"]["successful"])
            text = head["messages"][0]["text"]
            self.assertTrue(re.search(r"missing comma|not callable", text), text)
            self.assertEqual(head["messages"][0]["file"], "module_scripts.py")
            self.assertIn(head["messages"][0]["line"], (line, line + 1))
        finally:
            shutil.rmtree(folder, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()

