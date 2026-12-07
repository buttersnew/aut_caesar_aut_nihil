#!/usr/bin/env python3
"""Decode, encode and generate Warband face keys for heroes (lords, ladies, kings, companions).

A face key is 256 bits written as 64 hex digits, four 64-bit words from left to right:

    word 0: hair (bits 0-5, 0 = bald), beard (6-11, 0 = none; women: jewellery/eyelashes),
            face texture (12-17, index into the skin's face textures), hair color (24-29, 0-63),
            age (30-35, 0-63)
    word 1: morph sliders 0-20, 3 bits each (0-7), in the order of the skin's face key list
    word 2: morph sliders 21-41, 3 bits each
    word 3: unused

Hair, beard and face textures are indices into the lists of the troop's skin in module_skins.py.
The skin follows the troop flags: tf_male = man, tf_female = woman, tf_male_barbarian,
tf_male_black, tf_male_eastern, tf_male_north_african (see header_troops.py).

    python aux_functions/face_keys.py decode 0x000000000a110407586588b6d5b0b6da00000000000a985c0000000000000000
    python aux_functions/face_keys.py decode trp_kingdom_29_lord
    python aux_functions/face_keys.py skin man_barbarian
    python aux_functions/face_keys.py random --skin man --like culture_germanic --age 40 --count 3
    python aux_functions/face_keys.py random --skin woman --like culture_garamantian --age 10 --seed 7
    python aux_functions/face_keys.py encode --skin man --face manface_white2 --hair longshoulder \
        --beard beard_e --hair-color 20 --age 35 --morph chin_size=5 --morph nose_size=2
    python aux_functions/face_keys.py set 0x... --age 50 --beard 0

Paste the printed code as the troop's face key in module_troops.py (heroes use one key).
For strings (male_face_culture_*), drop the 0x.
"""
import argparse
import os
import random
import re
import sys
from collections import defaultdict

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
MS = os.path.join(ROOT, "module_system")

FIELDS = {  # name: (word, shift, bits)
    "hair": (0, 0, 6),
    "beard": (0, 6, 6),
    "face": (0, 12, 6),
    "hair_color": (0, 24, 6),
    "age": (0, 30, 6),
}
MORPH_BITS = 3
MORPHS_PER_WORD = 21


# ---------------------------------------------------------------- skins

def load_skins():
    """Import module_skins.py and return [{name, keys, hair, beard, faces}] in skin index order."""
    sys.path.insert(0, MS)
    cwd = os.getcwd()
    try:
        os.chdir(MS)
        import module_skins  # noqa: E402  (imports header_skins and IDs/ID_particle_systems)
    finally:
        os.chdir(cwd)
    skins = []
    for s in module_skins.skins:
        faces = [(f[0], f[3] if len(f) > 3 else []) for f in s[11]]
        skins.append(dict(
            name=s[0],
            keys=[k[4] for k in s[6]],
            key_ranges=[(k[2], k[3]) for k in s[6]],
            hair=["(none)"] + list(s[7]),
            beard=["(none)"] + list(s[8]),
            faces=faces,
            constraints=s[17] if len(s) > 17 else [],
        ))
    return skins


def find_skin(skins, name):
    for i, s in enumerate(skins):
        if s["name"] == name or str(i) == str(name):
            return i, s
    sys.exit(f"unknown skin '{name}'; skins: {', '.join(s['name'] for s in skins)}")


def key_slug(label):
    return re.sub(r"[^a-z0-9]+", "_", label.lower()).strip("_")


# ---------------------------------------------------------------- codec

def parse_code(text):
    t = text.strip().lower()
    if t.startswith("0x"):
        t = t[2:]
    if not re.fullmatch(r"[0-9a-f]{1,64}", t):
        sys.exit(f"not a face key: {text}")
    t = t.rjust(64, "0")
    return [int(t[i * 16:(i + 1) * 16], 16) for i in range(4)]


def format_code(words, prefix=True):
    return ("0x" if prefix else "") + "".join(f"{w:016x}" for w in words)


def get_field(words, name):
    w, shift, bits = FIELDS[name]
    return (words[w] >> shift) & ((1 << bits) - 1)


