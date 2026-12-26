#!/usr/bin/env python3
"""Read and patch Mount & Blade: Warband savegames (.sav) safely.

The parser handles the 1.174 / WRDR layout used by Aut Caesar Aut Nihil.
It parses parties, player-party stack extras, map events and troops, then
keeps the rest of the file as an opaque tail. Patching never re-serialises
the parsed save: patch scripts declare byte-range edits against the original
file offsets and the tool splices them in one pass, so unknown data and
length-dependent offsets stay correct.

Run with `python .claude/skills/warband-savegame/scripts/sav_tool.py --help`.
"""
from __future__ import annotations

import argparse
import hashlib
import os
import re
import runpy
import shutil
import struct
import sys
from pathlib import Path

MAGIC = b"WRDR"
SUPPORTED_GAME_VERSIONS = {1174}
MAX_STRING_BYTES = 10_000_000


class SaveFormatError(Exception):
    """Raised when the save file does not match the expected binary layout."""


class Reader:
    def __init__(self, data: bytes, offset: int = 0):
        self.data = data
        self.off = offset

    def read(self, n: int) -> bytes:
        if n < 0 or self.off + n > len(self.data):
            raise SaveFormatError(
                f"unexpected end of file at 0x{self.off:x} (need {n} bytes, "
                f"{len(self.data) - self.off} available)"
            )
        out = self.data[self.off:self.off + n]
        self.off += n
        return out

    def u32(self) -> int:
        return struct.unpack("<I", self.read(4))[0]

    def i32(self) -> int:
        return struct.unpack("<i", self.read(4))[0]

    def u64(self) -> int:
        return struct.unpack("<Q", self.read(8))[0]

    def i64(self) -> int:
        return struct.unpack("<q", self.read(8))[0]

    def f32(self) -> float:
        return struct.unpack("<f", self.read(4))[0]

    def bool(self) -> bool:
        value = self.read(1)[0]
        if value not in (0, 1):
            raise SaveFormatError(f"invalid bool value {value} at 0x{self.off - 1:x}")
        return bool(value)

    def string(self):
        """Return (raw_bytes, field_start, field_end)."""
        start = self.off
        n = self.u32()
        if n > MAX_STRING_BYTES:
            raise SaveFormatError(f"unreasonable string length {n} at 0x{start:x}")
        raw = self.read(n)
        return raw, start, self.off

    def note(self):
        text, _, _ = self.string()
        value = self.u32()
        material_id = self.i32()
        available = self.bool()
        return (text, value, material_id, available)


class Troop:
    pass


class Party:
    pass


class Save:
    pass


def _parse_quest(r: Reader):
    r.i32(); r.i32(); r.i32(); r.f32()
    r.string(); r.string(); r.string()
    notes = [r.note() for _ in range(16)]
    nslots = r.i32()
    slots = [r.i64() for _ in range(nslots)]
    return notes, slots


def _read_troops(r: Reader, num_troops: int):
    troops = []
    for index in range(num_troops):
        t = Troop()
        t.index = index
        t.start = r.off
        t.nslots = r.i32()
        if t.nslots < 0 or t.nslots > 1_000_000 or t.nslots * 8 > len(r.data) - r.off:
            raise SaveFormatError(
                f"bad slot count {t.nslots} for troop {index} at 0x{t.start:x}"
            )
        t.slots_off = r.off
        t.slots = [r.i64() for _ in range(t.nslots)]

        r.read(16 + 28 + 24)  # attributes, proficiencies, skills
        t.notes = [r.note() for _ in range(16)]
        t.flags_off = r.off
        t.flags = r.u64()
        t.site_id_and_entry_no = r.i32()
        t.skill_points = r.i32()
        t.attribute_points = r.i32()
        t.proficiency_points = r.i32()
        t.level = r.i32()

        t.gold = t.experience = t.health = t.faction_id = None
        t.renamed = False
        t.name = t.plural = None
        t.name_off = t.name_end = t.plural_off = t.plural_end = None
        if t.flags & 0x10:  # tf_hero
            t.gold = r.u32()
            t.experience = r.i32()
            t.health = r.f32()
            t.faction_id = r.i32()
            r.read(96 * 8 + 10 * 8 + 4 * 8)  # inventory, equipped, face keys
            t.renamed = r.bool()
            if t.renamed:
                t.name, t.name_off, t.name_end = r.string()
                t.plural, t.plural_off, t.plural_end = r.string()

        t.class_no = r.i32()
        t.end = r.off
        troops.append(t)
    return troops


