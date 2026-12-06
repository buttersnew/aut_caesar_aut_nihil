"""Operation metadata, read from header_operations.py: names, signatures, docs, flags, engine facts."""
import re

NEG = 0x80000000
THIS_OR_NEXT = 0x40000000
CODE_MASK = 0x3FFFFFFF
WSE_MARK = "### WSE2 specific operations"

# Conventionally written without their trailing operands, or documented with more operands than are used
# in singleplayer. A missing operand counts as 0, which is what these callers want.
TRAILING_OPTIONAL = {
    "add_visitors_to_current_scene": 3, "mission_cam_set_mode": 1, "mission_cam_animate_to_position": 2,
    "mission_cam_animate_to_position_and_aperture": 3, "store_troop_gold": 1, "store_num_regular_prisoners": 1,
    "agent_set_no_dynamics": 1, "particle_system_emit": 2, "agent_get_ammo": 2, "agent_get_wielded_item": 2,
    "agent_get_animation": 2, "agent_set_scripted_destination_no_attack": 2, "party_relocate_near_party": 2,
    "store_faction_of_party": 1, "set_visitor": 2, "set_visitors": 2, "jump_to_scene": 1,
    "agent_play_sound": 2, "play_sound": 1, "play_track": 1, "music_set_situation": 1, "particle_system_burst": 2,
    "display_message": 1, "display_log_message": 1, "tutorial_box": 1, "dialog_box": 1, "question_box": 1,
    "finish_mission": 0, "mission_tpl_entry_clear_override_items": 0, "create_slider_overlay": 2,
    "create_mesh_overlay": 1, "add_quest_note_from_sreg": 3,
}

# Operations where a missing operand is never intended.
CORE_PREFIXES = ("val_", "store_random", "try_for_range")
CORE_NAMES = {
    "assign", "store_add", "store_sub", "store_mul", "store_div", "store_mod", "eq", "ge", "gt", "is_between",
    "neq", "le", "lt", "call_script", "jump_to_menu", "str_store_string",
}

# Engine output registers besides the destination operand (from the operation docs).
WRITES_REG = {
    "spawn_around_party": (0,), "store_random_parties_in_range": (0, 1), "party_add_members": (0,),
    "party_add_prisoners": (0,), "party_remove_members": (0,), "party_remove_prisoners": (0,),
    "party_remove_members_wounded_first": (0,), "troop_remove_items": (0,), "spawn_scene_prop": (0,),
    "spawn_agent": (0,), "spawn_horse": (0,), "spawn_item": (0,),
}

# Engine callbacks: operations during which the engine runs a script of the module.
CALLBACKS = {
    "party_get_skill_level": "game_get_skill_modifier_for_troop",
    "store_skill_level": "game_get_skill_modifier_for_troop",
}

# Documented result ranges (inclusive). None means unbounded on that side.
RESULT_RANGE = {
    "party_get_morale": (0, 100), "store_skill_level": (0, 15), "party_get_skill_level": (0, 20),
    "store_time_of_day": (0, 24), "store_current_hours": (0, None), "store_current_day": (0, None),
    "store_relation": (-100, 100), "store_character_level": (0, 63), "store_attribute_level": (0, None),
    "store_proficiency_level": (0, None), "store_troop_gold": (0, None), "troop_get_type": (0, 15),
    "agent_get_division": (-1, 8), "troop_get_class": (0, 8), "party_get_num_companions": (0, None),
    "party_get_num_prisoners": (0, None), "party_get_num_companion_stacks": (0, None),
    "party_get_num_prisoner_stacks": (0, None), "party_stack_get_size": (0, None),
    "party_prisoner_stack_get_size": (0, None), "party_stack_get_num_wounded": (0, None),
    "party_count_members_of_type": (0, None), "party_count_companions_of_type": (0, None),
    "party_count_prisoners_of_type": (0, None), "store_party_size": (0, None),
    "store_party_size_wo_prisoners": (0, None), "party_get_current_terrain": (0, 15),
    "options_get_campaign_ai": (0, 2), "options_get_combat_ai": (0, 2), "options_get_battle_size": (0, 1000),
    "options_get_combat_speed": (0, 4), "agent_get_kill_count": (0, None), "agent_get_combat_state": (0, 8),
    "get_global_cloud_amount": (0, 100), "get_global_haze_amount": (0, 100), "store_mission_timer_a": (0, None),
    "store_mission_timer_b": (0, None), "store_mission_timer_c": (0, None), "store_item_kind_count": (0, None),
    "party_get_helpfulness": (0, None), "party_get_ai_initiative": (0, 100), "get_level_boundary": (0, None),
    "store_distance_to_party_from_party": (0, None), "get_distance_between_positions": (0, None),
    "get_distance_between_positions_in_meters": (0, None), "get_sq_distance_between_positions": (0, None),
    "get_sq_distance_between_positions_in_meters": (0, None), "scene_prop_get_num_instances": (0, None),
    "store_num_parties_of_template": (0, None), "party_get_num_attached_parties": (0, None),
    "troop_get_inventory_capacity": (0, None), "store_free_inventory_capacity": (0, None),
    "store_num_parties_created": (0, None), "store_num_parties_destroyed": (0, None),
    "store_num_parties_destroyed_by_player": (0, None), "store_item_value": (0, None),
    "agent_get_attack_action": (0, 8), "agent_get_defend_action": (0, 2), "store_remaining_team_no": (None, None),
    "agent_get_action_dir": (-1, 3), "agent_get_crouch_mode": (0, 1), "item_get_type": (0, 24),
    "get_angle_between_positions": (None, None), "val_abs": (0, None), "store_zoom_amount": (0, None),
    "troop_get_xp": (0, None), "agent_get_class": (-1, 8), "store_num_free_stacks": (0, None),
    "store_main_party_wounded": (0, None), "store_sqrt": (0, None),
}
RELATIVE_HEALTH = {"store_troop_health": (0, 100), "store_agent_hit_points": (0, 100)}