def set_field(words, name, value):
    w, shift, bits = FIELDS[name]
    if not 0 <= value < (1 << bits):
        sys.exit(f"{name} must be 0..{(1 << bits) - 1}, got {value}")
    mask = ((1 << bits) - 1) << shift
    words[w] = (words[w] & ~mask) | (value << shift)


def get_morph(words, i):
    w, j = (1, i) if i < MORPHS_PER_WORD else (2, i - MORPHS_PER_WORD)
    return (words[w] >> (MORPH_BITS * j)) & 7


def set_morph(words, i, value):
    if not 0 <= value <= 7:
        sys.exit(f"morph values are 0..7, got {value}")
    w, j = (1, i) if i < MORPHS_PER_WORD else (2, i - MORPHS_PER_WORD)
    mask = 7 << (MORPH_BITS * j)
    words[w] = (words[w] & ~mask) | (value << (MORPH_BITS * j))


def hair_rgb(face_colors, hair_color):
    """Interpolated hair color of a face texture's hair color list (as the face editor slider does)."""
    if not face_colors:
        return ""
    if len(face_colors) == 1:
        return f"#{face_colors[0] & 0xffffff:06x}"
    pos = hair_color / 63 * (len(face_colors) - 1)
    a, b = int(pos), min(int(pos) + 1, len(face_colors) - 1)
    t = pos - a
    ca, cb = face_colors[a] & 0xffffff, face_colors[b] & 0xffffff
    rgb = [round(((ca >> s) & 255) * (1 - t) + ((cb >> s) & 255) * t) for s in (16, 8, 0)]
    return "#%02x%02x%02x" % tuple(rgb)


def describe(words, skin):
    out = []
    h, b, f = get_field(words, "hair"), get_field(words, "beard"), get_field(words, "face")
    hc, age = get_field(words, "hair_color"), get_field(words, "age")
    name = lambda lst, i: lst[i] if i < len(lst) else f"?? index {i} (skin has {len(lst)})"
    face = skin["faces"][f] if f < len(skin["faces"]) else None
    out.append(f"skin        {skin['name']}")
    out.append(f"face        {f:2}  {face[0] if face else name([], f)}")
    out.append(f"hair        {h:2}  {name(skin['hair'], h)}")
    out.append(f"beard       {b:2}  {name(skin['beard'], b)}")
    out.append(f"hair color  {hc:2}  {hair_rgb(face[1], hc) if face else ''} (0 = first, 63 = last color of the face texture)")
    out.append(f"age         {age:2}  (0 = young, 63 = old; high values grey the hair)")
    out.append("morphs")
    for i, label in enumerate(skin["keys"]):
        out.append(f"  {i:2} {key_slug(label):<22} {get_morph(words, i)}")
    return "\n".join(out)


# ---------------------------------------------------------------- module data

def troop_codes():
    """{troop_id: (flags, faction, [face codes])} from module_troops.py (single-line headers)."""
    result, cur = {}, None
    with open(os.path.join(MS, "module_troops.py"), encoding="utf-8", errors="replace") as fh:
        for line in fh:
            m = re.match(r'^\["(\w+)", "[^"]*", "[^"]*", ([^,]+), [^,]+, [^,]+, (\w+)', line)
            if m:
                cur = m.group(1)
                result[cur] = (m.group(2), m.group(3), [])
            elif line.startswith("["):
                cur = None
            if cur:
                result[cur][2].extend(re.findall(r"0x[0-9a-fA-F]{64}", line))
    return result


def faction_cultures():
    """{faction_id: culture_id} from faction_set_slot ... slot_faction_culture."""
    out = {}
    with open(os.path.join(MS, "module_scripts.py"), encoding="utf-8", errors="replace") as fh:
        for line in fh:
            m = re.search(r'faction_set_slot, "(fac_\w+)", slot_faction_culture, "(fac_culture_\w+)"', line)
            if m and not line.lstrip().startswith("#"):
                out.setdefault(m.group(1), m.group(2))
    return out


SKIN_FLAGS = {"tf_female": "woman", "tf_male_barbarian": "man_barbarian", "tf_male_black": "man_black",
              "tf_male_eastern": "man_eastern", "tf_male_north_african": "man_north_african"}


def skin_of_flags(flags):
    for flag, skin in SKIN_FLAGS.items():
        if re.search(rf"\b{flag}\b", flags):
            return skin
    return "man"