def _read_map_events(r: Reader):
    count = r.i32()
    created = r.i32()
    if not (0 <= count <= 100_000) or not (0 <= created <= 100_000_000):
        raise SaveFormatError(
            f"bad map-event counts {count}/{created} at 0x{r.off - 8:x}"
        )
    events = []
    for _ in range(count):
        valid = r.i32()
        if valid not in (0, 1):
            raise SaveFormatError(f"bad map-event valid flag {valid} at 0x{r.off - 4:x}")
        if not valid:
            events.append(None)
            continue
        event = {}
        event["id"] = r.i32()
        event["unused"], _, _ = r.string()
        event["type"] = r.i32()
        event["floats"] = [r.f32() for _ in range(6)]
        event["attacker_party_id"] = r.i32()
        event["defender_party_id"] = r.i32()
        event["battle_simulation_timer"] = r.i64()
        event["next_battle_simulation"] = r.f32()
        events.append(event)
    return count, created, events


def _candidate_extra_lengths(stack_count: int):
    """Possible sizes of player_party_stack additional info.

    Every stack of the player party is either a hero (0 extra bytes) or a
    regular troop (16+32*4=136 bytes for stack index < 32, 8 bytes after).
    """
    first = min(stack_count, 32)
    rest = max(stack_count - first, 0)
    lengths = set()
    for non_hero_first in range(first + 1):
        for non_hero_rest in range(rest + 1):
            lengths.add(non_hero_first * 136 + non_hero_rest * 8)
    return sorted(lengths)


def _try_post_party_layout(data: bytes, parties_end: int, extra_len: int, player_party: Party):
    extra_end = parties_end + extra_len
    if extra_end > len(data):
        raise SaveFormatError("player-party extras extend past end of file")

    r = Reader(data, extra_end)
    map_events_offset = r.off
    map_event_count, map_events_created, map_events = _read_map_events(r)
    troops_count_offset = r.off
    num_troops = r.i32()
    if not (0 < num_troops <= 1_000_000):
        raise SaveFormatError(f"bad troop count {num_troops}")
    troops = _read_troops(r, num_troops)
    troops_end = r.off

    # Now that troop flags are known, verify the extra-info length matches.
    expected_extra = 0
    is_heroes = []
    for index, stack in enumerate(player_party.stacks):
        troop_id = stack[0]
        if not (0 <= troop_id < len(troops)):
            raise SaveFormatError(f"player-party stack references invalid troop {troop_id}")
        is_hero = bool(troops[troop_id].flags & 0x10)
        is_heroes.append(is_hero)
        if not is_hero:
            expected_extra += 136 if index < 32 else 8
    if expected_extra != extra_len:
        raise SaveFormatError(
            f"player-party extras length mismatch: candidate {extra_len}, actual {expected_extra}"
        )

    er = Reader(data, parties_end)
    stack_infos = []
    for index, is_hero in enumerate(is_heroes):
        if is_hero:
            stack_infos.append(None)
            continue
        experience = er.f32()
        num_upgradeable = er.i32()
        dnas = [er.i32() for _ in range(32)] if index < 32 else []
        stack_infos.append({"experience": experience, "num_upgradeable": num_upgradeable, "troop_dnas": dnas})
    if er.off != extra_end:
        raise SaveFormatError("player-party extras parser did not land on map events")

    return {
        "extra_end": extra_end,
        "player_party_stack_info": stack_infos,
        "map_events_offset": map_events_offset,
        "map_event_count": map_event_count,
        "map_events_created": map_events_created,
        "map_events": map_events,
        "troops_count_offset": troops_count_offset,
        "num_troops": num_troops,
        "troops": troops,
        "troops_end": troops_end,
    }


