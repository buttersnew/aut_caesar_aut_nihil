"""Abstract values: which integers a variable can hold, plus the exact distribution of random rolls.

A value is a sorted tuple of disjoint integer intervals. Values that come from a random roll with known
bounds also carry a distribution: a tuple of (low, high, probability), uniform inside each segment.
"""

NEG = -(1 << 62)
POS = 1 << 62
MAX_INTERVALS = 48
MAX_POINTS = 4096


class Value:
    __slots__ = ("iv", "kind", "dist")

    def __init__(self, iv, kind=None, dist=None):
        self.iv, self.kind, self.dist = iv, kind, dist

    @property
    def lo(self):
        return self.iv[0][0]

    @property
    def hi(self):
        return self.iv[-1][1]

    @property
    def empty(self):
        return not self.iv

    @property
    def single(self):
        return len(self.iv) == 1 and self.iv[0][0] == self.iv[0][1]

    def count(self):
        return sum(b - a + 1 for a, b in self.iv)

    def points(self):
        for a, b in self.iv:
            yield from range(a, b + 1)

    def contains(self, n):
        return any(a <= n <= b for a, b in self.iv)

    def same(self, other):
        return self.iv == other.iv

    def __repr__(self):
        return describe(self)


TOP = Value(((NEG, POS),))
NOTHING = Value(())
NOT_NEGATIVE = Value(((0, POS),))
_small = {}


def const(n, kind=None):
    if kind is None and -64 <= n <= 1024:
        value = _small.get(n)
        if value is None:
            value = _small[n] = Value(((n, n),))
        return value
    return Value(((n, n),), kind)


def between(lo, hi, kind=None):
    return Value(((lo, hi),), kind) if lo <= hi else NOTHING


def uniform(lo, hi, kind=None):
    """A random roll of lo..hi (inclusive)."""
    return Value(((lo, hi),), kind, ((lo, hi, 1.0),)) if lo <= hi else NOTHING


def normalise(pairs):
    pairs = sorted(p for p in pairs if p[0] <= p[1])
    out = []
    for a, b in pairs:
        if out and a <= out[-1][1] + 1:
            if b > out[-1][1]:
                out[-1] = (out[-1][0], b)
        else:
            out.append((a, b))
    while len(out) > MAX_INTERVALS:
        gap = min(range(len(out) - 1), key=lambda i: out[i + 1][0] - out[i][1])
        out[gap:gap + 2] = [(out[gap][0], out[gap + 1][1])]
    return tuple(out)


def join(a, b):
    if a is b or a.iv == b.iv and a.kind == b.kind and a.dist == b.dist:
        return a
    if a.empty:
        return b
    if b.empty:
        return a
    return Value(normalise(a.iv + b.iv), a.kind if a.kind == b.kind else None)


def widen(old, new):
    """Give up on bounds that keep moving."""
    merged = join(old, new)
    if merged.iv == old.iv:
        return old
    lo = old.lo if merged.lo >= old.lo else NEG
    hi = old.hi if merged.hi <= old.hi else POS
    return Value(((lo, hi),), merged.kind)


def _cut(iv, lo, hi):
    return tuple((max(a, lo), min(b, hi)) for a, b in iv if b >= lo and a <= hi)


def restrict(value, lo, hi):
    """The part of value inside lo..hi."""
    iv = _cut(value.iv, lo, hi)
    if iv == value.iv:
        return value
    return Value(iv, value.kind, _cut_dist(value.dist, iv))


def meet(a, b):
    iv = tuple(p for x in a.iv for p in _cut(b.iv, x[0], x[1]))
    if iv == a.iv:
        return a
    return Value(iv, a.kind or b.kind, _cut_dist(a.dist, iv))


def without(value, lo, hi):
    """value minus lo..hi"""
    iv = []
    for a, b in value.iv:
        if b < lo or a > hi:
            iv.append((a, b))
            continue
        if a < lo:
            iv.append((a, lo - 1))
        if b > hi:
            iv.append((hi + 1, b))
    iv = tuple(iv)
    if iv == value.iv:
        return value
    return Value(iv, value.kind, _cut_dist(value.dist, iv))


# -- distributions -------------------------------------------------------------------------------------------

