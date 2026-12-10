"""Runs the real game engine (WSE2) on a test build.

campaign  mb_warband_wse2_dedicated_campaign_x64.exe, headless, on a copy of a savegame. Time runs at about
          one game hour per second; simple triggers, party AI and battles between lords all happen.
battle    the game client starts the mod's quick battle by itself (script wse_initial_window_start in the
          test build) in a small window that does not take focus.

Everything runs in an isolated game folder in the scratch directory: executables are copies, asset folders
are directory junctions (read only use), the module is called acan_test. The game writes nothing into the
live module, the Dropbox folder or the user's configuration. The engine creates
Documents/Mount&Blade Warband WSE2/acan_test for its module settings and savegames; it is removed after
each run.
"""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

from . import compiling, counters, paths, profile, runner, sandbox

MODULE = "acan_test"
SERVER_EXE = "mb_warband_wse2_dedicated_campaign_x64.exe"
CLIENT_EXE = "mb_warband_wse2_x64.exe"
SKIP_SUFFIXES = {".pdb", ".wseprfb", ".dmp", ".sav"}
ROOT_DIRS = ["CommonRes", "Data", "DirectX", "GLShaders", "GLShadersOptimized", "languages", "music", "Skins",
             "Sounds", "Textures"]


class EngineError(Exception):
    pass


# -- locations ------------------------------------------------------------------------------------------------

def dev_module():
    """The dev export folder from compile_config.ini (or ACAN_GAME_MODULE)."""
    override = os.environ.get("ACAN_GAME_MODULE")
    if override:
        return Path(override)
    sys.path.insert(0, str(paths.MODULE_SYSTEM))
    try:
        from compile_config import export_dir_for
        configured = export_dir_for("dev", path=paths.MODULE_SYSTEM / "compile_config.ini")
    finally:
        sys.path.pop(0)
    if configured:
        return Path(configured.rstrip("/\\"))
    text = (paths.MODULE_SYSTEM / "module_info.py").read_text(encoding="utf-8", errors="replace")
    found = re.findall(r'^\s*export_dir\s*=\s*["\']([^"\']+)["\']', text, re.M)
    if not found:
        raise EngineError("no dev export_dir in compile_config.ini; set ACAN_GAME_MODULE to the module folder")
    chosen = [f for f in found if "dev" in f.lower()] or found
    return Path(chosen[-1].rstrip("/\\"))


def game_dir():
    folder = dev_module().parent.parent
    if not (folder / SERVER_EXE).exists():
        raise EngineError("WSE2 not found in %s" % folder)
    return folder


def documents():
    return Path(os.environ["USERPROFILE"]) / "Documents" / "Mount&Blade Warband WSE2"


def newest_save():
    folder = documents() / dev_module().name / "Savegames"
    saves = sorted(folder.glob("sg*.sav"), key=lambda p: p.stat().st_mtime, reverse=True) if folder.exists() else []
    if not saves:
        raise EngineError("no savegame in %s (use --save)" % folder)
    return saves[0]


def root():
    return paths.work_root() / "engine"


def _junction(source, target):
    if target.exists() or not source.exists():
        return
    if os.name == "nt":
        import _winapi
        _winapi.CreateJunction(str(source), str(target))
    else:
        target.symlink_to(source, target_is_directory=True)


def _copy_if_changed(source, target):
    if target.exists():
        a, b = source.stat(), target.stat()
        if a.st_size == b.st_size and int(a.st_mtime) <= int(b.st_mtime):
            return
    shutil.copy2(source, target)


def prepare_root():
    """Isolated game folder: copies of the small files, junctions to the big asset folders."""
    game, dev = game_dir(), dev_module()
    base = root()
    module = base / "Modules" / MODULE
    module.mkdir(parents=True, exist_ok=True)
    for item in game.iterdir():
        if item.is_file() and item.suffix.lower() not in SKIP_SUFFIXES and not item.name.lower().startswith(
                ("rgl_log", "wse_log", "wse_crash")):
            _copy_if_changed(item, base / item.name)
    for name in ROOT_DIRS:
        _junction(game / name, base / name)
    for item in dev.iterdir():
        if item.is_dir():
            if item.name.lower() != "lua":
                _junction(item, module / item.name)
        elif item.suffix.lower() not in (".sav",):
            _copy_if_changed(item, module / item.name)
    return base


# -- builds -----------------------------------------------------------------------------------------------------

