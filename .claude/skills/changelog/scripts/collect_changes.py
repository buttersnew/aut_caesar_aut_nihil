#!/usr/bin/env python3
"""Collect everything needed to write the changelog of one version.

A version is the commit that changed version.txt. The changes of a version are all commits between the
previous version bump and that bump (first-parent history, so merged branches do not confuse it).

    python collect_changes.py                      # the newest version (e.g. 1.1.0.7 since 1.1.0.6)
    python collect_changes.py --version 1.1.0.6    # an older version
    python collect_changes.py --unreleased         # everything after the newest version bump
    python collect_changes.py --from v1.1.0.5 --to v1.1.0.7

The normal source is the `Changelog:` trailer of each commit. The report lists finished entries by category,
commits that still need a trailer, and commits whose content was already in the previous version (stable-line
fixes merged under another hash, which must not be repeated in the notes).

Diffs are only written with --diffs. Read a single commit's diff instead of the whole range when a subject is
too vague to write an entry from. The repository is not modified; everything goes to a temp folder.
"""
import argparse
import collections
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

MODULE_FILE = re.compile(r"^module_system/module_[a-z_0-9]+\.py$")
MOD_DIR = "Aut_Caesar_Aut_Nihil/"
CATEGORIES = ("New", "Changed", "Balance", "Fixed")
TRAILER = re.compile(r"^\s*(?:[-*]\s*)?changelog:\s*(.*?)\s*$", re.IGNORECASE)
ENTRY = re.compile(r"^(new|changed|balance|fixed)\s*:\s*(.+)$", re.IGNORECASE)

# What a module file means to a player. Used in the report so a diff is read with the right eyes.
AREA = {
    "module_dialogs.py": "conversations",
    "module_game_menus.py": "menus and events (town, siege, castle, random events)",
    "module_scripts.py": "game logic (campaign AI, politics, economy, battles, quests)",
    "module_scripts_dplmc.py": "diplomacy logic (kingdoms, courts, lords)",
    "module_scripts_hardcoded.py": "engine-called logic (new game setup, battle results, party speed, skills)",
    "module_mission_templates.py": "battles and 3D scenes",
    "module_presentations.py": "screens and interface",
    "module_simple_triggers.py": "regular campaign events (hourly and daily)",
    "module_triggers.py": "event triggers (story events)",
    "module_items.py": "items and equipment",
    "module_troops.py": "troops and companions",
    "module_strings.py": "texts",
    "module_quests.py": "quests",
    "module_party_templates.py": "party and army compositions",
    "module_factions.py": "factions and cultures",
    "module_scenes.py": "scenes",
    "module_scene_props.py": "scene objects",
    "module_constants.py": "constants (balance values, slot numbers)",
    "module_info.py": "build settings",
}

# Words that carry no information about what a player notices. A subject made only of these is too vague
# to turn into a changelog entry without looking at the diff.
GENERIC = {
    "a", "an", "and", "by", "code", "definition", "definitions", "fix", "fixed", "fixes", "fixing", "for",
    "in", "minor", "misc", "more", "of", "on", "some", "stuff", "stufff", "the", "thing", "things", "to",
    "tweak", "tweaks", "typo", "typos", "update", "updated", "updates", "various", "wip", "cleanup", "clean",
    "improvement", "improvements", "adjustment", "adjustments", "change", "changed", "changes", "small",
}


def git(*args, check=True):
    result = subprocess.run(["git", *args], capture_output=True, text=True, encoding="utf-8", errors="replace",
                            cwd=ROOT)
    if check and result.returncode != 0:
        sys.exit("git %s failed: %s" % (" ".join(args), result.stderr.strip()))
    return result.stdout


def find_root():
    out = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True,
                         cwd=Path(__file__).resolve().parent)
    if out.returncode != 0:
        sys.exit("not inside a git repository")
    return out.stdout.strip()


def version_bumps():
    """[(commit, version, date)] newest first, one entry per change of version.txt."""
    bumps = []
    for line in git("log", "--first-parent", "--format=%H %ad", "--date=short", "--", "version.txt").splitlines():
        commit, date = line.split()
        version = git("show", "%s:version.txt" % commit, check=False).strip()
        if version and (not bumps or bumps[-1][1] != version):
            bumps.append((commit, version, date))
    return bumps


