"""Reader for WSE/WSE2 profiler recordings (*.wseprfb, format versions 1 and 2).

The file is a bit stream (least significant bit first). Numbers are stored as base-15 digits in four bits
each, ended by 15. Layout, from WSEProfilingContext.cpp:
  v1:  1 + string         new name        | 01 + id            block start | 00 + self ticks   block end
  v2:  11 + string        new name        | 01 + id + time     block start | 00 + time         block end
       100 + time         frame marker    | 101 + id + time    custom marker
       time = sign bit + difference to the previous time stamp
"""
import struct
from pathlib import Path

MAGIC = 0xDEADCAFE


class Entry:
    """Totals for one script or trigger. Times are in ticks until Profile.finish converts them to ms."""
    __slots__ = ("name", "calls", "self_time", "total_time", "max_time", "callers")

    def __init__(self, name):
        self.name = name
        self.calls = 0
        self.self_time = self.total_time = self.max_time = 0
        self.callers = {}


class Profile:
    def __init__(self):
        self.version = 0
        self.wse = ""
        self.entries = {}
        self.frames = 0
        self.markers = []
        self.seconds = 0.0
        self.script_ms = 0.0
        self.worst_frames = []
        self.complete = False
        self.problems = []

    def top(self, key="self_time", limit=20):
        return sorted(self.entries.values(), key=lambda e: -getattr(e, key))[:limit]


class FormatError(Exception):
    pass