BATTLE_PLUGIN = '''"""Test build only: start a quick battle from the main menu (tests/mstest/engine.py)."""
from compiler import *
register_plugin()
scripts = [
("wse_initial_window_start", [
  (try_begin),
    (eq, "$acan_battle_started", 0),
    (assign, "$acan_battle_started", 1),
    (call_script, "script_game_quick_start"),
    (assign, "$g_is_quick_battle", 1),
    (assign, "$g_quick_battle_game_type", 0),
    (assign, "$g_quick_battle_troop", quick_battle_troops_begin),
    (assign, "$g_quick_battle_team_1_faction", "%(faction1)s"),
    (assign, "$g_quick_battle_team_2_faction", "%(faction2)s"),
    (assign, "$g_quick_battle_army_1_size", %(size)d),
    (assign, "$g_quick_battle_army_2_size", %(size)d),
    (assign, "$g_quick_battle_map", "%(scene)s"),
    (modify_visitors_at_site, "%(scene)s"),
    (reset_visitors),
    (call_script, "script_spawn_quick_battle_army", 0, "$g_quick_battle_team_1_faction", 50, 25, 25, 0, 1),
    (call_script, "script_spawn_quick_battle_army", 16, "$g_quick_battle_team_2_faction", 50, 25, 25, 0, 0),
    (set_jump_mission, "mt_quick_battle_battle"),
    (jump_to_menu, "mnu_custom_battle_end"),
    (jump_to_scene, "%(scene)s"),
    (change_screen_mission),
  (try_end),
]),
]
'''


def build(kind, count=None, battle=None, ref=None):
    """Compile a test build (working tree, or ref) into the isolated module folder."""
    dev = dev_module()
    if ref:
        box = sandbox.from_commit(ref)
        sandbox._fresh_export(box, dev)
    else:
        box = sandbox.from_working_tree("engine", seed=dev)
    systems = box.ms / "systems"
    plan = None
    if count:
        result = runner.worker(box, {"plan_counters": count})
        if not result.get("ok"):
            raise EngineError("could not plan counters: %s" % (result.get("crash") or result.get("load_error")))
        plan = result["plan"]
        (systems / "acan_counters.json").write_text(json.dumps(plan), encoding="utf-8")
        (systems / "acan_counters.py").write_text(counters.PLUGIN, encoding="utf-8")
    if kind == "battle":
        (systems / "acan_battle.py").write_text(BATTLE_PLUGIN % battle, encoding="utf-8")
    try:
        result = compiling.compile_sandbox(box)
    finally:
        for name in ("acan_counters.json", "acan_counters.py", "acan_battle.py"):
            (systems / name).unlink(missing_ok=True)
    if not result["successful"]:
        raise EngineError("test build failed to compile:\n" + "\n".join(m["text"] for m in result["messages"][:5]))
    module = root() / "Modules" / MODULE
    for item in box.export.iterdir():
        if item.is_file():
            shutil.copyfile(item, module / item.name)
    blocks = runner.worker(box, {"blocks": True}).get("blocks", [])
    intervals = [b["event"] for b in blocks if b["kind"] == "simple_trigger" and isinstance(b.get("event"), (int, float))
                 and b["event"] > 0]
    step = max(0.004, min(intervals)) if intervals else 0.05
    return {"box": box, "plan": plan, "blocks": blocks, "step": step}


# -- running ------------------------------------------------------------------------------------------------------

LUA_COMMON = r'''
local acan_out = io.open("acan_log.txt", "w")
function acan_log(s) acan_out:write(tostring(s) .. "\n"); acan_out:flush() end
function acan_try(label, f, ...)
  local ok, err = pcall(f, ...)
  if not ok then acan_log("lua error in " .. label .. ": " .. tostring(err)) end
  return ok
end
function acan_finish()
  if acan_dump_counters then pcall(acan_dump_counters, "acan_counters.txt") end
  local f = io.open("acan_done.txt", "w"); f:write("done"); f:close()
end
'''

LUA_CAMPAIGN = r'''
local hours, profile, step, ticks, start_time, start_hours, last = %(hours)s, %(profile)s, %(step)s, 0, nil, nil, nil
game.OnWorldTrigger = function(date)
  ticks = ticks + 1
  -- The engine advances time by the real duration of a frame; slow frames would skip over short trigger
  -- intervals. Keep every step at most as long as the shortest simple trigger interval.
  if last and date - last > step then
    acan_try("set_campaign_time", game.set_campaign_time, math.floor((last + step) * 100000))
    date = last + step
  end
  last = date
  if ticks == 1 then
    start_time, start_hours = getTime(), date
    if profile then acan_try("profiler_start", game.profiler_start) end
    acan_log("start " .. date)
  elseif start_hours and date - start_hours >= hours then
    if profile then acan_try("profiler_stop", game.profiler_stop) end
    acan_log(string.format("end %%.2f hours in %%.1f s, %%d ticks", date - start_hours, (getTime() - start_time) / 1000, ticks))
    start_hours = nil
    acan_finish()
  end
end
'''

