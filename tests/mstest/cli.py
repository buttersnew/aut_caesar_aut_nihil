"""Command line interface. Output is plain text, short, and starts with the result."""
import argparse
import json
import sys
import time

from . import paths

LEVEL_ORDER = {"error": 0, "warning": 1, "info": 2}


def main(argv):
    parser = argparse.ArgumentParser(prog="check.py", description=__doc__)
    sub = parser.add_subparsers(dest="command")

    p = sub.add_parser("check", help="compile and check, compared with a base commit (default)")
    p.add_argument("--base", default="HEAD", help="commit to compare with (default HEAD)")
    p.add_argument("--no-base", action="store_true", help="do not compare; report everything as new")
    p.add_argument("--all", action="store_true", help="also show known findings and info level")
    p.add_argument("--json", help="write the full result to this file")
    p.add_argument("--limit", type=int, default=40, help="lines per section (default 40)")

    p = sub.add_parser("compile", help="sandbox compile only")
    p.add_argument("--json")

    p = sub.add_parser("explain", help="chances of every condition in one block")
    p.add_argument("target", help="script name, block name or module_x.py:line")
    p.add_argument("--local", action="store_true", help="ignore what the rest of the module assigns")
    p.add_argument("--json")

    p = sub.add_parser("findings", help="list current findings")
    p.add_argument("--level", choices=["error", "warning", "info"], default="warning")
    p.add_argument("--check", help="only this check (e.g. never, operands-missing)")
    p.add_argument("--file", help="only this file")
    p.add_argument("--json")
    p.add_argument("--limit", type=int, default=200)

    p = sub.add_parser("engine", help="run the real game engine (WSE2) on a test build")
    p.add_argument("kind", choices=["campaign", "battle", "shot"])
    p.add_argument("--hours", type=float, default=24.0, help="campaign: game hours to simulate (default 24)")
    p.add_argument("--save", help="campaign: savegame to load (default: newest of the dev module)")
    p.add_argument("--seconds", type=int, default=60, help="battle: seconds to measure (default 60)")
    p.add_argument("--size", type=int, help="battle/shot: army size slider (default 60, about 600 agents; "
                   "shot: 10)")
    p.add_argument("--scene", default="scn_quick_battle_scene_1",
                   help="battle/shot: scene with quick battle entry points 0 and 16 (default scn_quick_battle_scene_1)")
    p.add_argument("--at", default="8", help="shot: seconds after the battle start, comma separated (default 8)")
    p.add_argument("--camera", help="shot: fixed camera x,y,z,pitch,yaw in metres and degrees (default: player view)")
    p.add_argument("--time", type=float, help="shot: time of day in hours (default: the mission's, 15)")
    p.add_argument("--resolution", default="1280x720", help="shot: window size (default 1280x720)")
    p.add_argument("--count", nargs="?", const="auto", help="count how often conditions hold: auto, campaign, "
                   "battle, mt_<template>, block names or module files (comma separated)")
    p.add_argument("--no-profile", action="store_true")
    p.add_argument("--ref", help="build this commit instead of the working tree")
    p.add_argument("--diff", help="campaign: differential test of these scripts (comma separated): every call runs "
                   "the version of --diff-base and the working tree version on the same state and compares them")
    p.add_argument("--diff-base", default="HEAD", help="commit with the old version of the scripts (default HEAD)")
    p.add_argument("--diff-helpers", help="scripts called by the tested ones that changed as well: the old version "
                   "calls their old version (comma separated)")
    p.add_argument("--diff-ignore-slots", help="slots not compared, kind:slot_name or kind:number, comma separated "
                   "(scratch slots that only one version uses, e.g. faction:slot_faction_temp_peace_or_war_ally)")
    p.add_argument("--diff-ignore-objects", help="objects whose slots are not compared, comma separated (scratch "
                   "arrays that only one version uses, e.g. trp_temp_array_c)")
    p.add_argument("--diff-ignore-regs", help="registers not compared, comma separated (leftovers that no caller "
                   "reads, e.g. reg1,reg2)")
    p.add_argument("--diff-ignore-sregs", help="string registers not compared, comma separated (leftovers that no "
                   "caller reads, e.g. s14,s15)")
    p.add_argument("--diff-ignore-ops", help="operations left out of the compared sequence, comma separated (e.g. "
                   "set_trigger_result when a skipped callback set it)")
    p.add_argument("--diff-selftest", action="store_true", help="add deliberate differences to the new version "
                   "and check that each kind is reported")
    p.add_argument("--json")
    p.add_argument("--limit", type=int, default=25)

    p = sub.add_parser("profile", help="read a WSE profiler recording (*.wseprfb)")
    p.add_argument("file")
    p.add_argument("--top", type=int, default=30)
    p.add_argument("--json")

    p = sub.add_parser("accept", help="mark the findings at a line as intended (tests/accepted.txt)")
    p.add_argument("where", help="module_x.py:line")
    p.add_argument("--check", help="only this check (default: all findings on the line)")
    p.add_argument("--reason", required=True, help="why it is intended")

    sub.add_parser("record", help="play with the profiler on; the recording is read when the game closes")
    p = sub.add_parser("selftest", help="tests of this framework")
    p.add_argument("-k", help="only tests whose name contains this")

    if not argv or argv[0].startswith("-") and argv[0] not in ("-h", "--help"):
        argv = ["check"] + list(argv)
    args = parser.parse_args(argv)
    command = args.command or "check"
    try:
        return COMMANDS[command](args)
    except KeyboardInterrupt:
        return 130


