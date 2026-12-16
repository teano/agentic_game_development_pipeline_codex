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