def read(path, limit_bytes=None):
    data = Path(path).read_bytes()
    if len(data) < 28 or struct.unpack_from("<I", data)[0] != MAGIC:
        raise FormatError("%s is not a WSE profiler recording" % path)
    version, major, minor, build = struct.unpack_from("<4H", data, 4)
    frequency, overhead = struct.unpack_from("<QQ", data, 12)
    profile = Profile()
    profile.version, profile.wse = version, "%d.%d.%d" % (major, minor, build)
    end_bits = len(data) * 8
    stop_time = None
    if struct.unpack_from("<I", data, len(data) - 4)[0] == MAGIC:
        length = struct.unpack_from("<Q", data, len(data) - 12)[0]
        if length <= end_bits:
            end_bits, profile.complete = length, True
            if version >= 2:
                stop_time = struct.unpack_from("<Q", data, len(data) - 20)[0]
    if limit_bytes and limit_bytes * 8 < end_bits:
        end_bits = limit_bytes * 8
        profile.problems.append("only the first %d MB were read" % (limit_bytes // 1000000))
    if version == 1:
        _read_v1(data, end_bits, frequency, overhead, profile)
    elif version == 2:
        _read_v2(data, end_bits, frequency, stop_time, profile)
    else:
        raise FormatError("unknown profiler format version %d" % version)
    return profile


def _string(data, pos):
    window = int.from_bytes(data[pos >> 3:(pos >> 3) + 4], "little") >> (pos & 7)
    length = window & 0xFFF
    pos += 12
    raw = int.from_bytes(data[pos >> 3:(pos >> 3) + length + 1], "little") >> (pos & 7)
    text = (raw & ((1 << (8 * length)) - 1)).to_bytes(length, "little") if length else b""
    return text.decode("latin-1"), pos + 8 * length


def _read_v2(data, end, frequency, stop_time, profile):
    start_time = struct.unpack_from("<Q", data, 28)[0]
    pos = 36 * 8
    names, stack = [], []
    now = 0
    frame_self, frame_start, frames = {}, start_time, []
    from_bytes = int.from_bytes
    try:
        while pos < end:
            byte = pos >> 3
            window = from_bytes(data[byte:byte + 24], "little") >> (pos & 7)
            kind = window & 3  # first bit is bit 0: 0b10 = start, 0b01 = marker, 0b11 = string, 0b00 = end
            if kind == 3:
                text, pos = _string(data, pos + 2)
                names.append(Entry(text))
                continue
            window >>= 2
            pos += 2
            ident = -1
            if kind == 1:
                custom = window & 1
                window >>= 1
                pos += 1
            if kind == 2 or (kind == 1 and custom):
                ident, scale = 0, 1
                while True:
                    digit = window & 15
                    window >>= 4
                    pos += 4
                    if digit == 15:
                        break
                    ident += digit * scale
                    scale *= 15
            negative = window & 1
            window >>= 1
            pos += 1
            value, scale = 0, 1
            while True:
                digit = window & 15
                window >>= 4
                pos += 4
                if digit == 15:
                    break
                value += digit * scale
                scale *= 15
            now = now - value if negative else now + value
            if kind == 2:
                entry = names[ident]
                entry.calls += 1
                if stack:
                    caller = stack[-1][0].name
                    entry.callers[caller] = entry.callers.get(caller, 0) + 1
                stack.append([entry, now, 0])
            elif kind == 0:
                if stack:
                    entry, begin, children = stack.pop()
                    spent = now - begin
                    own = spent - children
                    entry.self_time += own
                    entry.total_time += spent
                    if spent > entry.max_time:
                        entry.max_time = spent
                    if stack:
                        stack[-1][2] += spent
                    frame_self[entry] = frame_self.get(entry, 0) + own
            elif ident >= 0:
                profile.markers.append((names[ident].name, (now - start_time) * 1000.0 / frequency))
            else:
                profile.frames += 1
                if frame_self:
                    frames.append((sum(frame_self.values()), frame_start, frame_self))
                    if len(frames) > 400:
                        frames.sort(key=lambda f: -f[0])
                        del frames[20:]
                    frame_self = {}
                frame_start = now
    except IndexError:
        profile.problems.append("the recording is damaged at bit %d of %d" % (pos, end))
    if stack:
        profile.problems.append("%d blocks were still running at the end" % len(stack))
    frames.sort(key=lambda f: -f[0])
    ms = 1000.0 / frequency
    for spent, begin, parts in frames[:10]:
        top = sorted(parts.items(), key=lambda p: -p[1])[:4]
        profile.worst_frames.append({
            "ms": spent * ms, "at_s": (begin - start_time) / frequency,
            "top": [(entry.name, own * ms) for entry, own in top]})
    _finish(profile, names, frequency)
    last = stop_time if stop_time is not None else now
    profile.seconds = max(0.0, (last - start_time) / frequency)


def _read_v1(data, end, frequency, overhead, profile):
    pos = 28 * 8
    names, stack = [], []
    total = 0
    from_bytes = int.from_bytes
    try:
        while pos < end:
            byte = pos >> 3
            window = from_bytes(data[byte:byte + 16], "little") >> (pos & 7)
            if window & 1:
                text, pos = _string(data, pos + 1)
                names.append(Entry(text))
                continue
            start = window & 2
            window >>= 2
            pos += 2
            value, scale = 0, 1
            while True:
                digit = window & 15
                window >>= 4
                pos += 4
                if digit == 15:
                    break
                value += digit * scale
                scale *= 15
            if start:
                entry = names[value]
                entry.calls += 1
                if stack:
                    caller = stack[-1][0].name
                    entry.callers[caller] = entry.callers.get(caller, 0) + 1
                stack.append([entry, 0])
            else:
                entry, children = stack.pop()
                own = max(0, value - overhead)
                spent = own + children
                entry.self_time += own
                entry.total_time += spent
                if spent > entry.max_time:
                    entry.max_time = spent
                if stack:
                    stack[-1][1] += spent
                else:
                    total += spent
    except IndexError:
        profile.problems.append("the recording is damaged at bit %d of %d" % (pos, end))
    _finish(profile, names, frequency)
    profile.seconds = 0.0


def _finish(profile, names, frequency):
    ms = 1000.0 / frequency
    for entry in names:
        if entry.calls == 0 and entry.name not in profile.entries:
            continue
        entry.self_time *= ms
        entry.total_time *= ms
        entry.max_time *= ms
        known = profile.entries.get(entry.name)
        if known is None:
            profile.entries[entry.name] = entry
        else:
            known.calls += entry.calls
            known.self_time += entry.self_time
            known.total_time += entry.total_time
            known.max_time = max(known.max_time, entry.max_time)
    profile.script_ms = sum(e.self_time for e in profile.entries.values())


# -- writing (for the framework's own tests) ----------------------------------------------------------------

class _Bits:
    def __init__(self):
        self.value, self.length = 0, 0

    def put(self, number, bits):
        self.value |= (number & ((1 << bits) - 1)) << self.length
        self.length += bits

    def bci15(self, number):
        while number:
            self.put(number % 15, 4)
            number //= 15
        self.put(15, 4)


def encode_v2(events, frequency=10000000, start=1000):
    """Build a v2 recording. events: ("start", name, t) | ("end", t) | ("frame", t) | ("mark", name, t)"""
    out = _Bits()
    for number, bits in ((MAGIC, 32), (2, 16), (5, 16), (0, 16), (0, 16), (frequency, 64), (0, 64), (start, 64)):
        out.put(number, bits)
    names, last = {}, 0

    def time(t):
        nonlocal last
        t += start
        out.put(1 if t < last else 0, 1)
        out.bci15(abs(t - last))
        last = t

    def intro(name):
        if name not in names:
            names[name] = len(names)
            out.put(1, 1)
            out.put(1, 1)
            out.put(len(name), 12)
            for ch in name.encode("latin-1"):
                out.put(ch, 8)

    for event in events:
        if event[0] == "start":
            intro(event[1])
            out.put(0, 1)
            out.put(1, 1)
            out.bci15(names[event[1]])
            time(event[2])
        elif event[0] == "end":
            out.put(0, 1)
            out.put(0, 1)
            time(event[1])
        elif event[0] == "frame":
            out.put(1, 1)
            out.put(0, 1)
            out.put(0, 1)
            time(event[1])
        else:
            intro(event[1])
            out.put(1, 1)
            out.put(0, 1)
            out.put(1, 1)
            out.bci15(names[event[1]])
            time(event[2])
    length = out.length
    out.length = (out.length + 31) // 32 * 32
    out.put(last, 64)
    out.put(length, 64)
    out.put(MAGIC, 32)
    return out.value.to_bytes(out.length // 8, "little")