def _dump(path, data):
    if path:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=1, default=str)
        print("Full result written to %s" % path)


def _where(item):
    if item.get("file"):
        return "%s:%s" % (item["file"], item.get("line") or "?")
    return "(no location)"


def _finding_lines(item):
    head = "  %-7s %s  %s" % (item["level"], _where(item), item["text"])
    if item.get("count", 1) > 1:
        head += " (%d times)" % item["count"]
    body = []
    if item.get("source"):
        body.append("          %s    [%s]" % (item["source"], item.get("block") or ""))
    else:
        context = ", ".join(x for x in (item.get("block"), item.get("op")) if x)
        if context:
            body.append("          " + context)
    if item.get("detail"):
        body.append("          " + item["detail"] + (" (module-wide)" if item.get("scope") == "module" else ""))
    if item.get("cause"):
        body.append("          because: " + item["cause"])
    return [head] + body


def _sort(items):
    return sorted(items, key=lambda i: (LEVEL_ORDER[i["level"]], i.get("file") or "", i.get("line") or 0))


# -- check ------------------------------------------------------------------------------------------------------

def _unformatted_files():
    """Module files that tools/format_module.py would change: [(file name, (first line, lines))]."""
    sys.path.insert(0, str(paths.REPO / "tools"))
    try:
        import format_module
    finally:
        sys.path.pop(0)
    out = []
    for path in sorted(paths.MODULE_SYSTEM.glob("module_*.py")):
        difference = format_module.first_difference(path)
        if difference:
            out.append((path.name, difference))
    return out


