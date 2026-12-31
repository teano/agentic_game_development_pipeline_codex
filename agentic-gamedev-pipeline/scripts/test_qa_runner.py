"""Real one-shot processes against disposable checkouts and the ledger protocol."""

import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch

from test_work_ledger import Fixture
from ledger.history import validate_history
from ledger.workspace import digest, encode
import qa_runner as runner


ADAPTER = """
import os, tempfile, time
from pathlib import Path
seen = []

def run(check, cases, files):
    assert not seen and 'PARENT_ONLY' not in os.environ
    seen.append(check)
    for folder in (Path.cwd(), Path.home(), Path(tempfile.gettempdir()),
                   Path(os.environ["XDG_CACHE_HOME"]), Path(os.environ["LOCALAPPDATA"])):
        # Several private paths may coincide within a single check.
        path = folder / 'cache.txt'
        if path.exists():
            assert path.read_text() == check
        path.write_text(check)
    cap = int(files["Game/cap.txt"])
    if check == "crash":
        os._exit(5)
    if check == "timeout":
        time.sleep(20)
    if check == "empty":
        return {}
    if check == "extra":
        return {cases[0]: cap, "unasked": cap}
    if check == "type":
        return {cases[0]: True}
    if check == "noise":
        print('{}')
    if check == "wrong":
        cap += 1
    return {case: min(int(case), cap) for case in reversed(cases)}
"""


