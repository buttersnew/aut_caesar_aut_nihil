"""Sandbox compilation: real success state, two passes when IDs move, errors mapped to file and line."""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

from . import paths

# Performance warnings stay enabled (no nested_loops), so a new nested loop shows up as a new message.
COMPILER_ARGS = ["tag", "bw"]
FRAME = re.compile(r'File "([^"]+)", line (\d+)')


def _read_ids(box):
    ids = {}
    for path in sorted((box.ms / "IDs").glob("ID_*.py")):
        table = {}
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            name, sep, value = line.partition(" = ")
            if sep:
                table[name.strip()] = int(value)
        ids[path.stem[3:]] = table
    return ids


def _run_once(box):
    result_path = box.root / "compile_result.json"
    result_path.unlink(missing_ok=True)
    env = dict(os.environ, PYTHONHASHSEED="0", PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1",
               GIT_DIR=str(paths.git_dir()))
    proc = subprocess.run([sys.executable, "-B", str(paths.PACKAGE / "compile_driver.py"), str(box.ms),
                           str(result_path)] + COMPILER_ARGS, cwd=box.ms, env=env, capture_output=True,
                          text=True, encoding="utf-8", errors="replace")
    if result_path.exists():
        result = json.loads(result_path.read_text(encoding="utf-8"))
    else:
        result = {"crash": "compiler process ended with code %d\n%s" % (proc.returncode, proc.stderr[-2000:]),
                  "successful": False, "errors": [], "warnings": [], "notices": []}
    result["stdout"] = proc.stdout
    result["stderr"] = proc.stderr
    return result


def compile_sandbox(box, max_passes=3):
    """Compile until the ID files are stable. Returns the result of the last pass plus ID information."""
    repo_ids = _read_ids(box)
    before = repo_ids
    for number in range(1, max_passes + 1):
        result = _run_once(box)
        if not result["successful"]:
            break
        after = _read_ids(box)
        if after == before:
            break
        before = after
    result["passes"] = number
    result["ids"] = before
    result["stale_ids"] = sorted(k for k in before if before[k] != repo_ids.get(k)) if result["successful"] else []
    result["moved_ids"] = {k: sorted(n for n, v in repo_ids.get(k, {}).items() if before[k].get(n, v) != v)
                           for k in result["stale_ids"]}
    result["messages"] = _messages(result, box)
    return result


_IMPORT = re.compile(r"^from\s+IDs\.ID_(\w+)\s+import\s+\*", re.M)


def stale_id_uses(ms, moved):
    """Module files that use numbers from IDs/ID_*.py which moved in this build, by their bare names.

    The compiler reads IDs/ before it writes the new ones, so a single real compile exports the old numbers
    there (the tomb chest held the wrong items after items were inserted). Names in quotes are resolved by
    the compiler and are safe. Returns [(file, line of the import, table, [names])]."""
    import io
    import tokenize
    moved = {table: set(names) for table, names in moved.items() if names}
    if not moved:
        return []
    out = []
    for path in sorted(Path(ms).glob("module_*.py")):
        text = path.read_text(encoding="utf-8", errors="replace")
        imports = {m.group(1): text.count("\n", 0, m.start()) + 1 for m in _IMPORT.finditer(text)}
        tables = [t for t in imports if t in moved]
        if not tables:
            continue
        used = {t: set() for t in tables}
        try:
            for token in tokenize.generate_tokens(io.StringIO(text).readline):
                if token.type == tokenize.NAME:
                    for table in tables:
                        if token.string in moved[table]:
                            used[table].add(token.string)
        except (tokenize.TokenError, SyntaxError):
            continue
        for table in tables:
            if used[table]:
                out.append((path.name, imports[table], table, sorted(used[table])))
    return out


def _messages(result, box):
    out = []
    for level in ("errors", "warnings", "notices"):
        for text in result[level]:
            out.append({"level": level[:-1], "text": text, "file": None, "line": None})
    if not result["successful"]:
        out.insert(0, _failure(result, box))
    return out