def cmd_check(args):
    from . import runner
    started = time.time()
    changed = paths.git("status", "--porcelain", "--", "module_system", check=False)
    report = runner.run_check(args.base, with_base=not args.no_base)
    head = report["head"]
    lines = []
    if report["base_label"]:
        lines.append("Compared with %s. Uncommitted changes in module_system: %s." % (
            report["base_label"], len([l for l in changed.splitlines() if l.strip()]) or "none"))
    ok = True
    build = head["compile"]
    if not build["successful"]:
        ok = False
        lines.append("Compile: FAILED")
        for message in head["messages"][:3]:
            lines.append("  %s %s" % (_where(message), message["text"].replace("\n", "\n    ")))
            for place in message.get("places", [])[:6]:
                lines.append("    " + place)
    else:
        extra = " (IDs changed: compiled %d times; %s in the repository are out of date)" % (
            build["passes"], ", ".join("ID_%s.py" % k for k in build["stale_ids"])) if build["stale_ids"] else ""
        lines.append("Compile: OK%s" % extra)
        for message in report["new_messages"][:args.limit]:
            failing = message["level"] == "error"
            ok = ok and not failing
            lines.append("  new %-7s %s  %s" % (message["level"], _where(message), message["text"][:300]))
    unformatted = _unformatted_files()
    if unformatted:
        ok = False
        lines.append("Format: %d module file(s) are not formatted. Fix with: python tools/format_module.py --write"
                     % len(unformatted))
        for name, (line, count) in unformatted[:args.limit]:
            lines.append("  error   %s:%d  %d line(s) with wrong indentation or spacing" % (name, line, count))
    else:
        lines.append("Format: OK")
    if head.get("analysis_error"):
        ok = False
        lines.append("Checks: the analysis crashed:\n%s" % str(head["analysis_error"])[-2000:])
    elif "findings" in head:
        new = _sort(report["new"])
        shown = [i for i in new if i["level"] != "info" or args.all]
        errors = sum(1 for i in new if i["level"] == "error")
        warnings = sum(1 for i in new if i["level"] == "warning")
        gone = [i for i in report["gone"] if i["level"] != "info"]
        lines.append("Checks: %d new errors, %d new warnings%s%s%s" % (
            errors, warnings, ", %d fixed" % len(gone) if gone else "",
            ", %d known" % len(report["known"]) if report["base_label"] else "",
            ", %d accepted" % len(report["accepted"]) if report.get("accepted") else ""))
        ok = ok and errors == 0
        for item in shown[:args.limit]:
            lines.extend(_finding_lines(item))
        if len(shown) > args.limit:
            lines.append("  ... %d more (use --limit or --json)" % (len(shown) - args.limit))
        if args.all and report["known"]:
            lines.append("Known findings (already in the base):")
            for item in _sort(report["known"])[:args.limit]:
                lines.extend(_finding_lines(item))
    for text in report.get("savegame", []):
        lines.append("Savegames: %s - existing savegames will load wrong data" % text)
    for row in report.get("cost", [])[:5]:
        factor = row["per_unit"] / row["before"] if row["before"] else None
        lines.append("Cost: %s (%s:%s) does %s work per %s in the worst case%s" % (
            row["block"], row["file"], row["line"], "%.0fx as much" % factor if factor else "new",
            row["unit"], "; measure with: python tests/check.py engine %s" % (
                "battle" if row["unit"] == "battle second" else "campaign")))
    lines.append("RESULT: %s (%.0f s)" % ("OK" if ok else "FAILED", time.time() - started))
    print("\n".join(lines))
    _dump(args.json, report)
    return 0 if ok else 1


def cmd_compile(args):
    from . import compiling, runner, sandbox
    with sandbox.Lock(sandbox.work_path("work")):
        box = sandbox.from_working_tree("work")
        result = compiling.compile_sandbox(box)
        if result["successful"]:
            mapped = runner.worker(box, {"messages": result["messages"]})
            if mapped.get("ok"):
                result["messages"] = mapped["messages"]
        elif result["messages"] and not result["messages"][0]["file"]:
            compiling.locate_undeclared(result["messages"], box.ms)
    print("Compile: %s%s" % ("OK" if result["successful"] else "FAILED",
                             ", %d passes" % result["passes"] if result["passes"] > 1 else ""))
    for message in result["messages"]:
        print("  %-7s %s  %s" % (message["level"], _where(message), message["text"][:400]))
        for place in message.get("places", [])[:6]:
            print("    " + place)
    if result["stale_ids"]:
        print("  IDs changed: %s" % ", ".join(result["stale_ids"]))
    _dump(args.json, {k: v for k, v in result.items() if k not in ("stdout", "stderr")})
    return 0 if result["successful"] else 1


def cmd_explain(args):
    from . import runner, sandbox, compiling
    with sandbox.Lock(sandbox.work_path("work")):
        box = sandbox.from_working_tree("work")
        build = compiling.compile_sandbox(box)
        if not build["successful"]:
            print("The module does not compile; run: python tests/check.py compile")
            return 1
        result = runner.worker(box, {"explain": args.target, "domains": not args.local})
    if not result.get("ok"):
        print(result.get("crash") or result.get("load_error"))
        return 1
    data = result["explain"]
    if isinstance(data, dict) and data.get("error"):
        print(data["error"])
        return 1
    for block in data:
        print("%s (%s:%s)%s" % (block["block"], block["file"], block["line"],
                                " " + block["role"] if block["role"] != "body" else ""))
        for row in block["rows"]:
            text = "  %6s  %s%s" % (row["line"], "  " * row["depth"], row["op"])
            if "holds" in row:
                text = "%-90s holds: %s" % (text, row["holds"])
                if row["reached"] != "always":
                    text += ", reached: %s" % row["reached"]
                if row.get("values") and row["values"] != "anything":
                    text += "  [%s]" % row["values"][:60]
            if row.get("problems"):
                text += "  <-- %s" % ", ".join(row["problems"])
            print(text)
        print("  completes: %s" % block["summary"]["completes"])
        if block["summary"].get("rate"):
            print("  %s" % block["summary"]["rate"])
        print()
    _dump(args.json, data)
    return 0