def parse_save(data: bytes, *, allow_other_versions: bool = False) -> Save:
    r = Reader(data)
    save = Save()
    save.data = data
    save.size = len(data)
    save.sha256 = hashlib.sha256(data).hexdigest()

    # Header
    save.magic = r.read(4)
    if save.magic != MAGIC:
        raise SaveFormatError(f"not a Warband save: magic is {save.magic!r}, expected {MAGIC!r}")
    save.game_version = r.u32()
    if save.game_version not in SUPPORTED_GAME_VERSIONS and not allow_other_versions:
        known = ", ".join(str(v) for v in sorted(SUPPORTED_GAME_VERSIONS))
        raise SaveFormatError(
            f"unsupported game version {save.game_version}; this parser is verified for {known} "
            "(pass --allow-other-versions to try anyway)"
        )
    save.module_version = r.u32()
    save.save_name, _, _ = r.string()
    save.player_name, _, _ = r.string()
    save.player_level = r.u32()
    save.date = r.f32()

    # Game state before party records (Warband 1.174)
    save.game_time = r.u64()
    save.random_seed = r.i32()
    save.save_mode = r.i32()
    if save.game_version > 1136:
        for _ in range(5):
            r.i32()
    save.date_timer = r.i64()
    for _ in range(6):
        r.i32()  # hour, day, week, month, year, unused
    for _ in range(4):
        r.f32()  # cloud, haze, average difficulty, difficulty period
    r.string()
    r.bool()
    for _ in range(10):
        r.i32()  # tutorial, prisoner price, encounter/menu/site/mission, creation randoms
    r.string()  # game log
    for _ in range(6):
        r.i32()
    r.i64()
    r.f32()
    for _ in range(3):
        r.i32()
    for _ in range(9):
        r.string()

    save.num_global_variables = r.i32()
    for _ in range(save.num_global_variables):
        r.i64()
    num_triggers = r.i32()
    for _ in range(num_triggers):
        r.i32(); r.i64(); r.i64(); r.i64()
    num_simple_triggers = r.i32()
    for _ in range(num_simple_triggers):
        r.i64()
    save.num_quests = r.i32()
    for _ in range(save.num_quests):
        _parse_quest(r)
    save.num_info_pages = r.i32()
    for _ in range(save.num_info_pages):
        for _ in range(16):
            r.note()
    save.num_sites = r.i32()
    for _ in range(save.num_sites):
        nslots = r.i32()
        for _ in range(nslots):
            r.i64()
    save.num_factions = r.i32()
    for _ in range(save.num_factions):
        nslots = r.i32()
        for _ in range(nslots):
            r.i64()
        for _ in range(save.num_factions):
            r.f32()
        r.string()
        r.bool()
        r.u32()
        r.i32()
        for _ in range(16):
            r.note()
    save.num_map_tracks = r.i32()
    for _ in range(save.num_map_tracks):
        for _ in range(5):
            r.f32()
        r.i32()
    save.num_party_templates = r.i32()
    for _ in range(save.num_party_templates):
        r.i32(); r.i32(); r.i32()
        nslots = r.i32()
        for _ in range(nslots):
            r.i64()

    save.party_records_declared = r.i32()
    save.parties_created = r.i32()
    parties = {}
    gv = save.game_version
    for record_index in range(save.party_records_declared):
        valid = r.i32()
        if not valid:
            continue
        p = Party()
        p.record_index = record_index
        p.start = r.off
        p.valid = valid
        p.raw_id = r.i32()
        p.pid = r.i32()
        p.party_id, p.party_id_off, p.party_id_end = r.string()
        p.pname, p.pname_off, p.pname_end = r.string()
        p.flags_off = r.off
        p.flags = r.u64()
        p.menu_id = r.i32()
        p.ptid = r.i32()
        p.fid = r.i32()
        p.pers = r.i32()
        p.db = r.i32()
        p.cb = r.i32()
        p.dbo = r.i32()
        p.cbo = r.i32()
        p.position_floats = [r.f32() for _ in range(7)]

        p.nstacks_off = r.off
        p.nstacks = r.i32()
        p.stacks_off = r.off
        p.stacks = [(r.i32(), r.i32(), r.i32(), r.i32()) for _ in range(p.nstacks)]
        p.stacks_end = r.off
        p.bearing = r.f32()
        p.renamed = r.bool()
        p.extra, p.extra_off, p.extra_end = r.string()
        p.morale = r.f32()
        p.hunger = r.f32()
        p.unused_f32 = r.f32()
        p.patrol_radius = r.f32()
        p.initiative = r.f32()
        p.helpfulness = r.f32()
        p.label_visible = r.i32()
        p.bandit_attraction = r.f32()
        p.marshall = r.i32() if ((900 <= gv < 1000) or gv >= 1020) else None
        p.ignore_player_timer = r.i64()
        p.banner_off = r.off
        p.banner = r.i32()
        p.extra_map_icon_id = None
        p.extra_map_icon_floats = []
        if gv > 1136:
            p.extra_map_icon_id = r.i32()
            p.extra_map_icon_floats = [r.f32() for _ in range(4)]
        p.unknown_1143 = r.i32() if gv > 1143 else None
        p.attached = r.i32() if gv > 1011 else None
        p.is_attached = r.bool()
        na = r.i32()
        p.attached_party_ids = [r.i32() for _ in range(na)]
        nps = r.i32()
        p.particle_system_ids = [r.i32() for _ in range(nps)]
        p.notes = [r.note() for _ in range(16)]
        p.nslots_off = r.off
        p.nslots = r.i32()
        p.slots_off = r.off
        p.slots = [r.i64() for _ in range(p.nslots)]
        p.end = r.off

        if p.pid in parties:
            raise SaveFormatError(f"duplicate live party id {p.pid}")
        parties[p.pid] = p

    save.parties = parties
    save.parties_end = r.off
    save.player_party_stack_extra_start = r.off

    player_party = parties.get(0)
    if player_party is None:
        raise SaveFormatError("player party (party id 0) not found")

    matches = []
    for extra_len in _candidate_extra_lengths(len(player_party.stacks)):
        try:
            result = _try_post_party_layout(data, save.parties_end, extra_len, player_party)
        except (SaveFormatError, EOFError, struct.error, ValueError):
            continue
        matches.append(result)

    if not matches:
        raise SaveFormatError(
            "could not locate the troop section after the party records; "
            "the save may use a different layout"
        )
    if len(matches) > 1:
        details = [
            f"extras={m['extra_end'] - save.parties_end} "
            f"(extra_end=0x{m['extra_end']:x}, troop_count=0x{m['troops_count_offset']:x}, "
            f"num_troops={m['num_troops']})"
            for m in matches
        ]
        raise SaveFormatError("ambiguous post-party layout: " + "; ".join(details))

    layout = matches[0]
    save.player_party_stack_info = layout["player_party_stack_info"]
    save.player_party_stack_extra_end = layout["extra_end"]
    save.map_events_offset = layout["map_events_offset"]
    save.map_event_count = layout["map_event_count"]
    save.map_events_created = layout["map_events_created"]
    save.map_events = layout["map_events"]
    save.troops_count_offset = layout["troops_count_offset"]
    save.troops_start = layout["troops_count_offset"] + 4
    save.num_troops = layout["num_troops"]
    save.troops = layout["troops"]
    save.troops_end = layout["troops_end"]
    save.tail = data[save.troops_end:]
    save.tail_size = len(save.tail)
    return save


