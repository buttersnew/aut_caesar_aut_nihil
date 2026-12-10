#!/usr/bin/env python3
"""Inventory and consistency check for factions and cultures in Aut Caesar Aut Nihil.

Reads module_system/module_*.py as text (never imports or writes anything).

    python faction_inventory.py                 # overview: cultures, kingdoms, minor and bandit factions, capacity
    python faction_inventory.py centers [FAC]   # every town/castle/village with owner, culture, bound center, position
    python faction_inventory.py scenes          # town/castle scene families and village scenes, with .sco status
    python faction_inventory.py --check         # structural errors + coverage warnings
    python faction_inventory.py --check --culture berber --kingdom 28
                                                # also treat missing branches of this culture/kingdom as errors

Exit code of --check: 1 if any error, else 0. Warnings never fail.
"""
import argparse
import os
import re
import sys
from collections import OrderedDict, defaultdict

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
MS = os.path.join(ROOT, "module_system")
SCENE_OBJ = os.path.join(ROOT, "Aut_Caesar_Aut_Nihil", "SceneObj")

ENTRY_PAREN = re.compile(r'^\s*\("(\w+)",')
ENTRY_BRACKET = re.compile(r'^\["(\w+)",')
TOP_ENTRY = re.compile(r'^\("(\w+)"')


def read(name):
    with open(os.path.join(MS, name), encoding="utf-8", errors="replace") as f:
        return f.read().splitlines()


def entry_ids(lines, pattern=ENTRY_PAREN):
    """Ordered list of (id, line_number) of top-level list entries."""
    out = []
    for i, line in enumerate(lines, 1):
        m = pattern.match(line)
        if m:
            out.append((m.group(1), i))
    return out


def bodies(*files):
    """{entry_name: [lines]} for column-0 entries ("name", ...) of scripts/presentations."""
    result = {}
    for name in files:
        lines = read(name)
        current = None
        for i, line in enumerate(lines, 1):
            m = TOP_ENTRY.match(line)
            if m:
                current = m.group(1)
                result[current] = [(name, i, line)]
            elif current:
                result[current].append((name, i, line))
    return result


def contiguous_run(ids, start, pattern):
    """Count consecutive ids from `start` that match regex `pattern`."""
    names = [x[0] for x in ids]
    if start not in names:
        return 0, []
    i = names.index(start)
    run = []
    while i < len(names) and re.fullmatch(pattern, names[i]):
        run.append(names[i])
        i += 1
    return len(run), run


def constants():
    """name -> raw value string for simple top-level assignments in module_constants.py."""
    out = {}
    for line in read("module_constants.py"):
        m = re.match(r'^(\w+)\s*=\s*([^#]+?)\s*(#.*)?$', line)
        if m:
            out[m.group(1)] = m.group(2)
    return out


def const_int(c, name, depth=0):
    v = c.get(name)
    if v is None or depth > 5:
        return None
    try:
        return int(v, 0)
    except ValueError:
        m = re.fullmatch(r'(\w+)\s*([+-])\s*(\d+)', v)
        if m:
            base = const_int(c, m.group(1), depth + 1)
            if base is not None:
                return base + int(m.group(3)) * (1 if m.group(2) == "+" else -1)
        if re.fullmatch(r'\w+', v):
            return const_int(c, v, depth + 1)
    return None


# ---------------------------------------------------------------- model

