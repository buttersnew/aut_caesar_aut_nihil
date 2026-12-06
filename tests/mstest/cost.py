"""Static cost estimate: worst-case number of operations per execution and per game day / battle second.

Coarse on purpose. Every branch is assumed to run, loops run their full range, and scripts cost what their
own code costs. It exists to notice that a change multiplies how much work something does; the engine
measurement (check.py engine ...) gives the real numbers.
"""
from .analysis import CALL_SCRIPT, Loop, Try, parse
from .blocks import Const

# Typical sizes when the loop bound is not a constant (measured in a headless run: ~1100 parties).
LOOP_SIZE = {"try_for_parties": 1100, "try_for_agents": 500, "try_for_prop_instances": 200,
             "try_for_players": 1, "try_for_dict_keys": 10}
UNKNOWN_RANGE = 50
FRAMES_PER_SECOND = 60.0
GAME_HOURS_PER_SECOND = 0.25  # campaign map at normal speed (module.ini time_multiplier)
EVENT_RATE_PER_SECOND = {  # rough rates of mission events in a large battle
    "ti_on_agent_spawn": 2.0, "ti_on_agent_hit": 30.0, "ti_on_agent_killed_or_wounded": 3.0,
    "ti_on_missile_hit": 20.0, "ti_on_item_wielded": 5.0, "ti_on_item_unwielded": 5.0,
    "ti_on_agent_knocked_down": 1.0, "ti_on_order_issued": 0.2, "ti_on_agent_mount": 0.1,
    "ti_on_agent_dismount": 0.1, "ti_on_weapon_attack": 30.0, "ti_on_shield_hit": 10.0,
    "ti_on_scene_prop_hit": 1.0, "ti_on_agent_blocked": 10.0,
}


class Cost:
    def __init__(self, program):
        self.program = program
        self.operations = program.operations
        self.names = {info.code: info.name for info in self.operations.by_code.values()}
        self.script_cost = {}
        self._busy = set()

    def script(self, name):
        known = self.script_cost.get(name)
        if known is not None:
            return known
        block = self.program.scripts.get(name)
        if block is None or name in self._busy:
            return 1.0
        self._busy.add(name)
        value = self.nodes(parse(block.ops, self.operations))
        self._busy.discard(name)
        self.script_cost[name] = value
        return value

    def block(self, block):
        return self.nodes(parse(block.ops, self.operations))

    def nodes(self, nodes):
        total = 0.0
        for node in nodes:
            if isinstance(node, Loop):
                total += 1 + self.trips(node.op) * sum(self.nodes(b) for b in node.branches)
            elif isinstance(node, Try):
                total += 1 + sum(self.nodes(b) for b in node.branches)
            else:
                total += 1
                if node.code == CALL_SCRIPT and node.args and isinstance(node.args[0], Const) \
                        and node.args[0].kind == "script":
                    target = self._script_name(node.args[0].value)
                    if target:
                        total += self.script(target)
        return total

    def trips(self, op):
        name = self.names.get(op.code, "")
        if name in ("try_for_range", "try_for_range_backwards"):
            lo, hi = (op.args[1] if len(op.args) > 1 else None), (op.args[2] if len(op.args) > 2 else None)
            if isinstance(lo, Const) and isinstance(hi, Const):
                return max(0, hi.value - lo.value)
            return UNKNOWN_RANGE
        return LOOP_SIZE.get(name, UNKNOWN_RANGE)

    def _script_name(self, index):
        names = getattr(self, "_names", None)
        if names is None:
            names = self._names = {i: n for n, i in self.program.index["script"].items()}
        return names.get(index)

    def rates(self):
        """Worst-case operations per call and per time unit for every block that the engine runs by itself."""
        out = []
        for block in self.program.blocks:
            ops = self.block(block)
            unit, rate = None, None
            if block.kind == "simple_trigger" or block.kind == "trigger":
                interval = block.event if isinstance(block.event, (int, float)) else None
                if block.kind == "trigger":
                    interval = (block.extra or {}).get("check")
                if isinstance(interval, (int, float)) and interval >= 0:
                    unit, rate = "game day", (24.0 / interval if interval > 0 else
                                              24.0 / GAME_HOURS_PER_SECOND * FRAMES_PER_SECOND)
            elif block.kind == "mission":
                check = (block.extra or {}).get("check")
                if isinstance(block.event, str):
                    unit, rate = "battle second", EVENT_RATE_PER_SECOND.get(block.event)
                elif isinstance(check, (int, float)) and 0 <= check < 1000:
                    unit, rate = "battle second", (1.0 / check if check > 0 else FRAMES_PER_SECOND)
            if unit and rate:
                out.append({"block": block.name, "file": block.file, "line": block.line, "per_call": ops,
                            "unit": unit, "per_unit": ops * rate, "role": block.role})
        return out
