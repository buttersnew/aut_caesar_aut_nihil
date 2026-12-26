"""Runs compile + analysis on the working tree and on a base commit, and compares the two."""
import concurrent.futures
import hashlib
import json
import os
import subprocess
import sys
import time

from . import checks, compiling, paths, sandbox, tasks


def framework_version():
    digest = hashlib.sha1()
    for path in sorted(paths.PACKAGE.glob("*.py")):
        digest.update(path.read_bytes())
    return digest.hexdigest()[:12]


def worker(box, request):
    """Run a task in a separate process (the module files are imported for real there)."""
    request = dict(request, ms=str(box.ms))
    request_path = box.root / ("request_%d.json" % os.getpid())
    result_path = box.root / ("result_%d.json" % os.getpid())
    request_path.write_text(json.dumps(request), encoding="utf-8")
    result_path.unlink(missing_ok=True)
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONIOENCODING="utf-8")
    proc = subprocess.run([sys.executable, "-B", "-m", "mstest.worker", str(request_path), str(result_path)],
                          cwd=paths.PACKAGE.parent, env=env, capture_output=True, text=True,
                          encoding="utf-8", errors="replace")
    if not result_path.exists():
        return {"ok": False, "crash": "analysis process ended with code %d\n%s" % (proc.returncode, proc.stderr[-3000:])}
    result = json.loads(result_path.read_text(encoding="utf-8"))
    request_path.unlink(missing_ok=True)
    result_path.unlink(missing_ok=True)
    return result


def analyse(box, label):
    """Compile, then analyse. Returns a dict that is stored in the cache for commits."""
    started = time.time()
    build = compiling.compile_sandbox(box)
    out = {"label": label, "compile": {k: build[k] for k in ("successful", "passes", "stale_ids", "crash")},
           "messages": build["messages"], "seconds": {}}
    out["seconds"]["compile"] = time.time() - started
    if not build["successful"]:
        if build["messages"] and not build["messages"][0]["file"]:
            mapped = worker(box, {"messages": build["messages"]})  # the files may still import fine
            if mapped.get("ok"):
                out["messages"] = build["messages"] = mapped["messages"]
            if not build["messages"][0]["file"]:
                compiling.locate_undeclared(build["messages"], box.ms)
        return out
    started = time.time()
    result = worker(box, {"messages": build["messages"], "check": True})
    out["seconds"]["analysis"] = time.time() - started
    if not result.get("ok"):
        out["analysis_error"] = result.get("crash") or result.get("load_error")
        return out
    out["messages"] = result["messages"]
    for key in ("findings", "structure", "cost"):
        out[key] = result[key]
    for file, line, table, names in compiling.stale_id_uses(box.ms, build.get("moved_ids", {})):
        shown = ", ".join(names[:6]) + (" ..." if len(names) > 6 else "")
        item = checks.Result("stale-id-import", "warning", file, line, "", "from IDs.ID_%s import *" % table,
                             "%d numbers from IDs/ID_%s.py moved in this build and %s uses them by name (%s): compile "
                             "twice, or write them as strings" % (len(names), table, file, shown))
        out["findings"].append(item.as_dict() | {"count": 1})
    return out


def analyse_commit(ref):
    sha = paths.git("rev-parse", "--verify", ref + "^{commit}")
    cache = paths.work_root() / "cache" / "results" / ("%s-%s.json" % (sha[:16], framework_version()))
    if cache.exists():
        return json.loads(cache.read_text(encoding="utf-8"))
    box = sandbox.from_commit(sha)
    with sandbox.Lock(box.root):
        result = analyse(box, "%s (%s)" % (ref, sha[:10]))
    if "findings" in result:
        cache.parent.mkdir(parents=True, exist_ok=True)
        cache.write_text(json.dumps(result), encoding="utf-8")
    return result


def analyse_tree(source=None, name="work"):
    with sandbox.Lock(sandbox.work_path(name)):
        return analyse(sandbox.from_working_tree(name, source=source), "working tree")


