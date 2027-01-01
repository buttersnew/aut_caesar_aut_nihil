"""Vegetation zones of the scene generator: the table fits the module's flora, the campaign map lookup
gives the expected zones, and the scatter keeps plants out of water and inside its budgets."""
import os
import sys
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MODULE = os.path.join(REPO, "Aut_Caesar_Aut_Nihil")
sys.path.insert(1, os.path.join(REPO, "tools", "scene_gen"))

try:
    import numpy as np
    import scipy  # noqa: F401
except ImportError:
    np = None


@unittest.skipIf(np is None, "numpy and scipy are needed")
class FloraZones(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import flora
        import flora_catalogue
        import flora_zones
        cls.zones = flora_zones
        cls.kinds = flora.read_kinds(os.path.join(MODULE, "Data", "flora_kinds.txt"))
        cls.sizes = flora_catalogue.measure(cls.kinds, os.path.join(MODULE, "Resource"))[0]

    def test_table(self):
        self.assertEqual(self.zones.check_table(), [])
        table = self.zones.resolve(self.kinds, self.sizes)
        self.assertEqual(set(table), set(self.zones.PLANTS))
        # no expensive meshes: they are placed by the hundred and have no LODs
        self.assertLess(max(row[5] for rows in table.values() for row in rows), 2000)

    def test_missing_mesh_is_reported(self):
        with self.assertRaises(ValueError):
            self.zones.resolve([k for k in self.kinds if k["name"] != "palm"])

    def test_places(self):
        for name, x, y, zone in (
                ("Roma", -117, 20, "mediterranean"), ("Lutetia", -190, 90, "atlantic"),
                ("Pinnata Castra", -219, 182, "atlantic"), ("Tulifurdum", -140, 119, "central_european"),
                ("Augusta Emerita", -270, 4, "dry_mediterranean"), ("Tur", -3, 120, "pontic_steppe"),
                ("Phasis", 105, 61, "humid_caucasus"), ("Ancyra", 59, 16, "anatolian_iranian"),
                ("Hierosolyma", 87, -56, "levant_margin"), ("Thebae", 82, -121, "river_oasis"),
                ("Ctesiphon", 161, -20, "river_oasis"), ("Palmyra", 110, -28, "desert"),
                ("Axum", 171, -220, "savanna"), ("Zafar", 233, -194, "levant_margin"),
                ("Ma'rib", 237, -177, "desert")):
            terrain, z = self.zones.map_position(MODULE, x, y)
            self.assertEqual(self.zones.zone_at(x, y, terrain, z), zone, name)
        self.assertIsNone(self.zones.zone_at(0, 0, 0))
        # the highlands of Aksum and South Arabia: the same zone on every open terrain but desert
        for terrain in (2, 3, 4):
            self.assertEqual(self.zones.zone_at(171, -220, terrain, 3.5), "savanna")          # Axum
            self.assertEqual(self.zones.zone_at(233, -194, terrain, 3.5), "levant_margin")    # Zafar

    def test_scatter(self):
        import flora_scatter
        n, cell = 80, 5.0
        water = np.zeros((n, n), bool)
        water[:, 38:42] = True
        slope, avoid = np.zeros((n, n)), np.zeros((n, n))
        fields = {r: (~water).astype(float) for r in ("tree", "bush", "rock")}
        for zone in self.zones.ZONES:
            forest = flora_scatter.procedural_forest(zone, (n, n), cell, 1)
            masks = flora_scatter.habitats(forest, slope, water, avoid, cell)
            self.assertTrue((sum(m.astype(int) for m in masks.values()) == ~water).all(), zone)

            def run(**kw):
                return flora_scatter.place(self.kinds, self.sizes, zone, forest, slope, water, avoid,
                                           fields, cell, lambda x, y: np.zeros_like(x), **kw)
            placed, stats, _ = run()
            self.assertEqual(len(placed), sum(stats.values()))
            self.assertTrue(stats["tree"] and stats["bush"], zone)
            self.assertEqual(placed, run()[0])                       # same seed, same scene
            for ki, _name, variant, x, y, _z, _angle, scale in placed:
                self.assertLess(variant, len(self.kinds[ki]["variants"]))
                self.assertFalse(water[int(round(x / cell)), int(round(y / cell))], zone)
                self.assertTrue(0.2 < scale < 2.5, (zone, _name, variant, scale))
            self.assertLessEqual(len(run(max_objects=60)[0]), 65)

    def test_every_trunk_stands_on_dry_ground(self):
        import flora_scatter
        water = np.zeros((20, 20), bool)
        water[12:] = True
        stems = np.array([[0.0, 0.0, -2.0], [10.0, 0.0, -2.0]])

        def stands(angle, slope=0.0):
            return flora_scatter._stands(stems, 50.0, 50.0, angle, 1.0, water, 5.0,
                                         lambda x, y: slope * y)
        self.assertFalse(stands(0.0))                   # second trunk in the water
        self.assertTrue(stands(np.pi))
        self.assertTrue(stands(np.pi / 2, slope=-0.1))  # 1 m lower, the trunk reaches 2 m down
        self.assertFalse(stands(np.pi / 2, slope=-0.5))

    def test_mountains_get_lower_without_plateaus(self):
        import dem
        x, y = np.meshgrid(np.arange(200) * 4.0, np.arange(200) * 4.0, indexing="ij")
        z = 150.0 * np.exp(-((x - 400) ** 2 + (y - 400) ** 2) / (2 * 130.0 ** 2)) \
            + 95.0 * np.exp(-((x - 100) ** 2 + (y - 650) ** 2) / (2 * 60.0 ** 2)) + 0.01 * x
        low, factor = dem.lower_mountains(z, 80.0)
        self.assertAlmostEqual(float(low.max()), 80.0, places=6)
        self.assertEqual(np.unravel_index(low.argmax(), low.shape), np.unravel_index(z.argmax(), z.shape))
        self.assertLess(float((z - low)[z <= 1.0].max()), 0.05)      # shores untouched
        order = np.argsort(z.ravel())
        steps, before = np.diff(low.ravel()[order]), np.diff(z.ravel()[order])
        self.assertTrue((steps >= factor * before - 1e-9).all())      # never flatter than the factor
        self.assertGreater(factor, 0.45)
        self.assertEqual(dem.lower_mountains(z * 0.3, 80.0)[1], 1.0)  # low maps stay as they are

    def test_grass_limit(self):
        import flora
        self.assertAlmostEqual(flora.grass_use(self.kinds, "plain", False, 900, 688)[0], 1.0, places=2)
        self.assertGreater(flora.grass_use(self.kinds, "plain", False, 840, 840)[0], 1.0)
        self.assertLess(flora.grass_use(self.kinds, "mediterranean", False, 900, 900)[0], 0.95)
        self.assertEqual(flora.grass_use(self.kinds, "desert", False, 1000, 1000)[0], 0.0)
        for biome in ("plain", "steppe", "mediterranean"):
            for forest in (False, True):
                self.assertLess(flora.grass_use(self.kinds, biome, forest, 620, 620)[0], 0.7)

    def test_ground_paint_has_no_holes(self):
        import ground
        rng = np.random.default_rng(5)
        n = 60
        slope = 20.0 + 14.0 * np.sin(np.arange(n) / 7.0)[:, None] * np.cos(np.arange(n) / 9.0)[None] \
            + rng.random((n, n)) * 4.0
        water = np.zeros((n, n), bool)
        water[:, 28:32] = True
        for name in ("turf", "steppe", "snow", "desert"):
            base = ground.SPECS.index(name)
            for margin in (1, 2):
                w = ground.natural_weights((n, n), base, 4.0, water=water, slope=slope)
                w = ground.soften(w, 4.0, base, blend=3.0, noise=0.9, octaves=2, min_faces=0.6)
                w = ground.solid_rock(w)
                self.assertTrue(np.allclose(w.sum(axis=0), 1.0))
                stone = w[0] + w[1]
                stone = stone[stone > 0.05]
                self.assertGreater((stone > 0.9).mean(), 0.5)
                self.assertLess(((stone > 0.1) & (stone < 0.9)).mean(), 0.3)
                w8 = ground.quantize(w, base, margin=margin)
                self.assertTrue((w8[:2] > 0).any())
                self.assertEqual(ground.see_through(w8, base), 0.0, (name, margin))
                # what one sees stays the wanted mix
                self.assertLess(np.abs(ground.effective_weights(w8, base) - w).max(), 0.12)
                # the check knows the case that let the sky through in game: opaque layers next to
                # each other over the stone underlay
                opaque = np.where((w8 == ground.COVER_MAX) & (w8[:1] == 255), 255, w8)
                self.assertGreater(ground.see_through(opaque, base), 0.005)


if __name__ == "__main__":
    unittest.main()
