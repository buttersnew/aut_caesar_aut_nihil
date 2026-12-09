"""The abstract interpreter on small synthetic scripts. Each case is a bug pattern found in this module."""
import unittest

from . import support

o = support.ops()


def checks(scripts, block="script_s", **kw):
    prog = support.program(scripts=scripts, **kw)
    return [(c, text) for c, text, excuse in support.findings(prog, block, kw.pop("with_domains", False))
            if excuse is None]


class Conditions(unittest.TestCase):
    def test_contradiction(self):
        found = checks([("s", [(o.store_random_in_range, ":x", 0, 10), (o.eq, ":x", 1), (o.eq, ":x", 2)])])
        self.assertIn(("never", "(eq, :x, 2)"), found)

    def test_duplicate_else_branch(self):
        # module_scripts.py:17115 before the fix: the same range tested twice
        code = [(o.store_random_in_range, ":slot", 0, 10),
                o.try_begin, (o.is_between, ":slot", 0, 4), (o.assign, ":m", 1),
                o.else_try, (o.is_between, ":slot", 0, 4), (o.assign, ":m", 2),
                o.try_end]
        self.assertIn(("never", "(is_between, :slot, 0, 4)"), checks([("s", code)]))

    def test_range_order_in_else_chain(self):
        # module_presentations.py:4669: "< 15" before "< -5"
        code = [(o.store_random_in_range, ":r", -100, 101),
                o.try_begin, (o.lt, ":r", 15), (o.assign, ":a", 1),
                o.else_try, (o.lt, ":r", -5), (o.assign, ":a", 2),
                o.try_end]
        self.assertIn(("never", "(lt, :r, -5)"), checks([("s", code)]))

    def test_or_of_two_inequalities_is_always_true(self):
        code = [(o.store_random_in_range, ":x", 0, 10),
                (o.this_or_next | o.neq, ":x", 1), (o.neq, ":x", 2)]
        self.assertIn(("always", "(neq, :x, 2)"), checks([("s", code)]))

    def test_missing_operand_counts_as_zero(self):
        # (is_between, minor_towns_begin, minor_towns_end) without the value: "between trp_c and 0" never holds
        found = checks([("s", [(o.is_between, "trp_b", "trp_c")])], troops=("player", "a", "b", "c"))
        self.assertIn(("never", '(is_between, "trp_b", "trp_c")'), found)

    def test_variable_against_itself_after_assignment(self):
        code = [(o.store_script_param, ":a", 1), (o.assign, ":b", ":a"), (o.neq, ":a", ":b")]
        self.assertIn(("never", "(neq, :a, :b)"), checks([("s", code)]))

    def test_unrelated_values_stay_open(self):
        code = [(o.store_script_param, ":a", 1), (o.store_script_param, ":b", 2), (o.eq, ":a", ":b")]
        self.assertEqual(checks([("s", code)]), [])

    def test_literal_switch_is_excused(self):
        prog = support.program(scripts=[("s", [(o.eq, 1, 0), (o.assign, ":x", 1)])])
        self.assertEqual(support.findings(prog, "script_s"), [("never", "(eq, 1, 0)", "switch")])


class Branches(unittest.TestCase):
    def test_else_after_unconditional_branch(self):
        code = [o.try_begin, (o.assign, ":x", 1), o.else_try, (o.assign, ":x", 2), o.try_end]
        self.assertIn(("dead-else", "(else_try)"), checks([("s", code)]))

    def test_else_after_can_fail_script_is_reachable(self):
        scripts = [("cf_maybe", [(o.store_random_in_range, ":r", 0, 2), (o.eq, ":r", 0)]),
                   ("s", [o.try_begin, (o.call_script, "script_cf_maybe"), (o.assign, ":x", 1),
                          o.else_try, (o.assign, ":x", 2), o.try_end])]
        self.assertEqual(checks(scripts), [])

    def test_loop_flag_settles(self):
        code = [(o.assign, ":found", 0),
                (o.try_for_range, ":i", 0, 10), (o.eq, ":found", 0), (o.eq, ":i", 5), (o.assign, ":found", 1),
                o.try_end,
                (o.eq, ":found", 1)]
        self.assertEqual(checks([("s", code)]), [])

    def test_local_set_in_one_branch_only(self):
        # module_scripts.py:53768: :slot is only assigned in the other branch
        code = [(o.store_script_param, ":leader", 1),
                o.try_begin, (o.eq, ":leader", 0), (o.assign, ":slot", 5), (o.assign, ":y", ":slot"),
                o.else_try, (o.assign, ":z", ":slot"),
                o.try_end]
        found = checks([("s", code)])
        self.assertIn(("maybe-unset", "(assign, :z, :slot)"), found)
        self.assertNotIn(("maybe-unset", "(assign, :y, :slot)"), found)

    def test_local_set_on_every_path(self):
        code = [(o.store_script_param, ":a", 1),
                o.try_begin, (o.eq, ":a", 0), (o.assign, ":x", 1), o.else_try, (o.assign, ":x", 2), o.try_end,
                (o.assign, ":y", ":x")]
        self.assertEqual(checks([("s", code)]), [])

    def test_empty_loop_and_random_range(self):
        found = checks([("s", [(o.try_for_range, ":i", 5, 0), (o.assign, ":x", 1), o.try_end,
                               (o.store_random_in_range, ":r", 3, 0)])])
        self.assertIn(("dead-loop", "(try_for_range, :i, 5, 0)"), found)
        self.assertIn(("empty-random", "(store_random_in_range, :r, 3, 0)"), found)