class Model:
    def __init__(self):
        self.c = constants()
        self._factions()
        self._troops()
        self.scripts = bodies("module_scripts.py", "module_scripts_hardcoded.py", "module_scripts_dplmc.py")
        self.presentations = bodies("module_presentations.py")
        self._parties()
        self._game_start()
        self._faction_slots()

    # factions -------------------------------------------------------
    def _factions(self):
        lines = read("module_factions.py")
        entries, cur = [], None
        in_list = False
        for i, line in enumerate(lines, 1):
            if line.startswith("factions = ["):
                in_list = True
                continue
            if not in_list:
                continue
            if line.startswith("]"):
                break
            if line.startswith('("'):
                cur = [i, line]
                entries.append(cur)
            elif cur and line.strip() and not line.lstrip().startswith("#"):
                cur[1] += " " + line.strip()
        self.factions = OrderedDict()
        for line_no, text in entries:
            m = re.match(r'\("(\w+)", "([^"]*)"', text)
            fid = m.group(1)
            rel_part = text.split("[", 1)[1].split("]", 1)[0] if "[" in text else ""
            rels = {a: float(b) for a, b in re.findall(r'\("(\w+)",\s*(-?[\d.]+)\)', rel_part)}
            color = re.search(r'(0x[0-9A-Fa-f]+)\s*\)', text)
            self.factions[fid] = dict(name=m.group(2), line=line_no, rels=rels,
                                      color=color.group(1) if color else "")
        order = list(self.factions)

        def span(a, b):
            return order[order.index(a):order.index(b)]
        self.cultures = span("culture_dacian", "player_faction")
        self.kingdoms = span("kingdom_1", "kingdoms_end")
        self.bandits = span(order[order.index("kingdoms_end") + 1], "nasamones")
        self.minors = span("nasamones", "minor_kingdoms_end")
        # effective relation (compiler mirrors relations)
        self.rel = defaultdict(dict)
        for a, d in self.factions.items():
            for b, v in d["rels"].items():
                self.rel[a][b] = v
                self.rel[b].setdefault(a, v)

    def culture_number(self, culture):
        """Numbered id used in culture_N_* strings and templates."""
        off = self.cultures.index(culture)
        return {0: "1", 1: "2", 2: "2_1"}.get(off, str(off))

    # troops -----------------------------------------------------------
    def _troops(self):
        lines = read("module_troops.py")
        self.troops = []  # (id, line, name, faction, flags)
        pat = re.compile(r'^\["(\w+)", "([^"]*)", "([^"]*)", ([^,]+), [^,]+, [^,]+, (\w+)')
        for i, line in enumerate(lines, 1):
            m = ENTRY_BRACKET.match(line)
            if not m:
                continue
            f = pat.match(line)
            self.troops.append((m.group(1), i, f.group(3) if f else "", f.group(5) if f else "", f.group(4) if f else ""))
        self.troop_index = {t[0]: n for n, t in enumerate(self.troops)}

    def troop_range(self, begin_const, end_const):
        def resolve(name):
            raw = self.c.get(name, "")
            for _ in range(5):  # follow aliases such as lords_end = kingdom_ladies_begin
                if raw.startswith('"') or raw not in self.c:
                    break
                raw = self.c[raw]
            return raw.strip('"').replace("trp_", "")
        b, e = resolve(begin_const), resolve(end_const)
        if b not in self.troop_index or e not in self.troop_index:
            return []
        return self.troops[self.troop_index[b]:self.troop_index[e]]

    # parties ----------------------------------------------------------
    def _parties(self):
        lines = read("module_parties.py")
        self.parties = OrderedDict()
        pat = re.compile(r'^\s*\("(\w+)", "([^"]*)", ([^,]+), [^,]+, [^,]+, (\w+), [^,]+, [^,]+, [^,]+, \(([-\d.]+),\s*([-\d.]+)\)')
        for i, line in enumerate(lines, 1):
            m = ENTRY_PAREN.match(line)
            if not m:
                continue
            p = pat.match(line)
            self.parties[m.group(1)] = dict(
                line=i, name=p.group(2) if p else "", flags=p.group(3) if p else "",
                faction=p.group(4) if p else "", pos=(p.group(5), p.group(6)) if p else None)
        ids = list(self.parties)
        self.towns = [x for x in ids[ids.index("town_1"):ids.index("castle_1")]]
        self.castles = [x for x in ids[ids.index("castle_1"):ids.index("village_1")]]
        self.villages = [x for x in ids[ids.index("village_1"):ids.index("salt_mine")]]
        mt_b = self.c.get("minor_towns_begin", '"p_baquates_town_1"').strip('"')[2:]
        mt_e = self.c.get("minor_towns_end", '"p_hanging_gardens"').strip('"')[2:]
        self.minor_towns = ids[ids.index(mt_b):ids.index(mt_e)] if mt_b in ids and mt_e in ids else []

    # game start ---------------------------------------------------------
    def _game_start(self):
        gs = self.scripts.get("game_start", [])
        self.owner, self.bound, self.culture_override, self.capital = {}, {}, {}, {}
        self.home = {}
        for _, _, line in gs:
            m = re.search(r'script_give_center_to_faction_aux", "p_(\w+)", "fac_(\w+)"', line)
            if m and not line.lstrip().startswith("#"):
                self.owner[m.group(1)] = m.group(2)
            m = re.search(r'script_give_village_to_center", "p_(\w+)", "p_(\w+)"', line)
            if m and not line.lstrip().startswith("#"):
                self.bound[m.group(1)] = m.group(2)
            m = re.search(r'party_set_slot, "p_(\w+)", slot_center_culture, "fac_(\w+)"', line)
            if m and not line.lstrip().startswith("#"):
                self.culture_override[m.group(1)] = m.group(2)
            m = re.search(r'script_give_center_to_lord2", "p_(\w+)", "trp_(\w+)"', line)
            if m and not line.lstrip().startswith("#"):
                self.capital.setdefault(m.group(2), m.group(1))
            m = re.search(r'troop_set_slot, "trp_(\w+)", slot_troop_home, "p_(\w+)"', line)
            if m and not line.lstrip().startswith("#"):
                self.home[m.group(1)] = m.group(2)
        for _, _, line in self.scripts.get("init_desert_cities", []):
            m = re.search(r'party_set_slot, "p_(\w+)", slot_center_culture, "fac_(\w+)"', line)
            if m:
                self.culture_override[m.group(1)] = m.group(2)
        self.adjective_set = set()
        for _, _, line in gs:
            m = re.search(r'faction_set_slot, "fac_(\w+)", slot_faction_adjective', line)
            if m and not line.lstrip().startswith("#"):
                self.adjective_set.add(m.group(1))

    def center_owner(self, center):
        if center in self.owner:
            return self.owner[center]
        if center in self.bound:
            return self.owner.get(self.bound[center], "")
        if center in self.minor_towns:
            return self.parties[center]["faction"].replace("fac_", "")
        return ""

    def center_culture(self, center):
        if center in self.culture_override:
            return self.culture_override[center]
        return self.faction_culture.get(self.center_owner(center), "")

    # faction slots ------------------------------------------------------
    def _faction_slots(self):
        self.fslots = defaultdict(dict)
        for name in ("initialize_factions", "init_desert_cities", "initialize_faction_troop_types"):
            for _, _, line in self.scripts.get(name, []):
                if line.lstrip().startswith("#"):
                    continue
                m = re.search(r'faction_set_slot, "fac_(\w+)", (slot_faction_\w+), "?(\w+)"?', line)
                if m:
                    self.fslots[m.group(1)][m.group(2)] = m.group(3)
        self.faction_culture = {f: s.get("slot_faction_culture", "").replace("fac_", "")
                                for f, s in self.fslots.items() if "slot_faction_culture" in s}


