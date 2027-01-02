"""Module-wide slot values: writes through a computed slot number must reach the slots they can hit."""
import unittest

from mstest import values as V
from mstest.analysis import Domains


def num(n):
    return V.Value(((n, n),))


class WildSlotWrites(unittest.TestCase):
    def test_direct_write_only(self):
        d = Domains()
        d.add_slot("troop", V.TOP, num(50), num(-1))
        self.assertFalse(d.slot_value("troop", V.TOP, num(50)).contains(3))

    def test_wild_write_reaches_slot_written_directly(self):
        # troop_set_slot, ":troop", ":slot", ":value" with an unknown slot number, plus a direct write elsewhere
        d = Domains()
        d.add_slot("troop", V.TOP, num(50), num(-1))
        d.add_slot("troop", V.TOP, V.TOP, num(3))
        self.assertTrue(d.slot_value("troop", V.TOP, num(50)).contains(3))

    def test_wild_write_outside_its_range_does_not_count(self):
        d = Domains()
        d.add_slot("party", V.TOP, num(300), num(0))
        d.add_slot("party", V.TOP, V.Value(((1000, 5000),)), num(7))
        self.assertFalse(d.slot_value("party", V.TOP, num(300)).contains(7))


if __name__ == "__main__":
    unittest.main()