def resolve_range(args, bumps):
    if args.frm or args.to:
        if not (args.frm and args.to):
            sys.exit("--from and --to go together")
        label = "%s..%s" % (args.frm, args.to)
        return git("rev-parse", args.frm).strip(), git("rev-parse", args.to).strip(), label, None
    if not bumps:
        sys.exit("version.txt has no history")
    if args.unreleased:
        newest = bumps[0]
        head = git("rev-parse", "HEAD").strip()
        return newest[0], head, "after %s (unreleased)" % newest[1], None
    index = 0
    if args.version:
        found = [i for i, b in enumerate(bumps) if b[1] == args.version]
        if not found:
            sys.exit("version %s not found in version.txt history (have: %s)" % (
                args.version, ", ".join(b[1] for b in bumps[:8])))
        index = found[0]
    if index + 1 >= len(bumps):
        sys.exit("no earlier version to compare with")
    new, old = bumps[index], bumps[index + 1]
    return old[0], new[0], "%s -> %s" % (old[1], new[1]), new


def parse_trailers(body):
    """Finished changelog entries in a commit body. Returns ([(category, sentence)], [problem]).

    Lenient on purpose: indented lines and leading bullets appear in the bodies of squashed commits.
    """
    entries, problems = [], []
    for line in body.splitlines():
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


def classify(commit):
    """Count what a commit changes, ignoring whitespace. Returns (counter, files)."""
    info = collections.Counter()
    files = collections.defaultdict(int)
    for line in git("show", "--format=", "-w", "--ignore-blank-lines", "--numstat", commit).splitlines():
        parts = line.split("\t")
        if len(parts) != 3:
            continue
        add, delete, path = parts
        size = (int(add) + int(delete)) if add.isdigit() and delete.isdigit() else 1  # binary file: counts as 1
        if MODULE_FILE.match(path):
            info["module"] += size
            files[os.path.basename(path)] += size
        elif path.startswith(MOD_DIR) and not path.endswith(".txt"):
            info["assets"] += max(size, 1)
            files[path[len(MOD_DIR):]] += size
        elif path.startswith(MOD_DIR):
            info["exported"] += size  # generated by the compiler, not read
        elif path.startswith(("website_code/", "website_content/")):
            info["website"] += size
        else:
            info["other"] += size
    return info, files


_LINES = {}


def lines_at(ref, path):
    """Whitespace-normalised lines of a file at a ref (cached)."""
    key = (ref, path)
    if key not in _LINES:
        text = git("show", "%s:%s" % (ref, path), check=False)
        _LINES[key] = {" ".join(line.split()) for line in text.splitlines()}
    return _LINES[key]


def content_status(commit, old_ref, new_ref):
    """How new are the lines a commit added? Commits of the stable line were merged into the beta line under
    other hashes, so a commit in the range can already be part of the start version. Returns (added, in_old,
    in_new) counted over its meaningful added module lines."""
    patch = git("show", "-w", "--ignore-blank-lines", "--format=", "-U0", commit, "--", "module_system")
    path, added, in_old, in_new = None, 0, 0, 0
    for line in patch.splitlines():
        if line.startswith("+++ "):
            path = line[6:] if line.startswith("+++ b/") else None
        elif line.startswith("+") and path and MODULE_FILE.match(path):
            norm = " ".join(line[1:].split())
            if len(norm) < 12 or norm.startswith("#"):
                continue
            added += 1
            in_old += norm in lines_at(old_ref, path)
            in_new += norm in lines_at(new_ref, path)
    return added, in_old, in_new


def commit_kind(info):
    if info["module"] and info["assets"]:
        return "game+assets"
    if info["module"]:
        return "game"
    if info["assets"]:
        return "assets"
    if info["website"]:
        return "website"
    if info["exported"]:
        return "exported-only"
    return "internal"


def asset_status(commit, old_ref, new_ref):
    """Asset-only commits cannot be compared line by line. If the end version has the same asset files as
    the start version, the commit's changes are already in it (stable-line commits merged under another hash)."""
    paths = [path for path in git("show", "--format=", "--name-only", commit, "--", MOD_DIR).splitlines()
             if path.startswith(MOD_DIR) and not path.endswith(".txt")]
    if not paths:
        return ""
    return "not new" if not git("diff", "--name-only", old_ref, new_ref, "--", *paths).strip() else ""