def encode_string(raw) -> bytes:
    if isinstance(raw, str):
        raw = raw.encode("utf-8")
    return struct.pack("<I", len(raw)) + raw


def encode_stacks(stacks) -> bytes:
    out = bytearray(struct.pack("<i", len(stacks)))
    for stack in stacks:
        if len(stack) != 4:
            raise ValueError(f"party stack needs 4 integers, got {stack!r}")
        out += struct.pack("<iiii", *stack)
    return bytes(out)


class Edit:
    def __init__(self, start: int, end: int, new: bytes, desc: str):
        self.start = start
        self.end = end
        self.new = new
        self.desc = desc


class Patcher:
    """Collect byte-range edits against original offsets, then splice once."""

    def __init__(self, save: Save):
        self.save = save
        self.edits = []

    def add(self, start: int, end: int, new, desc: str):
        if isinstance(new, str):
            new = new.encode("utf-8")
        elif isinstance(new, bytearray):
            new = bytes(new)
        if not isinstance(new, (bytes,)):
            raise TypeError("replacement must be bytes")
        size = len(self.save.data)
        if not (0 <= start <= end <= size):
            raise ValueError(f"invalid edit range 0x{start:x}..0x{end:x} for size {size}")
        self.edits.append(Edit(start, end, new, desc))

    def set_i32(self, off: int, value: int, desc: str):
        self.add(off, off + 4, struct.pack("<i", value), desc)

    def set_u32(self, off: int, value: int, desc: str):
        self.add(off, off + 4, struct.pack("<I", value), desc)

    def set_i64(self, off: int, value: int, desc: str):
        self.add(off, off + 8, struct.pack("<q", value), desc)

    def set_u64(self, off: int, value: int, desc: str):
        self.add(off, off + 8, struct.pack("<Q", value), desc)

    def set_slot(self, record, index: int, value: int, desc: str):
        """Set slot `index` of a parsed troop or party record (8-byte i64).

        Refuses indices outside the record's slot array: writing there would
        overwrite the fields stored after the slots. Growing a slot array is
        not supported.
        """
        count = len(record.slots)
        if not (0 <= index < count):
            if isinstance(record, Troop):
                what = f"troop {record.index}"
            elif isinstance(record, Party):
                what = f"party {record.pid}"
            else:
                what = "record"
            raise ValueError(
                f"slot {index} is outside the {count} slots of {what}; "
                "growing a slot array is not supported"
            )
        self.set_i64(record.slots_off + index * 8, value, desc)

    def set_string(self, off: int, end: int, raw, desc: str):
        self.add(off, end, encode_string(raw), desc)

    def set_stacks(self, nstacks_off: int, stacks_end: int, stacks, desc: str):
        self.add(nstacks_off, stacks_end, encode_stacks(stacks), desc)

    def sorted_edits(self):
        edits = sorted(self.edits, key=lambda e: (e.start, e.end))
        prev = None
        for e in edits:
            if prev is not None and e.start < prev.end:
                raise ValueError(
                    f"overlapping edits: {prev.desc!r} (0x{prev.start:x}..0x{prev.end:x}) "
                    f"and {e.desc!r} (0x{e.start:x}..0x{e.end:x})"
                )
            prev = e
        return edits

    def build(self) -> bytes:
        edits = self.sorted_edits()
        data = self.save.data
        out = bytearray()
        pos = 0
        for e in edits:
            out += data[pos:e.start]
            out += e.new
            pos = e.end
        out += data[pos:]
        return bytes(out)