# ---------------------------------------------------------------- reports

def culture_branches(model, script, culture):
    body = model.scripts.get(script, [])
    return any(f'"fac_{culture}"' in line and not line.lstrip().startswith("#") for _, _, line in body)


def scene_branches(model):
    """{(kind, culture): scene} from culture branches in game_set_scenes_for_towns."""
    body = model.scripts.get("game_set_scenes_for_towns", [])
    out = {}
    cultures, kind = [], None
    for _, _, line in body:
        s = line.strip()
        if s.startswith("(else_try)") or s.startswith("(try_end)") or s.startswith("(try_for_range"):
            cultures, kind = [], None
            continue
        m = re.search(r'party_slot_eq, ":(\w+)_no", slot_center_culture, "fac_(\w+)"', s)
        if m and not s.startswith("#"):
            kind = m.group(1)
            cultures.append(m.group(2))
            continue
        m = re.search(r'party_set_slot, ":(\w+)_no", slot_town_center, "?(:?\w+)"?', s)
        if m and cultures and not s.startswith("#"):
            for c in cultures:
                scene = m.group(2).replace("scn_", "")
                out.setdefault((m.group(1), c), "random range" if scene.startswith(":") else scene)
    return out


def print_overview(m):
    sb = scene_branches(m)
    print("CULTURES (offset, numbered id, kingdoms, town / castle / village scene)")
    users = defaultdict(list)
    for f, c in m.faction_culture.items():
        users[c].append(f)
    for off, c in enumerate(m.cultures):
        ks = ", ".join(sorted(users.get(c, []), key=lambda x: (len(x), x)))
        print(f"  {off:2} culture_{m.culture_number(c):<4} {c:<22} {m.factions[c]['name']:<12} "
              f"town={sb.get(('town', c), '-')} castle={sb.get(('castle', c), '-')} "
              f"village={sb.get(('village', c), '-')}")
        if ks:
            print(f"       used by: {ks}")
    print()
    kings = m.troop_range("kings_begin", "lords_begin")
    lords = m.troop_range("lords_begin", "lords_end")
    ladies = m.troop_range("kingdom_ladies_begin", "kingdom_ladies_end")
    count = lambda lst, f: sum(1 for t in lst if t[3] == "fac_" + f)
    print("KINGDOMS (culture, leader, lords, ladies, towns/castles/villages, capital)")
    for k in m.kingdoms:
        leader = m.fslots[k].get("slot_faction_leader", "-").replace("trp_", "")
        t = sum(1 for x in m.towns if m.owner.get(x) == k)
        c = sum(1 for x in m.castles if m.owner.get(x) == k)
        v = sum(1 for x in m.villages if m.center_owner(x) == k)
        cap = m.capital.get(leader, "-")
        cap_name = m.parties[cap]["name"] if cap in m.parties else ""
        print(f"  {k:<11} {m.factions[k]['name']:<34} {m.faction_culture.get(k, '-'):<20} "
              f"leader={leader:<20} lords={count(lords, k):<3} ladies={count(ladies, k):<3} "
              f"{t}/{c}/{v} capital={cap} {cap_name}")
    print()
    print("MINOR FACTIONS (culture, town)")
    for f in m.minors:
        towns = [x for x in m.minor_towns if m.parties[x]["faction"] == "fac_" + f]
        print(f"  {f:<12} {m.factions[f]['name']:<16} {m.faction_culture.get(f, '-'):<20} {', '.join(towns)}")
    print()
    print("BANDIT / REBEL FACTIONS (culture)")
    for f in m.bandits:
        print(f"  {f:<18} {m.factions[f]['name']:<20} {m.faction_culture.get(f, '-')}")
    print()
    print(f"CENTERS: {len(m.towns)} towns, {len(m.castles)} castles, {len(m.villages)} villages, "
          f"{len(m.minor_towns)} minor towns")
    nxt = lambda lst: max(int(x.rsplit("_", 1)[1]) for x in lst if re.fullmatch(r"[a-z]+_\d+", x)) + 1
    print(f"  next ids: town_{nxt(m.towns)}, castle_{nxt(m.castles)}, village_{nxt(m.villages)} "
          f"(numbering gaps are harmless; ranges use the first and last entry)")
    print(f"  next culture: culture_{len(m.cultures)} (offset {len(m.cultures)}), "
          f"next kingdom: kingdom_{len(m.kingdoms) + 1}")
    print()
    for line in capacity_lines(m):
        print("CAPACITY " + line[1])


