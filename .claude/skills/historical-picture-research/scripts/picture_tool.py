#!/usr/bin/env python3
"""Helper for historical picture research (see ../SKILL.md).

  commons TERM...                  search pictures on Wikimedia Commons
  page URL... [--text WORD...]     list the images of web pages and matching text lines
  fetch LIST.tsv OUTDIR            download "name<TAB>url" lines and check the files
  sheet OUT.png FILE...            labelled overview of pictures
  crop IN OUT X0 Y0 X1 Y1          close-up, enlarged to at least 800 px
  save FOLDER SRC=NAME...          copy into the research folder, never overwrites
  check SOURCES.txt [--prefix P] [--fix]   compare a source list with its folder

Needs Python 3 and Pillow. Contacts only the sites named in the arguments.
"""
import argparse
import html
import http.client
import json
import os
import re
import shutil
import site
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

UA = "Mozilla/5.0 (compatible; picture-research/1.0)"
TIMEOUT = 30
PAUSE = 1.5             # seconds between two requests to the same site
MAX_BYTES = 80 * 1024 * 1024
FIELDS = ("What", "From", "Date", "Source", "Link", "Rights")
EXT = {"JPEG": ".jpg", "PNG": ".png", "GIF": ".gif", "WEBP": ".webp", "TIFF": ".tif"}
PICTURE = r"[\w.()-]+\.(?:jpe?g|png|webp|tiff?|gif)"
BOT_CHECK = re.compile(r"not a bot|captcha|request verification|cf_chl|anubis|checking your browser", re.I)


# "python -I" hides packages installed for the user only, and Pillow is often one of them.
if sys.flags.isolated:
    sys.path.append(site.getusersitepackages())


class Blocked(Exception):
    """The site refuses automated requests, so no further request goes there."""


def get(url):
    """Return (bytes, content type). Raises Blocked for refusals and bot checks."""
    parts = urllib.parse.urlsplit(url)
    if parts.scheme not in ("http", "https"):
        raise ValueError("only http and https urls")
    url = urllib.parse.urlunsplit(parts._replace(
        path=urllib.parse.quote(parts.path, safe="/%:@!$&'()*+,;=~"),
        query=urllib.parse.quote(parts.query, safe="/%:@!$&'()*+,;=~?[]|")))
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=TIMEOUT) as r:
            data, kind, status = r.read(MAX_BYTES + 1), r.headers.get("Content-Type", ""), r.status
    except urllib.error.HTTPError as e:
        if e.code == 429:
            raise Blocked("429, too many requests: leave this site alone for a while")
        if e.code in (401, 403):
            raise Blocked(f"{e.code}, the site refuses the request: use another source")
        raise
    except http.client.RemoteDisconnected:
        raise Blocked("the site closes the connection: use another source")
    if len(data) > MAX_BYTES:
        raise ValueError("file is larger than 80 MB")
    if "html" in kind and len(data) < 60000 and BOT_CHECK.search(data.decode("utf-8", "replace")):
        raise Blocked("bot check: use another source")
    if status == 202 and not data:
        raise Blocked("empty answer (202), probably a bot check: use another source")
    return data, kind


def by_site(jobs, work):
    """Run work(job) for (url, ...) jobs: sites in parallel, one site one by one."""
    sites = {}
    for job in jobs:
        sites.setdefault(urllib.parse.urlsplit(job[0]).netloc, []).append(job)

    def run(site_jobs):
        out, blocked = [], None
        for n, job in enumerate(site_jobs):
            if blocked:
                out.append((job, None, f"skipped, site refused before ({blocked})"))
                continue
            if n:
                time.sleep(PAUSE)
            try:
                out.append((job, work(job), None))
            except Blocked as e:
                blocked = e
                out.append((job, None, str(e)))
            except Exception as e:
                out.append((job, None, f"{type(e).__name__}: {e}"))
        return out

    with ThreadPoolExecutor(8) as pool:
        return [r for part in pool.map(run, sites.values()) for r in part]


def commons_url(name, width=2560):
    name = urllib.parse.quote(re.sub(r"^File:", "", name.strip()).replace(" ", "_"), safe="")
    return f"https://commons.wikimedia.org/wiki/Special:FilePath/{name}?width={width}"