def read_save_file(path) -> bytes:
    return Path(path).read_bytes()


def format_slots(slots, *, all_slots=False, only=None):
    if only is not None:
        indexes = only
    elif all_slots:
        indexes = range(len(slots))
    else:
        indexes = [i for i, v in enumerate(slots) if v != 0]
    return [(i, slots[i]) for i in indexes if 0 <= i < len(slots)]


def decode(raw) -> str:
    if raw is None:
        return "None"
    return raw.decode("utf-8", "replace")


def _print_slots(label, slots, args):
    only = None
    if getattr(args, "slots", None):
        only = [int(x) for x in args.slots.split(",") if x.strip()]
    entries = format_slots(slots, all_slots=args.all_slots, only=only)
    print(f"  {label} ({len(slots)} total): {entries}")


def cmd_info(args):
    data = read_save_file(args.save)
    save = parse_save(data, allow_other_versions=args.allow_other_versions)
    print(f"file: {args.save}")
    print(f"size: {save.size} bytes, sha256: {save.sha256}")
    print(f"magic: {save.magic!r}, game version: {save.game_version}, module version: {save.module_version}")
    print(f"save name: {decode(save.save_name)!r}")
    print(f"player: {decode(save.player_name)!r}, level {save.player_level}")
    print(f"counts: globals={save.num_global_variables}, quests={save.num_quests}, "
          f"info_pages={save.num_info_pages}, sites={save.num_sites}, factions={save.num_factions}, "
          f"map_tracks={save.num_map_tracks}, party_templates={save.num_party_templates}")
    print(f"parties: {save.party_records_declared} records, {len(save.parties)} live, "
          f"{save.parties_created} created")
    print(f"player-party stacks: {len(save.parties[0].stacks)} "
          f"(extras end 0x{save.player_party_stack_extra_end:x})")
    print(f"map events: {save.map_event_count} records, {save.map_events_created} created")
    print(f"troops: {save.num_troops} (count at 0x{save.troops_count_offset:x}, "
          f"data at 0x{save.troops_start:x}, end 0x{save.troops_end:x})")
    print(f"parties end 0x{save.parties_end:x}; tail after troops: {save.tail_size} bytes")