class ModuleWide(unittest.TestCase):
    def test_global_chain_with_a_gap(self):
        # $senate_events: events 0..4 count up, 5 is never handled, so 6 is never reached
        chain = [o.try_begin]
        for n in (0, 1, 2, 3, 4, 6, 7):
            if n:
                chain.append(o.else_try)
            chain += [(o.eq, "$events", n), (o.val_add, "$events", 1)]
        chain.append(o.try_end)
        prog = support.program(scripts=[("s", chain)])
        found = [(c, t) for c, t, e in support.findings(prog, "script_s", with_domains=True) if e is None]
        self.assertIn(("never", "(eq, $events, 6)"), found)

    def test_global_never_set_is_zero(self):
        prog = support.program(scripts=[("s", [(o.eq, "$never_set", 1), (o.assign, ":x", 1)])])
        found = [(c, t) for c, t, e in support.findings(prog, "script_s", with_domains=True)]
        self.assertIn(("never", "(eq, $never_set, 1)"), found)
        self.assertEqual(support.findings(prog, "script_s"), [], "without module knowledge nothing is known")

    def test_parameter_values_from_callers(self):
        scripts = [("s", [(o.store_script_param, ":mode", 1),
                          o.try_begin, (o.eq, ":mode", 3), (o.assign, ":x", 1), o.try_end]),
                   ("a", [(o.call_script, "script_s", 1)]), ("b", [(o.call_script, "script_s", 2)])]
        prog = support.program(scripts=scripts)
        found = [(c, t) for c, t, e in support.findings(prog, "script_s", with_domains=True)]
        self.assertIn(("never", "(eq, :mode, 3)"), found)


class Chances(unittest.TestCase):
    def test_probability_of_a_roll(self):
        prog = support.program(scripts=[("s", [(o.store_random_in_range, ":r", 0, 100), (o.lt, ":r", 5),
                                               (o.assign, ":x", 1)])])
        notes, state = support.notes(prog, "script_s")
        self.assertAlmostEqual(notes[0].low, 0.05)
        self.assertAlmostEqual(notes[0].high, 0.05)
        self.assertAlmostEqual(state.high, 0.05)

    def test_probability_through_an_else_chain(self):
        code = [(o.store_random_in_range, ":r", 0, 4), o.try_begin, (o.eq, ":r", 0), (o.assign, ":x", 1),
                o.else_try, (o.eq, ":r", 1), (o.assign, ":x", 2), o.try_end]
        notes, state = support.notes(support.program(scripts=[("s", code)]), "script_s")
        self.assertAlmostEqual(notes[1].low, 1 / 3)   # given that the first branch failed
        self.assertAlmostEqual(notes[1].reach_low, 0.75)

    def test_unknown_state_gives_bounds(self):
        code = [(o.store_random_in_range, ":r", 0, 10), (o.eq, ":r", 0), (o.eq, "$flag", 1)]
        notes, state = support.notes(support.program(scripts=[("s", code)]), "script_s")
        self.assertAlmostEqual(state.low, 0.0)
        self.assertAlmostEqual(state.high, 0.1)


class Operands(unittest.TestCase):
    def operand_checks(self, scripts):
        from mstest import checks as C
        checker = C.Checker(support.program(scripts=scripts))
        checker.operands()
        return [(r.check, r.level, r.op) for r in checker.results]

    def test_neg_on_call_script(self):
        # module_scripts.py get_closest_port: (neg|call_script, "script_cf_party_is_in_red_sea", ...) let only
        # Red Sea ports through, because the engine ignores neg on call_script
        scripts = [("cf_maybe", [(o.store_script_param, ":p", 1), (o.eq, ":p", 1)]),
                   ("s", [(o.neg | o.call_script, "script_cf_maybe", 1)])]
        found = self.operand_checks(scripts)
        self.assertIn(("neg-call-script", "error", '(neg|call_script, "script_cf_maybe", 1)'), found)

    def test_plain_call_script_is_fine(self):
        scripts = [("cf_maybe", [(o.store_script_param, ":p", 1), (o.eq, ":p", 1)]),
                   ("s", [(o.call_script, "script_cf_maybe", 1)])]
        self.assertNotIn("neg-call-script", [c for c, _, _ in self.operand_checks(scripts)])


if __name__ == "__main__":
    unittest.main()