class RunnerTests(Fixture):
    def setUp(self):
        super().setUp()
        self.adapter = self.temp / "trusted qa.py"
        self.adapter.write_bytes(ADAPTER.encode())
        self.sha = digest(self.adapter.read_bytes())
        self.input = self.write("Game/cap.txt", "10")
        self.proof = self.root / "Proof"
        self.proof.mkdir()
        self.change = self.op["plan_update_step"]

    def prepare(self, *checks, manual=False):
        suites = {k: dict(cases=["12"], expected=[10]) for k in checks}
        if "range" in suites:
            suites["range"] = dict(cases=["10", "0", "11"], expected=[10, 0, 10])
        step = dict(
            id="cap",
            areas=["Game"],
            goal="Respect cap",
            suites=suites,
            checks=[*checks, *(["manual"] if manual else [])],
        )
        self.change("r", "o", "owner", "open", steps=[step], note="approval")
        self.change("r", "b", "dev", "begin", "cap")
        self.job = self.change(
            "r", "s", "dev", "submit", "cap", 1, note="ready", files=["Game/cap.txt"]
        )

    def invoke(self, **kw):
        args = dict(
            assigned=self.job["assignment"], adapter=self.adapter, sha=self.sha, evidence="Proof"
        )
        return runner.run(self.ws, "r", "cap", **(args | kw))

    def review(self, result):
        return self.change(
            "r",
            "q",
            "qa",
            "review",
            "cap",
            result["rev"],
            result["generation"],
            note="checked",
            observed=result["observed"],
            reports=result["reports"],
        )

    def test_isolation_prestart_full_handoff(self):
        self.prepare("one", "range", "three", "four", "five")
        # Clearing all of os.environ loses unrelated empty Git values on Windows.
        for key, value in {"PARENT_ONLY": "secret", "XDG_CACHE_HOME": str(self.temp)}.items():
            if key in os.environ:
                self.addCleanup(os.environ.__setitem__, key, os.environ[key])
            else:
                self.addCleanup(os.environ.pop, key, None)
            os.environ[key] = value
        result = self.invoke(workers=2, reserve=2)
        self.assertFalse((self.temp / "cache.txt").exists())
        self.assertEqual(len(result["reports"]), 5)
        for report in result["reports"]:
            self.assertEqual(report["status"], "PASS")
            raw = (self.root / report["files"][0]).read_bytes()
            self.assertEqual(report["sha256"], digest(raw))
            proof = json.loads(raw)
            self.assertEqual(proof["actual"], [10, 0, 10] if report["id"] == "range" else 10)
            self.assertEqual(proof["assignment"], self.job["assignment"])
        self.assertEqual(self.op["plan_get_active"]("r")["items"][0]["phase"], "QA")
        with self.ws.connect() as db:
            validate_history(db)
        self.assertEqual(self.review(result)["phase"], "HOLD")
        self.assertFalse(self.op["plan_get_active"]("r")["ready"])
        self.change(
            "r",
            "a",
            "owner",
            "accept",
            "cap",
            3,
            observed=result["observed"],
            note="independent owner decision",
            trial=self.job["trial"],
        )
        self.assertTrue(self.op["plan_get_active"]("r")["ready"])
        with self.ws.connect() as db:
            validate_history(db)

    def test_mismatch_and_infrastructure_blockers(self):
        self.prepare("crash", "timeout", "wrong", "empty", "extra", "type", "noise", "ok")
        result = self.invoke(workers=3, reserve=1, timeout=1.5)
        reports = {r["id"]: r for r in result["reports"]}
        self.assertIn("timed out", reports["timeout"]["observation"])
        self.assertEqual(reports.pop("wrong")["status"], "FAIL")
        self.assertEqual(reports.pop("ok")["status"], "PASS")
        self.assertEqual(len(reports), 6)
        self.assertTrue(
            all(r["status"] == "BLOCKED" and "files" not in r for r in reports.values())
        )
        self.assertEqual(len(list(self.proof.iterdir())), 2)
        self.assertEqual(self.review(result)["phase"], "REPAIR")

    def test_wrong_source_and_invalid_receipt(self):
        self.prepare("ok")
        work = runner.assignment.snapshot(self.ws, "r", "cap")
        job = dict(ticket="t")
        good = dict(ticket="t", pid=42, check="ok", actual={"12": 10})
        for change in (dict(ticket="old"), dict(pid=43), dict(check="other"), dict(extra=True)):
            with self.assertRaises(ValueError):
                runner.receipt(work, "ok", job, 42, encode(good | change).encode())
        with self.assertRaises(ValueError):
            runner.receipt(
                work, "ok", job, 42, encode(good).replace('"12":10', '"12":10,"12":10').encode()
            )

    def test_bad_args_never_claim_or_execute(self):
        self.prepare("one")
        local = self.write("bad.py", ADAPTER)
        for bad in [
            dict(assigned="old"),
            dict(adapter=local),
            dict(sha="0" * 64),
            dict(workers=0),
            dict(workers=7, reserve=2),
            dict(timeout=float("nan")),
            dict(evidence="Game"),
            dict(evidence="../escape"),
        ]:
            with self.assertRaises(ValueError):
                self.invoke(**bad)
        self.assertFalse(list(self.proof.iterdir()))
        self.assertEqual(self.review(self.invoke())["phase"], "HOLD")

    def test_lost_worker_reissue_and_drift(self):
        self.prepare("crash")
        result = self.invoke()
        with self.assertRaises(ValueError):
            self.invoke()
        self.job = self.review(result)
        self.assertNotEqual(self.job["assignment"], result["assignment"])
        original = runner.start

        def drift(directory, sha):
            self.input.write_bytes(b"9")
            return original(directory, sha)

        with patch.object(runner, "start", drift), self.assertRaises(ValueError):
            self.invoke()
        self.assertFalse(list(self.proof.iterdir()))

    def test_reserve_pressure_falls_back_to_cold_worker(self):
        self.prepare("one", "two")
        original = runner.start
        calls = []

        def constrained(directory, sha):
            calls.append(directory)
            if len(calls) == 2:
                raise OSError("no spare capacity")
            return original(directory, sha)

        with patch.object(runner, "start", constrained):
            self.assertEqual(self.review(self.invoke(reserve=1))["phase"], "HOLD")
        self.assertEqual(len(calls), 3)

    def test_owner_recovery_before_delivery_discards_wave_and_reserve(self):
        self.prepare("one", "two")
        original = runner.receipt
        workers = []
        start = runner.start

        def watch(*args):
            worker = start(*args)
            workers.append(worker)
            return worker

        def revoke(*args):
            result = original(*args)
            self.job = self.change("r", "stop", "owner", "recover", "cap", 2, note="revoke")
            return result

        with patch.object(runner, "start", watch), patch.object(runner, "receipt", revoke):
            with self.assertRaisesRegex(ValueError, "assignment changed"):
                self.invoke(reserve=1)
        self.assertEqual(len(workers), 2)
        self.assertTrue(all(worker.poll() is not None for worker in workers))
        self.assertFalse(list(self.proof.iterdir()))
        self.assertEqual(self.review(self.invoke())["phase"], "HOLD")

    def test_concurrent_claim(self):
        self.prepare("ok")

        def attempt(_):
            try:
                return self.invoke()["reports"][0]["status"]
            except ValueError as err:
                self.assertIn("already issued", str(err))
                return "duplicate"

        with ThreadPoolExecutor(2) as pool:
            self.assertCountEqual(pool.map(attempt, range(2)), ["PASS", "duplicate"])
        self.assertEqual(len(list(self.proof.iterdir())), 1)

    def test_cli_mixed_assignment(self):
        self.prepare("range", manual=True)
        args = [
            sys.executable,
            "-ISB",
            runner.__file__,
            "--root",
            self.root,
            "--cache",
            self.cache,
            "--task",
            "cap",
            "--run",
            "r",
            "--assignment",
            self.job["assignment"],
            "--adapter",
            self.adapter,
            "--adapter-sha256",
            self.sha,
            "--evidence",
            "Proof",
        ]
        child = subprocess.run(args, capture_output=True, timeout=20)
        self.assertEqual(child.returncode, 1, child.stderr)
        result = json.loads(child.stdout)
        self.assertEqual(result["remaining"], ["manual"])
        self.assertEqual(result["reports"][0]["status"], "PASS")
        with self.assertRaises(ValueError):
            self.review(result)
