"""Integration and contract tests on disposable checkouts only."""

import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path

BUNDLE = Path(__file__).resolve().parent
SCRIPT = BUNDLE / "work_ledger.py"
sys.path.insert(0, str(BUNDLE))
from ledger import operations
from ledger.workspace import Workspace, digest
from ledger.proof import facts_sha


class Fixture(unittest.TestCase):
    def setUp(self):
        box = tempfile.TemporaryDirectory()
        self.addCleanup(box.cleanup)
        self.temp = Path(box.name)
        self.root = self.temp / "проект 1"
        self.root.mkdir()
        self.cache = self.temp / "cache"
        self.write("Docs/plan.md", "# Plan")
        self.ws = Workspace(self.root, self.cache)
        self.op = operations(self.ws)

    def write(self, path, body):
        f = self.root / path
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(body.encode() if isinstance(body, str) else body)
        return f


class LedgerTests(Fixture):
    def setUp(self):
        super().setUp()
        self.path = "src/x.py"
        self.write(self.path, "def f(): pass")
        self.change = self.op["plan_update_step"]
        self.active = self.op["plan_get_active"]
        self.plan = [
            dict(id="one", goal="replace", checks=["A", "B"], areas=[self.path]),
            dict(id="two", goal="migrate", checks=["C"], after=["one"]),
        ]
        self.change(
            "run",
            "init",
            "owner",
            "open",
            note="decision",
            steps=self.plan,
            plan="Docs/plan.md",
            plan_sha=digest(b"# Plan"),
        )
        self.files = [self.path]
        self.write("proof/result.txt", "Observed transitions")
        self.reports = [
            dict(
                id=c,
                status="PASS",
                observation="observed " + c,
                files=["proof/result.txt"],
                expected="Observed transitions",
                actual="Observed transitions",
            )
            for c in ("A", "B")
        ]

    def confirmations(self):
        trial = self.active("run", "one")["items"][0]["trial"]
        return [
            dict(
                id=c,
                reviewer="qa2",
                source="proof/result.txt line 1",
                sources=["proof/result.txt"],
                trial=trial,
                files={"proof/result.txt": digest(b"Observed transitions")},
                actual="Observed transitions",
            )
            for c in ("A", "B")
        ]

    def submit(self):
        self.change("run", "begin", "dev", "begin", "one")
        return self.change(
            "run", "send", "dev", "submit", "one", 1, note="changes", files=self.files
        )["candidate"]

    def test_order_and_approval(self):
        self.assertEqual(self.active("run")["total"], 1)
        self.assertEqual(self.active("run", "two")["items"][0]["blocked_by"], ["one"])
        with self.assertRaises(ValueError):
            self.change("run", "skip", "dev", "begin", "two")
        rev = self.submit()
        with self.assertRaises(ValueError):
            self.change("run", "bad", "qa", "review", "one", 2, observed=rev, note="A PASS B PASS")
        self.change(
            "run", "qa", "qa", "review", "one", 2, observed=rev, note="ready", reports=self.reports
        )
        self.assertEqual(self.active("run")["items"][0]["phase"], "HOLD")
        with self.assertRaises(ValueError):
            self.change(
                "run",
                "release",
                "owner",
                "accept",
                "one",
                3,
                note="review",
                observed="old",
                trial=self.active("run", "one")["items"][0]["trial"],
                proof_sha=self.active("run", "one")["items"][0]["proof_sha"],
                basis={"proof/result.txt": digest(b"Observed transitions")},
                reports=self.confirmations(),
            )
        self.change(
            "run",
            "release",
            "owner",
            "accept",
            "one",
            3,
            note="review",
            observed=rev,
            trial=self.active("run", "one")["items"][0]["trial"],
            proof_sha=self.active("run", "one")["items"][0]["proof_sha"],
            basis={"proof/result.txt": digest(b"Observed transitions")},
            reports=self.confirmations(),
        )
        self.assertEqual(self.active("run")["items"][0]["task"], "two")

    def test_concurrency_and_loss(self):
        def work(i):
            return self.change("run", "claim", "dev", "begin", "one")

        with ThreadPoolExecutor(6) as pool:
            result = list(pool.map(work, range(12)))
        self.assertEqual(sum(r.get("replay", False) for r in result), 11)
        with self.assertRaises(ValueError):
            self.change("run", "claim", "dev", "begin", "two")
        self.change("run", "submit", "dev", "submit", "one", 1, files=self.files, note="stable")
        fresh = operations(Workspace(self.root, self.cache))
        events = fresh["handoffs"]("run", "qa")["items"]
        self.assertEqual(len(events), 1)
        self.change("run", "recover", "owner", "recover", "one", 2, note="stopped team")
        with self.assertRaises(ValueError):
            self.change("run", "late", "qa", "ack", "one", 2, event=2)
        self.change("run", "ack", "qa", "ack", "one", 3, 2, event=3)
        self.assertEqual(fresh["handoffs"]("run", "qa")["items"], [])
        self.assertEqual(work(0)["current"]["generation"], 2)

    def test_repair(self):
        v = self.submit()
        self.reports[0].update(status="FAIL", actual="Missing transitions")
        self.change(
            "run", "fail", "qa", "review", "one", 2, note="broken", observed=v, reports=self.reports
        )
        self.change("run", "fix", "dev", "begin", "one", 3)
        with self.assertRaises(ValueError):
            self.change("run", "again", "dev", "submit", "one", 4, files=self.files, note="same")
        self.write(self.path, "def f(): return 1")
        new = self.change("run", "new", "dev", "submit", "one", 4, files=self.files, note="fixed")
        self.assertNotEqual(v, new["candidate"])
        with self.assertRaises(ValueError):
            self.change(
                "run", "old", "qa", "review", "one", 5, observed=v, note="old", reports=self.reports
            )

    def test_controlled_retest_and_receipts(self):
        v = self.submit()
        self.write("proof/original.txt", "all ten matched")
        self.reports[0] = dict(id="A", status="PASS", automated=True, files=["proof/status.json"])
        for n, bad in enumerate(
            [{"completed": False}, {"total": 0}, {"failed": 1}, {"candidate": "wrong"}, {}]
        ):
            payload = dict(
                id="A",
                candidate=v,
                trial=self.active("run", "one")["items"][0]["trial"],
                completed=True,
                total=10,
                failed=0,
                expected=[True] * 10,
                actual=[True] * 10,
            )
            payload.update(bad)
            self.write("proof/status.json", json.dumps(payload))

            def review():
                return self.change(
                    "run",
                    "pass",
                    "qa",
                    "review",
                    "one",
                    2,
                    note="observed",
                    observed=v,
                    reports=self.reports,
                )

            if bad:
                with self.assertRaises(ValueError):
                    review()
            else:
                self.assertEqual(review()["phase"], "HOLD")
        self.write("proof/result.txt", "overwritten")
        self.assertEqual(self.op["evidence_summary"]("run", "one")["checks"]["B"], "STALE")
        with self.assertRaises(ValueError):
            self.change(
                "run",
                "accept",
                "owner",
                "accept",
                "one",
                3,
                note="ready",
                observed=v,
                trial=self.active("run", "one")["items"][0]["trial"],
                proof_sha=self.active("run", "one")["items"][0]["proof_sha"],
                basis={
                    "proof/result.txt": digest(b"Observed transitions"),
                    "proof/original.txt": digest(b"all ten matched"),
                },
                reports=[
                    dict(
                        id="A",
                        reviewer="qa-reader",
                        source="all ten rows",
                        sources=["proof/original.txt"],
                        facts_sha=facts_sha(
                            [True] * 10, [True] * 10, trial=payload["trial"], check="A"
                        ),
                    ),
                    self.confirmations()[1],
                ],
            )
        self.change(
            "run", "return", "owner", "return", "one", 3, note="test needs repair", observed=v
        )
        self.change("run", "retest", "dev", "retest", "one", 4, note="test corrected")
        self.assertEqual(self.op["evidence_summary"]("run", "one")["checks"]["B"], "NOT_RUN")

    def test_stale(self):
        v = self.submit()
        self.write(self.path, "other")
        self.assertFalse(self.active("run", "one")["items"][0]["current"])
        with self.assertRaises(ValueError):
            self.change(
                "run", "qa", "qa", "review", "one", 2, observed=v, note="pass", reports=self.reports
            )
        self.write("Docs/plan.md", "changed")
        self.assertFalse(self.active("run")["plan_current"])
        with self.assertRaises(ValueError):
            self.change("run", "other", "owner", "recover", "one", 2, note="test")

    def test_missing_check_duplicate_receipt_and_blocked(self):
        v = self.submit()
        for bad in [self.reports[:1], self.reports[:1] * 2]:
            with self.assertRaises(ValueError):
                self.change(
                    "run", "check", "qa", "review", "one", 2, observed=v, note="bad", reports=bad
                )
        self.reports[1] = dict(id="B", status="NOT_RUN", observation="not run", files=[])
        q = self.change(
            "run",
            "check",
            "qa",
            "review",
            "one",
            2,
            observed=v,
            note="missing",
            reports=self.reports,
        )
        self.assertEqual(q["phase"], "QA")
        p = self.op["evidence_summary"]("run", "one", limit=1)
        self.assertEqual(p["next"], 1)
        self.assertEqual(
            self.op["evidence_summary"]("run", "one", offset=1)["checks"], {"B": "NOT_RUN"}
        )

    def test_isolation_and_scope(self):
        other = self.temp / "other"
        other.mkdir()
        alien = operations(Workspace(other, self.cache))
        with self.assertRaises(ValueError):
            alien["plan_get_active"]("run")
        with self.assertRaises(ValueError):
            self.change("run", "reopen", "owner", "open", steps=self.plan, note="dup")
        with self.assertRaises(ValueError):
            self.change("run", "qa", "qa", "begin", "one")
        with self.assertRaises(ValueError):
            self.change(
                "bad", "init", "owner", "open", steps=list(reversed(self.plan)), note="out of order"
            )

    def test_real_process_interruption(self):
        # Exit between the journal event and the commit. Repeat after loss of the success reply.
        code = """
import sys,os
from pathlib import Path
sys.path.insert(0,sys.argv[1])
from ledger import workflow
from ledger.workspace import Workspace
ws=Workspace(Path(sys.argv[2]),Path(sys.argv[3]))
original=workflow.apply
def abort(*args,**kwargs):
    original(*args,**kwargs)
    os._exit(79)
if sys.argv[4]=="early":
    workflow.apply=abort
workflow.change(ws,"run","unique","dev","begin","one")
os._exit(80)
"""
        for mode, exitcode, revision in [("early", 79, 0), ("late", 80, 1)]:
            p = subprocess.run(
                [
                    sys.executable,
                    "-I",
                    "-B",
                    "-c",
                    code,
                    str(BUNDLE),
                    str(self.root),
                    str(self.cache),
                    mode,
                ],
                timeout=30,
            )
            self.assertEqual(p.returncode, exitcode)
            self.assertEqual(self.active("run", "one")["seq"], revision)
            self.assertEqual(len(self.op["handoffs"]("run")["items"]), revision)
        self.assertTrue(self.change("run", "unique", "dev", "begin", "one")["replay"])
        self.assertEqual(len(self.op["handoffs"]("run")["items"]), 1)

    def test_plan_and_handoff(self):
        with self.assertRaises(ValueError):
            self.change(
                "other",
                "start",
                "owner",
                "open",
                steps=self.plan,
                note="bad",
                plan="Docs/plan.md",
                plan_sha="bad",
            )
        self.change(
            "other",
            "start",
            "owner",
            "open",
            steps=self.plan,
            note="ok",
            plan="Docs/plan.md",
            plan_sha=digest(b"# Plan").upper(),
        )
        v = self.submit()
        self.change(
            "run", "pass", "qa", "review", "one", 2, observed=v, reports=self.reports, note="ready"
        )
        self.change(
            "run",
            "ok",
            "owner",
            "accept",
            "one",
            3,
            observed=v,
            note="reviewed",
            trial=self.active("run", "one")["items"][0]["trial"],
            proof_sha=self.active("run", "one")["items"][0]["proof_sha"],
            basis={"proof/result.txt": digest(b"Observed transitions")},
            reports=self.confirmations(),
        )
        self.write("proof/result.txt", "other")
        self.assertEqual(self.active("run")["total"], 0)
        self.assertEqual(self.active("run")["stale_prerequisites"], ["one"])
        with self.assertRaises(ValueError):
            self.change("run", "wrong", "dev", "begin", "two")
        self.change("run", "reopen", "owner", "return", "one", 4, observed=v, note="evidence drift")
        self.assertEqual(self.active("run")["items"][0]["phase"], "REPAIR")

    def test_duplicate_ack_and_complete_manifest(self):
        self.files += [f"src/{i}.py" for i in range(25)]
        for p in self.files:
            self.write(p, "print(1)")
        self.submit()

        def ack(i):
            try:
                self.change("run", f"ack{i}", "qa", "ack", "one", 2, event=2)
                return True
            except ValueError:
                return False

        with ThreadPoolExecutor(6) as pool:
            self.assertEqual(sum(pool.map(ack, range(6))), 1)
        ev = self.op["evidence_summary"]
        one = ev("run", "one", True)
        two = ev("run", "one", True, one["next_input"])
        self.assertEqual(set(one["inputs"]) | set(two["inputs"]), set(self.files))

    def test_qa_returns_and_retests(self):
        v = self.submit()
        self.reports[0] = dict(
            id="A", automated=True, status="BLOCKED", files=[], observation="busy"
        )
        self.change(
            "run",
            "blocked",
            "qa",
            "review",
            "one",
            2,
            observed=v,
            note="missing",
            reports=self.reports,
        )
        self.change(
            "run",
            "back",
            "owner",
            "return",
            "one",
            3,
            observed=v,
            note="architecture finding, released",
        )
        self.change("run", "fix", "dev", "begin", "one", 4)
        self.change("run", "retry", "dev", "retest", "one", 5, note="tool repaired, writer stopped")
        self.assertEqual(self.active("run", "one")["items"][0]["phase"], "QA")

    def test_invalid_receipts(self):
        v = self.submit()
        trial = self.active("run", "one")["items"][0]["trial"]
        a = "proof/a.json"
        b = "proof/b.json"
        rec = dict(id="A", candidate=v, trial=trial, completed=True, total=2, failed=0)
        self.reports[0] = dict(id="A", status="PASS")
        self.write(a, json.dumps(rec))
        self.write(b, json.dumps(dict(rec, failed=1)))

        def review():
            self.change(
                "run",
                "review",
                "qa",
                "review",
                "one",
                2,
                observed=v,
                reports=self.reports,
                note="test",
            )

        for paths in [[a, b], [b, a], [self.path]]:
            self.reports[0]["files"] = paths
            with self.assertRaises(ValueError):
                review()
        if os.name == "nt":
            self.reports[0]["files"] = [self.path.upper()]
            with self.assertRaises(ValueError):
                review()
        self.reports[0]["files"] = [a]
        self.write(a, json.dumps(rec).replace('"failed": 0', '"failed": 1,"failed": 0'))
        with self.assertRaises(ValueError):
            review()
        self.write(a, json.dumps(rec))
        review()
        self.change("run", "back", "owner", "return", "one", 3, observed=v, note="recheck")
        self.change("run", "retry", "dev", "retest", "one", 4, note="tool updated")
        with self.assertRaises(ValueError):
            self.change(
                "run", "old", "qa", "review", "one", 5, observed=v, reports=self.reports, note="old"
            )


class CliStorageTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.temp = Path(tmp.name)
        self.root = self.temp / "стенд"
        self.root.mkdir()
        (self.root / "Game").mkdir()
        (self.root / "Game/Box.cs").write_bytes(b"class Box {}")
        self.base = self.root / ".gamedev-pipeline"
        self.profile = self.temp / "profile"
        self.start = dict(
            run="team",
            request_id="first",
            action="open",
            role="owner",
            note="решение",
            steps=[dict(id="step", goal="test", checks=["verify"])],
        )
        self.begin = dict(run="team", request_id="begin", action="begin", role="dev", task="step")

    def cli(self, op, params=None, *flags, error=False, stdin=False):
        data = json.dumps(params or {}, ensure_ascii=False)
        result = subprocess.run(
            [
                sys.executable,
                "-I",
                "-B",
                "-S",
                SCRIPT,
                "--root",
                self.root,
                *flags,
                op,
                "--params",
                "-" if stdin else data,
            ],
            input=data if stdin else "",
            capture_output=True,
            encoding="utf-8",
            timeout=30,
            env={**os.environ, "LOCALAPPDATA": str(self.profile)},
        )
        self.assertEqual(result.returncode, 2 if error else 0, (result.stderr, result.stdout))
        return json.loads(result.stderr if error else result.stdout)

    def test_isolated_cli_and_scope(self):
        self.cli("plan_get_active", {"run": "team"}, error=True)
        self.assertFalse(self.base.exists())
        flags = ("--cache", self.temp / "outside", "--include", "Game")
        self.cli("plan_update_step", self.start, *flags, stdin=True)
        self.cli("plan_update_step", self.begin, *flags)
        self.cli("plan_get_active", {"run": "team"}, *flags[:2], error=True)
        task = {"run": "team", "task": "step"}
        state = self.cli("plan_get_active", task, *flags)
        self.assertEqual(state["approval"], "решение")
        self.assertEqual(state["items"][0]["phase"], "WRITING")
        self.assertEqual(self.cli("handoffs", {"run": "team"}, *flags)["current_seq"], 1)
        self.assertEqual(
            self.cli("evidence_summary", task, *flags)["checks"], {"verify": "NOT_RUN"}
        )
        update = dict(task, request_id="send", action="submit", role="dev", note="ok", rev=1)
        (self.root / "other").write_bytes(b"other")
        self.cli("plan_update_step", dict(update, files=["other"]), *flags, error=True)
        self.cli("plan_update_step", dict(update, files=["Game/Box.cs"]), *flags)
        self.assertFalse(self.base.exists())
        self.assertFalse((self.root / ".gamedev-mcp").exists())
        self.assertFalse(self.profile.exists())

    def test_invalid_first_open_preserves_import_and_huge_page_fails_cleanly(self):
        self.legacy()
        for invalid in [
            dict(role="qa"),
            dict(steps=[]),
            dict(plan="Game/Box.cs", plan_sha="bad"),
            dict(snapshot_sha="0" * 64),
            dict(basis={}),
            dict(trial="0" * 64),
            dict(proof_sha="0" * 64),
        ]:
            self.cli("plan_update_step", dict(self.start, **invalid), error=True)
            self.assertFalse(self.base.exists())
        self.cli("import-legacy")
        self.cli("handoffs", {"run": "team", "after": 2**72}, error=True)

    def test_scope_and_path_guards(self):
        for cache in ("relative", self.root / "forbidden"):
            with self.assertRaises(ValueError):
                Workspace(self.root, cache)
        ws = Workspace(self.root)
        (self.root / "nested").mkdir()
        (self.root / "nested/.git").mkdir()
        (self.root / "nested/x").write_bytes(b"x")
        os.link(self.root / "Game/Box.cs", self.root / "alias")
        for path in [
            "../other",
            "nested/x",
            ".gamedev-pipeline/.gitignore",
            "Game/Box.cs",
            "alias",
        ]:
            with self.subTest(path=path), self.assertRaises(ValueError):
                ws.hash_file(path)
        with self.assertRaises(ValueError):
            Workspace(self.root, includes=[".gamedev-pipeline"])
        self.assertNotEqual(ws.key, Workspace(self.root, includes=["Game"]).key)
        moved = self.temp / "renamed"
        self.root.rename(moved)
        self.assertNotEqual(ws.key, Workspace(moved).key)
        with self.assertRaises((ValueError, FileNotFoundError)), ws.connect():
            self.fail()

    @unittest.skipUnless(shutil.which("git"), "Requires Git")
    def test_project_ignore_and_tracked_state(self):
        def git(*args):
            return subprocess.check_output(["git", "-C", self.root, *args])

        git("init", "-q")
        before = git("status", "--porcelain", "-uall")
        ws = Workspace(self.root)
        db = (ws.store / "ledger.sqlite3").relative_to(self.root)
        for suffix in ("", "-wal", "-shm", "-journal"):
            git("check-ignore", str(db) + suffix)
        self.assertEqual(before, git("status", "--porcelain", "-uall"))
        self.assertFalse((self.root / ".gitignore").exists())
        git("add", "-f", str(db))
        with self.assertRaisesRegex(ValueError, "untracked"), ws.connect():
            self.fail()
        with self.assertRaisesRegex(ValueError, "untracked"):
            Workspace(self.root)

    def test_ignore_conflict_and_repair(self):
        ws = Workspace(self.root)
        rule = self.base / ".gitignore"
        rule.unlink()
        with ws.connect():
            self.assertEqual(rule.read_bytes(), b"*\n")
        for invalid in [b"  *\n", b"!*.sqlite3"]:
            rule.write_bytes(invalid)
            with self.assertRaisesRegex(ValueError, "gitignore"):
                Workspace(self.root)
            self.assertEqual(rule.read_bytes(), invalid)

    def test_linked_files_refused(self):
        ws = Workspace(self.root)
        other = self.temp / "other"
        other.write_text("sentinel")
        for suffix in ("-wal", "-journal", "-shm", ""):
            db = ws.store / ("ledger.sqlite3" + suffix)
            db.unlink(missing_ok=True)
            os.link(other, db)
            with self.assertRaises(ValueError), ws.connect():
                self.fail()
            db.unlink()
            self.assertEqual(other.read_text(), "sentinel")

    def test_linked_directory_refused(self):
        target = self.temp / "outside"
        target.mkdir()
        if os.name == "nt":
            import _winapi

            _winapi.CreateJunction(str(target), str(self.base))
        else:
            self.base.symlink_to(target, target_is_directory=True)
        with self.assertRaises(ValueError):
            Workspace(self.root)
        self.assertFalse(list(target.iterdir()))

    def test_concurrent_process_start(self):
        with ThreadPoolExecutor(6) as pool:
            replies = list(pool.map(lambda p: self.cli("plan_update_step", p), [self.start] * 8))
        self.assertEqual(sum(r.get("replay", False) for r in replies), 7)
        self.assertEqual(len(list(self.base.rglob("*.sqlite3"))), 1)

    def legacy(self, directory=None):
        # Fabricate an offline profile. No installed server or user database.
        ws = Workspace(self.root, directory or self.profile / "gamedev-pipeline")
        change = operations(ws)["plan_update_step"]
        change(**self.start)
        change(**self.begin)
        with ws.connect(True) as db:
            db.execute("CREATE TABLE files (path TEXT)")
            db.execute("INSERT INTO files VALUES ('ignored')")
        path = ws.store / "pipeline.sqlite3"
        (ws.store / "ledger.sqlite3").rename(path)
        return path

    def test_import_only_work_history_and_resume(self):
        source = self.legacy()
        before = source.read_bytes()
        self.cli("import-legacy", {}, "--include", "Game", error=True)
        self.assertFalse(list(self.base.rglob("*.sqlite3")))
        self.assertEqual(self.cli("import-legacy"), {"runs": 1, "requests": 2, "events": 1})
        expected = {"runs", "requests", "events", "deliveries"}
        ws = Workspace(self.root)
        with ws.connect() as db, closing(sqlite3.connect(source)) as old:
            names = db.execute("SELECT name FROM sqlite_master WHERE type='table'")
            self.assertEqual({row[0] for row in names}, expected | {"integrity"})
            for table in expected:
                sql = f"SELECT * FROM {table}"
                self.assertEqual(list(map(tuple, db.execute(sql))), old.execute(sql).fetchall())
        self.assertTrue(self.cli("plan_update_step", self.begin)["replay"])
        self.assertEqual(self.cli("handoffs", {"run": "team"})["current_seq"], 1)
        self.cli("import-legacy", error=True)
        self.assertEqual(source.read_bytes(), before)

    def test_import_rejects_broken_history_before_publication(self):
        source = self.legacy()
        clean = source.read_bytes()
        for sql in [
            "UPDATE runs SET body='{}'",
            "UPDATE runs SET body='!'",
            "UPDATE requests SET result='{}'",
            "UPDATE events SET body='{}'",
            "UPDATE requests SET run='alien'",
            "UPDATE events SET task='missing'",
            "DELETE FROM requests WHERE id='begin'",
            "DELETE FROM events",
        ]:
            with self.subTest(sql=sql):
                source.write_bytes(clean)
                with closing(sqlite3.connect(source)) as db, db:
                    db.execute(sql)
                self.cli("import-legacy", error=True)
                self.assertFalse(list(self.base.rglob("*.sqlite3")))
        source.write_bytes(clean)
        self.cli("import-legacy")

    def test_import_accepted_run_with_historical_evidence(self):
        previous = self.temp / "old"
        ws = Workspace(self.root, previous)
        change = operations(ws)["plan_update_step"]
        change(**self.start)
        change(**self.begin)
        submitted = change(
            "team", "submit", "dev", "submit", "step", 1, note="check", files=["Game/Box.cs"]
        )
        version = submitted["candidate"]
        fresh = change("team", "recover", "owner", "recover", "step", 2, note="new QA")
        change("team", "ack", "qa", "ack", "step", 3, 2, event=3)
        proof = self.root / "result.txt"
        proof.write_bytes(b"observed")
        reports = [
            dict(
                id="verify",
                status="PASS",
                observation="ok",
                files=["result.txt"],
                expected="observed",
                actual="observed",
            )
        ]
        change(
            "team",
            "qa",
            "qa",
            "review",
            "step",
            3,
            2,
            note="pass",
            observed=version,
            reports=reports,
        )
        proof_sha = operations(ws)["plan_get_active"]("team", "step")["items"][0]["proof_sha"]
        confirmations = [
            dict(
                id="verify",
                trial=submitted["trial"],
                reviewer="qa2",
                files={"result.txt": digest(b"observed")},
                source="result.txt line 1",
                sources=["result.txt"],
                actual="observed",
            )
        ]
        with self.assertRaises(ValueError):
            change(
                "team",
                "done",
                "owner",
                "accept",
                "step",
                4,
                2,
                note="approved",
                observed=version,
                trial=fresh["trial"],
                basis={"result.txt": digest(b"observed")},
                proof_sha=proof_sha,
                reports=confirmations,
            )
        confirmations[0]["trial"] = fresh["trial"]
        change(
            "team",
            "done",
            "owner",
            "accept",
            "step",
            4,
            2,
            note="approved",
            observed=version,
            trial=fresh["trial"],
            basis={"result.txt": digest(b"observed")},
            proof_sha=proof_sha,
            reports=confirmations,
        )
        (ws.store / "ledger.sqlite3").rename(ws.store / "pipeline.sqlite3")
        proof.unlink()
        self.cli("import-legacy", {}, "--legacy-dir", previous)
        result = self.cli("evidence_summary", {"run": "team", "task": "step"})
        self.assertEqual(result["checks"], {"verify": "STALE"})

    def test_import_into_external_storage(self):
        self.legacy()
        flags = ("--cache", self.temp / "external")
        self.cli("import-legacy", {}, *flags)
        self.assertTrue(self.cli("plan_update_step", self.begin, *flags)["replay"])
        self.assertFalse(self.base.exists())

    def test_explicit_legacy_cache_and_project_source(self):
        previous = self.temp / "old cache"
        source = self.legacy(previous)
        before = source.read_bytes()
        local = self.root / ".gamedev-mcp"
        copy = local / source.parent.name / source.name
        copy.parent.mkdir(parents=True)
        shutil.copyfile(source, copy)
        self.cli("import-legacy", error=True)
        for index, directory in enumerate([previous, local]):
            flags = ("--cache", self.temp / f"destination{index}")
            self.cli(
                "import-legacy",
                {},
                "--legacy-dir",
                directory,
                *flags,
                "--include",
                "Game",
                error=True,
            )
            result = self.cli("import-legacy", {}, "--legacy-dir", directory, *flags)
            self.assertEqual(result, {"runs": 1, "requests": 2, "events": 1})
            self.assertTrue(self.cli("plan_update_step", self.begin, *flags)["replay"])
        self.assertEqual(before, source.read_bytes())
        self.assertEqual(before, copy.read_bytes())
        self.assertFalse(self.profile.exists())

    def test_explicit_legacy_directory_guards(self):
        previous = self.temp / "previous"
        source = self.legacy(previous / "cache")
        self.cli("plan_update_step", self.start, "--legacy-dir", previous / "cache", error=True)
        self.assertFalse(self.base.exists())
        alias = self.temp / "linked"
        if os.name == "nt":
            import _winapi

            _winapi.CreateJunction(str(previous), str(alias))
        else:
            alias.symlink_to(previous, target_is_directory=True)
        traversal = previous / ".." / "previous" / "cache"
        for denied in ("relative", self.root / "Game", alias / "cache", traversal):
            self.cli("import-legacy", {}, "--legacy-dir", denied, error=True)
        self.legacy()  # Explicit source failures must never fall back to this valid profile.
        args = ("--legacy-dir", previous / "cache")
        journal = source.with_suffix(".sqlite3-journal")
        journal.write_bytes(b"busy")
        self.cli("import-legacy", {}, *args, error=True)
        self.assertEqual(journal.read_bytes(), b"busy")
        journal.unlink()
        os.link(source, self.temp / "alias")
        self.cli("import-legacy", {}, *args, error=True)
        self.assertFalse(list(self.base.rglob("*.sqlite3")))

    def test_import_rejects_live_invalid_or_partial_state(self):
        source = self.legacy()
        dst = self.base / source.parent.name
        dst.mkdir(parents=True)
        for conflict in [
            dst / ".gitignore",
            dst / "ledger.sqlite3-journal",
            dst / "ledger.sqlite3-wal",
            dst / "ledger.sqlite3-shm",
            source.with_suffix(".sqlite3-wal"),
        ]:
            conflict.write_bytes(b"stale")
            self.cli("import-legacy", error=True)
            self.assertFalse((dst / "ledger.sqlite3").exists())
            self.assertEqual(conflict.read_bytes(), b"stale")
            conflict.unlink()
        with closing(sqlite3.connect(source)) as db:
            db.execute("PRAGMA user_version=99")
        self.cli("import-legacy", error=True)
        with closing(sqlite3.connect(source)) as db:
            db.execute("PRAGMA user_version=1")
            db.execute("DROP TABLE events")
        self.cli("import-legacy", error=True)
        self.assertFalse(list(dst.iterdir()))


if __name__ == "__main__":
    unittest.main()
