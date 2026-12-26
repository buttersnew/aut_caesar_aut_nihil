"""Differential test (engine campaign --diff): analysis, generated plugin, Lua and result parsing. No engine."""
import json
import sys
import tempfile
import types
import unittest
from pathlib import Path

from mstest import difftest

from .support import ops, program

H = ops()


class Analysis(unittest.TestCase):
    def setUp(self):
        self.prog = program(scripts=[
            ("tested", [
                (H.store_script_param, ":party", 1),
                (H.party_set_slot, ":party", 5, 1),
                (H.str_store_string, 7, "@text"),
                (H.party_stack_get_troop_id, ":troop", ":party", 0),
                (H.assign, "$g_x", 1),
                (H.call_script, "script_helper", ":party"),
            ]),
            ("helper", [
                (H.store_script_param, ":party", 1),
                (H.party_detach, ":party"),
                (H.troop_add_gold, "trp_player", 5),
                (H.set_trigger_result, 1),
            ]),
        ])

    def test_graph_and_outputs(self):
        out = difftest.info(self.prog, ["tested", "missing"])
        self.assertFalse(out["scripts"]["missing"]["exists"])
        tested = out["scripts"]["tested"]
        self.assertEqual(tested["params"], 1)
        self.assertEqual(tested["sregs"], [7])
        self.assertEqual(tested["globals"], ["g_x"])
        self.assertEqual(sorted(tested["closure"]), ["helper", "tested"])
        graph = out["graph"]
        self.assertEqual(graph["tested"]["calls"], ["helper"])
        # Reading operations and slot writes are not recorded; operations that change engine state are.
        self.assertEqual(graph["tested"]["ops"], [])
        self.assertEqual(graph["helper"]["ops"], ["party_detach", "set_trigger_result", "troop_add_gold"])


class Copies(unittest.TestCase):
    GRAPH = {
        "a": {"ops": [], "calls": ["b", "c"]},
        "b": {"ops": ["party_detach"], "calls": []},
        "c": {"ops": [], "calls": ["d"]},
        "d": {"ops": [], "calls": []},
        "h": {"ops": [], "calls": []},
    }
    OLD = {"h": {"ops": ["party_detach"], "calls": ["c"]}}

    def test_reachable_uses_old_helpers(self):
        self.assertEqual(difftest._reachable(["h"], self.GRAPH, self.OLD, {"h"}), {"h", "c", "d"})
        self.assertEqual(difftest._reachable(["h"], self.GRAPH, self.OLD, set()), {"h"})

    def test_copies_only_where_a_recorded_operation_is_reached(self):
        names = {"a", "b", "c", "d"}
        self.assertEqual(difftest._needs_copy(names, self.GRAPH, self.OLD, set(), {"party_detach"}), {"a", "b"})
        self.assertEqual(difftest._needs_copy(names, self.GRAPH, self.OLD, set(), set()), set())


class Source(unittest.TestCase):
    def test_operation_list_of_the_named_script(self):
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / "module_x.py").write_text(
                'scripts = [\n("other", [(1, "x")]),\n("wanted", [\n    (2, ":a"), # note\n    (3, 4),\n]),\n]\n',
                encoding="utf-8")
            text = difftest._source(folder, "module_x.py", "wanted")
            self.assertEqual(eval(text), [(2, ":a"), (3, 4)])
            self.assertIsNone(difftest._source(folder, "module_x.py", "nothing"))

    def test_ignored_slots(self):
        self.assertEqual(difftest.parse_ignored(["faction:slot_x", "party:45"]), [("faction", "slot_x"), ("party", 45)])
        for bad in ("slot_x", "agent:3", "party:"):
            with self.assertRaises(difftest.DiffError):
                difftest.parse_ignored([bad])

    def test_ignored_objects(self):
        self.assertEqual(difftest.parse_objects(["trp_temp_array_c", " p_town_1"]),
                         [("troop", "trp_temp_array_c"), ("party", "p_town_1")])
        for bad in ("temp_array_c", "agent_1", "trp"):
            with self.assertRaises(difftest.DiffError):
                difftest.parse_objects([bad])
        spec = dict(LuaAndResults.SPEC, ignore_objects=[{"kind": "troop", "object": 1234, "text": "trp_x"}])
        self.assertIn('["troop object 1234"] = true', difftest.lua(spec))

    def test_ignored_regs(self):
        self.assertEqual(difftest.parse_regs(["reg1", " 2 "]), [1, 2])
        for bad in ("s1", "reg", "reg128", "-1"):
            with self.assertRaises(difftest.DiffError):
                difftest.parse_regs([bad])
        spec = dict(LuaAndResults.SPEC, ignore_regs=[1])
        self.assertIn('["reg 1"] = true', difftest.lua(spec))
        self.assertIn("reg1", difftest.results(spec, "", "")["ignored"])

    def test_ignored_sregs(self):
        self.assertEqual(difftest.parse_sregs(["s14", " 2 "]), [14, 2])
        for bad in ("reg1", "s", "s128", "-1"):
            with self.assertRaises(difftest.DiffError):
                difftest.parse_sregs([bad])
        spec = dict(LuaAndResults.SPEC, ignore_sregs=[14])
        self.assertIn('["sreg 14"] = true', difftest.lua(spec))
        self.assertIn("s14", difftest.results(spec, "", "")["ignored"])

    def test_ignored_ops(self):
        spec = dict(LuaAndResults.SPEC, ignore_ops=["set_trigger_result"])
        self.assertIn('["op set_trigger_result"] = true', difftest.lua(spec))
        self.assertIn("set_trigger_result", difftest.results(spec, "", "")["ignored"])


