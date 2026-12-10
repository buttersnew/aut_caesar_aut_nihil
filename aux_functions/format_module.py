"""Formatter for the module system sources (module_system/module_*.py).

It only changes whitespace: indentation, the gaps between tokens and blank lines between top-level entries.
Strings, comment text, token order and line breaks inside code are never touched, and every file is verified
before it is written (same tokens, same comments, no lines joined or split, formatting again changes nothing).

  python aux_functions/format_module.py --check              list files that are not formatted (exit 1 if any)
  python aux_functions/format_module.py --write              format all module_*.py files in place
  python aux_functions/format_module.py --write FILE ...     format only these files
  python aux_functions/format_module.py --diff FILE          show what would change
  python aux_functions/format_module.py --staged             pre-commit hook (.githooks/pre-commit)

Style (see AGENTS.md):
  * 4 spaces per level, no tabs, no trailing whitespace. CRLF line endings and the encoding (UTF-8, no BOM)
    stay as they are.
  * Entries of a top-level list start in column 0, the closing bracket of the list is in column 0.
    Continuation lines of an entry are indented one step. Exception: when a block opened on the entry's
    first line closes at the start of a line (dialogs "], "text",", triggers "], ["), the rest of the
    entry stays in column 0.
  * Scripts, game menus and presentations get a blank line between top-level entries.
  * Inside any bracket, lines are indented 4 more than the line with the opening bracket and the closing
    bracket is back at the indent of that line, whether or not elements follow the opening bracket.
  * try_begin / try_for_* open one more level, else_try and try_end sit at the level of their try_begin.
  * ", " after commas, no space before commas or inside brackets, one space before a trailing comment.
  * Commented out code keeps its text, only its indentation follows the code around it.
"""
import argparse
import difflib
import io
import subprocess
import sys
import tokenize
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
MODULE_SYSTEM = REPO / "module_system"
STEP = 4
OPEN, CLOSE = "([{", ")]}"
TRY_OPEN = {"try_begin"}
TRY_MIDDLE = {"else_try", "else_try_begin"}
TRY_CLOSE = {"try_end", "end_try"}
NO_TEXT = (tokenize.INDENT, tokenize.DEDENT, tokenize.ENDMARKER)


def is_try_open(name):
    return name in TRY_OPEN or name.startswith("try_for_")


class Frame:
    """One open bracket."""
    __slots__ = ("kind", "anchor", "top", "entry", "depth", "opener", "block")

    def __init__(self, kind, anchor, top, entry, opener):
        self.kind, self.anchor, self.top, self.entry, self.opener = kind, anchor, top, entry, opener
        self.depth = 0  # open try blocks directly inside this bracket
        # entry only: a block opened on the entry's first line closed at the start of a line
        # (dialogs "], "text",", triggers "], ["). The rest of such an entry stays in column 0.
        self.block = False

    def child_indent(self):
        """Lines inside the bracket: one step in from the line that opened it. Entries of the top-level list
        start in column 0, their continuation lines are indented one step (unless in block layout)."""
        if self.top:
            return 0
        if self.entry:
            return 0 if self.block else STEP
        return self.anchor + STEP

    def closer_indent(self):
        return 0 if self.top or self.entry else self.anchor


def gap_between(prev, tok, gap):
    """Whitespace between two tokens of the same line."""
    if tok.type in (tokenize.NL, tokenize.NEWLINE):
        return ""
    if tok.type == tokenize.COMMENT:
        return " "
    if prev.type == tokenize.OP:
        if prev.string == ",":
            return "" if tok.type == tokenize.OP and tok.string in CLOSE else " "
        if prev.string in OPEN:
            return ""
    if tok.type == tokenize.OP and (tok.string == "," or tok.string in CLOSE):
        return ""
    if "\t" in gap:
        return " "
    return gap


def separate_entries(path):
    """Files whose top-level entries get a blank line between them."""
    name = Path(path).name
    return name.startswith(("module_scripts", "module_presentations")) or name == "module_game_menus.py"


