"""Check docs/sources.md: contents list, table shape, status words, and names against the module files.

Run from the repository root: python .claude/skills/ancient-linguist/scripts/check_sources.py
Exit code 1 = errors. Warnings need a look but can be correct (e.g. a name used only in dialogue).
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
ENTRY = re.compile(r'^\s*[\[(]\s*"(\w+)"\s*,\s*"([^"]*)"(?:\s*,\s*"([^"]*)")?', re.M)


def cells(line):
    return [c.strip() for c in re.split(r"(?<!\\)\|", line.strip())[1:-1]]


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    text = (ROOT / "docs/sources.md").read_text("utf-8")
    lines = text.split("\n")
    errors, warnings = [], []

    # allowed status words: the words in backticks in the legend at the top of the file
    legend = re.search(r"(?m)^- \*\*Status:\*\*(.+)$", text)
    status = tuple(re.findall(r"`([^`]+)`", legend[1])) if legend else ()
    if not status:
        errors.append("no line '- **Status:** ...' with the status words in backticks at the top of the file")

    # contents list against headings, with GitHub's numbering of repeated anchors
    seen, heads = {}, []
    for level, title in re.findall(r"(?m)^(#{2,4}) (.+)$", text):
        slug = re.sub(r"[^\w\- ]", "", title.lower()).replace(" ", "-")
        n = seen.get(slug, 0)
        seen[slug] = n + 1
        if title != "Contents":
            heads.append((len(level), title, f"{slug}-{n}" if n else slug))
    toc = [(len(i) // 2 + 2, t, a) for i, t, a in re.findall(r"(?m)^( *)- \[(.+?)\]\(#(.+?)\)$", text)]
    for h in heads:
        if h not in toc:
            errors.append(f"contents: missing or wrong entry for '{h[1]}', expected {'  ' * (h[0] - 2)}- [{h[1]}](#{h[2]})")
    for t in toc:
        if t not in heads:
            errors.append(f"contents: entry '{t[1]}' (#{t[2]}) has no heading")
    if not errors and toc != heads:
        errors.append("contents: order differs from the headings")

    # names of all entries in the module files
    game = {}
    for path in sorted((ROOT / "module_system").glob("module_*.py")):
        for i, a, b in ENTRY.findall(path.read_text("utf-8")):
            game.setdefault(i, []).extend(x for x in (a, b) if x)

    head, rows = None, {}
    for no, line in enumerate(lines, 1):
        if not line.startswith("|"):
            head = None
            continue
        row = cells(line)
        if head is None:
            head = row
            continue
        if len(row) != len(head):
            errors.append(f"line {no}: {len(row)} cells, the table has {len(head)} columns")
            continue
        if set("".join(row)) <= set("-: "):
            continue
        d = dict(zip(head, row))
        if "Status" in d and status and not d["Status"].startswith(status):
            errors.append(f"line {no}: status '{d['Status']}' does not start with one of: {', '.join(status)}")
        if not d.get("Source", "x"):
            errors.append(f"line {no}: empty source, write '-' if there is none")
        used = d.get("Used as", "")
        ids = [i.removeprefix("trp_").removeprefix("p_") for i in re.findall(r"`(\w+)`", used)]
        name = row[0]
        if "Used as" in d and not ids:
            warnings.append(f"line {no}: '{name}' has no entry id in 'Used as'")
        for i in ids:
            if i not in game:
                errors.append(f"line {no}: '{i}' ({name}) is not in the module files")
                continue
            key = (name, i)
            if key in rows:
                errors.append(f"line {no}: '{name}' for '{i}' is already documented in line {rows[key]}")
            rows[key] = no
            parts = [p.strip() for p in re.split(r" / |, ", re.sub(r"\(.*?\)", "", name))]
            if not any(p and (p in g or g in p) for p in parts for g in game[i]):
                warnings.append(f"line {no}: '{name}' differs from the game name of '{i}': {' / '.join(dict.fromkeys(game[i]))}")

    for w in warnings:
        print("warning:", w)
    for e in errors:
        print("ERROR:", e)
    print(f"{len(errors)} errors, {len(warnings)} warnings")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
