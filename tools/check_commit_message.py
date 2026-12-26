#!/usr/bin/env python3
"""Block commits that change the game without a player-facing Changelog trailer.

Called by .githooks/commit-msg with the path of the commit message file. Only commits that stage real
(non-whitespace) changes to module_system/module_*.py or to mod assets are checked. Merge, fixup and squash
commits are skipped.

    Changelog: Fixed: Senate events 6 to 9 never appeared; the event chain stopped after the fifth event.

One line per player-visible change. Categories: New, Changed, Balance, Fixed. Internal commits use
"Changelog: none". See .claude/skills/changelog/SKILL.md.
"""
import argparse
import re
import subprocess
import sys

MODULE_FILE = re.compile(r"^module_system/module_[a-z_0-9]+\.py$")
MOD_DIR = "Aut_Caesar_Aut_Nihil/"
CATEGORIES = ("New", "Changed", "Balance", "Fixed")
TRAILER = re.compile(r"^\s*(?:[-*]\s*)?changelog:\s*(.*?)\s*$", re.IGNORECASE)
ENTRY = re.compile(r"^(new|changed|balance|fixed)\s*:\s*(.+)$", re.IGNORECASE)
SKIP_SUBJECT = ("Merge ", "fixup!", "squash!", "amend!")
SCISSORS = "# ------------------------ >8 ------------------------"

NO_TRAILER = (
    "this commit changes game code or assets but has no Changelog trailer.\n"
    "Add one line per player-visible change to the commit message:\n"
    "\n"
    "    Changelog: Fixed: Senate events 6 to 9 never appeared; the event chain stopped after the fifth event.\n"
    "\n"
    "Categories: New, Changed, Balance, Fixed.\n"
    "Use \"Changelog: none\" when players notice nothing (refactoring, formatting, tests, docs, tooling)."
)


def git(*args):
    return subprocess.run(["git", *args], capture_output=True, text=True, encoding="utf-8", errors="replace")


def staged_changes():
    """[(path, added, deleted)] of staged, non-whitespace changes. Binary files give -1 for the counts."""
    changes = []
    for line in git("diff", "--cached", "-w", "--ignore-blank-lines", "--numstat").stdout.splitlines():
        parts = line.split("\t")
        if len(parts) != 3:
            continue
        added, deleted, path = parts
        try:
            counts = (int(added), int(deleted))
        except ValueError:
            counts = (-1, -1)
        changes.append((path, *counts))
    return changes


def player_visible(changes):
    """True when a staged path changes the game itself (module code or mod assets, not generated .txt)."""
    for path, _added, _deleted in changes:
        if MODULE_FILE.match(path):
            return True
        if path.startswith(MOD_DIR) and not path.endswith(".txt"):
            return True
    return False


def message_body(text):
    """The message without git's comment lines and without the verbose diff after the scissors line."""
    lines = []
    for line in text.splitlines():
        if line.startswith(SCISSORS):
            break
        if line.startswith("#"):
            continue
        lines.append(line)
    return "\n".join(lines)


def parse_trailers(text):
    """Finished entries in a commit message. Returns ([(category, sentence)], [problem]).

    Lenient on purpose: indented lines and leading bullets appear in the bodies of squashed commits.
    """
    entries, problems = [], []
    for line in text.splitlines():
        match = TRAILER.match(line)
        if not match:
            continue
        value = match.group(1).strip()
        if not value:
            problems.append("empty Changelog line")
            continue
        if value.lower() == "none":
            entries.append(("none", ""))
            continue
        entry = ENTRY.match(value)
        if not entry:
            if re.match(r"^(new|changed|balance|fixed)\s*:\s*$", value, re.IGNORECASE):
                problems.append("empty sentence in %r" % value)
            else:
                problems.append("missing category in %r" % value)
            continue
        category = entry.group(1).capitalize()
        sentence = entry.group(2).strip()
        if len(sentence) < 15:
            problems.append("sentence too short in %r" % value)
            continue
        entries.append((category, sentence))
    if ("none", "") in entries and len(entries) > 1:
        problems.append("Changelog: none is combined with real entries")
    return entries, problems


def check(message, changes):
    """Problems with this commit message for these staged changes. Empty list means the commit may proceed."""
    text = message_body(message)
    subject = next((line.strip() for line in text.splitlines() if line.strip()), "")
    if subject.startswith(SKIP_SUBJECT):
        return []
    if not player_visible(changes):
        return []
    entries, problems = parse_trailers(text)
    if problems:
        return problems
    if not entries:
        return [NO_TRAILER]
    return []


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--message-file", required=True, help="file git passes to the commit-msg hook")
    args = parser.parse_args()

    try:
        with open(args.message_file, encoding="utf-8", errors="replace") as handle:
            message = handle.read()
    except OSError as error:
        print("commit-msg: cannot read %s: %s" % (args.message_file, error), file=sys.stderr)
        return 1

    problems = check(message, staged_changes())
    if not problems:
        return 0
    print("commit-msg: commit blocked.", file=sys.stderr)
    for problem in problems:
        print(problem, file=sys.stderr)
    print("\nSee .claude/skills/changelog/SKILL.md for the writing rules.", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