def _cut_dist(dist, iv):
    if dist is None:
        return None
    out, total = [], 0.0
    for lo, hi, p in dist:
        width = hi - lo + 1
        for a, b in iv:
            x, y = max(a, lo), min(b, hi)
            if x <= y:
                share = p * (y - x + 1) / width
                out.append((x, y, share))
                total += share
    if not out or total <= 0:
        return None
    return tuple((a, b, p / total) for a, b, p in out)


def probability(dist, lo, hi):
    """Probability that the roll lies in lo..hi."""
    total = 0.0
    for a, b, p in dist:
        x, y = max(a, lo), min(b, hi)
        if x <= y:
            total += p * (y - x + 1) / (b - a + 1)
    return min(1.0, total)


def _expand(dist):
    """dist as {value: probability}, or None when it has too many values."""
    if dist is None or sum(b - a + 1 for a, b, _ in dist) > MAX_POINTS:
        return None
    out = {}
    for a, b, p in dist:
        share = p / (b - a + 1)
        for n in range(a, b + 1):
            out[n] = out.get(n, 0.0) + share
    return out


def _compress(points):
    """Inverse of _expand: neighbouring values with equal probability become one segment."""
    out = []
    for n in sorted(points):
        p = points[n]
        if out and out[-1][1] == n - 1 and abs(out[-1][2] / (out[-1][1] - out[-1][0] + 1) - p) < 1e-12:
            a, _, total = out[-1]
            out[-1] = (a, n, total + p)
        else:
            out.append((n, n, p))
    return tuple(out)


# -- arithmetic ----------------------------------------------------------------------------------------------

def _clip(n):
    return NEG if n <= NEG else POS if n >= POS else n


def _plus(a, b):
    """Addition in which NEG and POS stay minus and plus infinity."""
    if a <= NEG or b <= NEG:
        return NEG
    if a >= POS or b >= POS:
        return POS
    return _clip(a + b)


def trunc_div(a, b):
    """Engine division truncates toward zero."""
    if b == 0:
        return 0
    q = abs(a) // abs(b)
    return q if (a >= 0) == (b >= 0) else -q


def trunc_mod(a, b):
    return a - trunc_div(a, b) * b if b else 0


POINTWISE = {
    "add": lambda a, b: a + b, "sub": lambda a, b: a - b, "mul": lambda a, b: a * b,
    "div": trunc_div, "mod": trunc_mod, "min": min, "max": max,
    "and": lambda a, b: a & b, "or": lambda a, b: a | b,
}


def binary(op, a, b):
    if a.empty or b.empty:
        return NOTHING
    func = POINTWISE[op]
    if a.single and b.single and NEG < a.lo < POS and NEG < b.lo < POS:
        kind = a.kind if op in ("add", "sub") and b.kind is None else None
        return const(_clip(func(a.lo, b.lo)), kind)
    ca, cb = a.count(), b.count()
    if ca * cb <= 256:
        dist = None
        if a.dist is not None and b.single or b.dist is not None and a.single:
            points = {}
            for x, p in (_expand(a.dist) or {a.lo: 1.0}).items() if a.dist else ((a.lo, 1.0),):
                for y, q in (_expand(b.dist) or {b.lo: 1.0}).items() if b.dist else ((b.lo, 1.0),):
                    n = func(x, y)
                    points[n] = points.get(n, 0.0) + p * q
            dist = _compress(points)
        return Value(normalise([(n, n) for n in {func(x, y) for x in a.points() for y in b.points()}]), None, dist)
    dist = None
    if a.dist is not None and b.single:
        dist = _shift_dist(op, a.dist, b.lo, func)
    elif b.dist is not None and a.single and op in ("add", "mul"):
        dist = _shift_dist(op, b.dist, a.lo, func)
    elif b.dist is not None and a.single and op == "sub":
        dist = tuple(sorted((a.lo - y, a.lo - x, p) for x, y, p in b.dist))
    return Value(_hull(op, a, b), a.kind if op in ("add", "sub") and b.kind is None else None, dist)


def _shift_dist(op, dist, n, func):
    if op == "add":
        return tuple((a + n, b + n, p) for a, b, p in dist)
    if op == "sub":
        return tuple((a - n, b - n, p) for a, b, p in dist)
    points = _expand(dist)
    if points is None:
        return None
    out = {}
    for x, p in points.items():
        y = func(x, n)
        out[y] = out.get(y, 0.0) + p
    return _compress(out)