def format_text(text, separate=False):
    """text uses \\n line ends. Returns the formatted text. separate: blank line between top-level entries."""
    lines = text.split("\n")
    starts = [0]
    for line in lines:
        starts.append(starts[-1] + len(line) + 1)
    toks = list(tokenize.generate_tokens(io.StringIO(text).readline))
    out = []
    col = 0
    line_indent = 0
    stack = []
    prev = None  # previous emitted token
    row_start = True
    entry_ended = False  # a top-level entry ended on this line

    def emit(piece):
        nonlocal col
        out.append(piece)
        if "\n" in piece:
            col = len(piece) - piece.rfind("\n") - 1
        else:
            col += len(piece)

    for i, tok in enumerate(toks):
        if tok.type in NO_TEXT:
            continue
        srow, scol = tok.start
        string = tok.string.rstrip() if tok.type == tokenize.COMMENT else tok.string
        if row_start:
            leading = lines[srow - 1][:scol]
            if tok.type == tokenize.NL:
                indent = 0
            elif not stack:
                indent = None
                leading = leading.replace("\t", " " * STEP)
            elif tok.type == tokenize.OP and tok.string in CLOSE:
                indent = stack[-1].closer_indent()
                if len(stack) >= 2 and stack[-2].entry and stack[-1].anchor == 0:
                    stack[-2].block = True
            else:
                frame = stack[-1]
                depth = frame.depth if frame.kind == "[" else 0
                if tok.type == tokenize.OP and tok.string == "(" and frame.kind == "[":
                    following = toks[i + 1]
                    if following.type == tokenize.NAME and (following.string in TRY_MIDDLE or following.string in TRY_CLOSE):
                        depth = max(0, depth - 1)
                indent = frame.child_indent() + STEP * depth
            if indent is None:
                emit(leading)
                line_indent = len(leading)
            else:
                emit(" " * indent)
                line_indent = indent
        elif prev is not None:
            gap_start = starts[prev.end[0] - 1] + prev.end[1]
            gap_end = starts[srow - 1] + scol
            gap = text[gap_start:gap_end]
            if srow != prev.end[0]:
                # backslash continuation: keep as written
                emit(gap)
                line_indent = len(gap) - gap.rfind("\n") - 1
            else:
                emit(gap_between(prev, tok, gap))
        emit(string)
        if separate and tok.type == tokenize.OP and tok.string == "," and len(stack) == 1 and stack[0].top:
            entry_ended = True
        if entry_ended and tok.type in (tokenize.NL, tokenize.NEWLINE):
            entry_ended = False
            following = next((t for t in toks[i + 1:] if t.type not in NO_TEXT), None)
            if following is not None and following.type != tokenize.NL and not (
                    following.type == tokenize.OP and following.string in CLOSE):
                emit("\n")
        if tok.type == tokenize.OP:
            if tok.string in OPEN:
                parent = stack[-1] if stack else None
                stack.append(Frame(tok.string, line_indent, parent is None and tok.string == "[",
                                   parent is not None and parent.top, tok))
            elif tok.string in CLOSE and stack:
                stack.pop()
        elif tok.type == tokenize.NAME and prev is not None and prev.type == tokenize.OP and prev.string == "(":
            if len(stack) >= 2 and stack[-1].opener is prev and stack[-2].kind == "[":
                parent = stack[-2]
                if is_try_open(tok.string):
                    parent.depth += 1
                elif tok.string in TRY_CLOSE:
                    parent.depth = max(0, parent.depth - 1)
        prev = tok
        row_start = tok.type in (tokenize.NL, tokenize.NEWLINE)
    return "".join(out)


def signature(text):
    """Everything that must not change: tokens (without positions), the structure of blocks, comment texts."""
    tokens, comments = [], []
    for tok in tokenize.generate_tokens(io.StringIO(text).readline):
        if tok.type == tokenize.NL:
            continue
        if tok.type == tokenize.COMMENT:
            comments.append(tok.string.rstrip())
        elif tok.type in (tokenize.INDENT, tokenize.DEDENT, tokenize.NEWLINE, tokenize.ENDMARKER):
            tokens.append((tok.type, ""))
        else:
            tokens.append((tok.type, tok.string))
    return tokens, comments


def read(path):
    return decode(Path(path).read_bytes())


def decode(raw):
    bom = raw.startswith(b"\xef\xbb\xbf")
    text = raw[3:].decode("utf-8") if bom else raw.decode("utf-8")
    eol = "\r\n" if "\r\n" in text else "\n"
    return bom, eol, text.replace("\r\n", "\n")


def render(bom, eol, text):
    return (b"\xef\xbb\xbf" if bom else b"") + text.replace("\n", eol).encode("utf-8")


class VerificationError(Exception):
    pass


def format_file(path):
    """Returns (old_text, new_text, bom, eol). Raises VerificationError if the result is not safe."""
    bom, eol, old = read(path)
    separate = separate_entries(path)
    new = format_text(old, separate)
    old_sig, new_sig = signature(old), signature(new)
    if old_sig[0] != new_sig[0]:
        at = next((n for n, (a, b) in enumerate(zip(old_sig[0], new_sig[0])) if a != b), min(len(old_sig[0]), len(new_sig[0])))
        raise VerificationError("%s: token %d differs (%r vs %r)" % (
            Path(path).name, at, old_sig[0][at:at + 1], new_sig[0][at:at + 1]))
    if old_sig[1] != new_sig[1]:
        raise VerificationError("%s: comments differ" % Path(path).name)
    if non_blank_lines(old) != non_blank_lines(new):
        raise VerificationError("%s: lines were joined or split" % Path(path).name)
    if format_text(new, separate) != new:
        raise VerificationError("%s: formatting is not stable (second run changes the result)" % Path(path).name)
    return old, new, bom, eol