def cmd_commons(a):
    def search(job):
        for wait in (6, 0):
            data = json.loads(get(job[0])[0])
            error = data.get("error")
            if not error:
                return data
            if "too-busy" not in error.get("code", ""):
                break
            time.sleep(wait)
        raise ValueError(f"no search result, this does not mean that nothing exists: {error.get('info')}")

    jobs = []
    for term in a.terms:
        query = urllib.parse.urlencode({
            "action": "query", "format": "json", "generator": "search", "gsrnamespace": 6,
            "gsrsearch": term + " filetype:bitmap", "gsrlimit": a.limit, "prop": "imageinfo",
            "iiprop": "size|extmetadata", "iiextmetadatafilter": "LicenseShortName|Artist"})
        jobs.append(("https://commons.wikimedia.org/w/api.php?" + query, term))
    failed = 0
    for (_, term), data, error in by_site(jobs, search):
        print(f"## {term}")
        if error:
            failed += 1
            print("  FAILED", error)
            continue
        pages = sorted(data.get("query", {}).get("pages", {}).values(), key=lambda p: p["index"])
        if not pages:
            print("  nothing found: use fewer words or browse the category pages")
        for p in pages:
            i = p["imageinfo"][0]
            meta = {k: re.sub(r"<[^>]*>", "", str(v.get("value", ""))).strip()
                    for k, v in i.get("extmetadata", {}).items()}
            print(f"  {p['title']} | {i['width']}x{i['height']} | "
                  f"{meta.get('LicenseShortName', '?')} | {meta.get('Artist', '?')[:50]}")
    return failed


def cmd_page(a):
    def load(job):
        data, kind = get(job[0])
        if "html" not in kind:
            raise ValueError(f"not a web page ({kind})")
        return data.decode("utf-8", "replace")

    failed = 0
    for (url,), source, error in by_site([(u,) for u in a.urls], load):
        print(f"## {url}")
        if error:
            failed += 1
            print("  FAILED", error)
            continue
        found = []
        for raw in re.findall(r"""["'(,\s]([^"'(),\s<>]+\.(?:jpe?g|png|webp|tiff?)(?:\?[^"'(),\s<>]*)?)""", source, re.I):
            link = urllib.parse.urljoin(url, html.unescape(raw).replace("\\/", "/"))
            if link.startswith("http") and not re.search(r"logo|icon|avatar|emoji|flags?/|favicon", link, re.I):
                original = re.sub(r"-\d+x\d+(\.\w+)$", r"\1", link)
                found += [original + "   (original size, guessed)", link] if original != link else [link]
        for link in list(dict.fromkeys(found))[:a.limit]:
            print("  ", link)
        text = re.sub(r"(?is)<(script|style)\b.*?</\1>", " ", source)
        text = html.unescape(re.sub(r"(?i)<br[^>]*>|</?(p|div|li|tr|td|h\d|dd|dt)\b[^>]*>", "\n", text))
        lines = [" ".join(re.sub(r"<[^>]*>", " ", part).split()) for part in text.split("\n")]
        for line in dict.fromkeys(line for line in lines if line):
            if a.text and any(w.lower() in line.lower() for w in a.text):
                print("   >", line[:700])
    return failed


def cmd_fetch(a):
    from PIL import Image
    os.makedirs(a.outdir, exist_ok=True)
    jobs = []
    with open(a.list, encoding="utf-8-sig") as f:
        for line in f:
            if not line.strip() or line.startswith("#"):
                continue
            name, sep, url = line.rstrip("\r\n").partition("\t")
            if not sep or not re.fullmatch(r"[\w.-]+", name):
                sys.exit(f"bad line, expected name<TAB>url with a simple name: {line!r}")
            url = url.strip()
            jobs.append((commons_url(url[8:]) if url.startswith("commons:") else url, name))
    names = [name for _, name in jobs]
    if len(set(names)) != len(names):
        sys.exit("a name is used twice in the list")

    def load(job):
        url, name = job
        for old in os.listdir(a.outdir):
            if os.path.splitext(old)[0] == name:
                return old, "already there"
        data, kind = get(url)
        path = os.path.join(a.outdir, name + ".part")
        with open(path, "wb") as f:
            f.write(data)
        try:
            with Image.open(path) as im:
                im.load()
                size, ext = im.size, EXT.get(im.format, ".img")
        except Exception:
            os.remove(path)
            raise ValueError(f"not a readable image ({kind}, {len(data)} bytes)")
        os.replace(path, os.path.join(a.outdir, name + ext))
        return name + ext, f"{size[0]}x{size[1]}" + ("   SMALL" if max(size) < 500 else "")

    failed = 0
    for (url, name), result, error in by_site(jobs, load):
        failed += bool(error)
        print(f"FAILED {name}: {error}\n       {url}" if error else f"ok     {result[0]}  {result[1]}")
    return failed


def cmd_sheet(a):
    from PIL import Image, ImageDraw
    cell, label, cols = 330, 16, min(6, len(a.files))
    rows = (len(a.files) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * cell, rows * (cell + label)), "white")
    draw = ImageDraw.Draw(sheet)
    failed = 0
    for n, path in enumerate(a.files):
        x, y = n % cols * cell, n // cols * (cell + label)
        try:
            with Image.open(path) as im:
                size = im.size
                im = im.convert("RGB")
            im.thumbnail((cell - 6, cell - 6))
            sheet.paste(im, (x, y + label))
            text = f"{os.path.basename(path)[:42]} {size[0]}x{size[1]}"
        except Exception as e:
            failed += 1
            text = f"{os.path.basename(path)[:30]} UNREADABLE"
            print(path, e)
        draw.text((x + 2, y + 2), text, fill="black")
    sheet.save(a.out)
    print(a.out, f"{sheet.width}x{sheet.height}")
    return failed