def run_check(base="HEAD", with_base=True, source=None, name="work"):
    """Analyse the working tree (or another module_system folder) and the base in parallel; compare them."""
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        head_job = pool.submit(analyse_tree, source, name)
        base_job = pool.submit(analyse_commit, base) if with_base else None
        head = head_job.result()
        base_result = base_job.result() if base_job else None
    return compare(head, base_result)


ACCEPTED = paths.REPO / "tests" / "accepted.txt"


def accepted():
    """fingerprint -> reason, from tests/accepted.txt (one entry per line: fingerprint <TAB> reason)."""
    out = {}
    if ACCEPTED.exists():
        for line in ACCEPTED.read_text(encoding="utf-8").splitlines():
            if line.strip() and not line.startswith("#"):
                fingerprint, _, reason = line.partition("\t")
                out[fingerprint.strip()] = reason.strip()
    return out


def compare(head, base):
    report = {"head": head, "base_label": base["label"] if base else None}
    ok = accepted()
    head_findings = [f for f in head.get("findings", []) if f["fingerprint"] not in ok]
    report["accepted"] = [dict(f, reason=ok[f["fingerprint"]]) for f in head.get("findings", [])
                          if f["fingerprint"] in ok]
    if base is None or "findings" not in base:
        report["new"] = head_findings
        report["known"], report["gone"] = [], []
    else:
        base_findings = [f for f in base["findings"] if f["fingerprint"] not in ok]
        report["new"], report["known"], report["gone"] = checks.compare(head_findings, base_findings)
    base_messages = {}
    for message in (base or {}).get("messages", []):
        key = compiling.normalise(message["text"])
        base_messages[key] = base_messages.get(key, 0) + 1
    new_messages = []
    for message in head["messages"]:
        key = compiling.normalise(message["text"])
        if base_messages.get(key, 0) > 0:
            base_messages[key] -= 1
        else:
            new_messages.append(message)
    report["new_messages"] = new_messages
    report["savegame"] = savegame_changes(head.get("structure"), (base or {}).get("structure"))
    report["cost"] = cost_changes(head.get("cost"), (base or {}).get("cost"))
    return report


def savegame_changes(head, base):
    if not head or not base:
        return []
    out = []
    for kind, old in base.items():
        new = head.get(kind, [])
        label = tasks.SAVEGAME_NAMES.get(kind, kind.replace("_", " ") + "s")
        removed = [name for name in old if name not in set(new)] if kind not in ("simple_trigger", "trigger") else []
        if kind in ("simple_trigger", "trigger"):
            # Savegames store trigger state by position. Editing a trigger in place is fine; inserting,
            # removing or reordering is not. A trigger counts as moved when its content shows up elsewhere.
            moved = next((i for i, h in enumerate(old) if (i >= len(new) or new[i] != h)
                          and h in new and new.index(h) != i), None)
            if len(new) < len(old):
                out.append("%s: %d removed (savegames keep their state by position)" % (label, len(old) - len(new)))
            elif moved is not None:
                out.append("%s: order changed from #%d on (insert new ones at the end)" % (label, moved))
            continue
        for i, name in enumerate(old):
            if i >= len(new) or new[i] != name:
                out.append("%s: entries from %s_%s (#%d) on moved to other indices" % (label, kind, name, i))
                break
        if removed:
            out.append("%s removed: %s" % (label, ", ".join("%s_%s" % (kind, n) for n in removed[:8])))
    return out


def cost_changes(head, base, factor=2.0, minimum=2000.0):
    """Blocks whose worst-case operations per game day / battle second grew a lot."""
    if not head or not base:
        return []
    out = []
    for key, row in head.items():
        old = base.get(key)
        before = old["per_unit"] if old else 0.0
        if row["per_unit"] >= minimum and row["per_unit"] > factor * max(before, 1.0):
            out.append(dict(row, before=before))
    out.sort(key=lambda r: -r["per_unit"])
    return out