def reference_faces(culture, skin_name, face_count=None):
    """Face texture and hair color pairs of existing heroes of a culture with the same skin.

    Face textures outside the skin (face_count) are skipped."""
    culture = culture if culture.startswith("fac_culture_") else "fac_culture_" + culture.replace("culture_", "")
    fc = faction_cultures()
    pairs = []
    for tid, (flags, faction, codes) in troop_codes().items():
        if "tf_hero" not in flags or not codes:
            continue
        fac_culture = faction if faction.startswith("fac_culture_") else fc.get(faction)
        if fac_culture != culture or skin_of_flags(flags) != skin_name:
            continue
        w = parse_code(codes[0])
        if face_count is not None and get_field(w, "face") >= face_count:
            continue
        pairs.append((get_field(w, "face"), get_field(w, "hair_color"), tid))
    return pairs


# ---------------------------------------------------------------- generator

def constraints_ok(words, skin):
    """Face key constraints of the skin, evaluated on slider positions 0..1."""
    for c in skin["constraints"]:
        limit, comp, terms = c[0], c[1], c[2:]
        total = sum(weight * get_morph(words, idx) / 7 for weight, idx in terms)
        if comp > 0 and not limit > total:
            return False
        if comp < 0 and not limit < total:
            return False
    return True


def random_face(skin, rng, age=None, face=None, hair_color=None, beard=None, hair=None, like=None):
    for _ in range(200):
        w = [0, 0, 0, 0]
        if like:
            f, hc, _src = rng.choice(like)
        else:
            f, hc = rng.randrange(len(skin["faces"])), rng.randrange(64)
        set_field(w, "face", face if face is not None else f)
        set_field(w, "hair_color", hair_color if hair_color is not None else min(63, max(0, hc + rng.randint(-6, 6))))
        set_field(w, "age", age if age is not None else rng.randint(0, 40))
        set_field(w, "hair", hair if hair is not None else rng.randrange(1, len(skin["hair"])))
        if beard is not None:
            set_field(w, "beard", beard)
        elif len(skin["beard"]) > 1:
            set_field(w, "beard", 0 if rng.random() < 0.15 else rng.randrange(1, len(skin["beard"])))
        for i in range(len(skin["keys"])):  # moderate values, extremes are rare (as in existing heroes)
            set_morph(w, i, rng.choices(range(8), weights=[1, 3, 6, 8, 8, 6, 3, 1])[0])
        if constraints_ok(w, skin):
            return w
    return w


def index_of(lst, value, what):
    if value is None:
        return None
    if str(value).isdigit():
        return int(value)
    for i, x in enumerate(lst):
        if x == value:
            return i
    sys.exit(f"unknown {what} '{value}'; choose from: {', '.join(lst)}")