def _finite(a):
    return a.lo > NEG and a.hi < POS


def _hull(op, a, b):
    al, ah, bl, bh = a.lo, a.hi, b.lo, b.hi
    if op == "add":
        if b.single and len(a.iv) > 1:
            return normalise([(_plus(x, bl), _plus(y, bl)) for x, y in a.iv])
        return ((_plus(al, bl), _plus(ah, bh)),)
    if op == "sub":
        if b.single and len(a.iv) > 1:
            return normalise([(_plus(x, -bl), _plus(y, -bl)) for x, y in a.iv])
        return ((_plus(al, -bh), _plus(ah, -bl)),)
    if op == "min":
        return ((min(al, bl), min(ah, bh)),)
    if op == "max":
        return ((max(al, bl), max(ah, bh)),)
    if op == "mul":
        if _finite(a) and _finite(b):
            corners = [x * y for x in (al, ah) for y in (bl, bh)]
            return ((_clip(min(corners)), _clip(max(corners))),)
        if al >= 0 and bl >= 0:
            return ((_clip(al * bl), POS),)
        return TOP.iv
    if op == "div":
        if b.single and bl != 0:
            if bl < 0:
                return ((trunc_div(ah, bl) if ah < POS else NEG, trunc_div(al, bl) if al > NEG else POS),)
            return ((trunc_div(al, bl) if al > NEG else NEG, trunc_div(ah, bl) if ah < POS else POS),)
        if al >= 0 and bl >= 0:
            return ((0, ah),)
        if _finite(a):
            top = max(abs(al), abs(ah))
            return ((-top, top),)
        return TOP.iv
    if op == "mod":
        if b.single and bl != 0:
            size = abs(bl) - 1
            if al >= 0:
                return ((al, ah),) if ah <= size else ((0, size),)
            return ((-size, size),) if ah > 0 else ((-size, 0),)
        if _finite(b):
            size = max(abs(bl), abs(bh)) - 1
            return ((0 if al >= 0 else -size, max(0, size)),)
        return ((0, POS),) if al >= 0 else TOP.iv
    if op in ("and", "or") and al >= 0 and bl >= 0:
        if op == "and":
            return ((0, min(ah, bh)),)
        return ((0, POS),)
    return TOP.iv


def absolute(a):
    if a.empty:
        return a
    out = [(x, y) if x >= 0 else (-y, _clip(-x)) if y <= 0 else (0, max(-x, y)) for x, y in a.iv]
    return Value(normalise([(_clip(x), _clip(y)) for x, y in out]))


# -- comparisons ---------------------------------------------------------------------------------------------
# Each returns (verdict, true_a, true_b, false_a, false_b, p_low, p_high); verdict is True, False or None.

def _bounds(a, b, test):
    """Probability bounds of test(x, y) when a (or b) is a known roll. test is monotone in y."""
    if a.dist is not None and b.single:
        p = sum(q * test(x, y, b.lo, b.lo) for x, y, q in a.dist)
        return p, p
    if b.dist is not None and a.single:
        p = sum(q * test(a.lo, a.lo, x, y) for x, y, q in b.dist)
        return p, p
    if a.dist is not None and b.dist is not None:
        total = 0.0
        for x, y, q in a.dist:
            for u, v, r in b.dist:
                total += q * r * test(x, y, u, v)
        return total, total
    if a.dist is not None and not b.empty:
        ends = [sum(q * test(x, y, n, n) for x, y, q in a.dist) for n in (b.lo, b.hi)]
        return min(ends), max(ends)
    if b.dist is not None and not a.empty:
        ends = [sum(q * test(n, n, x, y) for x, y, q in b.dist) for n in (a.lo, a.hi)]
        return min(ends), max(ends)
    return 0.0, 1.0