def capacity_lines(m):
    """[(ok, text)] for per-faction slot ranges and the kingdom selection screen."""
    out = []
    # The slot is begin + absolute faction id, so every range must be wider than the whole faction list.
    n = len(m.factions)
    names = ["slot_faction_truce_days_with_factions_begin", "slot_faction_provocation_days_with_factions_begin",
             "slot_faction_war_damage_inflicted_on_factions_begin", "slot_faction_sum_advice_about_factions_begin",
             "slot_faction_neighbors_begin", "slot_faction_neighbors_end"]
    vals = [const_int(m.c, x) for x in names]
    for a, b, va, vb in zip(names, names[1:], vals, vals[1:]):
        if va is None or vb is None:
            continue
        out.append((n <= vb - va, f"{a}: {vb - va} slots for {n} factions (indexed by absolute faction id)"))
    others = sorted(v for k, v in m.c.items() if k.startswith("slot_faction_") and isinstance(v, int)
                    and k not in names and k != "faction_slots_end")
    if vals[0] is not None and vals[-1] is not None:
        clash = [v for v in others if vals[0] <= v < vals[-1]]
        out.append((not clash, f"diplomacy slot ranges {vals[0]}..{vals[-1]} overlap other faction slots: {clash}"
                    if clash else f"diplomacy slot ranges {vals[0]}..{vals[-1]} overlap no other faction slot"))
    body = m.presentations.get("select_kingdom", [])
    limits = set()
    for _, _, line in body:
        x = re.search(r'try_for_range, ":slot", 1, (\d+)\)', line) or re.search(r'assign, ":end", (\d+)\)', line)
        if x:
            limits.add(int(x.group(1)))
    for lim in sorted(limits):
        out.append((lim > len(m.kingdoms), f"select_kingdom loop limit {lim} for {len(m.kingdoms)} kingdoms (needs > count)"))
    return out