def _find_party(save, pid):
    if pid not in save.parties:
        raise SystemExit(f"party {pid} not found (use `list`/`find` to locate it)")
    return save.parties[pid]


def cmd_show(args):
    data = read_save_file(args.save)
    save = parse_save(data, allow_other_versions=args.allow_other_versions)
    if args.kind == "troop":
        if not (0 <= args.id < len(save.troops)):
            raise SystemExit(f"troop {args.id} out of range (0..{len(save.troops) - 1})")
        t = save.troops[args.id]
        print(f"troop {t.index}:")
        print(f"  name: {t.name!r} ({decode(t.name)!r}), plural: {t.plural!r}")
        print(f"  flags: 0x{t.flags:x}, class_no: {t.class_no}, renamed: {t.renamed}")
        print(f"  slots@{t.slots_off:#x}:")
        _print_slots("slots", t.slots, args)
        print(f"  bytes: 0x{t.start:x}..0x{t.end:x}")
        return
    p = _find_party(save, args.id)
    print(f"party {p.pid}:")
    print(f"  id: {p.party_id!r}, raw_id: {p.raw_id}, record: {p.record_index}")
    print(f"  name: {p.pname!r} ({decode(p.pname)!r})")
    print(f"  extra: {p.extra!r} ({decode(p.extra)!r}), renamed: {p.renamed}")
    print(f"  flags: 0x{p.flags:x}, menu_id: {p.menu_id}, party_template: {p.ptid}, "
          f"faction: {p.fid}, personality: {p.pers}")
    print(f"  behaviors: default={p.db}, current={p.cb}, default_obj={p.dbo}, current_obj={p.cbo}")
    print(f"  banner: {p.banner}, attached: {p.attached}, is_attached: {p.is_attached}")
    print(f"  stacks ({len(p.stacks)}): {p.stacks}")
    print(f"  slots@{p.slots_off:#x}:")
    _print_slots("slots", p.slots, args)
    print(f"  bytes: 0x{p.start:x}..0x{p.end:x}")


def cmd_find(args):
    data = read_save_file(args.save)
    save = parse_save(data, allow_other_versions=args.allow_other_versions)
    rx = re.compile(args.pattern, re.IGNORECASE)
    for t in save.troops:
        for field in ("name", "plural"):
            raw = getattr(t, field)
            if raw is not None:
                text = decode(raw)
                if rx.search(text):
                    print(f"troop {t.index} {field}: {text!r}")
    for p in save.parties.values():
        for field in ("party_id", "pname", "extra"):
            text = decode(getattr(p, field))
            if rx.search(text):
                print(f"party {p.pid} {field}: {text!r}")


def cmd_list(args):
    data = read_save_file(args.save)
    save = parse_save(data, allow_other_versions=args.allow_other_versions)
    if args.kind == "troops":
        for t in save.troops:
            if t.name is not None:
                print(f"{t.index}\t{decode(t.name)}\t{decode(t.plural)}\tflags=0x{t.flags:x}")
            else:
                print(f"{t.index}\t-\t-\tflags=0x{t.flags:x}")
    else:
        for p in sorted(save.parties.values(), key=lambda x: x.pid):
            print(f"{p.pid}\t{decode(p.pname)}\textra={decode(p.extra)!r}\t"
                  f"stacks={len(p.stacks)}\tbanner={p.banner}")