def vague_subject(subject):
    """True when the subject alone says too little to write a player-facing sentence."""
    words = re.findall(r"[a-z0-9_]+", subject.lower())
    content = [word for word in words if word not in GENERIC]
    return len(content) < 2


def detail(info, files):
    parts = ["%s %d" % (name, count) for name, count in sorted(files.items(), key=lambda item: -item[1])[:4]]
    size = info["module"] + info["assets"]
    if size:
        parts.append("%d changed lines" % size)
    return ", ".join(parts)


def main():
    global ROOT
    ROOT = find_root()
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--version", help="version to describe (default: the newest)")
    parser.add_argument("--unreleased", action="store_true", help="changes after the newest version bump")
    parser.add_argument("--from", dest="frm", help="start ref (exclusive)")
    parser.add_argument("--to", help="end ref (inclusive)")
    parser.add_argument("--out", help="output folder (default: temp folder)")
    parser.add_argument("--diffs", action="store_true", help="also write the whole-range module diffs")
    args = parser.parse_args()

    bumps = version_bumps()
    frm, to, label, new = resolve_range(args, bumps)
    release_hashes = {new[0]} if new else set()
    out = Path(args.out or os.path.join(tempfile.gettempdir(), "acan_changelog"))
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("*"):
        if old.is_file():
            old.unlink()

    commits = git("log", "--no-merges", "--reverse", "--format=%H", "%s..%s" % (frm, to)).split()
    rows, groups = [], collections.OrderedDict()
    for commit in commits:
        subject = git("show", "-s", "--format=%s", commit).strip()
        body = git("show", "-s", "--format=%b", commit).strip()
        date = git("show", "-s", "--format=%ad", "--date=short", commit).strip()
        info, files = classify(commit)
        kind = commit_kind(info)
        key = subject
        if key in groups:  # the same change cherry-picked or merged between branches
            groups[key]["copies"] += 1
            continue
        status = ""
        if info["module"]:
            added, in_old, in_new = content_status(commit, frm, to)
            if added and in_old / added >= 0.8:
                status = "not new"      # the start version already contains these lines
            elif added and in_new / added <= 0.2:
                status = "replaced"     # later changed or reverted, the final version no longer has them
        elif info["assets"]:
            status = asset_status(commit, frm, to)
        entries, problems = parse_trailers(body)
        groups[key] = {
            "hash": commit[:7], "subject": subject, "body": body, "date": date, "kind": kind,
            "info": info, "files": files, "copies": 1, "status": status,
            "entries": entries, "problems": problems, "release": commit in release_hashes,
        }
        rows.append(groups[key])

    # Finished entries, grouped by category. Nothing from a commit whose content is already in the start
    # version or was replaced later belongs in the notes.
    finished = collections.OrderedDict((category, collections.OrderedDict()) for category in CATEGORIES)
    for row in rows:
        if row["release"] or row["status"]:
            continue
        for category, sentence in row["entries"]:
            if category == "none":
                continue
            finished[category].setdefault(sentence, []).append(row["hash"])

    needs_trailer = [row for row in rows if row["kind"] in ("game", "game+assets", "assets")
                     and not row["release"] and not row["status"] and not row["entries"]]
    no_entry = [row for row in rows if row["kind"] in ("game", "game+assets", "assets")
                and not row["release"] and not row["status"] and row["entries"]
                and all(category == "none" for category, _ in row["entries"])]
    dropped = [row for row in rows if row["status"]]
    release_rows = [row for row in rows if row["release"]]

    module_files = sorted(path for path in git("diff", "--name-only", frm, to, "--", "module_system").splitlines()
                          if MODULE_FILE.match(path))
    if args.diffs:
        diff_names = []
        for path in module_files:
            diff = git("diff", "-w", "--ignore-blank-lines", "-U0", frm, to, "--", path)
            if not diff.strip():
                continue  # whitespace-only
            name = "diff_%s.diff" % os.path.basename(path)[:-3]
            (out / name).write_text(diff, encoding="utf-8")
            diff_names.append((name, path, diff.count("\n@@ ") + diff.startswith("@@ ")))

    assets = git("diff", "--name-status", frm, to, "--", MOD_DIR, ":(exclude)*.txt").strip()
    (out / "assets.txt").write_text(assets + "\n", encoding="utf-8")
    website = git("diff", "--name-status", frm, to, "--", "website").strip()

    lines = []
    add = lines.append
    add("# Changelog %s" % label)
    if new:
        add("Version %s, bumped on %s (commit %s)" % (new[1], new[2], new[0][:7]))
    add("Commits: %d (%d unique subjects; identical subjects are the same change on another branch)" % (
        len(commits), len(rows)))
    add("")
    add("## Finished entries (from Changelog: trailers)")
    add("These are ready to use. The short hash at the end is only for review; copy the sentence without it.")
    add("")
    if any(finished.values()):
        for category in CATEGORIES:
            entries = finished[category]
            if not entries:
                continue
            add("### %s (%d)" % (category, len(entries)))
            for sentence, hashes in entries.items():
                add("- %s  (%s)" % (sentence, ", ".join(sorted(set(hashes)))))
            add("")
    else:
        add("No trailers in this range. This is normal for history written before the convention.")
        add("Write the entries from the subjects and bodies below, reading a single diff only when the")
        add("subject is marked vague.")
        add("")

    add("## Commits without a trailer (player-visible: %d)" % len(needs_trailer))
    if needs_trailer:
        add("Turn each of these into an entry, or mark it Changelog: none in the commit if players do not")
        add("notice it. Commits marked vague need their own diff:  git show -w --ignore-blank-lines <hash>")
        for row in needs_trailer:
            vague = "  VAGUE" if vague_subject(row["subject"]) else ""
            add("- %s %s %s%s  [%s]" % (row["hash"], row["date"], row["subject"], vague, detail(row["info"],
                                                                                               row["files"])))
            if row["body"]:
                add("    body: " + row["body"].replace("\n", " | ")[:300])
            if row["problems"]:
                add("    trailer problems: " + "; ".join(row["problems"]))
    else:
        add("None. Every player-visible commit has a trailer.")
    add("")

    if no_entry:
        add("## Internal changes with Changelog: none (%d)" % len(no_entry))
        for row in no_entry:
            add("- %s %s %s" % (row["hash"], row["date"], row["subject"]))
        add("")

    if release_rows:
        add("## Release commit (version bump)")
        for row in release_rows:
            add("- %s %s %s  [%s]" % (row["hash"], row["date"], row["subject"],
                                       detail(row["info"], row["files"])))
        add("Assets changed in the release commit are listed at the end; they are player-visible.")
        add("")

    if dropped:
        add("## Dropped: not in this version's notes")
        add("Their content is already in the start version, or a later commit replaced it. Do not repeat")
        add("these entries: players of the previous version already have them.")
        for row in dropped:
            reason = "already in start version" if row["status"] == "not new" else "changed again later"
            trailers = "; ".join(sentence for category, sentence in row["entries"] if category != "none")
            add("- %s %s %s  (%s)" % (row["hash"], row["date"], row["subject"], reason))
            if trailers:
                add("    trailer: " + trailers)
        add("")

    add("## Module files with real (non-whitespace) changes")
    for path in module_files:
        add("- %s (%s)" % (path, AREA.get(os.path.basename(path), "?")))
    if args.diffs:
        add("")
        add("Whole-range diffs written to the output folder:")
        for name, path, hunks in diff_names:
            add("- %s: %d hunks  (%s)" % (name, hunks, out / name))
    else:
        add("")
        add("No diffs written. To inspect one commit:  git show -w --ignore-blank-lines <hash>")
        add("Run again with --diffs only if the whole range is needed.")
    add("")

    add("## Mod assets changed (generated .txt excluded): %s" % (out / "assets.txt"))
    for line in assets.splitlines()[:40]:
        add("  " + line)
    if len(assets.splitlines()) > 40:
        add("  ... %d more in the file" % (len(assets.splitlines()) - 40))
    if website:
        add("")
        add("## Website changes (not part of the player changelog)")
        for line in website.splitlines()[:15]:
            add("  " + line)
    add("")
    add("Write the result to docs/changelog/<version>.md. The release workflows copy it to GitHub.")
    report = "\n".join(lines) + "\n"
    (out / "report.md").write_text(report, encoding="utf-8")
    print(report)
    print("Report is in %s" % (out / "report.md"))


if __name__ == "__main__":
    main()
