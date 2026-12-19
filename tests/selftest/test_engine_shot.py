"""Screenshot runs (engine shot): argument parsing and the generated test build code. No engine is started."""
import unittest

from mstest import engine


class ShotArguments(unittest.TestCase):
    def test_camera_in_metres_and_degrees(self):
        self.assertEqual(engine.parse_camera("60,10.5,40,-30,90"), [6000, 1050, 4000, -30, 90])
        self.assertIsNone(engine.parse_camera(None))

    def test_camera_needs_five_values(self):
        with self.assertRaises(engine.EngineError):
            engine.parse_camera("1,2,3")

    def test_times_sorted_and_unique(self):
        self.assertEqual(engine.parse_times("12,8,8"), [8, 12])
        for bad in ("", "0", "x"):
            with self.assertRaises((engine.EngineError, ValueError)):
                engine.parse_times(bad)


class ShotBuild(unittest.TestCase):
    def test_initial_menu_moved_off_screen(self):
        text = ("initial_start_new_game_button_position_x = 0.05\n"
                "initial_start_new_game_button_position_y = 0.465\n"
                "initial_game_logo_position_x = -0.031\n"
                "map_button_position_x = 0.05\n")
        out = engine.hide_initial_menu(text)
        self.assertIn("initial_start_new_game_button_position_x = 9.0\n", out)
        self.assertIn("initial_game_logo_position_x = 9.0\n", out)
        self.assertIn("initial_start_new_game_button_position_y = 0.465\n", out)
        self.assertIn("map_button_position_x = 0.05\n", out)

    def test_plugin_formats_with_and_without_shot_scripts(self):
        battle = {"faction1": "fac_a", "faction2": "fac_b", "size": 10, "scene": "scn_x"}
        plain = engine.BATTLE_PLUGIN % dict(battle, extra="")
        shot = engine.BATTLE_PLUGIN % dict(battle, extra=engine.SHOT_SCRIPTS)
        self.assertNotIn("acan_shot_camera", plain)
        self.assertIn('("acan_shot_camera", [', shot)
        self.assertTrue(shot.rstrip().endswith("]"))
        compile(shot, "acan_battle.py", "exec")

    def test_lua_formats(self):
        code = engine.LUA_SHOT % {"times": "8, 12", "day_time": "6.0", "camera": "{6000, 1000, 4000, -30, 0}",
                                  "camera_script": 5, "before_start": "-19.0"}
        self.assertIn("local times, day_time, camera, camera_script = {8, 12}, 6.0, {6000, 1000, 4000, -30, 0}, 5",
                      code)
        self.assertIn('game.sreg[3] = name', code)
        self.assertNotIn("%(", code)


if __name__ == "__main__":
    unittest.main()