def write_patched(path, new_data: bytes, backup_suffix=".bak"):
    path = Path(path)
    backup = Path(str(path) + backup_suffix)
    if backup.exists():
        raise RuntimeError(f"backup already exists: {backup}")
    shutil.copy2(path, backup)
    tmp = Path(str(path) + ".tmp")
    try:
        tmp.write_bytes(new_data)
        os.replace(tmp, path)
    except Exception:
        if tmp.exists():
            tmp.unlink()
        raise
    return backup


def _outside_record_regions(save: Save):
    """Return (label, start, end) for every byte range not inside a parsed
    party or troop record, in file order. Together with the records they
    cover the whole file."""
    parties = sorted(save.parties.values(), key=lambda x: x.record_index)
    spans = [(x.start, x.end, "party", x.pid) for x in parties]
    spans += [(x.start, x.end, "troop", x.index) for x in save.troops]
    regions = []
    pos = 0
    first_party = True
    for start, end, kind, key in spans:
        if kind == "party":
            if first_party:
                label = ("header and game state before the party records "
                         "(globals, triggers, quests, factions, party templates)")
                first_party = False
            else:
                label = f"party record flags/ids before party {key}"
        elif key == 0:
            label = "player-party stack extras, map events and troop count"
        else:
            label = f"between troops {key - 1} and {key}"
        regions.append((label, pos, start))
        pos = end
    regions.append(("data after the troop section", pos, len(save.data)))
    return regions


def verify_save_bytes(original: bytes, patched: bytes, *, allow_other_versions=False,
                      expected_troops=None, expected_parties=None):
    o = parse_save(original, allow_other_versions=allow_other_versions)
    p = parse_save(patched, allow_other_versions=allow_other_versions)
    header_fields = ["magic", "game_version", "module_version", "save_name", "player_name", "player_level"]
    for field in header_fields:
        if getattr(o, field) != getattr(p, field):
            raise SaveFormatError(f"header changed: {field}")
    if len(o.troops) != len(p.troops):
        raise SaveFormatError(f"troop count changed: {len(o.troops)} -> {len(p.troops)}")
    if set(o.parties) != set(p.parties):
        raise SaveFormatError("live party id set changed")
    if any(o.parties[pid].record_index != p.parties[pid].record_index for pid in o.parties):
        raise SaveFormatError("party record order changed")

    # Every byte outside the parsed party and troop records must be identical.
    o_regions = _outside_record_regions(o)
    p_regions = _outside_record_regions(p)
    changed_regions = []
    for (label, os_, oe), (_, ps, pe) in zip(o_regions, p_regions):
        if original[os_:oe] != patched[ps:pe]:
            changed_regions.append(f"{label} (original bytes 0x{os_:x}..0x{oe:x})")
    if changed_regions:
        raise SaveFormatError(
            "bytes outside the party and troop records changed: " + "; ".join(changed_regions)
        )
    outside_bytes = sum(end - start for _, start, end in p_regions)

    changed_troops = [
        i for i, (ot, pt) in enumerate(zip(o.troops, p.troops))
        if original[ot.start:ot.end] != patched[pt.start:pt.end]
    ]
    changed_parties = sorted(
        pid for pid in o.parties
        if original[o.parties[pid].start:o.parties[pid].end]
        != patched[p.parties[pid].start:p.parties[pid].end]
    )
    if expected_troops is not None and changed_troops != sorted(expected_troops):
        raise SaveFormatError(
            f"changed troops {changed_troops} != expected {sorted(expected_troops)}"
        )
    if expected_parties is not None and changed_parties != sorted(expected_parties):
        raise SaveFormatError(
            f"changed parties {changed_parties} != expected {sorted(expected_parties)}"
        )
    return {
        "changed_troops": changed_troops,
        "changed_parties": changed_parties,
        "size_before": len(original),
        "size_after": len(patched),
        "tail_size": len(p.tail),
        "outside_bytes": outside_bytes,
    }


