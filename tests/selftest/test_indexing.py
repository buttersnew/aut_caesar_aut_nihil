"""The checks on computed indexes and constant layout. Each case is a bug that was fixed in this module."""
import tempfile
import unittest
from pathlib import Path

from . import support

o = support.ops()


def run_checks(folder, code, constants="", **lists):
    """All findings of the Checker for one script "s" written in module_test.py: [(check, level, detail)]."""
    from mstest import checks as C
    ops = support.module_folder(folder, constants, code)
    troops = lists.pop("troops", ("player",))
    quests = lists.pop("quests", ())
    prog = support.program(scripts=[("s", ops)], troops=troops, quests=quests, folder=folder, lists=lists)
    checker = C.Checker(prog)
    checker.flow()
    checker.indexing()
    checker.layout()
    return [(r.check, r.level, r.detail) for r in checker.results]


def only(found, check):
    return [(level, detail) for c, level, detail in found if c == check]


class Base(unittest.TestCase):
    def setUp(self):
        self._dir = tempfile.TemporaryDirectory()
        self.folder = Path(self._dir.name)

    def tearDown(self):
        self._dir.cleanup()


class SlotOverlap(Base):
    # 3813107: slot_faction_neighbors_begin + kingdom ran into slot_faction_government_type
    CONSTANTS = "slot_faction_neighbors_begin = 190\nslot_faction_government_type = 195\n"
    FACTIONS = ["no_faction"] + ["kingdom_%d" % n for n in range(1, 10)] + ["outlaws", "deserters"]

    def code(self):
        return [((o.try_for_range, ":f", "fac_kingdom_1", "fac_outlaws"), '(try_for_range, ":f", "fac_kingdom_1", "fac_outlaws"),'),
                ((o.store_add, ":slot", 190, ":f"), '(store_add, ":slot", slot_faction_neighbors_begin, ":f"),'),
                ((o.faction_set_slot, ":f", ":slot", 1), '(faction_set_slot, ":f", ":slot", 1),'),
                (o.try_end, "(try_end),")]

    def test_array_runs_into_named_slot(self):
        found = only(run_checks(self.folder, self.code(), self.CONSTANTS, factions=self.FACTIONS), "slot-overlap")
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0][0], "error")
        self.assertIn("slot_faction_government_type (195)", found[0][1])

    def test_array_with_room(self):
        constants = "slot_faction_neighbors_begin = 190\nslot_faction_government_type = 230\n"
        found = only(run_checks(self.folder, self.code(), constants, factions=self.FACTIONS), "slot-overlap")
        self.assertEqual(found, [])

    def test_named_elements_of_the_same_array(self):
        # slot_center_walker_0_type + walker number reaches slot_center_walker_1_type on purpose
        constants = "slot_center_walker_0_type = 140\nslot_center_walker_1_type = 141\nslot_center_walker_2_type = 142\n"
        code = [((o.try_for_range, ":w", 0, 3), '(try_for_range, ":w", 0, 3),'),
                ((o.store_add, ":slot", 140, ":w"), '(store_add, ":slot", slot_center_walker_0_type, ":w"),'),
                ((o.party_set_slot, "p_main_party", ":slot", 1), '(party_set_slot, "p_main_party", ":slot", 1),'),
                (o.try_end, "(try_end),")]
        found = only(run_checks(self.folder, code, constants, parties=["main_party"]), "slot-overlap")
        self.assertEqual(found, [])


class ParallelLists(Base):
    # df104b4: the Batavian town watch string sat at another place than its party template
    PTS = ["none"] + ["culture_%s_town_watch" % n for n in ("1", "2", "3", "4_1", "4", "5", "6")] + ["end"]

    def code(self):
        return [((o.store_script_param, ":pt", 1), '(store_script_param, ":pt", 1),'),
                ((o.is_between, ":pt", "pt_culture_1_town_watch", "pt_end"), '(is_between, ":pt", "pt_culture_1_town_watch", "pt_end"),'),
                ((o.store_sub, ":i", ":pt", "pt_culture_1_town_watch"), '(store_sub, ":i", ":pt", "pt_culture_1_town_watch"),'),
                ((o.val_add, ":i", "str_culture_1_town_watch"), '(val_add, ":i", "str_culture_1_town_watch"),'),
                ((o.str_store_string, 1, ":i"), '(str_store_string, s1, ":i"),')]

    def test_order_differs(self):
        strings = ["no_string"] + ["culture_%s_town_watch" % n for n in ("1", "2", "3", "4", "5", "6", "4_1")]
        found = only(run_checks(self.folder, self.code(), party_templates=self.PTS, strings=strings), "parallel-order")
        self.assertEqual(len(found), 1)
        self.assertIn("do not line up by name: pt_culture_4_1_town_watch -> str_culture_4_town_watch", found[0][1])

    def test_same_order(self):
        strings = ["no_string"] + ["culture_%s_town_watch" % n for n in ("1", "2", "3", "4_1", "4", "5", "6")]
        found = run_checks(self.folder, self.code(), party_templates=self.PTS, strings=strings)
        self.assertEqual(only(found, "parallel-order") + only(found, "id-out-of-block"), [])