def apply_args(words, skin, a):
    faces = [f[0] for f in skin["faces"]]
    for field, lst, what in (("face", faces, "face texture"), ("hair", skin["hair"], "hair"),
                             ("beard", skin["beard"], "beard")):
        v = index_of(lst, getattr(a, field), what)
        if v is not None:
            set_field(words, field, v)
    if a.hair_color is not None:
        set_field(words, "hair_color", a.hair_color)
    if a.age is not None:
        set_field(words, "age", a.age)
    slugs = [key_slug(k) for k in skin["keys"]]
    for m in a.morph or []:
        k, _, v = m.partition("=")
        i = int(k) if k.isdigit() else (slugs.index(k) if k in slugs else None)
        if i is None:
            sys.exit(f"unknown morph '{k}'; choose from: {', '.join(slugs)}")
        set_morph(words, i, int(v))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    d = sub.add_parser("decode", help="show the fields of a face key or of a troop's face key")
    d.add_argument("code", help="0x... face key or trp_<troop>")
    d.add_argument("--skin", help="skin name (default: from the troop flags, else man)")

    s = sub.add_parser("skin", help="list hair, beards, face textures and morph sliders of a skin")
    s.add_argument("name")
    sub.add_parser("check", help="list heroes whose face key uses a hair, beard or face texture their skin lacks")

    def common(p):
        p.add_argument("--skin", default="man", help="man, woman, man_barbarian, man_black, man_eastern, man_north_african")
        p.add_argument("--face", help="face texture name or index")
        p.add_argument("--hair", help="hair mesh name or index (0 = bald)")
        p.add_argument("--beard", help="beard mesh name or index (0 = none)")
        p.add_argument("--hair-color", type=int, help="0-63")
        p.add_argument("--age", type=int, help="0-63 (0 young, 63 old)")
        p.add_argument("--morph", action="append", help="slider=value (0-7), slider by name or index, repeatable")

    e = sub.add_parser("encode", help="build a face key from fields (unset morph sliders = 3, the middle)")
    common(e)
    st = sub.add_parser("set", help="change fields of an existing face key")
    st.add_argument("code")
    common(st)
    r = sub.add_parser("random", help="generate random face keys")
    common(r)
    r.add_argument("--like", help="culture (e.g. culture_germanic): sample face texture and hair color from its heroes")
    r.add_argument("--count", type=int, default=1)
    r.add_argument("--seed", type=int)
    r.add_argument("--describe", action="store_true", help="also print the decoded fields")
    a = ap.parse_args()

    skins = load_skins()

    if a.cmd == "skin":
        _, sk = find_skin(skins, a.name)
        print(f"skin {sk['name']}")
        print("face textures: " + ", ".join(f"{i}={f[0]}" for i, f in enumerate(sk["faces"])))
        print("hair:          " + ", ".join(f"{i}={x}" for i, x in enumerate(sk["hair"])))
        print("beard:         " + ", ".join(f"{i}={x}" for i, x in enumerate(sk["beard"])))
        print("morphs:        " + ", ".join(f"{i}={key_slug(k)}" for i, k in enumerate(sk["keys"])))
        return

    if a.cmd == "check":
        by_name = {x["name"]: x for x in skins}
        problems = 0
        for tid, (flags, _faction, codes) in troop_codes().items():
            if "tf_hero" not in flags or not codes:
                continue
            sk = by_name[skin_of_flags(flags)]
            w = parse_code(codes[0])
            for field, size in (("hair", len(sk["hair"])), ("beard", len(sk["beard"])), ("face", len(sk["faces"]))):
                v = get_field(w, field)
                if v >= size:
                    problems += 1
                    print(f"trp_{tid:<32} skin {sk['name']:<18} {field} {v} (skin has 0..{size - 1})")
        print(f"\n{problems} problems")
        sys.exit(1 if problems else 0)

    if a.cmd == "decode":
        code, skin_name = a.code, a.skin
        if code.startswith("trp_"):
            t = troop_codes().get(code[4:])
            if not t or not t[2]:
                sys.exit(f"{code}: no troop with a face key")
            skin_name = skin_name or skin_of_flags(t[0])
            for i, c in enumerate(t[2]):
                print(f"face key {i + 1}: {c}")
            code = t[2][0]
        _, sk = find_skin(skins, skin_name or "man")
        print(describe(parse_code(code), sk))
        return

    _, sk = find_skin(skins, a.skin)
    if a.cmd in ("encode", "set"):
        if a.cmd == "set":
            words = parse_code(a.code)
        else:
            words = [0, 0, 0, 0]
            for i in range(len(sk["keys"])):
                set_morph(words, i, 3)
        apply_args(words, sk, a)
        print(format_code(words))
        return

    rng = random.Random(a.seed)
    like = None
    if a.like:
        like = reference_faces(a.like, sk["name"], len(sk["faces"]))
        if not like:
            sys.exit(f"no heroes of {a.like} with skin {sk['name']} found; use --face/--hair-color instead")
        print(f"# sampling face textures/hair colors from {len(like)} heroes: "
              + ", ".join(sorted({x[2] for x in like})[:8]) + (" ..." if len(like) > 8 else ""), file=sys.stderr)
    faces = [f[0] for f in sk["faces"]]
    for _ in range(a.count):
        w = random_face(sk, rng, age=a.age, face=index_of(faces, a.face, "face texture"),
                        hair_color=a.hair_color, beard=index_of(sk["beard"], a.beard, "beard"),
                        hair=index_of(sk["hair"], a.hair, "hair"), like=like)
        if a.morph:
            apply_args(w, sk, argparse.Namespace(face=None, hair=None, beard=None, hair_color=None,
                                                 age=None, morph=a.morph))
        print(format_code(w))
        if a.describe:
            print(describe(w, sk) + "\n")


if __name__ == "__main__":
    main()
