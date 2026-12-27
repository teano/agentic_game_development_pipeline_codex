#!/usr/bin/env python3
"""Offline CLI checks for the bundled visual comparison helper."""

import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from PIL import Image, ImageDraw

TOOL = Path(__file__).resolve().parents[1] / "skills/gamedev-pipeline/scripts/compare_visual.py"


class VisualComparisonTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        self.left = self.folder / "макет.png"
        self.right = self.folder / "current frame.png"
        self.out = self.folder / "pair.png"
        self.data = self.folder / "fields.json"
        Image.new("RGB", (210, 80), "navy").save(self.left)
        Image.new("RGB", (210, 80), "orange").save(self.right)

    def invoke(self, *args, fail=False, disable_cv=False, stdin=None):
        cmd = [sys.executable, "-B"]
        if disable_cv:
            cmd += ["-c", "import runpy,sys;sys.modules['cv2']=None;"
                    "sys.argv=sys.argv[1:];runpy.run_path(sys.argv[0],run_name='__main__')"]
        proc = subprocess.run(
            [*cmd, str(TOOL), self.left, self.right, self.out, *args],
            cwd=self.folder, input=stdin, capture_output=True, timeout=20,
        )
        self.assertEqual(proc.returncode, 2 if fail else 0, proc.stderr)
        if fail:
            self.assertNotIn(b"Traceback", proc.stderr)
            return
        return json.loads(proc.stdout)

    def test_interior_sample_exposes_grain_and_steps_on_each_axis(self):
        for kind in ("grain", "bands"):
            with self.subTest(kind=kind):
                self.out = self.folder / (kind + ".png")
                for path, changed in [(self.left, False), (self.right, True)]:
                    im = Image.new("RGB", (37, 13))
                    for y in range(13):
                        for x in range(37):
                            value = x * 4
                            if changed and 2 <= x < 35 and 2 <= y < 11:
                                value = (value + (8 if (x+y)%2 else -8)
                                         if kind == "grain" else value // 32 * 32)
                            im.putpixel((x, y), (value, value, value))
                    im.save(path)
                result = self.invoke("--sample", "3", "3", "31", "7", disable_cv=True)
                a, b = (result["sample"][k] for k in ("reference", "actual"))
                self.assertEqual(a["horizontal"]["mean_step"], 4)
                self.assertEqual(a["vertical"]["maximum_step"], 0)
                self.assertEqual(a["horizontal"]["mean_bend"], 0)
                self.assertGreater(b["horizontal"]["mean_bend"], 0)
                if kind == "grain":
                    self.assertGreater(b["vertical"]["mean_step"], 0)
                else:
                    self.assertGreater(b["horizontal"]["equal_fraction"], 0.8)

    def test_sample_rejects_bad_geometry_without_writing(self):
        for box in (("-1", "0", "6", "6"), ("0", "0", "2", "6"),
                    ("0", "79", "4", "4")):
            self.invoke("--sample", *box, fail=True)
            self.assertFalse(self.out.exists())
        Image.new("RGB", (209, 80)).save(self.left)
        self.invoke("--sample", "1", "1", "4", "4", fail=True)
        self.assertFalse(self.out.exists())

    def test_native_scale_unequal_sizes_and_alpha(self):
        Image.new("RGBA", (90, 110), (255, 0, 0, 128)).save(self.left)
        raw = self.left.read_bytes()
        meta = self.invoke("--matte", "#0000FF")
        self.assertFalse(meta["same_size"])
        self.assertNotIn("pixel_estimates", meta)
        self.assertEqual(meta["reference"]["sha256"], hashlib.sha256(raw).hexdigest())
        self.assertEqual(self.left.read_bytes(), raw)
        with Image.open(self.out) as pair:
            for (x, y), w, h, color in zip(meta["origins"], (90, 210), (110, 80),
                                            ((128, 0, 127), (255, 165, 0))):
                self.assertEqual(pair.crop((x, y, x + w, y + h)).getcolors(), [(w * h, color)])

    def test_structured_evidence_and_literal_text(self):
        self.data.write_text(json.dumps({
            "reference": {"a": {"text": "Игра ", "bounds": [10, 4, 25, 12]},
                          "b": {"text": "OK"}, "c": {"text": "Continue"}},
            "actual": {"a": {"text": "Игра", "bounds": [5, 6, 25, 14]},
                       "b": {"text": "OK"}, "d": {"text": "Extra"}}
        }), encoding="utf-8-sig")
        meta = self.invoke("--data", self.data, "--measure")
        self.assertIn("Skipped", meta["pixel_estimates"])
        elements = meta["elements"]
        self.assertEqual(elements["a"]["text"]["reference"], "Игра ")
        self.assertEqual(elements["a"]["bounds"]["delta"], [-5, 2, 0, 2])
        self.assertEqual(elements["b"]["text"], "equal")
        self.assertEqual(elements["c"]["text"]["missing_in_data"], "actual")
        self.assertEqual(elements["d"]["text"]["missing_in_data"], "reference")

    def test_stdin_does_not_require_a_metadata_file(self):
        raw = b'{"reference":{"cta":{"text":"Continue"}},"actual":{"cta":{"text":"Contiune"}}}'
        result = self.invoke("--data", "-", stdin=raw)
        self.assertEqual(result["data_sha256"], hashlib.sha256(raw).hexdigest())
        self.assertEqual(result["elements"]["cta"]["text"]["actual"], "Contiune")
        self.assertFalse(self.data.exists())

    def test_orientation_applies_before_comparison(self):
        frame = Image.new("RGB", (80, 210))
        exif = frame.getexif()
        exif[274] = 6
        frame.save(self.left, format="JPEG", exif=exif)
        meta = self.invoke()
        self.assertTrue(meta["same_size"])
        self.assertEqual(meta["reference"]["size"], [210, 80])

    def test_skip_delta_when_geometry_is_not_comparable(self):
        Image.new("RGB", (110, 100)).save(self.right)
        box = {"title": {"bounds": [0, 0, 10, 15]}}
        self.data.write_text(json.dumps({"reference": box, "actual": box}))
        self.assertNotIn("delta", self.invoke("--data", self.data)["elements"]["title"]["bounds"])

    def test_bad_data_does_not_create_output(self):
        for bad in ['{"reference":{},"reference":{},"actual":{}}',
                    '{"reference":{"x":{"bounds":[1,2,-3,4]}},"actual":{}}',
                    '{"reference":{"x":{"text":null}},"actual":{}}']:
            with self.subTest(data=bad):
                self.data.write_text(bad)
                self.invoke("--data", self.data, fail=True)
                self.assertFalse(self.out.exists())

    def test_existing_file_is_untouched(self):
        self.out = self.left
        raw = self.left.read_bytes()
        self.invoke(fail=True)
        self.assertEqual(self.out.read_bytes(), raw)

    def test_no_silent_first_frame(self):
        Image.new("RGB", (20, 20)).save(
            self.right, format="GIF", save_all=True,
            append_images=[Image.new("RGB", (20, 20), "white")])
        self.invoke(fail=True)
        self.assertFalse(self.out.exists())

    def test_missing_optional_backend_keeps_pair(self):
        meta = self.invoke("--measure", disable_cv=True)
        self.assertIn("Unavailable", meta["pixel_estimates"])
        self.assertTrue(self.out.is_file())

    def test_layer_edges_ignore_transparent_rgb_and_keep_source_coordinates(self):
        layer = self.folder / "overlay.png"
        img = Image.new("RGBA", (30, 20), (255, 255, 255, 0))
        draw = ImageDraw.Draw(img)
        draw.rectangle((4, 2, 10, 4), fill=(20, 45, 70, 255))
        draw.line((5, 4, 9, 4), fill=(240, 230, 220, 210))
        draw.point((11, 5), fill=(50, 20, 30, 240))
        img.save(layer)
        report = self.invoke("--layer", layer, "--limit", "1", "--matte", "#000000")
        result = report["layers"][0]
        if "unavailable" in result:
            self.skipTest(result["unavailable"])
        self.assertEqual(result["components"], 2)
        self.assertEqual(len(result["regions"]), 1)
        region = result["regions"][0]
        self.assertEqual(region["bounds"], [4, 2, 7, 3])
        self.assertEqual(region["area"], 21)
        self.assertEqual(region["edges"]["bottom"], [7, 240, 230, 220])
        self.assertEqual(region["edges"]["left"], [3, 20, 45, 70])
        self.assertEqual(result["sha256"], hashlib.sha256(layer.read_bytes()).hexdigest())

    def test_layers_keep_empty_and_opaque_inputs_distinct(self):
        empty = self.folder / "empty.png"
        Image.new("RGBA", (16, 8)).save(empty)
        layers = self.invoke("--layer", empty, "--layer", self.left)["layers"]
        self.assertEqual(len(layers), 2)
        self.assertEqual(layers[0]["components"], 0)
        self.assertEqual(layers[0]["regions"], [])
        self.assertIn("opaque", layers[1]["unavailable"])

    def test_layer_cutoff_separates_faint_bridge_without_changing_the_pair(self):
        layer = self.folder / "bridge.png"
        img = Image.new("RGBA", (16, 8))
        draw = ImageDraw.Draw(img)
        draw.line((2, 4, 12, 4), fill=(40, 50, 60, 170))
        draw.point((6, 4), fill=(20, 40, 80, 5))
        img.save(layer)
        self.invoke("--layer", layer, "--min-alpha", "0", fail=True)
        self.assertFalse(self.out.exists())
        joined = self.invoke("--layer", layer)["layers"][0]
        if "unavailable" in joined:
            self.skipTest(joined["unavailable"])
        pair = self.out.read_bytes()
        self.out = self.folder / "second.png"
        split = self.invoke("--layer", layer, "--min-alpha", "170")["layers"][0]
        self.assertEqual(joined["components"], 1)
        self.assertEqual(split["components"], 2)
        self.assertEqual(self.out.read_bytes(), pair)

    def test_optional_layer_analysis_can_be_unavailable(self):
        layer = self.folder / "input.png"
        img = Image.new("RGBA", (16, 16))
        img.putpixel((0, 0), (12, 45, 67, 255))
        img.save(layer)
        result = self.invoke("--layer", layer, disable_cv=True)
        self.assertIn("OpenCV", result["layers"][0]["unavailable"])
        self.assertTrue(self.out.is_file())

    def test_measured_shift_on_grayscale(self):
        for f, x in [(self.left, 20), (self.right, 31)]:
            img = Image.new("L", (210, 80))
            ImageDraw.Draw(img).rectangle((x, 20, x + 70, 51), fill=255)
            img.save(f)
        regions = self.invoke("--measure", "--limit", "1")["pixel_estimates"]
        if isinstance(regions, str):
            self.skipTest(regions)
        self.assertEqual(len(regions["actual"]), 1)
        self.assertEqual(regions["actual"][0][0] - regions["reference"][0][0], 11)


if __name__ == "__main__":
    unittest.main(verbosity=2)