def cmd_findings(args):
    from . import runner
    report = runner.compare(runner.analyse_tree(), None)
    items = [i for i in report["new"] if LEVEL_ORDER[i["level"]] <= LEVEL_ORDER[args.level]]
    if args.check:
        items = [i for i in items if i["check"] == args.check]
    if args.file:
        items = [i for i in items if (i.get("file") or "") == args.file]
    items = _sort(items)
    counts = {}
    for item in items:
        counts[item["check"], item["level"]] = counts.get((item["check"], item["level"]), 0) + 1
    print("%d findings: %s" % (len(items), ", ".join("%s %s %d" % (l, c, n) for (c, l), n in sorted(counts.items()))))
    for item in items[:args.limit]:
        print("\n".join(_finding_lines(item)))
    if len(items) > args.limit:
        print("... %d more (use --limit or --json)" % (len(items) - args.limit))
    _dump(args.json, items)
    return 0


# -- engine -----------------------------------------------------------------------------------------------------

def cmd_engine(args):
    from . import engine
    count = args.count
    if count == "auto":
        count = "campaign" if args.kind == "campaign" else "battle"
    size = args.size if args.size is not None else (10 if args.kind == "shot" else 60)
    diff = None
    if args.diff:
        diff = {"names": _names(args.diff), "base": args.diff_base, "helpers": _names(args.diff_helpers),
                "selftest": args.diff_selftest,
                "ignore": [t.strip() for t in (args.diff_ignore_slots or "").split(",") if t.strip()],
                "ignore_objects": [t.strip() for t in (args.diff_ignore_objects or "").split(",") if t.strip()],
                "ignore_regs": [t.strip() for t in (args.diff_ignore_regs or "").split(",") if t.strip()],
                "ignore_sregs": [t.strip() for t in (args.diff_ignore_sregs or "").split(",") if t.strip()],
                "ignore_ops": [t.strip() for t in (args.diff_ignore_ops or "").split(",") if t.strip()]}
    try:
        width, height = (int(v) for v in args.resolution.lower().split("x"))
        # The wrappers run every tested script twice and call Lua: timings of a diff run mean nothing.
        report = engine.run(args.kind, hours=args.hours, seconds=args.seconds, save=args.save, count=count,
                            profile_on=not args.no_profile and not diff, size=size, ref=args.ref, scene=args.scene,
                            shots=args.at, camera=args.camera, day_time=args.time, resolution=(width, height),
                            diff=diff)
    except ValueError:
        print("--resolution needs WIDTHxHEIGHT, e.g. 1280x720")
        return 2
    except engine.EngineError as e:
        print("Engine run not possible: %s" % e)
        return 2
    lines = ["Engine %s run: %s in %.0f s" % (args.kind, "finished" if report["finished"] else "DID NOT FINISH",
                                              report["seconds"])]
    if args.kind == "shot":
        shots = report.get("screenshots", [])
        lines.append("Screenshots: %d of %d" % (len(shots), len(engine.parse_times(args.at))))
        lines.extend("  " + path for path in shots)
    if report["user_files_changed"]:
        lines.append("WARNING: your WSE2 settings changed during the run: %s" % report["user_files_changed"])
    if report["lua_log"].strip():
        lines.append("  " + report["lua_log"].strip().splitlines()[-1])
    for error in report.get("lua_errors", []):
        lines.append("  harness: %s" % error)
    errors = report["errors"]
    lines.append("Script errors: %d different, %d in total" % (len(errors), sum(e["count"] for e in errors)))
    for error in errors[:args.limit]:
        lines.append("  %4dx %s  %s" % (error["count"], error["place"] or "?", error["error"]))
        if error["stack"]:
            lines.append("         " + " <- ".join(error["stack"][:4]))
    prof = report.get("profile")
    if prof:
        lines.append("Profile: %.1f s recorded, %.0f ms in module code (%s)" % (
            prof["seconds"], prof["script_ms"], prof["unit"] + "s simulated" if args.kind == "campaign" else
            "%d frames" % prof["frames"]))
        lines.append("  %9s %9s %9s %9s  %s" % ("self ms", "total ms", "calls", "us/call", "where"))
        for row in prof["rows"][:args.limit]:
            where = "%s:%s" % (row["file"], row["line"]) if row["file"] else ""
            lines.append("  %9.1f %9.1f %9d %9.1f  %s  %s" % (row["self_ms"], row["total_ms"], row["calls"],
                                                              row["avg_us"], row["name"], where))
        for frame in prof["worst_frames"][:3]:
            lines.append("  slow frame: %.1f ms at %.1f s - %s" % (frame["ms"], frame["at_s"], ", ".join(
                "%s %.1f ms" % (name, ms) for name, ms in frame["top"][:3])))
    rows = report.get("counters")
    if rows:
        measured = [r for r in rows if r["seen"] > 0]
        lines.append("Conditions: %d counted, %d were reached during the run" % (len(rows), len(measured)))

        def show(row):
            return "  %9d reached %6.1f%% true  %s:%s  %s" % (row["seen"], 100.0 * row["rate"], row["file"],
                                                              row["line"], row["op"][:70])

        if count not in ("campaign", "battle"):
            for row in sorted(rows, key=lambda r: (r["file"] or "", r["line"] or 0)):
                lines.append(show(row) if row["seen"] > 0 else "  %9s reached          %s:%s  %s" % (
                    "never", row["file"], row["line"], row["op"][:70]))
        else:
            never = sorted([r for r in measured if r["passed"] == 0 and r["seen"] >= 20], key=lambda r: -r["seen"])
            always = sorted([r for r in measured if r["passed"] == r["seen"] and r["seen"] >= 20],
                            key=lambda r: -r["seen"])
            lines.append("  never true although reached 20+ times: %d (most reached first)" % len(never))
            lines.extend(show(r) for r in never[:args.limit // 2])
            lines.append("  always true, reached 20+ times: %d" % len(always))
            lines.extend(show(r) for r in always[:args.limit // 2])
            lines.append("  all rates: --json <file>, or --count <block name> for one block")
    diff_ok = True
    if report.get("diff"):
        diff_ok = _diff_lines(report["diff"], lines, args.limit)
    print("\n".join(lines))
    _dump(args.json, report)
    if args.kind == "shot" and len(report.get("screenshots", [])) < len(engine.parse_times(args.at)):
        return 2
    if not report["finished"]:
        return 2
    return 0 if diff_ok else 1


def _names(text):
    return [n.strip().lower().removeprefix("script_") for n in (text or "").split(",") if n.strip()]


def _diff_lines(diff, lines, limit):
    from . import difftest
    lines.append("Differential test: %s -> working tree%s" % (diff["base"], " (selftest)" if diff["selftest_run"] else ""))
    lines.append("  %-58s %9s %9s" % ("script", "calls", "differ"))
    for row in diff["scripts"]:
        cats = ", ".join("%s %d" % (k, v) for k, v in sorted(row["categories"].items()))
        lines.append("  %-58s %9d %9d%s" % (row["name"], row["calls"], row["differing"], "  (%s)" % cats if cats else ""))
        lines.append("    compared: %s; %s; %s; every slot written; operations: %s" % (
            _regs("reg", row["regs"]), _regs("s", row["sregs"]),
            ", ".join("$" + g for g in row["globals"][:8]) + (" ..." if len(row["globals"]) > 8 else "")
            if row["globals"] else "no globals",
            ", ".join(row["hooks"][:8]) + (" ..." if len(row["hooks"]) > 8 else "") if row["hooks"] else "none"))
    if diff["ignored"]:
        lines.append("    not compared: %s" % ", ".join(diff["ignored"]))
    names = {row["number"]: row["name"] for row in diff["scripts"]}
    for number in sorted({row["number"] for row in diff["selftest"]}):
        rows = [row for row in diff["selftest"] if row["number"] == number and row["mutation"] != "none"]
        lines.append("  selftest %s: %s" % (names.get(number), ", ".join(
            "%s %d/%d" % (row["mutation"], row["detected"], row["calls"]) for row in rows)))
    for warning in diff["warnings"][:limit]:
        lines.append("  note: " + warning)
    for entry in diff["details"][:limit]:
        lines.append("  " + entry[0])
        lines.extend("      " + more for more in entry[1:])
    ok, problems = difftest.verdict(diff)
    if diff["open"]:
        problems.append("%d wrapper calls were still running when the run ended" % diff["open"])
        ok = False
    lines.append("DIFF RESULT: %s" % ("OK, no differences" if ok else "FAILED - " + "; ".join(problems)))
    return ok


def _regs(prefix, values):
    if not values:
        return "no %s" % ("registers" if prefix == "reg" else "string registers")
    if len(values) == 128:
        return "all %s" % ("registers" if prefix == "reg" else "string registers")
    return ", ".join("%s%d" % (prefix, v) for v in values)


def cmd_profile(args):
    from . import profile
    recording = profile.read(args.file)
    print("WSE %s, profiler format %d, %s, %.1f s, %d frames, %.0f ms in module code%s" % (
        recording.wse, recording.version, "complete" if recording.complete else "INCOMPLETE", recording.seconds,
        recording.frames, recording.script_ms, "; " + "; ".join(recording.problems) if recording.problems else ""))
    print("  %9s %9s %9s %9s %8s  %s" % ("self ms", "total ms", "calls", "us/call", "max ms", "name"))
    for entry in recording.top("self_time", args.top):
        print("  %9.1f %9.1f %9d %9.1f %8.2f  %s" % (entry.self_time, entry.total_time, entry.calls,
                                                      entry.total_time * 1000 / max(1, entry.calls), entry.max_time,
                                                      entry.name))
    for frame in recording.worst_frames[:5]:
        print("  slow frame: %.1f ms at %.1f s - %s" % (frame["ms"], frame["at_s"], ", ".join(
            "%s %.1f ms" % (name, ms) for name, ms in frame["top"][:3])))
    _dump(args.json, {"entries": [{"name": e.name, "calls": e.calls, "self_ms": e.self_time,
                                   "total_ms": e.total_time, "max_ms": e.max_time} for e in recording.top(limit=10000)],
                      "worst_frames": recording.worst_frames})
    return 0


def cmd_record(args):
    from . import engine
    print("Starting the game with the profiler on. Play, then quit the game normally.")
    path = engine.record()
    print("Recording: %s" % path)
    return cmd_profile(argparse.Namespace(file=str(path), top=30, json=None))


def cmd_accept(args):
    from . import runner
    file, _, line = args.where.replace("\\", "/").split("/")[-1].rpartition(":")
    found = [f for f in runner.analyse_tree().get("findings", [])
             if f["file"] == file and str(f["line"]) == line and (not args.check or f["check"] == args.check)]
    if not found:
        print("No finding at %s%s" % (args.where, " for " + args.check if args.check else ""))
        return 1
    known = runner.accepted()
    with open(runner.ACCEPTED, "a", encoding="utf-8") as out:
        if not runner.ACCEPTED.exists() or runner.ACCEPTED.stat().st_size == 0:
            out.write("# Findings that are intended. fingerprint <TAB> reason. Written by: python tests/check.py accept\n")
        for item in found:
            if item["fingerprint"] not in known:
                out.write("%s\t%s\n" % (item["fingerprint"], args.reason.replace("\n", " ")))
                print("accepted: %s %s  %s" % (item["check"], args.where, item.get("source") or item["op"]))
    return 0


def cmd_selftest(args):
    import unittest
    loader = unittest.TestLoader()
    if args.k:
        loader.testNamePatterns = ["*%s*" % args.k]
    suite = loader.discover(str(paths.REPO / "tests" / "selftest"), top_level_dir=str(paths.REPO / "tests"))
    result = unittest.TextTestRunner(verbosity=1).run(suite)
    return 0 if result.wasSuccessful() else 1


COMMANDS = {"check": cmd_check, "compile": cmd_compile, "explain": cmd_explain, "findings": cmd_findings,
            "engine": cmd_engine, "profile": cmd_profile, "record": cmd_record, "selftest": cmd_selftest,
            "accept": cmd_accept}