LUA_BATTLE = r'''
local seconds, warmup, profile, n = %(seconds)d, %(warmup)d, %(profile)s, 0
for _, name in ipairs({"tutorial_box", "dialog_box", "question_box"}) do
  pcall(game.hookOperation, name, function() return false end)
end
game.addTrigger("mst_quick_battle_battle", 1, 0, 0, function()
  n = n + 1
  -- The mod's deployment and formation AI hold the armies; repeat the charge order until they fight.
  if n >= 2 and n %% 3 == 0 then
    for team = 0, 1 do acan_try("team_give_order", game.team_give_order, team, %(everyone)d, %(charge)d) end
  end
  if n == warmup and profile then acan_try("profiler_start", game.profiler_start) end
  if n %% 10 == 0 or n == warmup then
    local alive = 0
    for a in game.agentsIt() do if game.agent_is_alive(a) then alive = alive + 1 end end
    acan_log("second " .. n .. " agents alive " .. alive)
  end
  if n == warmup + seconds then
    if profile then acan_try("profiler_stop", game.profiler_stop) end
    acan_finish()
  end
  return false
end)
'''


def _set(text, key, value):
    pattern = re.compile(r"(?m)^%s=.*$" % re.escape(key))
    line = "%s=%s" % (key, value)
    return pattern.sub(lambda m: line, text) if pattern.search(text) else text


def _section(text, section, values):
    for key, value in values.items():
        if re.search(r"(?m)^%s=" % re.escape(key), text):
            text = _set(text, key, value)
        else:
            text = text.rstrip() + "\n[%s]\n%s=%s\n" % (section, key, value)
    return text


def _server_config():
    text = (game_dir() / "server_config.ini").read_text(encoding="utf-8", errors="replace")
    text = _section(text, "General", {"iMaxFrameRate": 10000})
    text = _section(text, "Network", {"bLoopbackServer": "true", "iServerPort": 27999})
    text = _section(text, "DedicatedServer", {"bAutoRestartOnCrash": "false"})
    text = _section(text, "Profiling", {"bEnabled": "false"})
    text = _section(text, "Campaign", {"fTimeMultiplier": 100})
    return text


def _client_config():
    text = (documents() / "rgl_config.ini").read_text(encoding="utf-8", errors="replace")
    width, height, x, y = _corner(800, 600)
    for key, value in {"bWindowed": "true", "bMaximized": "false", "iWindowedDisplayWidth": width,
                       "iWindowedDisplayHeight": height, "iWindowedDisplayX": x, "iWindowedDisplayY": y,
                       "bSound": "false", "bMusic": "false", "bMainMenuScene": "true", "bEnableAltF4": "false",
                       "bPauseWhenMinimized": "false", "iMaxFrameRate": 60, "sIntroVideos": "",
                       "bForceVSync": "false"}.items():
        text = _set(text, key, value)
    return _section(text, "Profiling", {"bEnabled": "false"})


def _corner(width, height):
    """Window position in the bottom right corner of the main screen."""
    try:
        import ctypes
        user = ctypes.windll.user32
        return width, height, max(0, user.GetSystemMetrics(0) - width - 20), max(0, user.GetSystemMetrics(1) - height - 80)
    except (AttributeError, OSError):
        return width, height, 0, 0


def _user_files():
    folder = documents()
    return [folder / "rgl_config.ini", folder / "controls.ini"]


def _fingerprint(files):
    return {str(p): hashlib.sha1(p.read_bytes()).hexdigest() for p in files if p.exists()}


def _cleanup_documents():
    folder = documents() / MODULE
    if not folder.exists():
        return
    allowed = {"module_config.ini", "module_controls.ini", "savegames"}
    if all(item.name.lower() in allowed for item in folder.iterdir()):
        shutil.rmtree(folder, ignore_errors=True)