def cmd_crop(a):
    from PIL import Image
    if os.path.exists(a.output):
        sys.exit(f"{a.output} exists, nothing changed")
    x0, y0, x1, y1 = a.box
    with Image.open(a.input) as im:
        if not (0 <= x0 < x1 <= im.width and 0 <= y0 < y1 <= im.height):
            sys.exit(f"box does not fit into the picture ({im.width}x{im.height})")
        part = im.convert("RGB").crop((x0, y0, x1, y1))
    scale = 800 / max(part.size)
    if scale > 1:
        part = part.resize((round(part.width * scale), round(part.height * scale)), Image.LANCZOS)
        print(f"enlarged {scale:.1f}x" + (": very coarse, look for a better picture" if scale > 6 else ""))
    part.save(a.output, quality=93)
    print(a.output, f"{part.width}x{part.height}")
    return 0


def cmd_save(a):
    if not os.path.isdir(a.folder):
        sys.exit(f"folder not found: {a.folder}")
    failed = 0
    for pair in a.pairs:
        source, _, name = pair.rpartition("=")
        target = os.path.join(a.folder, name)
        if not re.fullmatch(PICTURE, name, re.I) or not os.path.isfile(source):
            problem = "expected SOURCE=NAME with an existing picture and a plain file name"
        elif os.path.splitext(source)[1].lower() != os.path.splitext(name)[1].lower():
            problem = "source and name have different file types"
        elif os.path.exists(target):
            problem = "a file with this name exists, not overwritten"
        else:
            shutil.copyfile(source, target)
            print("saved ", name)
            continue
        failed += 1
        print(f"FAILED {pair}: {problem}")
    return failed


def cmd_check(a):
    folder = os.path.dirname(os.path.abspath(a.sources))
    with open(a.sources, "rb") as f:
        raw = f.read()
    lines = raw.decode("utf-8-sig").replace("\r\n", "\n").split("\n")
    wanted = ("\ufeff" + "\r\n".join(lines)).encode("utf-8")
    problems, entries, listed = [], [], set()
    for n, line in enumerate(lines):
        names = re.findall(PICTURE, line, re.I)
        if names and line.startswith(names[0]):
            entries.append((names[0], n))
        if not re.match(r"\s*Link:|\s+https?:", line):
            listed.update(names)
    for i, (name, start) in enumerate(entries):
        end = entries[i + 1][1] if i + 1 < len(entries) else len(lines)
        block = "\n".join(lines[start:end])
        missing = [f for f in FIELDS if not re.search(rf"^\s+{f}:\s*\S", block, re.M)]
        if missing:
            problems.append(f"{name}: no {', '.join(missing)}")
        if not os.path.isfile(os.path.join(folder, name)):
            problems.append(f"{name}: entry without a picture")
    if a.prefix:
        for name in sorted(os.listdir(folder)):
            if name.startswith(a.prefix) and re.fullmatch(PICTURE, name, re.I) and name not in listed:
                problems.append(f"{name}: picture without an entry")
    if raw != wanted:
        if a.fix:
            with open(a.sources, "wb") as f:
                f.write(wanted)
            print("line endings and encoding set for Windows")
        else:
            problems.append("line endings or encoding are not Windows style (use --fix)")
    print("\n".join(problems) if problems else "OK", f"\n{len(entries)} entries")
    return len(problems)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("commons")
    c.add_argument("terms", nargs="+")
    c.add_argument("--limit", type=int, default=15)
    c = sub.add_parser("page")
    c.add_argument("urls", nargs="+")
    c.add_argument("--text", nargs="+", default=[])
    c.add_argument("--limit", type=int, default=30)
    c = sub.add_parser("fetch")
    c.add_argument("list")
    c.add_argument("outdir")
    c = sub.add_parser("sheet")
    c.add_argument("out")
    c.add_argument("files", nargs="+")
    c = sub.add_parser("crop")
    c.add_argument("input")
    c.add_argument("output")
    c.add_argument("box", nargs=4, type=int, metavar=("X0", "Y0", "X1", "Y1"))
    c = sub.add_parser("save")
    c.add_argument("folder")
    c.add_argument("pairs", nargs="+", metavar="SRC=NAME")
    c = sub.add_parser("check")
    c.add_argument("sources")
    c.add_argument("--prefix")
    c.add_argument("--fix", action="store_true")
    a = p.parse_args()
    sys.exit(1 if globals()["cmd_" + a.cmd](a) else 0)


if __name__ == "__main__":
    main()