def print_centers(m, fac):
    rows = []
    for kind, lst in (("town", m.towns), ("castle", m.castles), ("village", m.villages), ("minor", m.minor_towns)):
        for c in lst:
            owner = m.center_owner(c)
            if fac and fac not in (owner, m.center_culture(c), "culture_" + fac, "kingdom_" + fac) \
                    and owner != fac and m.center_culture(c) != fac:
                continue
            p = m.parties[c]
            pos = f"({p['pos'][0]}, {p['pos'][1]})" if p["pos"] else ""
            rows.append(f"  {c:<14} {p['name']:<26} owner={owner:<14} culture={m.center_culture(c):<22} "
                        f"bound={m.bound.get(c, ''):<10} {pos}  module_parties.py:{p['line']}")
    print("\n".join(rows) if rows else "no centers match")


def print_scenes(m):
    ids = [x[0] for x in entry_ids(read("module_scenes.py"))]
    have = set(ids)
    sco = set(os.listdir(SCENE_OBJ)) if os.path.isdir(SCENE_OBJ) else set()

    def sco_ok(s):
        return "scn_%s.sco" % s in sco
    print("TOWN SCENE FAMILIES (prefix: parts present, parts with .sco)")
    parts = ["center", "castle", "prison", "walls", "tavern", "store", "arena"]
    for s in ids:
        if s.endswith("_center") and (s[:-7] + "_tavern" in have or s[:-7] + "_walls" in have):
            p = s[:-7]
            present = [x for x in parts if f"{p}_{x}" in have]
            print(f"  {p:<28} {len(present)}/7 {len([x for x in present if sco_ok(f'{p}_{x}')])}/7 .sco"
                  + ("" if len(present) == 7 else "  missing: " + ", ".join(x for x in parts if x not in present)))
    print("CASTLE SCENE FAMILIES (prefix: exterior/interior/prison present)")
    for s in ids:
        if s.endswith("_exterior"):
            p = s[:-9]
            present = [x for x in ("exterior", "interior", "prison") if f"{p}_{x}" in have]
            print(f"  {p:<28} {'/'.join(present)}  .sco: {sum(sco_ok(f'{p}_{x}') for x in present)}/{len(present)}")
    print("VILLAGE SCENES")
    vs = [s for s in ids if s.startswith("village_")]
    print("  " + ", ".join(vs))
    print()
    print("CULTURE SCENE BRANCHES (game_set_scenes_for_towns; towns and castles have no fallback)")
    sb = scene_branches(m)
    for c in m.cultures:
        print(f"  {c:<22} town={sb.get(('town', c), 'NONE'):<22} castle={sb.get(('castle', c), 'NONE'):<26} "
              f"village={sb.get(('village', c), 'roman fallback')}")


# ---------------------------------------------------------------- checks

CULTURE_SLOTS = [
    "slot_faction_tier_1_troop", "slot_faction_tier_2_troop", "slot_faction_tier_3_troop",
    "slot_faction_tier_4_troop", "slot_faction_tier_5_troop", "slot_faction_deserter_troop",
    "slot_faction_guard_troop", "slot_faction_messenger_troop", "slot_faction_prison_guard_troop",
    "slot_faction_castle_guard_troop", "slot_faction_reinforcements_a", "slot_faction_reinforcements_b",
    "slot_faction_reinforcements_c", "slot_faction_town_walker_male_troop", "slot_faction_town_walker_female_troop",
    "slot_faction_village_walker_male_troop", "slot_faction_village_walker_female_troop",
    "slot_faction_town_spy_male_troop", "slot_faction_town_spy_female_troop",
]