def non_blank_lines(text):
    return sum(1 for line in text.split("\n") if line.strip())


def changed_lines(old, new):
    """(first line of old that changes, number of changed lines)."""
    first, count = None, 0
    matcher = difflib.SequenceMatcher(None, old.split("\n"), new.split("\n"), autojunk=False)
    for tag, a1, a2, b1, b2 in matcher.get_opcodes():
        if tag != "equal":
            first = a1 + 1 if first is None else first
            count += max(a2 - a1, b2 - b1)
    return first, count


def first_difference(path):
    """None if the file is formatted, else (first line that would change, number of lines that would change).
    Quick: one formatting run, no verification (used by tests/check.py)."""
    _, _, old = read(path)
    new = format_text(old, separate_entries(path))
    if new == old:
        return None
    return changed_lines(old, new)


def git(*args):
    proc = subprocess.run(["git", *args], cwd=REPO, capture_output=True)
    if proc.returncode != 0:
        raise RuntimeError("git %s failed: %s" % (" ".join(args), proc.stderr.decode("utf-8", "replace").strip()))
    return proc.stdout


def staged():
    """Pre-commit hook: check the staged version of every staged module file. If some are not formatted,
    format those files in the working tree and block the commit, so the result can be reviewed and staged.
    (Staging automatically would also stage changes that were deliberately left unstaged.)"""
    names = [n for n in git("diff", "--cached", "--name-only", "--diff-filter=ACMR", "-z", "--",
                            "module_system/module_*.py").decode("utf-8").split("\0") if n]
    unformatted = []
    for name in names:
        _, _, text = decode(git("show", ":" + name))
        try:
            if format_text(text, separate_entries(name)) != text:
                unformatted.append(name)
        except (tokenize.TokenError, SyntaxError) as error:
            print("pre-commit: %s cannot be read as Python (%s)" % (name, error))
            return 1
    if not unformatted:
        return 0
    print("pre-commit: commit blocked, %d staged module file(s) were not formatted:" % len(unformatted))
    failed = False
    for name in unformatted:
        path = REPO / name
        try:
            _, new, bom, eol = format_file(path)
        except (VerificationError, tokenize.TokenError, SyntaxError) as error:
            print("  FAILED     %s: %s" % (name, error))
            failed = True
            continue
        raw = render(bom, eol, new)
        if path.read_bytes() != raw:
            path.write_bytes(raw)
        print("  formatted  %s" % name)
    if failed:
        print("Fix the files listed as FAILED by hand.")
    print("Review the changes, stage them (git add) and commit again. Skip the check once with: git commit --no-verify")
    return 1


def module_files(names):
    if names:
        return [Path(n) for n in names]
    return sorted(MODULE_SYSTEM.glob("module_*.py"))


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true", help="report files that need formatting")
    mode.add_argument("--write", action="store_true", help="format files in place")
    mode.add_argument("--diff", action="store_true", help="print a unified diff")
    mode.add_argument("--staged", action="store_true", help="pre-commit hook: check staged files, format and block")
    parser.add_argument("files", nargs="*", help="default: module_system/module_*.py")
    args = parser.parse_args(argv)
    if args.staged:
        return staged()

    changed, failed = 0, 0
    for path in module_files(args.files):
        try:
            old, new, bom, eol = format_file(path)
        except (VerificationError, tokenize.TokenError, SyntaxError) as error:
            print("FAILED  %s" % error)
            failed += 1
            continue
        raw_old = Path(path).read_bytes()
        raw_new = render(bom, eol, new)
        if raw_old == raw_new:
            print("ok      %s" % Path(path).name)
            continue
        changed += 1
        differing = changed_lines(old, new)[1]
        print("%s %s (%d lines)" % ("wrote  " if args.write else "changes", Path(path).name, differing))
        if args.write:
            Path(path).write_bytes(raw_new)
        elif args.diff:
            sys.stdout.writelines(difflib.unified_diff(old.splitlines(True), new.splitlines(True),
                                                       "a/" + Path(path).name, "b/" + Path(path).name, n=2))
    if failed:
        print("%d file(s) failed verification and were left unchanged." % failed)
        return 2
    if args.check and changed:
        print("%d file(s) are not formatted. Run: python aux_functions/format_module.py --write" % changed)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