class Plugin(unittest.TestCase):
    """The generated W.R.E.C.K. plugin, run on hand-made compiler input."""

    def run_plugin(self, spec, entries):
        folder = tempfile.mkdtemp()
        (Path(folder) / difftest.PLUGIN_JSON).write_text(json.dumps(spec), encoding="utf-8")
        sys.modules["compiler"] = types.SimpleNamespace(register_plugin=lambda *a, **k: None)
        sys.modules["module_fake"] = types.SimpleNamespace(**vars(H))
        namespace = {"__file__": str(Path(folder) / difftest.PLUGIN_PY), "__name__": "acan_difftest"}
        try:
            exec(compile(difftest.PLUGIN, "acan_difftest.py", "exec"), namespace)
        finally:
            del sys.modules["compiler"]
        glob = {"scripts": entries + [(name, list(code)) for name, code in namespace["scripts"]]}
        namespace["preprocess_entities"](glob)
        del sys.modules["module_fake"]
        return {e[0]: e[1] for e in glob["scripts"]}

    def spec(self, **extra):
        spec = {"base": "HEAD", "selftest": False, "warnings": [], "ignore": [], "helpers": [],
                "recorded": ["party_detach", "troop_add_gold"], "run_both": ["troop_add_gold"],
                "copies": ["helper"], "run_copies": ["helper"],
                "scripts": [{"number": 1, "name": "tested", "file": "module_fake.py", "old_file": "module_fake.py",
                             "params": 1, "regs": [0], "sregs": [], "globals": [], "hooks": [],
                             "source": '[(store_script_param, ":p", 1), (party_detach, ":p"), '
                                       '(call_script, "script_helper", ":p"), (call_script, "script_tested", 1)]'}]}
        spec.update(extra)
        return spec

    def entries(self):
        return [
            ("tested", [(H.store_script_param, ":p", 1), (H.call_script, "script_helper", ":p"),
                        (H.call_script, "script_tested", 2)]),
            ("helper", [(H.party_detach, "p_main_party"), (H.troop_add_gold, "trp_player", 1)]),
        ]

    def codes(self, code):
        return [op[0] if isinstance(op, tuple) else op for op in code]

    def test_scratch_parties_are_filled_in_the_old_run(self):
        entries = [("tested", []), ("helper", [(H.party_clear, "p_temp_party_2"), (H.party_clear, "p_town_1")])]
        spec = self.spec(recorded=["party_clear"], run_both=[])
        scripts = self.run_plugin(spec, entries)
        runs = [op[1] for op in scripts["helper_acanrec"] if isinstance(op, tuple) and op[0] == H.party_clear]
        self.assertEqual(runs, ["p_temp_party_2"])

    def test_wrapper_old_and_new(self):
        out = self.run_plugin(self.spec(), self.entries())
        wrapper = out["tested"]
        self.assertIn((H.call_script, "script_tested_old", ":acan_p1"), wrapper)
        self.assertIn((H.call_script, "script_tested_new", ":acan_p1"), wrapper)
        self.assertEqual(wrapper[-1], (H.eq, ":acan_ok", 1))
        self.assertEqual(self.codes(wrapper).count(H.set_random_seed), 2)
        # Old version: from the source text; party_detach only reports, recursion stays in the old version.
        old = out["tested_old"]
        self.assertNotIn(H.party_detach, self.codes(old))
        self.assertIn((H.lua_push_int, 1), old)
        self.assertIn((H.call_script, "script_helper_acanrec", ":p"), old)
        self.assertIn((H.call_script, "script_tested_old", 1), old)
        # New version: the working tree code; recorded operations report and run.
        new = out["tested_new"]
        self.assertIn((H.call_script, "script_helper_acanrun", ":p"), new)
        self.assertIn((H.call_script, "script_tested_new", 2), new)

    def test_copies(self):
        out = self.run_plugin(self.spec(), self.entries())
        old_copy, run_copy = out["helper_acanrec"], out["helper_acanrun"]
        self.assertNotIn(H.party_detach, self.codes(old_copy))  # cannot be undone: not run in the old version
        self.assertIn(H.troop_add_gold, self.codes(old_copy))  # inventory is restored: runs in both
        self.assertIn(H.party_detach, self.codes(run_copy))
        self.assertIn((H.lua_push_int, -1), run_copy)
        self.assertEqual(out["helper"], self.entries()[1][1])  # the original stays as it is

    def test_selftest_mutations(self):
        out = self.run_plugin(self.spec(selftest=True, scripts=[dict(self.spec()["scripts"][0], mutation_reg=99,
                                                                     mutation_sreg=98)]), self.entries())
        new = out["tested_new"]
        self.assertIn((H.neq, "$acan_diff_mutation", 6), new)
        self.assertIn((H.str_store_string, 98, "@{s98}x"), new)

    def test_old_source_error_names_the_script(self):
        spec = self.spec()
        spec["scripts"][0]["source"] = "[(no_such_operation, 1)]"
        with self.assertRaises(Exception) as caught:
            self.run_plugin(spec, self.entries())
        self.assertIn("old version of script tested", str(caught.exception))


