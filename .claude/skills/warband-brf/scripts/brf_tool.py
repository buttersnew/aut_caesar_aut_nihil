#!/usr/bin/env python3
"""Read and edit Mount & Blade Warband BRF files (texture, shader and material chunks).

Format after Swyter's mab_brf_file.bt (github.com/Swyter/mab-tools). Every BRF is a list of chunks:
a length-prefixed tag ("rfver ", "texture", "shader", "material", "mesh", "body", "skeleton",
"skeleton_anim", "end") followed by its data. This tool parses every chunk type for reading and can
rewrite files that only contain rfver/texture/shader/material chunks. Files with meshes, collision
bodies or skeletons are read-only here; edit them with OpenBRF.

Every write first checks that the file re-encodes byte for byte (round trip), and re-reads the result.

    python brf_tool.py info  <file.brf>
    python brf_tool.py list  <file.brf> [--type texture|shader|material] [--grep REGEX]
    python brf_tool.py show  <file.brf> <name>
    python brf_tool.py find  <name|REGEX> [--dir <Resource folder>]
    python brf_tool.py add-texture  <file.brf> <name.dds>... [--like <existing.dds> | --flags 0x0]
    python brf_tool.py add-material <file.brf> <name>... --like <existing material>
                                    [--diffuse <tex>] [--shader <shader>] [--flags 0x300]
    python brf_tool.py remove <file.brf> <name>... [--type texture|shader|material]
    python brf_tool.py rename <file.brf> <old> <new> [--type ...]
    python brf_tool.py new    <file.brf>          (empty Warband BRF; then register it in module.ini)

Add --dry-run to any writing command to see the result without writing.
For add-material, the diffuse texture defaults to the material name (without .dds);
with several names, --diffuse may contain {name}.
"""
import argparse
import os
import re
import struct
import sys

WRITABLE = {"rfver ", "texture", "shader", "material", "end"}
TEX_FIELDS = ("diffuse_a", "diffuse_b", "bump", "environ", "specular")


# ---------------------------------------------------------------- reading

class Reader:
    def __init__(self, data, path):
        self.d, self.p, self.path = data, 0, path

    def need(self, n):
        if self.p + n > len(self.d):
            raise ValueError(f"{self.path}: unexpected end of file at byte {self.p}")

    def u32(self):
        self.need(4)
        v = struct.unpack_from("<I", self.d, self.p)[0]
        self.p += 4
        return v

    def i32(self):
        self.need(4)
        v = struct.unpack_from("<i", self.d, self.p)[0]
        self.p += 4
        return v

    def f32(self, n=1):
        self.need(4 * n)
        v = struct.unpack_from(f"<{n}f", self.d, self.p)
        self.p += 4 * n
        return v if n > 1 else v[0]

    def skip(self, n):
        self.need(n)
        self.p += n

    def tag(self):
        n = self.u32()
        self.need(n)
        s = self.d[self.p:self.p + n].decode("latin-1")
        self.p += n
        return s


def read_texture(r):
    return [dict(name=r.tag(), flags=r.u32()) for _ in range(r.u32())]


def read_shader(r):
    items = []
    for _ in range(r.u32()):
        s = dict(name=r.tag(), flags=r.u32(), unk=r.u32(), technique=r.tag())
        s["alts"] = [r.tag() for _ in range(r.u32())]
        s["entries"] = [(r.i32(), r.u32(), r.u32(), r.u32()) for _ in range(r.u32())]
        items.append(s)
    return items


def read_material(r):
    items = []
    for _ in range(r.u32()):
        m = dict(name=r.tag(), flags=r.u32(), shader=r.tag())
        for k in TEX_FIELDS:
            m[k] = r.tag()
        m["coeff"] = r.f32()
        m["spec"] = r.f32(3)
        items.append(m)
    return items