def _failure(result, box):
    """Extract the part of the output that explains a failed build."""
    text = result["stdout"]
    start = text.find("FAILED.")
    body = text[start + len("FAILED."):] if start >= 0 else (result["crash"] or text[-1500:])
    body = body.split("COMPILATION FAILED")[0].strip()
    if result["crash"] and start < 0:
        body = result["crash"]
    body = body or "build failed without a message"
    file = line = None
    for m in FRAME.finditer(body):
        name = os.path.basename(m.group(1))
        if name.startswith(("module_", "header_")):
            file, line = name, int(m.group(2))
    lines = [x for x in body.splitlines() if x.strip()]
    if "Traceback" in body:
        keep = [x for x in lines if not x.strip().startswith(("Traceback", "File ", "^", "exec(", "from module", "import "))]
        hint = [x for x in lines if "Compiler hint" in x or "Please check" in x]
        lines = keep if len(keep) < 14 else keep[:2] + keep[-6:] + hint
    body = "\n".join(lines).replace(str(box.ms), "module_system")
    return {"level": "error", "text": body, "file": file, "line": line}


# -- mapping compiler messages to source lines -------------------------------------------------------------

_ON_LINE = re.compile(r" in (\S.*?) on line (\d+)")
_TON = re.compile(r"closing condition: (.+) line (-?\d+)$")
_PLAIN = [
    re.compile(r"operations do not match in (.+?): \d+ try_end"),
    re.compile(r"^Nested performance heavy loops in (.+)$"),
    re.compile(r"^(.+?) can fail but it's name"),
    re.compile(r"declared but never used in (.+)$"),
    re.compile(r"^Code object <'?(.+?)'?> using"),
]
_UNDECLARED = re.compile(r"\* (\w+)\.(\S+) \(referenced by")
_ILLEGAL = re.compile(r"illegal string parameter '([^']+)'")
_REFERENCE = re.compile(r"illegal reference `(\w+)\.(\w+)`")


def locate(messages, program):
    """Fill in file and line using the block model of the same sandbox."""
    for message in messages:
        if message["file"]:
            continue
        text = message["text"]
        m = None
        for m in _ON_LINE.finditer(text):
            pass
        block_name, op_index = (m.group(1), int(m.group(2)) - 1) if m else (None, None)
        if not m:
            m = _TON.search(text)
            if m:
                block_name, op_index = m.group(1), int(m.group(2))
        if not m:
            for pattern in _PLAIN:
                m = pattern.search(text)
                if m:
                    block_name, op_index = m.group(1), 0
                    break
        block = program.by_compiler_name.get(block_name) if block_name else None
        if block is None or not block.ops:
            continue
        message["block"] = block.name
        unused = re.match(r"local l\.(\w+) declared", text)
        op = next((o for o in block.ops if o.index == op_index), block.ops[0])
        if unused:
            for candidate in block.ops:
                if candidate.args and getattr(candidate.args[0], "name", None) == unused.group(1):
                    op = candidate
                    break
        message["file"], message["line"] = op.file, op.line


def locate_undeclared(messages, ms_path):
    """Find the source lines of identifiers that the compiler could not resolve."""
    for message in messages:
        names = ["%s_%s" % ("str" if a == "s" else a, b) for a, b in _UNDECLARED.findall(message["text"])]
        names += _ILLEGAL.findall(message["text"])
        names += ["%s_%s" % ("str" if a == "s" else a, b) for a, b in _REFERENCE.findall(message["text"])]
        found = []
        for name in names:
            pattern = re.compile(r"""["']%s["']""" % re.escape(name), re.I)
            for path in sorted(Path(ms_path).glob("module_*.py")):
                for number, line in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
                    if pattern.search(line) and not line.lstrip().startswith("#"):
                        found.append((name, path.name, number))
        if found:
            message["places"] = ["%s at %s:%d" % f for f in found[:12]]
            if not message["file"]:
                message["file"], message["line"] = found[0][1], found[0][2]


def normalise(text):
    """Message text without positions, for comparing two builds."""
    text = re.sub(r"\(#\d+\)", "", text)
    text = re.sub(r"\bl\.\w+\[@[^\]]*\]", lambda m: m.group(0).split("[")[0], text)
    return re.sub(r"(on )?line -?\d+", "", text)
