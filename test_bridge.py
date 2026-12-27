import unittest
from bridge import make_scene


class SceneTests(unittest.TestCase):
    def setUp(self):
        self.request = {
            "objects": [{"x": 100, "y": 100, "w": 30, "h": 30},
                        {"x": 600, "y": 250, "w": 30, "h": 30}],
            "used_groups": [100, 101],
            "used_colors": [900, 901],
        }
        self.plan = {
            "colors": ["#137da3", "#6de5ff", "#c4ffff"],
            "layers": [{"motif": "bubble", "layout": "scatter", "count": 10,
                        "scale": 0.8, "color": 1, "motion": "drift",
                        "duration": 2, "amount": 12}],
        }

    def test_drift_and_free_ids(self):
        scene = make_scene(self.request, self.plan)
        lines = scene.split(";")[:-1]
        self.assertEqual(len(lines), 15)
        self.assertTrue(lines[0].startswith("1,899,"))
        self.assertIn(",23,902,", lines[0])
        self.assertIn(",57,102", scene)
        self.assertEqual(sum(line.startswith("1,901,") for line in lines), 2)

    def test_all_motion_types(self):
        for motion, trigger in [("pulse", 1006), ("rotate", 1346), ("drift", 901)]:
            self.plan["layers"][0]["motion"] = motion
            self.assertIn(f"1,{trigger},", make_scene(self.request, self.plan))

    def test_reject_bad_plan(self):
        self.plan["layers"][0]["motif"] = "unknown"
        with self.assertRaises(ValueError):
            make_scene(self.request, self.plan)

    def test_reject_unbounded_geometry(self):
        self.request["objects"][1]["x"] = 90000
        with self.assertRaises(ValueError):
            make_scene(self.request, self.plan)

    def test_reject_invalid_palette(self):
        self.plan["colors"][0] = "not a color"
        with self.assertRaises(ValueError):
            make_scene(self.request, self.plan)


if __name__ == "__main__":
    unittest.main()
