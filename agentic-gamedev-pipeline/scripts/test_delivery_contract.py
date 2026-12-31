"""Public entry points used by an independent reviewer, without opening storage."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from ledger.proof import facts_sha


class DecisionCommandTests(unittest.TestCase):
    def test_exact_facts_from_stdin_without_touching_checkout(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            cli = Path(__file__).with_name("work_ledger.py")
            args = [sys.executable, "-IB", cli, "--root", root, "facts_sha", "--params", "-"]
            data = dict(trial="d" * 64, check="flow", expected=[1, 0], actual=[1, 0],
                        cases=["enter", "cancel"])
            for fields in (data, {**data, "trial": "e" * 64}, {**data, "check": "other"}):
                result = subprocess.check_output(args, input=json.dumps(fields).encode())
                self.assertEqual({"facts_sha": facts_sha(**fields)}, json.loads(result))
            for bad in ({"trial": ""}, {"cases": ["enter"]}, {"actual": [1]}):
                result = subprocess.run(args, input=json.dumps({**data, **bad}).encode(),
                                        capture_output=True)
                self.assertEqual(2, result.returncode)
                self.assertFalse(result.stdout)
                self.assertIn("error", json.loads(result.stderr))
            self.assertEqual([], list(root.iterdir()))
