"""Annotated listing of one block: for each condition how likely it is to hold and to be reached."""
from . import analysis
from .opinfo import CODE_MASK

TRY_BEGIN, ELSE_TRY, TRY_END = 4, 5, 3


def find(program, target):
    """Blocks by name (exact, then substring) or by file:line."""
    target = target.strip()
    if ":" in target and target.rsplit(":", 1)[1].isdigit():
        file, line = target.rsplit(":", 1)
        file, line = file.replace("\\", "/").split("/")[-1], int(line)
        best = []
        for block in program.blocks:
            lines = [op.line for op in block.ops if op.file == file]
            if lines and min(lines) <= line <= max(lines):
                best.append((max(lines) - min(lines), block))
        best.sort(key=lambda x: x[0])
        return [b for _, b in best[:2]]
    exact = [b for b in program.blocks if b.name == target or b.name == "script_" + target]
    if exact:
        return exact
    return [b for b in program.blocks if target in b.name][:6]


def _domains(program, analyzer):
    analyzer.domains = None
    for _ in range(2):
        record = analysis.Domains()
        analyzer.record = record
        for block in program.blocks:
            analyzer.run(block, reporting=False)
        analyzer.domains = record
    analyzer.record = None


def chance(low, high):
    if high <= 0.0:
        return "never"
    if low >= 1.0:
        return "always"
    if abs(high - low) < 1e-9:
        return "%.3g%%" % (100 * low)
    if low <= 0.0 and high >= 1.0:
        return "depends on game state"
    return "%.3g%%..%.3g%%" % (100 * low, 100 * high)


def explain(program, target, use_domains=True):
    blocks = find(program, target)
    if not blocks:
        return {"error": "no block matches %r" % target}
    analyzer = analysis.Analyzer(program)
    if use_domains:
        _domains(program, analyzer)
    out = []
    for block in blocks[:3]:
        state, fails = analyzer.run(block)
        notes = {id(n.op): n for n in analyzer.notes}
        problems = {}
        for f in analyzer.findings:
            problems.setdefault(id(f.op), []).append(f.check + (" (%s)" % f.excuse if f.excuse else ""))
        rows, depth = [], 0
        for op in block.ops:
            code = op.code & CODE_MASK
            if code in (ELSE_TRY, TRY_END):
                depth = max(0, depth - 1)
            row = {"line": op.line, "depth": depth, "op": program.show(op)}
            note = notes.get(id(op))
            if note is not None:
                row["holds"] = chance(note.low, note.high)
                row["reached"] = chance(note.reach_low, note.reach_high)
                if note.left is not None:
                    row["values"] = analysis.V.describe(note.left)
            if id(op) in problems:
                row["problems"] = problems[id(op)]
            rows.append(row)
            if code in (TRY_BEGIN, ELSE_TRY) or program.operations.get(code) and \
                    program.operations.get(code).name.startswith("try_for_"):
                depth += 1
        low, high = (state.low, state.high) if state is not None else (0.0, 0.0)
        summary = {"completes": chance(low, high)}
        rate = _rate(block, low, high)
        if rate:
            summary["rate"] = rate
        out.append({"block": block.name, "file": block.file, "line": block.line, "role": block.role,
                    "rows": rows, "summary": summary})
    return out


def _rate(block, low, high):
    """Expected executions of the code after all top-level conditions."""
    if block.kind == "simple_trigger" and isinstance(block.event, (int, float)) and block.event > 0:
        per_day = 24.0 / block.event
        return "%s per game day (checked %g times per day)" % (_times(per_day * low, per_day * high), per_day)
    if block.kind in ("trigger", "mission") and block.role == "condition":
        check = (block.extra or {}).get("check")
        if isinstance(check, (int, float)) and 0 < check < 1000:
            unit = "game day" if block.kind == "trigger" else "mission second"
            per = 24.0 / check if block.kind == "trigger" else 1.0 / check
            return "condition holds %s per %s (checked %g times)" % (_times(per * low, per * high), unit, per)
    return None


def _times(low, high):
    if high <= 0:
        return "never"
    if abs(high - low) < 1e-9:
        return "%.3g times" % low
    if low <= 0:
        return "at most %.3g times" % high
    return "%.3g to %.3g times" % (low, high)
