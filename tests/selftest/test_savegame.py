"""Savegame compatibility: which structural changes break existing savegames."""
import unittest

from mstest.runner import savegame_changes


class Triggers(unittest.TestCase):
    def test_edit_in_place_is_fine(self):
        self.assertEqual(savegame_changes({"trigger": ["24 a", "24 B", "1 c"]}, {"trigger": ["24 a", "24 b", "1 c"]}), [])

    def test_appending_is_fine(self):
        self.assertEqual(savegame_changes({"trigger": ["a", "b", "c"]}, {"trigger": ["a", "b"]}), [])

    def test_inserting_in_the_middle_breaks(self):
        self.assertTrue(savegame_changes({"trigger": ["a", "x", "b"]}, {"trigger": ["a", "b"]}))

    def test_removing_breaks(self):
        self.assertTrue(savegame_changes({"trigger": ["a"]}, {"trigger": ["a", "b"]}))


class Entities(unittest.TestCase):
    def test_new_troop_at_the_end_is_fine(self):
        self.assertEqual(savegame_changes({"trp": ["player", "a", "b"]}, {"trp": ["player", "a"]}), [])

    def test_troop_inserted_breaks(self):
        self.assertTrue(savegame_changes({"trp": ["player", "x", "a"]}, {"trp": ["player", "a"]}))


if __name__ == "__main__":
    unittest.main()