# Conditional operations missing from can_fail_operations in header_operations.py.
EXTRA_CAN_FAIL = {"is_camera_in_first_person", "prop_instance_is_animating"}

LOOPS = {"try_for_range", "try_for_range_backwards", "try_for_parties", "try_for_agents",
         "try_for_prop_instances", "try_for_players", "try_for_dict_keys"}


class Param:
    __slots__ = ("name", "optional")

    def __init__(self, name, optional):
        self.name, self.optional = name, optional


class OpInfo:
    __slots__ = ("name", "code", "params", "variadic", "doc", "wse_only", "vanilla_params", "lhs", "can_fail")

    @property
    def required(self):
        return sum(1 for p in self.params if not p.optional)

    @property
    def required_core(self):
        """Operands whose absence is suspicious."""
        return min(self.required, TRAILING_OPTIONAL.get(self.name, 99))

    @property
    def writes_first(self):
        return self.lhs or (bool(self.params) and self.params[0].name.startswith("destination"))

    @property
    def is_core(self):
        return (self.name in CORE_NAMES or self.can_fail or self.name.startswith(CORE_PREFIXES)
                or "_set_slot" in self.name or "_get_slot" in self.name)

    @property
    def expensive(self):
        return "(expensive)" in self.doc


def _parse_signature(comment):
    """'(op, <a>, [<b>]), text' -> params, variadic, rest"""
    start = comment.find("(")
    if start < 0:
        return [], False, comment
    depth, end = 0, -1
    for i in range(start, len(comment)):
        if comment[i] == "(":
            depth += 1
        elif comment[i] == ")":
            depth -= 1
            if depth == 0:
                end = i
                break
    if end < 0:
        return [], False, comment
    parts = [p.strip() for p in comment[start + 1:end].split(",")][1:]
    params, variadic = [], False
    for part in parts:
        if not part:
            continue
        if "..." in part:
            variadic = True
        name = part.strip("[]<> .")
        params.append(Param(name, part.startswith("[") or "..." in part))
    return params, variadic, comment[end + 1:].lstrip(" ,#")


class Operations:
    def __init__(self, module_system):
        ho = module_system.header_operations
        self.lhs_codes = set(ho.lhs_operations) | set(getattr(ho, "global_lhs_operations", []))
        self.can_fail_codes = set(ho.can_fail_operations)
        self.by_code, self.by_name = {}, {}
        text = (module_system.ms / "header_operations.py").read_text(encoding="utf-8", errors="replace")
        vanilla, _, wse = text.partition(WSE_MARK)
        values = {k: v for k, v in vars(ho).items() if isinstance(v, int) and not k.startswith("_")}
        self._read(vanilla, values, False)
        self._read(wse, values, True)
        for name in ("depth",):
            pass

    def _read(self, text, values, wse):
        pattern = re.compile(r"^([a-z_0-9]+)\s*=\s*[^#\[]+?\s*#\s*(.*)$")
        current = None
        for line in text.splitlines():
            m = pattern.match(line)
            if m:
                name, comment = m.groups()
                code = values.get(name)
                if code is None or name in ("neg", "this_or_next") or code & (NEG | THIS_OR_NEXT):
                    current = None
                    continue
                params, variadic, doc = _parse_signature(comment)
                existing = self.by_code.get(code)
                if existing is not None and existing.name == name:
                    if params and len(params) >= len(existing.params):
                        existing.params = params
                    current = existing
                    continue
                info = OpInfo()
                info.name, info.code, info.params, info.variadic, info.doc = name, code, params, variadic, doc
                info.wse_only = wse and existing is None
                info.vanilla_params = len(params) if not wse else None
                info.lhs = code in self.lhs_codes or name.startswith("val_") and name != "val_not" \
                    or name.startswith("convert_")
                info.can_fail = code in self.can_fail_codes or name in EXTRA_CAN_FAIL
                self.by_code.setdefault(code, info)
                self.by_name[name] = info if existing is None else existing
                current = self.by_code[code]
            elif current is not None:
                more = re.match(r"^\s+#\s?(.*)$", line)
                if more:
                    current.doc += " " + more.group(1)
                elif line.strip():
                    current = None

    def get(self, code):
        return self.by_code.get(code & CODE_MASK)

    def name(self, opcode):
        """Readable name including modifiers, with neq/lt/le shown the way they are written in the source."""
        if not isinstance(opcode, int):
            return repr(opcode)
        info = self.by_code.get(opcode & CODE_MASK)
        base = info.name if info else str(opcode & CODE_MASK)
        prefix = "this_or_next|" if opcode & THIS_OR_NEXT else ""
        if opcode & NEG:
            short = {"eq": "neq", "ge": "lt", "gt": "le"}.get(base)
            return prefix + (short if short else "neg|" + base)
        return prefix + base
