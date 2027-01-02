"""range-end: a numbered constant that lies outside the begin/end pair of its own group in module_constants.py.

    p_afrc_maur_ting = 58
    p_provinces_end = p_adiabene + 1      # 58: Mauretania Tingitana is left out of every province loop

The group of an X_end constant is the X_begin..X_end block when X_begin is defined above it, otherwise the run
of constants with the same prefix directly above it (blank lines and comments do not end the run).
"""
import ast

SKIP_SUFFIXES = ("_end", "_begin", "_count", "_num", "_max", "_min", "_size", "_length", "_total")


def _prefix(name):
    words = name.split("_")
    if words[0] == "slot" and len(words) > 2:
        return "_".join(words[:2]) + "_"
    if words[0] == "dplmc" and len(words) > 3 and words[1] == "slot":
        return "_".join(words[:3]) + "_"
    return words[0] + "_"


def _assignments(path):
    """[(line, name)] of the top-level single-name assignments, in file order."""
    tree = ast.parse(path.read_text(encoding="utf-8", errors="replace"), str(path))
    out = []
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            out.append((node.lineno, node.targets[0].id))
        else:
            out.append((node.lineno, None))  # anything else (import, function, expression) ends a run
    return out


def _int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def check(program):
    """[(line, end name, member name, detail)]"""
    path = program.ms.ms / "module_constants.py"
    if not path.exists():
        return []
    values = vars(program.ms.constants)
    order = _assignments(path)
    position = {}
    for i, (_, name) in enumerate(order):
        if name is not None:
            position[name] = i  # the last assignment counts
    found = []
    for i, (line, name) in enumerate(order):
        if name is None or not name.endswith("_end") or not _int(values.get(name)):
            continue
        if position.get(name) != i:
            continue
        end = values[name]
        stem = name[:-len("_end")]
        begin_name = stem + "_begin"
        begin = values.get(begin_name)
        prefix = _prefix(name)
        if _int(begin) and begin_name in position and position[begin_name] < i:
            members = [n for _, n in order[position[begin_name] + 1:i] if n is not None]
            low = begin
        else:
            members = []
            for _, other in reversed(order[:i]):
                if other is None or not other.startswith(prefix) or other.endswith(("_end", "_begin")) \
                        or not _int(values.get(other)):
                    break
                members.append(other)
            low = None
        for member in members:
            if member.endswith(SKIP_SUFFIXES) or not member.startswith(prefix) or not _int(values.get(member)):
                continue
            value = values[member]
            if value >= end:
                found.append((line, name, member, "%s = %d is not below %s = %d, so loops up to %s leave it out"
                              % (member, value, name, end, name)))
            elif low is not None and value < low:
                found.append((line, name, member, "%s = %d is below %s = %d" % (member, value, begin_name, low)))
    return found