def run(kind, hours=24.0, seconds=60, warmup=5, save=None, count=None, profile_on=True, size=60,
        factions=("fac_kingdom_7", "fac_kingdom_1"), scene="scn_quick_battle_scene_1", ref=None, timeout=None):
    base = prepare_root()
    battle = {"faction1": factions[0], "faction2": factions[1], "size": size, "scene": scene}
    made = build(kind, count=count, battle=battle if kind == "battle" else None, ref=ref)
    module = base / "Modules" / MODULE
    lua = module / "lua"
    (lua / "msfiles").mkdir(parents=True, exist_ok=True)
    for name in ("header_operations.py", "header_triggers.py"):  # Lua maps operation names with these
        shutil.copyfile(made["box"].ms / name, lua / "msfiles" / name)
    for name in ("acan_log.txt", "acan_done.txt", "acan_counters.txt"):
        (lua / name).unlink(missing_ok=True)
    code = LUA_COMMON
    if made["plan"]:
        code += counters.lua_dump(len(made["plan"]["counters"]))
    flag = "true" if profile_on else "false"
    if kind == "campaign":
        code += LUA_CAMPAIGN % {"hours": float(hours), "profile": flag, "step": made["step"]}
        saves = documents() / MODULE / "Savegames"
        saves.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(Path(save) if save else newest_save(), saves / "sg00.sav")
        (base / "acan_server.ini").write_text(_server_config(), encoding="utf-8")
        exe, args, show = SERVER_EXE, ["--config-path", "acan_server.ini", "--module", MODULE, "--load-game",
                                       "--save-no", "0"], 0
        limit = timeout or (90 + hours * 8)
    else:
        constants = _mission_constants()
        code += LUA_BATTLE % {"seconds": seconds, "warmup": warmup, "profile": flag,
                              "everyone": constants["grc_everyone"], "charge": constants["mordr_charge"]}
        (base / "acan_client.ini").write_text(_client_config(), encoding="utf-8")
        exe, args, show = CLIENT_EXE, ["--config-path", "acan_client.ini", "--module", MODULE, "--no-intro"], 4
        limit = timeout or (90 + warmup + seconds * 1.5)
    (lua / "main.lua").write_text(code, encoding="utf-8")
    log_path = base / "rgl_log.txt"
    log_path.unlink(missing_ok=True)
    before = {p.name for p in base.glob("*.wseprfb")}
    guarded = _fingerprint(_user_files())
    started = time.time()
    info = subprocess.STARTUPINFO() if os.name == "nt" else None
    if info is not None:
        info.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        info.wShowWindow = show
    process = subprocess.Popen([str(base / exe)] + args, cwd=base, startupinfo=info)
    finished = False
    try:
        while time.time() - started < limit and process.poll() is None:
            if (lua / "acan_done.txt").exists():
                finished = True
                time.sleep(0.5)
                break
            time.sleep(0.25)
    finally:
        if process.poll() is None:
            subprocess.run(["taskkill", "/PID", str(process.pid), "/F", "/T"], capture_output=True)
            process.wait(timeout=30)
        _cleanup_documents()
    changed = [p for p, h in guarded.items() if _fingerprint([Path(p)]).get(p) != h]
    report = {"kind": kind, "finished": finished, "seconds": time.time() - started, "exit": process.returncode,
              "user_files_changed": changed}
    report["lua_log"] = (lua / "acan_log.txt").read_text(errors="replace") if (lua / "acan_log.txt").exists() else ""
    log = log_path.read_text(encoding="utf-8", errors="replace") if log_path.exists() else ""
    lua_errors = sorted({line.split(" - ", 1)[-1] for line in log.splitlines() if "Lua error" in line})
    report["lua_errors"] = lua_errors[:10]
    report["errors"] = script_errors(log, made["blocks"])
    report["warnings"] = [line for line in log.splitlines() if " - WARNING" in line
                          and "Duplicate language" not in line and "GUI widget" not in line][:50]
    recordings = [p for p in base.glob("*.wseprfb") if p.name not in before]
    if recordings:
        newest = max(recordings, key=lambda p: p.stat().st_mtime)
        keep = paths.work_root() / "profiles" / newest.name
        keep.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(newest), keep)
        report["profile"] = summarise(profile.read(keep), made["blocks"], kind)
        report["profile"]["file"] = str(keep)
    if made["plan"] and (lua / "acan_counters.txt").exists():
        report["counters"] = counters.results(made["plan"], (lua / "acan_counters.txt").read_text())
    for old in base.glob("*.wseprfb"):
        old.unlink(missing_ok=True)
    return report


def _mission_constants():
    names = {}
    text = (paths.MODULE_SYSTEM / "header_mission_templates.py").read_text(encoding="utf-8", errors="replace")
    for key in ("grc_everyone", "mordr_charge"):
        m = re.search(r"(?m)^%s\s*=\s*(\d+)" % key, text)
        names[key] = int(m.group(1)) if m else 0
    return names