class BlockEnd(Base):
    # 850fe55: slave traders existed for towns 1-49 only, later towns got unrelated troops
    PARTIES = ["main_party"] + ["town_%d" % n for n in range(1, 7)] + ["castle_1", "castle_2"]

    def code(self):
        return [((o.store_script_param, ":party", 1), '(store_script_param, ":party", 1),'),
                ((o.is_between, ":party", "p_town_1", "p_castle_1"), '(is_between, ":party", "p_town_1", "p_castle_1"),'),
                ((o.store_sub, ":offset", ":party", "p_town_1"), '(store_sub, ":offset", ":party", "p_town_1"),'),
                ((o.store_add, ":trader", "trp_town_1_slave_trader", ":offset"), '(store_add, ":trader", "trp_town_1_slave_trader", ":offset"),'),
                ((o.troop_set_slot, ":trader", 1, 1), '(troop_set_slot, ":trader", 1, 1),')]

    def test_block_ends_too_early(self):
        troops = ["player"] + ["town_%d_slave_trader" % n for n in range(1, 5)] + ["lord_a", "lord_b", "lord_c"]
        found = only(run_checks(self.folder, self.code(), troops=troops, parties=self.PARTIES), "id-out-of-block")
        self.assertEqual(len(found), 1)
        self.assertIn("end at p_town_4 -> trp_town_4_slave_trader", found[0][1])

    def test_block_past_end_of_list(self):
        troops = ["player"] + ["town_%d_slave_trader" % n for n in range(1, 5)]
        found = only(run_checks(self.folder, self.code(), troops=troops, parties=self.PARTIES), "id-out-of-block")
        self.assertEqual(len(found), 1)
        self.assertIn("past the end of the list", found[0][1])

    def test_complete_block(self):
        troops = ["player"] + ["town_%d_slave_trader" % n for n in range(1, 7)] + ["lord_a"]
        found = run_checks(self.folder, self.code(), troops=troops, parties=self.PARTIES)
        self.assertEqual(only(found, "id-out-of-block") + only(found, "parallel-order"), [])


class ZeroSentinel(Base):
    # a84a666: (gt, ":other_quest", 0) skipped the first quest; store_partner_quest gives -1 for none
    QUESTS = ("scout_waypoints", "deliver_message")

    def test_zero_is_a_real_quest(self):
        code = [((o.store_partner_quest, ":q"), '(store_partner_quest, ":q"),'),
                ((o.gt, ":q", 0), '(gt, ":q", 0),'),
                ((o.assign, "$g_other_quest", ":q"), '(assign, "$g_other_quest", ":q"),')]
        found = only(run_checks(self.folder, code, quests=self.QUESTS), "zero-sentinel")
        self.assertEqual(len(found), 1)
        self.assertIn("qst_scout_waypoints", found[0][1])

    def test_minus_one_test(self):
        code = [((o.store_partner_quest, ":q"), '(store_partner_quest, ":q"),'),
                ((o.ge, ":q", 0), '(ge, ":q", 0),'),
                ((o.assign, "$g_other_quest", ":q"), '(assign, "$g_other_quest", ":q"),')]
        self.assertEqual(only(run_checks(self.folder, code, quests=self.QUESTS), "zero-sentinel"), [])

    def test_troop_zero_is_left_out_on_purpose(self):
        code = [((o.troop_get_upgrade_troop, ":u", "trp_a", 0), '(troop_get_upgrade_troop, ":u", "trp_a", 0),'),
                ((o.gt, ":u", 0), '(gt, ":u", 0),'),
                ((o.assign, "$x", ":u"), '(assign, "$x", ":u"),')]
        self.assertEqual(only(run_checks(self.folder, code, troops=("player", "a")), "zero-sentinel"), [])


class RangeEnd(Base):
    # 59cd4b0: p_provinces_end stopped before Mauretania Tingitana
    def test_member_after_end(self):
        constants = "p_hisp = 1\np_afrc = 2\n\n## added later\np_maur_ting = 3\n\np_provinces_end = p_afrc + 1\n"
        found = only(run_checks(self.folder, [], constants), "range-end")
        self.assertEqual(len(found), 1)
        self.assertIn("p_maur_ting = 3 is not below p_provinces_end = 3", found[0][1])

    def test_end_after_last_member(self):
        constants = "p_hisp = 1\np_afrc = 2\np_maur_ting = 3\np_provinces_end = p_maur_ting + 1\n"
        self.assertEqual(only(run_checks(self.folder, [], constants), "range-end"), [])

    def test_begin_end_block(self):
        constants = "slot_x_begin = 10\nslot_x_a = 11\nslot_x_b = 25\nslot_x_end = 20\n"
        found = only(run_checks(self.folder, [], constants), "range-end")
        self.assertEqual(len(found), 1)
        self.assertIn("slot_x_b = 25", found[0][1])


class StaleIds(Base):
    # 356e5df: module_troops.py took item numbers from IDs/ID_items.py, which a single compile leaves outdated
    def test_bare_names_of_moved_ids(self):
        from mstest import compiling
        (self.folder / "module_troops.py").write_text(
            "from IDs.ID_items import *\nfrom IDs.ID_factions import *\n"
            "chest = [itm_sword, \"itm_shield\", itm_bow]  # itm_axe\n", encoding="utf-8")
        found = compiling.stale_id_uses(self.folder, {"items": ["itm_sword", "itm_shield", "itm_axe"],
                                                      "scenes": ["scn_x"]})
        self.assertEqual(found, [("module_troops.py", 1, "items", ["itm_sword"])])


if __name__ == "__main__":
    unittest.main()
