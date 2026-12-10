#!/usr/bin/env python3
"""Keep the binary assets of the repository in line with the export (playtest) module folder.

The export folder from module_system/compile_config.ini is the source of truth for binary assets
(textures, BRF resources, scene files, music, sounds): they are edited and tested there, because
OpenBRF and the in-game editors work on the module the game loads. The repository copy in
Aut_Caesar_Aut_Nihil/ follows it.

    python aux_functions/sync_assets.py status          # differences, nothing is changed
    python aux_functions/sync_assets.py pull            # copy new and changed files export -> repository
    python aux_functions/sync_assets.py pull --delete   # also delete repository files missing in the export folder
    python aux_functions/sync_assets.py status --profile main

The export folder follows compile_config.ini like the compiler (profile auto: main branch -> [main],
every other branch -> [dev]). Covered: Textures/, Resource/, SceneObj/, Music/, Sounds/ and *.brf
in the module root. Shaders, Data/ and the exported .txt files come from the repository and the
compiler and are not touched.
"""
import argparse
import hashlib
import os
import shutil
import subprocess
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
REPO_MODULE = os.path.join(ROOT, "Aut_Caesar_Aut_Nihil")
FOLDERS = ["Textures", "Resource", "SceneObj", "Music", "Sounds"]
ROOT_EXTENSIONS = (".brf",)


def export_dir(profile=None):
    sys.path.insert(0, os.path.join(ROOT, "module_system"))
    import compile_config  # noqa: E402
    if profile:
        path = compile_config.export_dir_for(profile)
    else:
        branch = subprocess.run(["git", "rev-parse", "--abbrev-ref", "HEAD"], cwd=ROOT,
                                capture_output=True, text=True).stdout.strip()
        path = compile_config.configure(branch, None, verbose=False).export_dir
    if not path or not os.path.isdir(path):
        sys.exit(f"export folder not found: {path!r} (check module_system/compile_config.ini)")
    return path


def files(base):
    """{relative path lowercased: relative path} of all covered asset files below base."""
    out = {}
    for folder in FOLDERS:
        top = os.path.join(base, folder)
        for dirpath, _dirs, names in os.walk(top):
            for n in names:
                rel = os.path.relpath(os.path.join(dirpath, n), base)
                out[rel.lower()] = rel
    for n in os.listdir(base):
        if n.lower().endswith(ROOT_EXTENSIONS) and os.path.isfile(os.path.join(base, n)):
            out[n.lower()] = n
    return out


def same(a, b):
    if os.path.getsize(a) != os.path.getsize(b):
        return False
    with open(a, "rb") as fa, open(b, "rb") as fb:
        return hashlib.md5(fa.read()).digest() == hashlib.md5(fb.read()).digest()


def compare(exp):
    e, r = files(exp), files(REPO_MODULE)
    only_export = sorted(e[k] for k in e.keys() - r.keys())
    only_repo = sorted(r[k] for k in r.keys() - e.keys())
    changed = sorted(e[k] for k in e.keys() & r.keys()
                     if not same(os.path.join(exp, e[k]), os.path.join(REPO_MODULE, r[k])))
    return only_export, only_repo, changed, r


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["status", "pull"])
    ap.add_argument("--profile", choices=["main", "dev"], help="override the profile from compile_config.ini")
    ap.add_argument("--delete", action="store_true", help="pull: delete repository files missing in the export folder")
    a = ap.parse_args()

    exp = export_dir(a.profile)
    print(f"export folder: {exp}")
    only_export, only_repo, changed, repo_files = compare(exp)

    def show(title, items):
        print(f"{title} ({len(items)})")
        for x in items:
            print(f"  {x}")

    if a.command == "status":
        show("new in export folder", only_export)
        show("changed in export folder", changed)
        show("only in repository (missing in export folder)", only_repo)
        if only_repo:
            print("Files only in the repository are not in the game. Copy them into the export folder, "
                  "or delete them with 'pull --delete' if they were removed on purpose.")
        print("in sync" if not (only_export or only_repo or changed) else "")
        sys.exit(0 if not (only_export or only_repo or changed) else 1)

    for rel in only_export + changed:
        dst = os.path.join(REPO_MODULE, repo_files.get(rel.lower(), rel))
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(os.path.join(exp, rel), dst)
        print(f"copied {rel}")
    if a.delete:
        for rel in only_repo:
            os.remove(os.path.join(REPO_MODULE, rel))
            print(f"deleted {rel}")
    elif only_repo:
        show("kept, only in repository (use --delete to remove)", only_repo)
    print(f"{len(only_export) + len(changed)} copied" + (f", {len(only_repo)} deleted" if a.delete else ""))


if __name__ == "__main__":
    main()