CULTURE_SCRIPTS = [  # scripts with one branch per culture (required for a new culture)
    "get_improvement_details", "get_improvement_picture", "mcc_generate_skill_set",
    "get_character_name_for_troop", "add_item_depending_on_culture", "add_lady_items",
    "get_party_full_culture_string", "get_peasant_warrior_for_culture", "get_default_formation",
    "deity_compatibility_with_culture", "get_culture_with_faction_for_music", "set_icon_for_walled_center",
    "update_party_icon", "process_village_raids", "dplmc_appoint_chamberlain", "dplmc_appoint_chancellor",
    "dplmc_appoint_constable",
]


def run_checks(m, focus_cultures, focus_kingdoms):
    errors, warnings = [], []
    E, W = errors.append, warnings.append
    strings = entry_ids(read("module_strings.py"))
    meshes = entry_ids(read("module_meshes.py"))
    templates = entry_ids(read("module_party_templates.py"))
    nk, nc, nm = len(m.kingdoms), len(m.cultures), len(m.minors)

    # kingdom ids contiguous
    for i, k in enumerate(m.kingdoms, 1):
        if k != f"kingdom_{i}":
            E(f"module_factions.py: kingdom #{i} is '{k}', expected kingdom_{i} (offset lists assume this order)")
            break

    # offset-indexed lists ------------------------------------------------
    def expect(label, got, want, where):
        if got != want:
            E(f"{where}: {label} has {got} entries, expected {want} (selected by offset; must match faction order)")
    expect("kingdom_N_adjective", contiguous_run(strings, "kingdom_1_adjective", r"kingdom_\d+_adjective")[0], nk,
           "module_strings.py")
    expect("kingdom_N_description", contiguous_run(strings, "kingdom_1_description", r"kingdom_\d+_description")[0],
           nk, "module_strings.py")
    names = [x[0] for x in meshes]
    if "pic_recruits" in names and names[names.index("pic_recruits") + 1] != "pic_arms_swadian":
        E("module_meshes.py: pic_arms_swadian must directly follow pic_recruits (mesh_pic_recruits + faction offset)")
    expect("kingdom arms meshes (from pic_arms_swadian)",
           contiguous_run(meshes, "pic_arms_swadian", r"pic_\w*arms\w*")[0], nk, "module_meshes.py")
    # minor arms: mesh_pic_arms_<first> + (faction - minor_kingdoms_begin) in module_tableau_materials.py
    base = None
    for line in read("module_tableau_materials.py"):
        x = re.search(r'store_add, ":banner_mesh", "mesh_(pic_arms_\w+)", ":faction_no"', line)
        if x:
            base = x.group(1)
    if base:
        _, run = contiguous_run(meshes, base, r"pic_arms_\w+")
        want = [f"pic_arms_{f}" for f in m.minors]
        if run[:nm] != want:
            E(f"module_meshes.py: minor arms meshes from {base} are {run[:nm]}, expected {want} "
              f"(mesh_{base} + minor faction offset; mesh names follow the faction ids)")
    expect("minor_faction_description_*",
           contiguous_run(strings, "minor_faction_description_nasamones", r"minor_faction_description_\w+")[0], nm,
           "module_strings.py")
    for first, pat in (("culture_1_title_male", r"culture_[\d_]+_title_male"),
                       ("culture_1_title_male_leader", r"culture_[\d_]+_title_male_leader"),
                       ("culture_1_title_female", r"culture_[\d_]+_title_female"),
                       ("culture_1_title_female_leader", r"culture_[\d_]+_title_female_leader"),
                       ("culture_1_rized", r"culture_[\d_]+_rized"),
                       ("culture_dacian", r"culture_[a-z][a-z_]*"),
                       ("male_face_culture_dacian", r"male_face_culture_\w+"),
                       ("female_face_culture_dacian", r"female_face_culture_\w+")):
        n, run = contiguous_run(strings, first, pat)
        expect(first.replace("1", "N").replace("dacian", "<culture>"), n, nc, "module_strings.py")
        nums = [re.match(r"culture_(\d+(?:_\d+)?)_", x) for x in run]
        want = [m.culture_number(c) for c in m.cultures]
        got = [x.group(1) for x in nums if x]
        if got and got[:len(want)] != want[:len(got)]:
            E(f"module_strings.py: {first} block order {got} != culture order {want}")
    # pt_culture_1_town_watch + culture offset; extra watches (culture_4_1) may follow after the last culture
    _, run = contiguous_run(templates, "culture_1_town_watch", r"culture_[\d_]+_town_watch")
    want = [f"culture_{m.culture_number(c)}_town_watch" for c in m.cultures]
    if run[:nc] != want:
        E(f"module_party_templates.py: culture_N_town_watch templates {run[:nc]} must start with one per culture "
          f"in culture order {want} (pt_culture_1_town_watch + culture offset)")
    # cohort templates vs strings (str_mercenary_guard + (pt - pt_mercenary_guard))
    tn, sn = [x[0] for x in templates], [x[0] for x in strings]
    if "mercenary_guard" in tn and "steppe_bandit_lair" in tn and "mercenary_guard" in sn:
        tl = tn[tn.index("mercenary_guard"):tn.index("steppe_bandit_lair")]
        sl = sn[sn.index("mercenary_guard"):sn.index("mercenary_guard") + len(tl)]
        norm = lambda s: s.replace("mercenary_", "")
        bad = [(t, s) for t, s in zip(tl, sl) if norm(t) != norm(s)]
        if bad:
            E(f"module_strings.py: cohort name strings out of line with party templates "
              f"(pt_mercenary_guard..pt_steppe_bandit_lair), first mismatch template {bad[0][0]} -> string {bad[0][1]} "
              f"({len(bad)} mismatches)")

    # per-center troops ---------------------------------------------------
    tids = [(t[0], t[1]) for t in m.troops]
    nt, ncs, nv = len(m.towns), len(m.castles), len(m.villages)
    for role in ("mayor", "tavernkeeper", "weaponsmith", "armorer", "merchant", "horse_merchant",
                 "master_craftsman", "arena_master"):
        n = contiguous_run(tids, f"town_1_{role}", rf"town_\d+_{role}")[0]
        if n != nt:
            E(f"module_troops.py: {n} town_N_{role} troops for {nt} towns (selected by town offset)")
    n = contiguous_run(tids, "town_1_seneschal", r"(town|castle)_\d+_seneschal")[0]
    if n != nt + ncs:
        E(f"module_troops.py: {n} seneschals for {nt + ncs} walled centers (selected by walled-center offset)")
    n = contiguous_run(tids, "village_1_elder", r"village_\d+_elder")[0]
    if n != nv:
        E(f"module_troops.py: {n} village elders for {nv} villages")
    n = contiguous_run(tids, "town_1_slave_trader", r"(town|castle)_\d+_slave_trader")[0]
    if n != nt + ncs:
        E(f"module_troops.py: {n} slave traders for {nt + ncs} walled centers (get_slave_merchant_troop uses the "
          f"walled-center offset; towns first, then castles)")

    # center blocks -------------------------------------------------------
    for kind, lst in (("town", m.towns), ("castle", m.castles), ("village", m.villages)):
        for c in lst:
            if not re.fullmatch(rf"{kind}_\d+", c):
                E(f"module_parties.py:{m.parties[c]['line']}: '{c}' sits inside the {kind} block "
                  f"({kind}s_begin..{kind}s_end); only {kind}_N entries belong there")
        for c in lst:
            if m.parties[c]["faction"] not in ("fac_neutral", ""):
                W(f"module_parties.py:{m.parties[c]['line']}: {c} declared with {m.parties[c]['faction']}; "
                  f"centers are declared fac_neutral and given away in game_start")
    for v in m.villages:
        if v not in m.bound:
            E(f"module_scripts_hardcoded.py game_start: {v} is never bound with give_village_to_center")
    for c in m.towns + m.castles:
        if c not in m.owner:
            W(f"module_scripts_hardcoded.py game_start: {c} has no give_center_to_faction_aux")

    # capacity ------------------------------------------------------------
    for ok, text in capacity_lines(m):
        if not ok:
            E("capacity: " + text)

    # cultures --------------------------------------------------------------
    sb = scene_branches(m)
    for c in m.cultures:
        sink = E if c in focus_cultures else W
        missing = [s for s in CULTURE_SLOTS if s not in m.fslots.get(c, {})]
        if missing:
            sink(f"initialize_factions: fac_{c} misses {', '.join(x.replace('slot_faction_', '') for x in missing)}")
        for kind in ("town", "castle"):
            if (kind, c) not in sb:
                sink(f"game_set_scenes_for_towns: no {kind} scene branch for fac_{c} (no fallback)")
        miss = [s for s in CULTURE_SCRIPTS if s in m.scripts and not culture_branches(m, s, c)]
        if miss:
            sink(f"fac_{c} has no branch in: {', '.join(miss)}")

    # kingdoms ----------------------------------------------------------
    kings = {t[0] for t in m.troop_range("kings_begin", "lords_begin")}
    for k in m.kingdoms:
        sink = E if k in focus_kingdoms else W
        s = m.fslots.get(k, {})
        for slot in ("slot_faction_culture", "slot_faction_leader", "slot_faction_banner"):
            if slot not in s:
                sink(f"initialize_factions: fac_{k} has no {slot}")
        if k not in m.adjective_set:
            sink(f"game_start: fac_{k} has no slot_faction_adjective")
        leader = s.get("slot_faction_leader", "").replace("trp_", "")
        if leader and leader not in m.troop_index:
            E(f"fac_{k} leader trp_{leader} does not exist")
        if k in focus_kingdoms:
            if leader and leader in kings and leader not in m.capital:
                E(f"game_start: leader trp_{leader} of fac_{k} gets no center via give_center_to_lord2")
            if leader and leader not in m.home:
                W(f"game_start: leader trp_{leader} has no slot_troop_home")
            if not any(m.owner.get(x) == k for x in m.towns):
                W(f"fac_{k} owns no town at game start (its villages get no market town)")
        for b in m.bandits:
            if b not in m.rel.get(k, {}):
                W(f"module_factions.py: {k} has no relation to bandit faction {b}")
    # minor factions
    for f in m.minors:
        sink = E if f in focus_kingdoms else W
        if "slot_faction_culture" not in m.fslots.get(f, {}):
            sink(f"init_desert_cities/initialize_factions: fac_{f} has no slot_faction_culture")
    for f in m.bandits:
        if "slot_faction_culture" not in m.fslots.get(f, {}):
            W(f"initialize_factions: bandit faction fac_{f} has no slot_faction_culture")

    # relations reference existing factions
    for f, d in m.factions.items():
        for other in d["rels"]:
            if other not in m.factions:
                E(f"module_factions.py:{d['line']}: {f} has a relation to unknown faction '{other}'")
    return errors, warnings