class LuaAndResults(unittest.TestCase):
    SPEC = {"base": "HEAD", "selftest": True, "warnings": ["w"], "ignore": [{"kind": "faction", "slot": 70,
                                                                             "text": "faction:slot_x"}],
            "recorded": ["party_detach"], "copies": [], "run_copies": [], "run_both": [],
            "scripts": [{"number": 1, "name": "tested", "regs": [0, 99], "sregs": [], "globals": ["g_x"],
                         "hooks": ["party_detach"]}]}

    def test_lua_formats(self):
        code = difftest.lua(self.SPEC)
        self.assertNotIn("%(", code)
        for name in ("acan_diff_begin", "acan_diff_mid", "acan_diff_end", "acan_diff_record", "acan_dump_diff"):
            self.assertIn("function %s(" % name, code)
        self.assertIn('[1] = {name = "tested", regs = {0, 99}, sregs = {}, gvars = {"g_x"}', code)
        self.assertIn('["faction 70"] = true', code)
        self.assertIn('string.format("%q", v)', code)

    def test_results_and_verdict(self):
        text = ("seed true\nopen 0\nscript 1 tested 50 2 slot=2,op=1\n"
                "selftest 1 none 5 5\nselftest 1 random 6 6\nselftest 1 slot 6 5\n")
        log = "start 1\nDIFF tested call 3: slot: party 1 slot 2 old 0 new 1\n  op: x\nend\n"
        report = difftest.results(self.SPEC, text, log)
        row = report["scripts"][0]
        self.assertEqual((row["calls"], row["differing"], row["categories"]), (50, 2, {"slot": 2, "op": 1}))
        self.assertEqual(report["details"], [["tested call 3: slot: party 1 slot 2 old 0 new 1", "op: x"]])
        ok, problems = difftest.verdict(report)
        self.assertFalse(ok)
        self.assertIn("tested: 2 of 50 calls differ", problems)
        self.assertIn("selftest tested slot: detected in 5 of 6 calls", problems)

    def test_clean_run(self):
        spec = dict(self.SPEC, selftest=False)
        report = difftest.results(spec, "seed true\nopen 0\nscript 1 tested 50 0 \n", "")
        self.assertEqual(difftest.verdict(report), (True, []))
        report = difftest.results(spec, "seed false\nscript 1 tested 0 0\n", "")
        ok, problems = difftest.verdict(report)
        self.assertFalse(ok)
        self.assertEqual(problems, ["seed check failed", "tested was never called"])


if __name__ == "__main__":
    unittest.main()