def _share_ge(x, y, u, v):
    """Share of pairs (n in x..y, m in u..v) with n >= m."""
    if x >= v:
        return 1.0
    if y < u:
        return 0.0
    if u == v:
        return (y - max(x, u) + 1) / (y - x + 1) if y >= u else 0.0
    if x == y:
        return (min(v, x) - u + 1) / (v - u + 1)
    if (y - x) > 2000 or (v - u) > 2000:
        steps = 512
        hit = 0
        for i in range(steps):
            n = x + (y - x) * (i + 0.5) / steps
            hit += max(0.0, min(1.0, (n - u + 0.5) / (v - u + 1)))
        return hit / steps
    hits = sum(max(0, min(v, n) - u + 1) for n in range(x, y + 1))
    return hits / ((y - x + 1) * (v - u + 1))


def compare_ge(a, b):
    if a.empty or b.empty:
        return None, a, b, a, b, 0.0, 1.0
    if a.lo >= b.hi:
        return True, a, b, NOTHING, NOTHING, 1.0, 1.0
    if a.hi < b.lo:
        return False, NOTHING, NOTHING, a, b, 0.0, 0.0
    low, high = _bounds(a, b, _share_ge)
    return (None, restrict(a, b.lo, POS), restrict(b, NEG, a.hi),
            restrict(a, NEG, b.hi - 1), restrict(b, a.lo + 1, POS), low, high)


def compare_gt(a, b):
    verdict, ta, tb, fa, fb, low, high = compare_ge(b, a)  # a > b is not (b >= a)
    if verdict is not None:
        return not verdict, fb, fa, tb, ta, 1.0 - high, 1.0 - low
    return None, fb, fa, tb, ta, 1.0 - high, 1.0 - low


def compare_eq(a, b):
    if a.empty or b.empty:
        return None, a, b, a, b, 0.0, 1.0
    both = meet(a, b)
    if both.empty:
        return False, NOTHING, NOTHING, a, b, 0.0, 0.0
    if a.single and b.single:
        return True, a, b, NOTHING, NOTHING, 1.0, 1.0
    low, high = 0.0, 1.0
    if a.dist is not None and b.single:
        low = high = probability(a.dist, b.lo, b.lo)
    elif b.dist is not None and a.single:
        low = high = probability(b.dist, a.lo, a.lo)
    elif a.dist is not None and b.dist is not None:
        pa, pb = _expand(a.dist), _expand(b.dist)
        if pa is not None and pb is not None:
            low = high = sum(p * pb.get(n, 0.0) for n, p in pa.items())
    elif a.dist is not None or b.dist is not None:
        points = _expand(a.dist or b.dist)
        if points:
            high = max(points.values())
    fa = without(a, b.lo, b.lo) if b.single else a
    fb = without(b, a.lo, a.lo) if a.single else b
    return None, Value(both.iv, a.kind or b.kind), Value(both.iv, b.kind or a.kind), fa, fb, low, high


def compare_between(x, lo, hi):
    """lo <= x < hi. Returns (verdict, true_x, false_x, p_low, p_high)."""
    if x.empty or lo.empty or hi.empty:
        return None, x, x, 0.0, 1.0
    if x.hi < lo.lo or x.lo >= hi.hi or lo.lo >= hi.hi:
        return False, NOTHING, x, 0.0, 0.0
    if x.lo >= lo.hi and x.hi < hi.lo:
        return True, x, NOTHING, 1.0, 1.0
    low, high = 0.0, 1.0
    true_x = restrict(x, lo.lo, hi.hi - 1)
    false_x = x
    if lo.single and hi.single:
        false_x = without(x, lo.lo, hi.lo - 1)
        if true_x.empty:
            return False, NOTHING, x, 0.0, 0.0
        if false_x.empty:
            return True, x, NOTHING, 1.0, 1.0
        if x.dist is not None:
            low = high = probability(x.dist, lo.lo, hi.lo - 1)
    elif true_x.empty:
        return False, NOTHING, x, 0.0, 0.0
    return None, true_x, false_x, low, high


# -- text ----------------------------------------------------------------------------------------------------

def describe(value, limit=6):
    if value.empty:
        return "nothing"
    parts = []
    for a, b in value.iv[:limit]:
        if a == b:
            parts.append(str(a))
        else:
            parts.append("%s..%s" % ("-inf" if a <= NEG else a, "inf" if b >= POS else b))
    if len(value.iv) > limit:
        parts.append("...")
    if parts == ["-inf..inf"]:
        return "anything"
    return ", ".join(parts)