def resolve_focus(m, cultures, kingdoms):
    fc, fk = set(), set()
    for c in cultures or []:
        c = c if c.startswith("culture_") else "culture_" + c
        if c not in m.cultures:
            sys.exit(f"unknown culture {c}")
        fc.add(c)
    for k in kingdoms or []:
        k = f"kingdom_{k}" if k.isdigit() else k
        if k not in m.kingdoms and k not in m.minors:
            sys.exit(f"unknown kingdom or minor faction {k}")
        fk.add(k)
    return fc, fk


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("view", nargs="?", default="overview", choices=["overview", "centers", "scenes"])
    ap.add_argument("filter", nargs="?", help="for 'centers': faction or culture id (e.g. kingdom_7, culture_roman)")
    ap.add_argument("--check", action="store_true", help="run consistency checks")
    ap.add_argument("--culture", action="append", help="culture to check strictly (repeatable)")
    ap.add_argument("--kingdom", action="append", help="kingdom number/id or minor faction to check strictly")
    ap.add_argument("--quiet", action="store_true", help="with --check: hide warnings")
    a = ap.parse_args()
    m = Model()
    if a.check:
        fc, fk = resolve_focus(m, a.culture, a.kingdom)
        errors, warnings = run_checks(m, fc, fk)
        for e in errors:
            print("ERROR   " + e)
        if not a.quiet:
            for w in warnings:
                print("WARNING " + w)
        print(f"\n{len(errors)} errors, {len(warnings)} warnings")
        sys.exit(1 if errors else 0)
    if a.view == "centers":
        print_centers(m, a.filter)
    elif a.view == "scenes":
        print_scenes(m)
    else:
        print_overview(m)


if __name__ == "__main__":
    main()
