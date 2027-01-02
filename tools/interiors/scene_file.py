"""Read, compare and install .sco files.

    python scene_file.py dump <scene id or .sco> [--full]     props by number, or every object
    python scene_file.py diff <old> <new>                     what was moved, added or removed (e.g. by the user)
    python scene_file.py install <new.sco> <scene id> --over <file the new one was made from>

install backs the old scene up to <module>/sco_backups/ and copies the new one into the module, its Steam copy and
the repository. It refuses when Warband runs (its scene editor would write the old scene back) or when the scene in
the module is not the --over file any more, i.e. the user has changed it: then start again from their version.
--over is not needed while the module still has the empty 28 byte scene."""
import argparse
import math
import shutil
import subprocess

from common import *  # noqa: F403
sys.path.append(os.path.join(REPO, "module_system"))
import compile_config  # noqa: E402


def objects(name):
    with open(scene_path(name), "rb") as f:
        return read_sco(f.read())


def line(o):
    r, (e, m) = o["rot"], numbers(o)
    extra = f" entry {e} menu {m}" if o["type"] in (1, 5) else ""
    return (f"t{o['type']} {o['name'] or '-':36s} ({', '.join(f'{v:.2f}' for v in o['pos'])}) yaw {round(math.degrees(math.atan2(r[1], r[0]))) % 360}"
            f" tilt {math.degrees(math.acos(max(-1, min(1, r[8])))):.0f} scale {', '.join(f'{v:.2f}' for v in o['scale'])}{extra}")


def dump(name, full):
    _, objs, tail = objects(name)
    print(len(objs), "objects;", "no AI mesh" if len(tail) <= 16 else f"{len(tail)} bytes of AI mesh and ground")
    if full:
        for i, o in enumerate(objs):
            print(f"{i:3d}", line(o))
    else:
        print(", ".join(f"{k or 'entries, passages'} {v}" for k, v in collections.Counter(o["name"][4:] for o in objs).most_common()))


def diff(a, b):
    x, y = (collections.Counter(line(o).replace("-0.00", "0.00") for o in objects(n)[1]) for n in (a, b))
    for s in (x - y).elements():
        print("-", s)
    for s in (y - x).elements():
        print("+", s)
    print(sum((x - y).values()), "gone,", sum((y - x).values()), "new")


def steam_copy():
    branch = subprocess.run(["git", "branch", "--show-current"], cwd=REPO, capture_output=True, text=True).stdout.strip()
    return compile_config.configure(branch, None, verbose=False).target


def install(new, scene, over):
    objects(new)  # readable?
    tasks = subprocess.run(["tasklist"], capture_output=True, text=True, errors="replace").stdout.lower()
    if "mb_warband" in tasks:
        raise SystemExit("Warband is running: ask the user to close it, its editor would overwrite the scene")
    dst = scene_path(scene)
    if os.path.exists(dst) and os.path.getsize(dst) > 28:
        if not over or open(over, "rb").read() != open(dst, "rb").read():
            raise SystemExit(f"{dst} is not the --over file: somebody changed it, look at it with diff first")
    if os.path.exists(dst):
        print("backup", backup(dst, "before_interior"))
    steam = steam_copy()
    rel = os.path.join("SceneObj", os.path.basename(dst))
    for d in (dst, os.path.join(steam, rel) if steam and os.path.isdir(steam) else None, os.path.join(REPO, "Aut_Caesar_Aut_Nihil", rel)):
        if d:
            shutil.copyfile(new, d)
            print("installed", d)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("command", choices=("dump", "diff", "install"))
    p.add_argument("files", nargs="+")
    p.add_argument("--full", action="store_true")
    p.add_argument("--over")
    a = p.parse_args()
    if len(a.files) != (1 if a.command == "dump" else 2):
        p.error("wrong number of files")
    if a.command == "dump":
        dump(a.files[0], a.full)
    elif a.command == "diff":
        diff(*a.files)
    else:
        install(*a.files, a.over)
