#!/usr/bin/env python3
"""Assemble the website into _site/ for local preview.

Mirrors the assembly step in .github/workflows/static.yml: website_code/ becomes the site root,
website_content/ supplies images/, gallery/ and data/, and the download placeholder is filled with
the "unavailable" blocks (the CI workflow uses the real release data instead).
"""
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "_site"
CODE = ROOT / "website_code"
CONTENT = ROOT / "website_content"
CONTENT_FOLDERS = ("images", "gallery", "data")


def read(path):
    return path.read_text(encoding="utf-8")


def main():
    if SITE.exists():
        shutil.rmtree(SITE)
    shutil.copytree(CODE, SITE)
    shutil.rmtree(SITE / "_blocks", ignore_errors=True)
    for name in CONTENT_FOLDERS:
        shutil.copytree(CONTENT / name, SITE / name)

    blocks = read(CODE / "_blocks" / "stable_unavailable.html")
    blocks += read(CODE / "_blocks" / "prerelease_unavailable.html")
    index = read(SITE / "index.template.html").replace("__DOWNLOAD_SECTIONS__", blocks)
    with open(SITE / "index.html", "w", encoding="utf-8", newline="") as handle:
        handle.write(index)

    print("Website assembled in %s" % SITE)


if __name__ == "__main__":
    main()