def skip_mesh(r):
    names = []
    for _ in range(r.u32()):
        names.append(r.tag())
        flags = r.u32()
        r.tag()  # material
        r.skip(12 * r.u32())  # positions
        for _ in range(r.u32()):  # bone influences
            r.u32()
            r.skip(8 * r.u32())
        for _ in range(r.u32()):  # vertex frames
            r.u32()
            r.skip(12 * r.u32())
            r.skip(12 * r.u32())
        n = r.u32()
        if not flags & 0x20000:
            vsize = 4 + 4 + 12 + 16
        elif flags & 0x10000:
            vsize = 4 + 4 + 12 + 13 + 8
        else:
            vsize = 4 + 4 + 12 + 8
        r.skip(vsize * n)
        r.skip(12 * r.i32())  # triangles
    return names


def skip_body_part(r):
    kind = r.tag()
    if kind == "composite":
        for _ in range(r.u32()):
            skip_body_part(r)
    elif kind == "sphere":
        r.skip(4 * 4 + 4)
    elif kind == "capsule":
        r.skip(4 * 7 + 4)
    elif kind == "face":
        r.skip(12 * r.u32() + 4)
    elif kind == "manifold":
        r.skip(12 * r.u32())
        for _ in range(r.u32()):
            r.skip(8)
            r.skip(4 * r.u32())
    else:
        raise ValueError(f"{r.path}: unknown body part '{kind}' at byte {r.p}")


def skip_body(r):
    names = []
    for _ in range(r.u32()):
        names.append(r.tag())
        skip_body_part(r)
    return names


def skip_skeleton(r):
    names = []
    for _ in range(r.u32()):
        names.append(r.tag())
        for _ in range(r.u32()):
            r.i32()
            r.tag()
            r.skip(4 + 9 * 4 + 12)
    return names


def skip_skeleton_anim(r):
    names = []
    for _ in range(r.u32()):
        names.append(r.tag())
        for _ in range(r.u32()):
            r.skip(20 * r.u32())
        r.skip(16 * r.u32())
    return names


def read_brf(path):
    """[(tag, data)]; data is a list of dicts for texture/shader/material, a list of names otherwise."""
    with open(path, "rb") as f:
        r = Reader(f.read(), path)
    sections = []
    while r.p < len(r.d):
        t = r.tag()
        if t == "end":
            sections.append((t, None))
            break
        reader = {"rfver ": lambda r: r.u32(), "texture": read_texture, "shader": read_shader,
                  "material": read_material, "mesh": skip_mesh, "body": skip_body,
                  "skeleton": skip_skeleton, "skeleton_anim": skip_skeleton_anim}.get(t)
        if not reader:
            raise ValueError(f"{path}: unknown chunk '{t}' at byte {r.p}")
        sections.append((t, reader(r)))
    if r.p != len(r.d):
        raise ValueError(f"{path}: {len(r.d) - r.p} bytes after the end chunk")
    return sections


# ---------------------------------------------------------------- writing

def w_u32(v):
    return struct.pack("<I", v)


def w_i32(v):
    return struct.pack("<i", v)


def w_tag(s):
    b = s.encode("latin-1")
    return w_u32(len(b)) + b


def encode(sections):
    out = bytearray()
    for t, data in sections:
        if t not in WRITABLE:
            raise ValueError(f"cannot write '{t}' chunks; use OpenBRF for this file")
        out += w_tag(t)
        if t == "end":
            break
        if t == "rfver ":
            out += w_u32(data)
        elif t == "texture":
            out += w_u32(len(data))
            for x in data:
                out += w_tag(x["name"]) + w_u32(x["flags"])
        elif t == "shader":
            out += w_u32(len(data))
            for s in data:
                out += w_tag(s["name"]) + w_u32(s["flags"]) + w_u32(s["unk"]) + w_tag(s["technique"])
                out += w_u32(len(s["alts"])) + b"".join(w_tag(a) for a in s["alts"])
                out += w_u32(len(s["entries"]))
                for m, c, a, f in s["entries"]:
                    out += w_i32(m) + w_u32(c) + w_u32(a) + w_u32(f)
        elif t == "material":
            out += w_u32(len(data))
            for m in data:
                out += w_tag(m["name"]) + w_u32(m["flags"]) + w_tag(m["shader"])
                out += b"".join(w_tag(m[k]) for k in TEX_FIELDS)
                out += struct.pack("<4f", m["coeff"], *m["spec"])
    return bytes(out)


