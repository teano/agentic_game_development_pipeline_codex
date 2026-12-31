"""Real one-shot processes against disposable checkouts and the ledger protocol."""

import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
from types import SimpleNamespace
from unittest.mock import patch

from test_work_ledger import Fixture
from ledger.history import validate_history
from ledger.workspace import digest, encode
from qa_runtime import launcher as runtime_launcher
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

EXTERNAL = """
def run(check, cases, files, *, external):
    assert set(files) == {"Game/cap.txt"}
    if check == "local":
        assert not external
        cap = int(files["Game/cap.txt"])
    else:
        assert set(external) == {"limit"}
        cap = int(external["limit"])
    return {case: min(int(case), cap) for case in cases}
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
            f"q{result['rev']}",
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
        from test_decision import machine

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
        held = self.op["plan_get_active"]("r", "cap")["items"][0]
        source = "Proof/independent.txt"
        self.write(source, "At cap 10, input 12 gives 10. Inputs 10, 0, 11 give 10, 0, 10.")
        findings = [
            machine(key, 10, 10, source, cases=["12"], trial=held["trial"])
            for key in ("one", "three", "four", "five")
        ]
        values = [10, 0, 10]
        findings.append(
            machine("range", values, values, source, cases=["10", "0", "11"], trial=held["trial"])
        )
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
            proof_sha=held["proof_sha"],
            basis={source: self.ws.hash_file(source)},
            reports=findings,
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

    def test_worker_executable_guards(self):
        launcher = self.temp / "env" / "Scripts" / "python.exe"
        launcher.parent.mkdir(parents=True)
        base = self.temp / "python.exe"
        fake = dict(
            implementation=SimpleNamespace(name="cpython"),
            executable=str(launcher),
            _base_executable=str(base),
            base_prefix=str(self.temp),
        )

        def selected(**overrides):
            with patch.object(runtime_launcher, "sys", SimpleNamespace(**(fake | overrides))):
                return runner.worker_executable()

        with patch.object(runtime_launcher, "os", SimpleNamespace(name="nt")):
            self.assertEqual(selected(), str(launcher))
            (launcher.parent.parent / "pyvenv.cfg").touch()
            self.assertEqual(selected(), str(launcher))
            base.touch()
            self.assertEqual(selected(), str(base))
            self.assertEqual(selected(_base_executable=None), str(launcher))
            self.assertEqual(selected(_base_executable="python.exe"), str(launcher))
            self.assertEqual(selected(base_prefix=str(self.root)), str(launcher))
            self.assertEqual(selected(implementation=SimpleNamespace(name="other")), str(launcher))
        with patch.object(runtime_launcher, "os", SimpleNamespace(name="posix")):
            self.assertEqual(selected(), str(launcher))

    def external(self, **overrides):
        self.adapter.write_bytes(EXTERNAL.encode())
        self.sha = digest(self.adapter.read_bytes())
        manifest = self.temp / "external" / "inputs.json"
        manifest.parent.mkdir(exist_ok=True)
        suites = {"cached": {"limit": digest(b"10")}, "local": {}}
        data = dict(assignment=self.job["assignment"], adapter_sha256=self.sha, suites=suites)
        raw = encode(data | overrides).encode()
        manifest.write_bytes(raw)
        return dict(external=manifest, external_sha256=digest(raw))

    def test_external_corruption_sealed_then_clean_reissue(self):
        self.prepare("cached", "local")
        approved = self.external()
        limit = approved["external"].parent / "limit"
        limit.write_bytes(b"09")
        result = self.invoke(**approved, workers=2)
        reports = {r["id"]: r for r in result["reports"]}
        self.assertEqual(reports["cached"]["status"], "BLOCKED")
        self.assertIn("external input", reports["cached"]["observation"])
        self.assertNotIn("files", reports["cached"])
        self.assertEqual(reports["local"]["status"], "PASS")
        self.assertEqual(limit.read_bytes(), b"09")
        with self.assertRaises(ValueError):
            self.invoke(**approved)
        self.job = self.review(result)
        self.assertNotEqual(self.job["assignment"], result["assignment"])
        limit.write_bytes(b"10")
        with self.assertRaisesRegex(ValueError, "authorization"):
            self.invoke(**approved)
        fresh = self.external()
        retry = self.invoke(**fresh, reserve=1)
        self.assertEqual(retry["external_sha256"], fresh["external_sha256"])
        self.assertEqual([r["status"] for r in retry["reports"]], ["PASS", "PASS"])
        self.assertEqual(self.review(retry)["phase"], "HOLD")
        self.assertEqual(limit.read_bytes(), b"10")
        self.assertEqual(len(list(self.proof.iterdir())), 3)

    def test_external_wrong_value_cannot_hide_defect_or_be_substituted_after_capture(self):
        self.input.write_bytes(b"9")
        self.prepare("cached", "local")
        suites = {"cached": {"limit": digest(b"9")}, "local": {}}
        approved = self.external(suites=suites)
        limit = approved["external"].parent / "limit"
        limit.write_bytes(b"10")
        result = self.invoke(**approved)
        self.assertEqual([r["status"] for r in result["reports"]], ["BLOCKED", "FAIL"])
        self.job = self.change("r", "again", "owner", "recover", "cap", 2, note="reissue")
        limit.write_bytes(b"9")
        original = runner.inputs.stage

        def tamper(authorization, check, directory):
            files = original(authorization, check, directory)
            if files:
                (directory / files["limit"]).write_bytes(b"10")
            return files

        with patch.object(runner.inputs, "stage", tamper):
            retry = self.invoke(**self.external(suites=suites))
        self.assertEqual([r["status"] for r in retry["reports"]], ["BLOCKED", "FAIL"])
        self.assertEqual(self.review(retry)["phase"], "REPAIR")

    def test_invalid_external_authority_never_claims(self):
        self.prepare("cached", "local")
        approved = self.external()
        for bad in [
            dict(external=approved["external"]),
            dict(external_sha256=approved["external_sha256"]),
            approved | dict(external_sha256="0" * 64),
            approved | dict(external=self.write("inside.json", approved["external"].read_bytes())),
        ]:
            with self.assertRaises(ValueError):
                self.invoke(**bad)
        for change in [
            dict(assignment="old"),
            dict(adapter_sha256="0" * 64),
            dict(extra=True),
            dict(suites={"cached": {"limit": digest(b"10")}}),
            dict(suites={"cached": {}, "local": {}}),
            dict(suites={"cached": {"limit": "invalid"}, "local": {}}),
            dict(suites={"cached": {"../limit": digest(b"10")}, "local": {}}),
            dict(suites={"cached": {"inputs.json": digest(b"10")}, "local": {}}),
            dict(suites={"cached": {"limit": digest(b"10")}, "local": {"LIMIT": digest(b"9")}}),
        ]:
            with self.assertRaises(ValueError):
                self.invoke(**self.external(**change))
        result = self.invoke(**self.external())
        self.assertEqual([r["status"] for r in result["reports"]], ["BLOCKED", "PASS"])
        self.assertFalse((approved["external"].parent / "limit").exists())

    def test_external_missing_manifest_never_defaults_to_cached_value(self):
        self.prepare("cached", "local")
        self.external()
        result = self.invoke()
        self.assertEqual([r["status"] for r in result["reports"]], ["BLOCKED", "BLOCKED"])
        self.assertFalse(list(self.proof.iterdir()))

    def test_external_rejects_link_and_duplicate_key(self):
        self.prepare("cached", "local")
        approved = self.external()
        manifest = approved["external"]
        raw = manifest.read_bytes()
        duplicate = b'{"suites":{},' + raw[1:]
        manifest.write_bytes(duplicate)
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            self.invoke(external=manifest, external_sha256=digest(duplicate))
        manifest.write_bytes(raw)
        other = self.temp / "unapproved"
        other.write_bytes(b"10")
        (manifest.parent / "limit").hardlink_to(other)
        result = self.invoke(**approved)
        self.assertEqual([r["status"] for r in result["reports"]], ["BLOCKED", "PASS"])
        self.assertEqual(other.read_bytes(), b"10")

    def test_external_exact_file_name_even_on_case_insensitive_volumes(self):
        self.prepare("cached", "local")
        approved = self.external()
        renamed = approved["external"].parent / "LIMIT"
        renamed.write_bytes(b"10")
        result = self.invoke(**approved)
        self.assertEqual([r["status"] for r in result["reports"]], ["BLOCKED", "PASS"])
        self.assertEqual(renamed.read_bytes(), b"10")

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
            dict(timeout=True),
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

    def test_partial_start_pid_mismatch_and_hung_worker_never_claim(self):
        self.prepare("one", "two")
        original = runner.start
        cleanup = runner.cleanup
        launched = []

        def partial(directory, sha):
            if not launched:
                process = original(directory, sha)
            elif mode == "missing":
                raise OSError("no launcher")
            else:
                directory.mkdir()
                script = (
                    "from pathlib import Path; import sys; "
                    "Path('ready').write_bytes(b'0'); sys.stdin.buffer.read()"
                    if mode == "redirect"
                    else "import time; time.sleep(60)"
                )
                process = subprocess.Popen(
                    [runner.worker_executable(), "-ISB", "-c", script],
                    cwd=directory,
                    stdin=subprocess.PIPE,
                )
            launched.append(process)
            return process

        def verify_exit(directory):
            self.assertTrue(all(p.returncode is not None and p.stdin.closed for p in launched))
            cleanup(directory)

        for mode, error in [
            ("missing", "no launcher"),
            ("redirect", "PID mismatch"),
            ("hung", "startup timed out"),
        ]:
            launched.clear()
            with (
                self.subTest(mode=mode),
                patch.object(runner, "start", partial),
                patch.object(runner, "cleanup", verify_exit),
                patch.object(runner, "START_TIMEOUT", 1),
                patch.object(runner, "LAUNCHER_EXIT_TIMEOUT", 0.5),
                patch.object(runner.tempfile, "tempdir", str(self.temp)),
                self.assertRaisesRegex((ValueError, OSError), error),
            ):
                self.invoke(workers=2)
            self.assertTrue(all(p.returncode is not None and p.stdin.closed for p in launched))
            with self.ws.connect() as db:
                self.assertNotIn("dispatch", runner.load(db, "r")["tasks"]["cap"])
            self.assertFalse(list(self.proof.iterdir()))
        self.assertEqual(self.review(self.invoke(workers=2))["phase"], "HOLD")

    def test_partial_submission_reaps_every_process(self):
        self.prepare("one", "two")
        submit, start = runner.ThreadPoolExecutor.submit, runner.start
        launched = []

        def watch(*args):
            p = start(*args)
            launched.append(p)
            return p

        def submit_one(pool, fn, worker, *args):
            if worker[0] == launched[1]:
                raise OSError("submission failed")
            return submit(pool, fn, worker, *args)

        with (
            patch.object(runner, "start", watch),
            patch.object(runner.ThreadPoolExecutor, "submit", submit_one),
            self.assertRaisesRegex(OSError, "submission failed"),
        ):
            self.invoke(workers=2)
        self.assertEqual(len(launched), 2)
        self.assertTrue(all(p.returncode is not None and p.stdin.closed for p in launched))
        self.assertFalse(list(self.proof.iterdir()))
        with self.ws.connect() as db:
            self.assertNotIn("pins", runner.load(db, "r")["tasks"]["cap"]["dispatch"])

    def test_worker_ready_open_retries_transient_denial_only(self):
        self.prepare("one")
        original = runner.Path.open
        denied = []

        def sometimes_locked(path, *args, **kwargs):
            if path.name == "ready" and path.is_file() and (permanent or not denied):
                denied.append(path)
                raise PermissionError("locked marker")
            return original(path, *args, **kwargs)

        with (
            patch.object(runner.Path, "open", sometimes_locked),
            patch.object(runner.tempfile, "tempdir", str(self.temp)),
        ):
            permanent = True
            with patch.object(runner, "START_TIMEOUT", 1):
                with self.assertRaisesRegex((ValueError, OSError), "locked marker"):
                    self.invoke()
            self.assertGreater(len(denied), 1)
            denied.clear()
            permanent = False
            self.assertEqual(self.review(self.invoke())["phase"], "HOLD")
            self.assertEqual(len(denied), 1)

    def test_redirected_worker_outlives_launcher(self):
        if os.name != "nt":
            self.skipTest("Windows detached launcher")
        self.prepare("one")
        folder = self.temp / "qa_runtime"
        folder.mkdir()
        (folder / "worker.py").write_text(
            "import subprocess, sys, time\n"
            "from pathlib import Path\n"
            "subprocess.Popen([sys.executable, '-ISB', str(Path(__file__).with_name('child.py'))])\n"
            "while not Path('ready').exists(): time.sleep(0.01)\n"
            "time.sleep(0.1)\n"
        )
        finished = self.temp / "finished"
        (folder / "child.py").write_text(
            "import os, sys, time\n"
            "from pathlib import Path\n"
            "Path('starting').write_text(str(os.getpid()))\n"
            "Path('starting').replace('ready')\n"
            "sys.stdin.buffer.read()\n"
            "time.sleep(0.5)\n"
            "Path(__file__).parent.parent.joinpath('finished').touch()\n"
        )
        cleanup = runner.cleanup

        def verify_exit(directory):
            self.assertTrue(finished.is_file())
            cleanup(directory)

        with (
            patch.object(runner, "HERE", self.temp),
            patch.object(runner, "cleanup", verify_exit),
            self.assertRaisesRegex(ValueError, "PID mismatch"),
        ):
            self.invoke()
        self.assertEqual(self.review(self.invoke())["phase"], "HOLD")

    def test_cleanup_retries_sharing_violation_and_reports_persistent_failure(self):
        self.prepare("one")
        remove = runner.shutil.rmtree
        locked = OSError("sharing violation")
        locked.winerror = 32
        paths = []

        def transient(path):
            paths.append(path)
            if len(paths) == 1:
                raise locked
            remove(path)

        with patch.object(runner.shutil, "rmtree", side_effect=locked) as denied:
            with self.assertRaisesRegex(OSError, "QA cleanup failed.*sharing violation"):
                self.invoke()
            self.assertEqual(denied.call_count, 8)
            retained = denied.call_args.args[0]
        self.addCleanup(remove, retained)
        self.assertFalse(list(self.proof.iterdir()))
        with self.ws.connect() as db:
            self.assertNotIn("pins", runner.load(db, "r")["tasks"]["cap"]["dispatch"])
        self.job = self.change("r", "retry", "owner", "recover", "cap", 2, note="reissue")
        with patch.object(runner.shutil, "rmtree", transient):
            result = self.invoke()
        self.assertEqual(paths[0], paths[1])
        self.assertFalse(paths[0].exists())
        self.assertEqual(self.review(result)["phase"], "HOLD")

    def test_revocation_inside_stage_stops_external_read(self):
        self.prepare("cached", "local")
        approved = self.external()
        limit = approved["external"].parent / "limit"
        limit.write_bytes(b"10")
        stage = runner.inputs.stage

        def revoke(*args):
            self.job = self.change("r", "stop", "owner", "recover", "cap", 2, note="revoke")
            return stage(*args)

        with (
            patch.object(runner.inputs, "stage", revoke),
            patch.object(runner.inputs, "_read", wraps=runner.inputs._read) as read,
            self.assertRaisesRegex(ValueError, "assignment changed"),
        ):
            self.invoke(**approved)
        self.assertNotIn(limit, [call.args[0] for call in read.call_args_list])
        self.assertFalse(list(self.proof.iterdir()))
        self.assertEqual(self.review(self.invoke(**self.external()))["phase"], "HOLD")

    def test_manifest_required_per_file_and_before_publication(self):
        self.prepare("cached", "local")
        read, receive = runner.inputs._read, runner.receipt
        for point in ("during", "after"):
            suites = {"cached": {"a": digest(b"10"), "b": digest(b"10")}, "local": {}}
            approved = self.external(**({"suites": suites} if point == "during" else {}))
            manifest = approved["external"]
            for name in ("a", "b", "limit"):
                (manifest.parent / name).write_bytes(b"10")
            seen = []

            def watched(path, *args):
                result = read(path, *args)
                seen.append(path.name)
                if path.name == "a":
                    manifest.unlink()
                return result

            def changed(*args):
                result = receive(*args)
                if args[1] == "local":
                    manifest.write_bytes(b"{}")
                return result

            with (
                patch.object(runner.inputs, "_read", watched),
                patch.object(runner, "receipt", changed),
                self.assertRaisesRegex(ValueError, "External authorization changed"),
            ):
                self.invoke(**approved)
            self.assertIn("a" if point == "during" else "limit", seen)
            self.assertNotIn("b", seen)
            self.assertFalse(list(self.proof.iterdir()))
            with self.ws.connect() as db:
                self.assertNotIn("pins", runner.load(db, "r")["tasks"]["cap"]["dispatch"])
            if point == "during":
                self.job = self.change("r", "stop", "owner", "recover", "cap", 2, note="revoke")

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

    def cli_args(self, *extra):
        return [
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
            *extra,
        ]

    def cli(self, *extra):
        return subprocess.run(self.cli_args(*extra), capture_output=True, timeout=20)

    def test_detached_cli_never_claims_without_output_channels(self):
        self.prepare("one")
        for name in ("stdout", "stderr"):
            streams = SimpleNamespace(
                stdout=SimpleNamespace(buffer=BytesIO()), stderr=SimpleNamespace(buffer=BytesIO())
            )
            setattr(streams, name, None)
            with patch.object(runner, "sys", streams), patch.object(runner, "Workspace") as workspace:
                self.assertEqual(runner.main(), 2)
                workspace.assert_not_called()
        if os.name == "nt":
            args = self.cli_args()
            args[0] = runner.Path(sys.base_prefix) / "pythonw.exe"
            if args[0].is_file():
                child = subprocess.run(args, creationflags=0x8, timeout=20)  # DETACHED_PROCESS
                self.assertEqual(child.returncode, 2)
        with self.ws.connect() as db:
            self.assertNotIn("dispatch", runner.load(db, "r")["tasks"]["cap"])
        self.assertFalse(list(self.proof.iterdir()))
        with patch.object(sys, "stdout", None), patch.object(sys, "stderr", None):
            result = self.invoke()
        self.assertEqual(self.review(result)["phase"], "HOLD")

    def test_cli_external(self):
        self.prepare("cached", "local")
        approved = self.external()
        manifest = approved["external"]
        (manifest.parent / "limit").write_bytes(b"10")
        child = self.cli("--external", manifest, "--external-sha256", approved["external_sha256"])
        self.assertEqual(child.returncode, 0, child.stderr)
        result = json.loads(child.stdout)
        self.assertEqual(result["external_sha256"], approved["external_sha256"])
        self.assertEqual(self.review(result)["phase"], "HOLD")

    def test_external_invalid_unicode_rejected_before_claim(self):
        self.prepare("cached", "local")
        approved = self.external()
        manifest = approved["external"]
        original = manifest.read_bytes()
        for invalid in (rb"\ud800", rb"\udfff"):
            raw = original.replace(b'"limit"', b'"' + invalid + b'"')
            manifest.write_bytes(raw)
            child = self.cli("--external", manifest, "--external-sha256", digest(raw))
            self.assertEqual(child.returncode, 2)
            self.assertIn("Invalid Unicode", json.loads(child.stderr)["error"])
            with self.ws.connect() as db:
                self.assertNotIn("dispatch", runner.load(db, "r")["tasks"]["cap"])
            self.assertFalse(list(self.proof.iterdir()))
        manifest.write_bytes(original)
        (manifest.parent / "limit").write_bytes(b"10")
        self.assertEqual(self.review(self.invoke(**approved))["phase"], "HOLD")

    def test_cli_mixed_assignment(self):
        self.prepare("range", manual=True)
        child = self.cli()
        self.assertEqual(child.returncode, 1, child.stderr)
        result = json.loads(child.stdout)
        self.assertEqual(result["remaining"], ["manual"])
        self.assertEqual(result["reports"][0]["status"], "PASS")
        with self.assertRaises(ValueError):
            self.review(result)