# -- mapping engine names to the source ---------------------------------------------------------------------------

NAME = re.compile(r"^(Script|Simple Trigger|Trigger|Mission Template|Presentation|Scene Prop|Item|Map Icon|Game Menu|"
                  r"Dialog)\s*\[(\d+)\]\s*(.*)$")


def locate(name, blocks):
    """'Script [197] process_alarms' -> block row (name, file, line)."""
    m = NAME.match(name.strip())
    if not m:
        return None
    kind, number, rest = m.group(1), int(m.group(2)), m.group(3)
    want = {"Script": "script", "Simple Trigger": "simple_trigger", "Trigger": "trigger",
            "Mission Template": "mission", "Presentation": "presentation", "Scene Prop": "scene_prop",
            "Item": "item", "Map Icon": "map_icon", "Game Menu": "menu", "Dialog": "dialog"}[kind]
    role = "condition" if "Condition" in rest else "consequence" if "Consequence" in rest else None
    sub = re.search(r"Trigger \[(\d+)\]", rest)
    for row in blocks:
        if row["kind"] != want:
            continue
        if want == "script":
            if rest and row["name"] == "script_" + rest.split()[0]:
                return row
            continue
        if row["owner"] != number:
            continue
        if sub and row["extra"].get("number") != int(sub.group(1)):
            continue
        if role and row["role"] != role:
            continue
        return row
    return None


def summarise(recording, blocks, kind, limit=25):
    per = recording.seconds or 1.0
    unit = "game hour" if kind == "campaign" else "battle second"
    rows = []
    for entry in recording.top("total_time", limit * 3):
        where = locate(entry.name, blocks)
        rows.append({"name": entry.name, "calls": entry.calls, "self_ms": entry.self_time,
                     "total_ms": entry.total_time, "max_ms": entry.max_time,
                     "avg_us": entry.total_time * 1000.0 / max(1, entry.calls),
                     "file": where["file"] if where else None, "line": where["line"] if where else None})
    rows.sort(key=lambda r: -r["self_ms"])
    frames = []
    for frame in recording.worst_frames[:5]:
        frames.append({"ms": frame["ms"], "at_s": frame["at_s"], "top": frame["top"]})
    return {"seconds": recording.seconds, "script_ms": recording.script_ms, "frames": recording.frames,
            "unit": unit, "rows": rows[:limit], "worst_frames": frames, "problems": recording.problems}


ERROR = re.compile(r"^\S+ - SCRIPT ERROR: (.*)$")
FRAME = re.compile(r"^\S+ - - (.+?) \(line (\d+)")


def script_errors(log, blocks):
    """Group SCRIPT ERROR lines by message and place; map to the source line of the failing operation."""
    grouped = {}
    lines = log.splitlines()
    for i, line in enumerate(lines):
        m = ERROR.match(line)
        if not m:
            continue
        stack = []
        for following in lines[i + 1:i + 12]:
            f = FRAME.match(following)
            if not f:
                break
            stack.append((f.group(1), int(f.group(2))))
        place = None
        if stack:
            row = locate(stack[0][0], blocks)
            if row and 0 <= stack[0][1] < len(row["lines"]):
                place = "%s:%s" % (row["file"], row["lines"][stack[0][1]])
        key = (m.group(1), stack[0] if stack else None)
        item = grouped.setdefault(key, {"error": m.group(1), "place": place, "count": 0,
                                        "stack": ["%s (operation %d)" % s for s in stack]})
        item["count"] += 1
    return sorted(grouped.values(), key=lambda e: -e["count"])


# -- recording a normal play session -----------------------------------------------------------------------------

def record():
    """Start the game normally (live dev module) with the profiler on; analyse the recording afterwards."""
    game, dev = game_dir(), dev_module()
    config = paths.work_root() / "record_config.ini"
    text = (documents() / "rgl_config.ini").read_text(encoding="utf-8", errors="replace")
    config.write_text(_section(text, "Profiling", {"bEnabled": "true", "iFlushInterval": 10}), encoding="utf-8")
    before = {p.name for p in game.glob("*.wseprfb")}
    started = time.time()
    subprocess.run([str(game / CLIENT_EXE), "--config-path", str(config), "--module", dev.name], cwd=game)
    made = [p for p in game.glob("*.wseprfb") if p.name not in before and p.stat().st_mtime >= started - 5]
    if not made:
        raise EngineError("the game wrote no profiler recording")
    newest = max(made, key=lambda p: p.stat().st_mtime)
    keep = paths.work_root() / "profiles" / newest.name
    keep.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(newest), keep)
    return keep
