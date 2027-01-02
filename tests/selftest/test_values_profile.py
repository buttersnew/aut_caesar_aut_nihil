"""Value domain and the profiler file reader."""
import tempfile
import unittest
from pathlib import Path

from mstest import profile, values as V


class Values(unittest.TestCase):
    def test_join_and_meet(self):
        a = V.join(V.const(1), V.const(3))
        self.assertEqual(a.iv, ((1, 1), (3, 3)))
        self.assertEqual(V.join(a, V.const(2)).iv, ((1, 3),))
        self.assertEqual(V.meet(V.between(0, 10), V.between(5, 20)).iv, ((5, 10),))

    def test_engine_division_truncates_toward_zero(self):
        self.assertEqual(V.binary("div", V.const(-7), V.const(2)).iv, ((-3, -3),))
        self.assertEqual(V.binary("mod", V.const(-7), V.const(2)).iv, ((-1, -1),))

    def test_infinity_stays_infinite(self):
        self.assertEqual(V.binary("add", V.TOP, V.const(5)).iv, V.TOP.iv)

    def test_compare_uniform(self):
        roll = V.uniform(0, 99)
        verdict, *_, low, high = V.compare_ge(roll, V.const(90))
        self.assertIsNone(verdict)
        self.assertAlmostEqual(low, 0.10)
        self.assertEqual(V.compare_ge(roll, V.const(0))[0], True)
        self.assertEqual(V.compare_gt(roll, V.const(99))[0], False)

    def test_between_with_shifted_roll(self):
        roll = V.binary("add", V.uniform(0, 9), V.const(10))
        verdict, _, _, low, high = V.compare_between(roll, V.const(10), V.const(15))
        self.assertAlmostEqual(low, 0.5)


class ProfileFiles(unittest.TestCase):
    def test_v2_round_trip(self):
        events = [("frame", 0), ("start", "Simple Trigger [3]", 100), ("start", "Script [5] foo", 150), ("end", 250),
                  ("end", 400), ("mark", "m", 420), ("frame", 500), ("start", "Simple Trigger [3]", 600), ("end", 1600)]
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "t.wseprfb"
            path.write_bytes(profile.encode_v2(events, frequency=1000))
            result = profile.read(path)
        trigger = result.entries["Simple Trigger [3]"]
        self.assertEqual(trigger.calls, 2)
        self.assertAlmostEqual(trigger.total_time, 1300.0)
        self.assertAlmostEqual(trigger.self_time, 1200.0)
        self.assertEqual(result.entries["Script [5] foo"].callers, {"Simple Trigger [3]": 1})
        self.assertEqual(result.frames, 2)
        self.assertEqual(result.markers, [("m", 420.0)])
        self.assertTrue(result.complete)
        self.assertEqual(result.problems, [])

    def test_rejects_other_files(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "x.wseprfb"
            path.write_bytes(b"not a profile at all" * 4)
            with self.assertRaises(profile.FormatError):
                profile.read(path)


if __name__ == "__main__":
    unittest.main()
