"""Black-box checks of the optional local repair reservation."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

TOOL = Path(__file__).resolve().parents[1] / "skills/gamedev-qa-lead/scripts/repair_guard.py"


class RepairGuardTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.db = self.root / "очередь QA.db"
        self.packet = self.root / "замечания.md"
        self.packet.write_bytes(b"Fix #1")

    def run_guard(self, action, key="r1", owner="eng1", resource="tree", rev="v1"):
        cmd = [sys.executable, "-B", str(TOOL), action, str(self.db), key]
        if action != "status":
            cmd += ["--owner", owner, "--resource", resource, "--packet", str(self.packet)]
        if action == "issue":
            cmd += ["--source", rev]
        if action in ("claim", "finish"):
            cmd += ["--current", rev]
        return subprocess.run(cmd, capture_output=True, timeout=20)

    def check(self, expected, *args, **kwargs):
        p = self.run_guard(*args, **kwargs)
        self.assertNotIn(b"Traceback", p.stderr)
        self.assertEqual(p.returncode, 0 if expected in
                         {"ISSUED", "CLAIMED", "DONE", "CANCELLED", "ALREADY_DONE", "STATUS"} else 3,
                         (p.stdout, p.stderr))
        reply = json.loads(p.stdout)
        self.assertEqual(reply["status"], expected)
        return reply

    def test_exact_replay_and_new_attempt(self):
        self.check("ISSUED", "issue")
        self.check("DUPLICATE", "issue")
        self.check("CLAIMED", "claim")
        self.check("IN_PROGRESS", "claim")
        self.check("DONE", "finish", rev="v2")
        self.check("STALE", "claim")
        reply = self.check("ALREADY_DONE", "claim", rev="v2")
        self.assertEqual(reply["candidate"], "v2")
        self.check("STALE", "finish", rev="v3")
        self.check("ALREADY_DONE", "finish", rev="v2")
        self.check("ISSUED", "issue", "r2", rev="v2")
        self.check("CLAIMED", "claim", "r2", rev="v2")

    def test_mismatch_and_old_candidate_cannot_proceed(self):
        self.check("ISSUED", "issue")
        self.check("UNKNOWN", "claim", "other")
        self.check("CONFLICT", "claim", owner="other")
        self.check("CONFLICT", "claim", resource="other")
        self.check("CONFLICT", "issue", rev="v0")
        self.check("STALE", "claim", rev="v2")
        self.check("INVALID_STATE", "finish")
        self.packet.write_bytes(b"Fix #2")
        self.check("CONFLICT", "claim")
        self.packet.write_bytes(b"Fix #1")
        self.check("CLAIMED", "claim")
        self.check("CONFLICT", "finish", owner="other")
        self.check("DONE", "finish", rev="v2")
        self.packet.write_bytes(b"Fix #2")
        self.check("CONFLICT", "claim", rev="v2")
        self.assertEqual(self.check("STATUS", "status")["state"], "DONE")

    def test_exclusive_resource_and_cancelled_id(self):
        for key in ("r1", "r2"):
            self.check("ISSUED", "issue", key)
        self.check("ISSUED", "issue", "r3", resource="isolated")
        self.check("CLAIMED", "claim")
        self.check("BUSY", "claim", "r2")
        self.check("CLAIMED", "claim", "r3", resource="isolated")
        self.check("CONFLICT", "cancel", owner="other")
        self.check("CANCELLED", "cancel")
        self.check("INVALID_STATE", "claim")
        self.check("INVALID_STATE", "issue")
        self.check("CLAIMED", "claim", "r2")
        self.check("DONE", "finish", "r2", rev="v2")
        self.check("INVALID_STATE", "cancel", "r2")

    def test_competing_processes_get_one_claim(self):
        for key in ("r1", "r2"):
            self.check("ISSUED", "issue", key)
        with ThreadPoolExecutor(max_workers=8) as pool:
            jobs = list(pool.map(lambda key: self.run_guard("claim", key), ["r1", "r2"] * 4))
        self.assertEqual(sorted(p.returncode for p in jobs), [0] + [3] * 7)
        statuses = [json.loads(p.stdout)["status"] for p in jobs]
        self.assertCountEqual(statuses, ["CLAIMED"] + ["IN_PROGRESS"] * 3 + ["BUSY"] * 4)

    def test_independent_owners_and_reordered_results(self):
        self.check("ISSUED", "issue")
        self.check("ISSUED", "issue", "r2", owner="eng2", resource="copy2")
        self.check("CLAIMED", "claim", "r2", owner="eng2", resource="copy2")
        self.check("CLAIMED", "claim")
        self.check("DONE", "finish", rev="v2")
        self.check("CONFLICT", "finish", "r2", owner="eng1", resource="copy2", rev="v2")
        self.assertEqual(self.check("STATUS", "status", "r2")["state"], "ACTIVE")
        self.check("DONE", "finish", "r2", owner="eng2", resource="copy2", rev="v3")
        self.check("STALE", "claim", rev="v3")
        self.assertEqual(self.check("STATUS", "status")["candidate"], "v2")

    def test_identical_delivery_from_multiple_processes(self):
        self.check("ISSUED", "issue")
        with ThreadPoolExecutor(max_workers=6) as pool:
            jobs = list(pool.map(lambda _: self.run_guard("claim"), range(6)))
        self.assertCountEqual([json.loads(r.stdout)["status"] for r in jobs],
                              ["CLAIMED"] + ["IN_PROGRESS"] * 5)
        self.assertCountEqual([r.returncode for r in jobs], [0] + [3] * 5)
        self.check("DONE", "finish", rev="new")
        self.check("ALREADY_DONE", "claim", rev="new")

    def test_missing_or_unreadable_inputs_fail_closed(self):
        for action in ("claim", "finish", "status", "cancel"):
            self.assertNotEqual(self.run_guard(action).returncode, 0)
            self.assertFalse(self.db.exists())
        self.packet.unlink()
        self.assertNotEqual(self.run_guard("issue").returncode, 0)
        self.assertFalse(self.db.exists())
        self.db.write_bytes(b"broken")
        self.assertNotEqual(self.run_guard("status").returncode, 0)
        self.assertEqual(self.db.read_bytes(), b"broken")


if __name__ == "__main__":
    unittest.main()