def load_writable(path):
    sections = read_brf(path)
    bad = sorted({t for t, _ in sections if t not in WRITABLE})
    if bad:
        sys.exit(f"{path} contains {', '.join(bad)} chunks; this tool only rewrites texture/shader/material files. Use OpenBRF.")
    with open(path, "rb") as f:
        if encode(sections) != f.read():
            sys.exit(f"{path}: round trip is not byte-identical; refusing to write")
    return sections


def save(path, sections, dry_run):
    data = encode(sections)
    if dry_run:
        print(f"dry run: {path} would be {len(data)} bytes")
        return
    tmp = path + ".tmp"
    with open(tmp, "wb") as f:
        f.write(data)
    if encode(read_brf(tmp)) != data:
        os.remove(tmp)
        sys.exit("verification failed; nothing written")
    os.replace(tmp, path)
    print(f"written {path} ({len(data)} bytes)")


def chunk(sections, t, create=False):
    for tag, data in sections:
        if tag == t:
            return data
    if not create:
        return None
    data = []
    pos = next(i for i, (tag, _) in enumerate(sections) if tag == "end")
    sections.insert(pos, (t, data))
    return data


def items(sections, kind=None):
    for t, data in sections:
        if t in ("rfver ", "end") or (kind and t != kind):
            continue
        for x in data:
            yield t, (x["name"] if isinstance(x, dict) else x), x


# ---------------------------------------------------------------- commands

