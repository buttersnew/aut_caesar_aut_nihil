"""The commit-msg trailer check (aux_functions/check_commit_message.py)."""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from mstest import paths

sys.path.insert(0, str(paths.REPO / "aux_functions"))
import check_commit_message as cc  # noqa: E402

GOOD = "Changelog: Fixed: Senate events 6 to 9 never appeared; the event chain stopped after the fifth event."
MODULE = ("module_system/module_scripts.py", 3, 1)
ASSET = ("Aut_Caesar_Aut_Nihil/Resource/mod_helms.brf", -1, -1)


class Parsing(unittest.TestCase):
    def test_valid_entry(self):
        entries, problems = cc.parse_trailers("Body\n\n" + GOOD)
        self.assertEqual(problems, [])
        self.assertEqual(entries, [("Fixed", "Senate events 6 to 9 never appeared; the event chain stopped "
                                             "after the fifth event.")])

    def test_categories_are_case_insensitive(self):
        entries, problems = cc.parse_trailers("changelog: balance: Lords now pay 25,000 denarii for a gift.")
        self.assertEqual(problems, [])
        self.assertEqual(entries[0][0], "Balance")

    def test_indented_and_bulleted_lines_from_squashed_commits(self):
        entries, problems = cc.parse_trailers("  * Changelog: New: You can now enlist with Praefectus Scipio.")
        self.assertEqual(problems, [])
        self.assertEqual(entries[0][0], "New")

    def test_none_is_allowed(self):
        entries, problems = cc.parse_trailers("Changelog: none")
        self.assertEqual(problems, [])
        self.assertEqual(entries, [("none", "")])

    def test_none_with_an_entry_is_an_error(self):
        _entries, problems = cc.parse_trailers("Changelog: none\n" + GOOD)
        self.assertTrue(any("none is combined" in problem for problem in problems))

    def test_unknown_category(self):
        _entries, problems = cc.parse_trailers("Changelog: Improved: Something changed for players.")
        self.assertTrue(any("missing category" in problem for problem in problems))

    def test_empty_and_short_sentences(self):
        _entries, problems = cc.parse_trailers("Changelog: Fixed:\nChangelog: Fixed: Crash")
        self.assertEqual(len(problems), 2)
        self.assertTrue(any("empty" in problem for problem in problems))
        self.assertTrue(any("too short" in problem for problem in problems))

    def test_comment_lines_are_ignored(self):
        text = "# Changelog: Fixed: this only exists in the template\n\n" + GOOD
        entries, problems = cc.parse_trailers(cc.message_body(text))
        self.assertEqual(problems, [])
        self.assertEqual(len(entries), 1)


class Visible(unittest.TestCase):
    def test_module_and_assets_are_visible(self):
        self.assertTrue(cc.player_visible([MODULE]))
        self.assertTrue(cc.player_visible([ASSET]))

    def test_generated_text_docs_and_tests_are_not(self):
        for path in ("Aut_Caesar_Aut_Nihil/data/scripts.txt", "docs/companions.md",
                     "tests/selftest/test_format.py", "website_code/index.template.html"):
            self.assertFalse(cc.player_visible([(path, 3, 1)]), path)

    def test_generated_ids_are_not_module_files(self):
        self.assertFalse(cc.player_visible([("module_system/IDs/ID_scripts.py", 3, 1)]))

    def test_none_is_always_allowed(self):
        self.assertEqual(cc.check("Internal refactor\n\nChangelog: none", [MODULE]), [])

    def test_merge_and_fixup_are_skipped(self):
        self.assertEqual(cc.check("Merge branch 'develop'", [MODULE]), [])
        self.assertEqual(cc.check("fixup! Fix senate chain\n\nno trailer", [MODULE]), [])

    def test_missing_trailer_is_reported(self):
        problems = cc.check("Fix senate chain", [MODULE])
        self.assertEqual(len(problems), 1)
        self.assertIn("no Changelog trailer", problems[0])


class HookScript(unittest.TestCase):
    """Runs the real script against a temporary git repository."""

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.repo = Path(self.temp.name)
        self.git("init", "-q")
        (self.repo / "module_system").mkdir()
        (self.repo / "Aut_Caesar_Aut_Nihil").mkdir()

    def tearDown(self):
        self.temp.cleanup()

    def git(self, *args):
        return subprocess.run(["git", *args], cwd=self.repo, capture_output=True, text=True)

    def run_hook(self, message):
        message_file = self.repo / "message.txt"
        message_file.write_text(message, encoding="utf-8")
        return subprocess.run([sys.executable, str(paths.REPO / "aux_functions" / "check_commit_message.py"),
                               "--message-file", str(message_file)], cwd=self.repo, capture_output=True, text=True)

    def stage(self, path, text):
        target = self.repo / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
        self.git("add", "--", path)

    def test_module_change_without_trailer_blocks(self):
        self.stage("module_system/module_scripts.py", "(assign, reg1, 1),\n")
        result = self.run_hook("Fix senate chain")
        self.assertEqual(result.returncode, 1)
        self.assertIn("no Changelog trailer", result.stderr)

    def test_module_change_with_trailer_passes(self):
        self.stage("module_system/module_scripts.py", "(assign, reg1, 1),\n")
        result = self.run_hook("Fix senate chain\n\n" + GOOD)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_whitespace_only_module_change_passes(self):
        self.stage("module_system/module_scripts.py", "(assign, reg1, 1),\n")
        self.git("-c", "user.name=Test", "-c", "user.email=test@example.com", "commit", "-qm", "base")
        self.stage("module_system/module_scripts.py", "(assign,reg1,1),\n")
        result = self.run_hook("Formatting")
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_asset_change_without_trailer_blocks(self):
        self.stage("Aut_Caesar_Aut_Nihil/Resource/mod_helms.brf", "binary\n")
        result = self.run_hook("Update helmets")
        self.assertEqual(result.returncode, 1)

    def test_generated_text_is_not_checked(self):
        self.stage("Aut_Caesar_Aut_Nihil/data/scripts.txt", "generated\n")
        result = self.run_hook("Compile")
        self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()
