import unittest
from bridge import (make_scene, normalize_palette, normalize_layer_numbers,
                    resolve_style, preset_plan, custom_palette, fast_plan,
                    generate_scene, cached_ai_plan)
from styles import STYLES, STYLE_NAMES, PROFILES
from pathlib import Path
import re
from unittest.mock import patch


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

    def test_normalize_model_palette(self):
        self.assertEqual(normalize_palette(["blue", "0x00ff88", [255, 0, 12]], ""),
                         ["#247BFF", "#00FF88", "#FF000C"])
        self.plan["colors"] = normalize_palette(["invalid"], "aquarium with water")
        self.assertEqual(self.plan["colors"], ["#1479B8", "#42E5FF", "#C5F7FF"])
        self.assertTrue(make_scene(self.request, self.plan))

    def test_normalize_model_numbers(self):
        layer = self.plan["layers"][0]
        layer.update(count=100, color=-2, scale=0, duration=100, amount=float("nan"))
        normalize_layer_numbers(self.plan["layers"])
        self.assertEqual((layer["count"], layer["color"], layer["scale"],
                          layer["duration"], layer["amount"]), (45, 0, 0.15, 5, 12))
        self.assertTrue(make_scene(self.request, self.plan))

    def test_all_styles_generate_valid_scenes(self):
        self.assertEqual(len(STYLES), 132)
        self.assertEqual(len(set(STYLE_NAMES)), 133)
        for style in STYLES:
            with self.subTest(style=style[0]):
                self.assertIn(style[1], PROFILES)
                self.assertEqual(resolve_style(style[0], ""), style)
                scene = make_scene(self.request, preset_plan(style, "decorate"))
                self.assertTrue(scene.endswith(";"))
                self.assertLessEqual(scene.count(";"), 300)

    def test_background_and_custom_color(self):
        self.request["change_background"] = True
        self.plan["colors"] = custom_palette("#12abef")
        scene = make_scene(self.request, self.plan)
        self.assertEqual(self.plan["colors"][1], "#12ABEF")
        self.assertIn(",23,1000,", scene)
        self.request["change_background"] = False
        self.assertNotIn(",23,1000,", make_scene(self.request, self.plan))
        self.assertIsNone(custom_palette("wrong"))

    def test_editor_style_catalog_matches(self):
        header = Path(__file__).with_name("src").joinpath("styles.hpp").read_text(encoding="utf-8")
        self.assertEqual(re.findall(r'"([^"]+)"', header), STYLE_NAMES)

    def test_fast_generation_never_calls_ollama(self):
        self.request["description"] = "Blue water with bubbles, no animation"
        with patch("bridge.plan_with_ai", side_effect=AssertionError("Unexpected AI call")):
            scene, mode = generate_scene(self.request)
        self.assertEqual(mode, "fast")
        self.assertTrue(scene.endswith(";"))
        plan = fast_plan(resolve_style("Auto", self.request["description"]), self.request["description"])
        self.assertEqual(plan["layers"][0]["motif"], "bubble")
        self.assertTrue(all(layer["motion"] == "none" for layer in plan["layers"]))
        self.assertEqual(plan["colors"][1], "#258BFF")

    def test_optional_ai_cache_and_fallback(self):
        self.request.update(description="Aquarium", use_ai=True)
        cached_ai_plan.cache_clear()
        with patch("bridge.plan_with_ai", return_value=self.plan) as model:
            self.assertEqual(generate_scene(self.request)[1], "ai")
            self.assertEqual(generate_scene(self.request)[1], "ai")
            self.assertEqual(model.call_count, 1)
        cached_ai_plan.cache_clear()
        with patch("bridge.plan_with_ai", side_effect=TimeoutError("timeout")):
            self.assertEqual(generate_scene(self.request)[1], "preset")
        cached_ai_plan.cache_clear()


if __name__ == "__main__":
    unittest.main()