def _print_verify_result(result):
    print(f"changed troops: {result['changed_troops']}")
    print(f"changed parties: {result['changed_parties']}")
    print(f"bytes outside party/troop records unchanged: {result['outside_bytes']} "
          f"(incl. {result['tail_size']} bytes after the troops)")


def _parse_int_list(value):
    if value is None:
        return None
    if not value.strip():
        return []
    return [int(x) for x in value.split(",") if x.strip()]


def cmd_verify(args):
    original = read_save_file(args.backup)
    patched = read_save_file(args.patched)
    result = verify_save_bytes(
        original, patched,
        allow_other_versions=args.allow_other_versions,
        expected_troops=_parse_int_list(args.troops),
        expected_parties=_parse_int_list(args.parties),
    )
    print(f"size: {result['size_before']} -> {result['size_after']} "
          f"({result['size_after'] - result['size_before']:+d} bytes)")
    _print_verify_result(result)
    print("VERIFY OK")


def cmd_patch(args):
    path = Path(args.save)
    data = path.read_bytes()
    save = parse_save(data, allow_other_versions=args.allow_other_versions)
    patch = Patcher(save)
    init_globals = {
        "save": save,
        "patch": patch,
        "__name__": "__sav_patch__",
        "__file__": str(Path(args.patch_script).resolve()),
    }
    try:
        runpy.run_path(str(args.patch_script), init_globals=init_globals)
    except AssertionError as exc:
        raise RuntimeError(f"patch script assertion failed: {exc}") from exc

    edits = patch.sorted_edits()
    if not edits:
        print("No edits declared.")
        return 0
    print(f"{len(edits)} edit(s):")
    for e in edits:
        print(f"  0x{e.start:x}..0x{e.end:x} ({e.end - e.start} -> {len(e.new)} bytes) | {e.desc}")
    new_data = patch.build()
    print(f"size: {len(data)} -> {len(new_data)} ({len(new_data) - len(data):+d} bytes)")

    # Check the result in memory before anything is written: a patch that
    # breaks parsing or touches bytes outside the records never reaches disk.
    result = verify_save_bytes(data, new_data, allow_other_versions=args.allow_other_versions)
    _print_verify_result(result)

    if not args.apply:
        print("CHECK OK. Dry run; pass --apply to write (creates .bak).")
        return 0

    backup = write_patched(path, new_data)
    if path.read_bytes() != new_data:
        raise RuntimeError(f"written file differs from the checked result; restore from {backup}")
    print(f"Wrote {path} (backup: {backup})")
    print("PATCH VERIFY OK")
    return 0


def build_parser():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--allow-other-versions", action="store_true",
                        help="try parsing a game version other than the verified 1.174 layout")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("info", help="show save header, sections and offsets")
    p.add_argument("save")
    p.set_defaults(func=cmd_info)

    p = sub.add_parser("show", help="show one troop or party record")
    p.add_argument("kind", choices=["troop", "party"])
    p.add_argument("save")
    p.add_argument("id", type=int)
    p.add_argument("--all-slots", action="store_true", help="show zero slots too")
    p.add_argument("--slots", help="comma-separated slot indices to show")
    p.set_defaults(func=cmd_show)

    p = sub.add_parser("find", help="regex search in troop and party names")
    p.add_argument("save")
    p.add_argument("pattern")
    p.set_defaults(func=cmd_find)

    p = sub.add_parser("list", help="list troops or parties")
    p.add_argument("kind", choices=["troops", "parties"])
    p.add_argument("save")
    p.set_defaults(func=cmd_list)

    p = sub.add_parser("patch", help="dry-run or apply a Python patch script")
    p.add_argument("save")
    p.add_argument("patch_script")
    p.add_argument("--apply", action="store_true", help="write the result (creates <save>.bak)")
    p.set_defaults(func=cmd_patch)

    p = sub.add_parser("verify", help="verify a patched save against its backup")
    p.add_argument("backup")
    p.add_argument("patched")
    p.add_argument("--troops", help="expected comma-separated changed troop indices")
    p.add_argument("--parties", help="expected comma-separated changed party ids")
    p.set_defaults(func=cmd_verify)

    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.func(args) or 0
    except (SaveFormatError, RuntimeError, ValueError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