def fmt(t, x):
    if t == "texture":
        return f"texture   {x['name']}  flags=0x{x['flags']:x}"
    if t == "material":
        tex = ", ".join(f"{k}={x[k]}" for k in TEX_FIELDS if x[k] != "none")
        return (f"material  {x['name']}  shader={x['shader']} flags=0x{x['flags']:x} {tex} "
                f"coeff={x['coeff']:g} spec={tuple(round(v, 3) for v in x['spec'])}")
    if t == "shader":
        return f"shader    {x['name']}  technique={x['technique']} flags=0x{x['flags']:x} alts={x['alts']}"
    return f"{t:<9} {x}"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("info"); p.add_argument("file")
    p = sub.add_parser("list"); p.add_argument("file"); p.add_argument("--type"); p.add_argument("--grep")
    p = sub.add_parser("show"); p.add_argument("file"); p.add_argument("name")
    p = sub.add_parser("find"); p.add_argument("pattern"); p.add_argument("--dir", default=".")
    p = sub.add_parser("add-texture"); p.add_argument("file"); p.add_argument("names", nargs="+")
    p.add_argument("--like"); p.add_argument("--flags", type=lambda s: int(s, 0), default=0)
    p.add_argument("--dry-run", action="store_true")
    p = sub.add_parser("add-material"); p.add_argument("file"); p.add_argument("names", nargs="+")
    p.add_argument("--like", required=True); p.add_argument("--diffuse"); p.add_argument("--shader")
    p.add_argument("--flags", type=lambda s: int(s, 0)); p.add_argument("--dry-run", action="store_true")
    p = sub.add_parser("remove"); p.add_argument("file"); p.add_argument("names", nargs="+")
    p.add_argument("--type"); p.add_argument("--dry-run", action="store_true")
    p = sub.add_parser("rename"); p.add_argument("file"); p.add_argument("old"); p.add_argument("new")
    p.add_argument("--type"); p.add_argument("--dry-run", action="store_true")
    p = sub.add_parser("new"); p.add_argument("file")
    a = ap.parse_args()
    if a.cmd == "new":
        if os.path.exists(a.file):
            sys.exit(f"{a.file} already exists")
        with open(a.file, "wb") as f:
            f.write(encode([("rfver ", 1), ("end", None)]))
        print(f"created empty Warband BRF {a.file}; add it to module.ini (load_mod_resource = {os.path.splitext(os.path.basename(a.file))[0]})")
        return
    if getattr(a, "file", None) and not os.path.isfile(a.file):
        sys.exit(f"no such file: {a.file}")

    if a.cmd == "info":
        secs = read_brf(a.file)
        for t, data in secs:
            if t not in ("rfver ", "end"):
                print(f"{t:<14} {len(data)}")
        print("writable with this tool:", all(t in WRITABLE for t, _ in secs))
    elif a.cmd == "list":
        rx = re.compile(a.grep, re.I) if a.grep else None
        for t, name, x in items(read_brf(a.file), a.type):
            if not rx or rx.search(name):
                print(fmt(t, x))
    elif a.cmd == "show":
        found = [(t, x) for t, name, x in items(read_brf(a.file)) if name.lower() == a.name.lower()]
        for t, x in found:
            print(fmt(t, x))
        if not found:
            sys.exit(f"{a.name} not found in {a.file}")
    elif a.cmd == "find":
        rx = re.compile(a.pattern, re.I)
        for fn in sorted(os.listdir(a.dir)):
            if not fn.lower().endswith(".brf"):
                continue
            try:
                secs = read_brf(os.path.join(a.dir, fn))
            except ValueError as e:
                print(f"WARNING {e}", file=sys.stderr)
                continue
            for t, name, x in items(secs):
                if rx.fullmatch(name) or rx.search(name):
                    print(f"{fn:<32} {fmt(t, x)}")
    else:
        secs = load_writable(a.file)
        if a.cmd == "add-texture":
            tex = chunk(secs, "texture", create=True)
            flags = a.flags
            if a.like:
                like = next((x for x in tex if x["name"].lower() == a.like.lower()), None)
                if not like:
                    sys.exit(f"texture {a.like} not in {a.file}")
                flags = like["flags"]
            for n in a.names:
                n = n if n.lower().endswith(".dds") else n + ".dds"
                if any(x["name"].lower() == n.lower() for x in tex):
                    sys.exit(f"texture {n} already exists")
                tex.append(dict(name=n, flags=flags))
                print(f"+ texture {n} flags=0x{flags:x}")
        elif a.cmd == "add-material":
            mats = chunk(secs, "material", create=True)
            like = next((x for x in mats if x["name"].lower() == a.like.lower()), None)
            if not like:
                sys.exit(f"material {a.like} not in {a.file} (templates must be in the same file; use find)")
            for n in a.names:
                if any(x["name"].lower() == n.lower() for x in mats):
                    sys.exit(f"material {n} already exists")
                m = dict(like, name=n, diffuse_a=(a.diffuse or "{name}").format(name=n))
                if a.shader:
                    m["shader"] = a.shader
                if a.flags is not None:
                    m["flags"] = a.flags
                mats.append(m)
                print("+ " + fmt("material", m))
        elif a.cmd == "remove":
            for n in a.names:
                hit = False
                for t, data in secs:
                    if t in ("texture", "shader", "material") and (not a.type or a.type == t):
                        before = len(data)
                        data[:] = [x for x in data if x["name"].lower() != n.lower()]
                        hit |= len(data) != before
                if not hit:
                    sys.exit(f"{n} not found")
                print(f"- {n}")
        elif a.cmd == "rename":
            hit = False
            for t, data in secs:
                if t in ("texture", "shader", "material") and (not a.type or a.type == t):
                    for x in data:
                        if x["name"].lower() == a.old.lower():
                            x["name"], hit = a.new, True
            if not hit:
                sys.exit(f"{a.old} not found")
            print(f"{a.old} -> {a.new} (references to it, e.g. a material's diffuse texture, are not changed)")
        save(a.file, secs, a.dry_run)


if __name__ == "__main__":
    main()
