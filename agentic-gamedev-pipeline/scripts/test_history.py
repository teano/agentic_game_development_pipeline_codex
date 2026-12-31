"""Recover only from internally consistent durable ledger records."""

import json
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

from ledger import history, operations
from ledger.history import checksum, validate_history
from ledger.workspace import Workspace, encode


class HistoryTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "checkout"
        self.root.mkdir()
        self.cache = self.root.parent / "cache"
        self.ws = Workspace(self.root, self.cache)
        self.db = self.ws.store / "ledger.sqlite3"
        self.op = operations(self.ws)
        self.change = self.op["plan_update_step"]
        self.change(
            "r",
            "start",
            "owner",
            "open",
            note="approved",
            steps=[dict(id="t", goal="test", checks=["check"])],
        )
        self.change("r", "write", "dev", "begin", "t")
        self.change("r", "ack", "dev", "ack", "t", 1, event=1)
        self.change("r", "replace", "owner", "recover", "t", 1, note="stopped")

    def damage(self, sql, *args):
        with closing(sqlite3.connect(self.db)) as db, db:
            db.execute(sql, args)

    def cli(self, op, params):
        script = Path(sys.modules["ledger"].__file__).resolve().parents[1] / "work_ledger.py"
        reply = subprocess.run(
            [
                sys.executable,
                "-I",
                "-B",
                str(script),
                "--root",
                self.root,
                "--cache",
                self.cache,
                op,
                "--params",
                "-",
            ],
            input=params,
            capture_output=True,
            encoding="utf-8",
            timeout=30,
        )
        self.assertEqual(reply.returncode, 2, reply)
        self.assertFalse(reply.stdout)
        self.assertTrue(json.loads(reply.stderr)["error"])

    def test_bad_shape_cli(self):
        self.damage("UPDATE runs SET body='{}'")
        self.cli("plan_get_active", '{"run":"r"}')

    def test_nested_json_cli(self):
        self.cli("plan_get_active", '{"run":' + "[" * 1200 + "0" + "]" * 1200 + "}")

    def test_lost_event_and_receipt_refuse_all_access(self):
        original = self.db.read_bytes()
        for sql in [
            "DELETE FROM events WHERE seq=1",
            "DELETE FROM requests WHERE id='start'",
            "DELETE FROM requests WHERE id='ack'",
            "UPDATE events SET acked=0",
            "UPDATE requests SET result='{}' WHERE id='write'",
            "UPDATE runs SET body=json_set(body,'$.seq',99)",
            "UPDATE runs SET body=json_set(body,'$.tasks.t.rev',77)",
            "UPDATE events SET body=json_set(body,'$.generation',99)",
            "UPDATE requests SET hash=lower(hex(zeroblob(32))) WHERE id='write'",
        ]:
            with self.subTest(sql=sql):
                self.db.write_bytes(original)
                self.damage(sql)
                before = self.db.read_bytes()
                with self.assertRaises(ValueError):
                    self.op["plan_get_active"]("r")
                with self.assertRaises(ValueError):
                    self.op["handoffs"]("r")
                with self.assertRaises(ValueError):
                    self.op["evidence_summary"]("r", "t")
                with self.assertRaises(ValueError):
                    self.change("r", "replace", "owner", "recover", "t", 1, note="stopped")
                with self.assertRaises(ValueError):
                    self.change("r", "new", "owner", "recover", "t", 2, 2, note="next")
                self.assertEqual(before, self.db.read_bytes())

    def legacy(self):
        with closing(sqlite3.connect(self.db)) as db, db:
            db.execute("DROP TABLE IF EXISTS integrity")
            db.execute("DROP TABLE deliveries")
            db.execute("PRAGMA user_version=1")

    def test_legacy_replay_checks_types_receipts_and_delivery_lifetime(self):
        self.legacy()
        original = self.db.read_bytes()
        for sql in [
            "UPDATE events SET body=json_set(body,'$.rev',json('true')) WHERE seq=1",
            "UPDATE requests SET result=json_set(result,'$.seq',2) WHERE id='ack'",
            "UPDATE requests SET result=json_set(result,'$.extra',1) WHERE id='ack'",
            "UPDATE requests SET result='{}' WHERE id='replace'",
            "UPDATE runs SET body='{}'",
            "DELETE FROM requests WHERE id='write'",
            "DELETE FROM events WHERE seq=1",
        ]:
            with self.subTest(sql=sql):
                self.db.write_bytes(original)
                self.damage(sql)
                before = self.db.read_bytes()
                with closing(sqlite3.connect(self.db)) as db, self.assertRaises(ValueError):
                    validate_history(db)
                with self.assertRaises(ValueError):
                    self.op["handoffs"]("r")
                self.assertEqual(before, self.db.read_bytes())

    def test_legacy_consistent_but_impossible_transition(self):
        self.legacy()
        # The second event claims recover itself submitted a candidate.
        for table, field, where in [
            ("events", "body", "seq=2"),
            ("requests", "result", "id='replace'"),
        ]:
            self.damage(
                f"UPDATE {table} SET {field}=json_set({field},'$.phase','QA',"
                f"'$.recipient','qa','$.next','review') WHERE {where}"
            )
        self.damage("UPDATE runs SET body=json_set(body,'$.tasks.t.phase','QA')")
        with closing(sqlite3.connect(self.db)) as db, self.assertRaises(ValueError):
            validate_history(db)

    def test_v1_read_unchanged_then_upgrade_on_write(self):
        self.legacy()
        before = self.db.read_bytes()
        ws = Workspace(self.root, self.cache)
        self.assertEqual(operations(ws)["handoffs"]("r")["current_seq"], 2)
        self.assertEqual(before, self.db.read_bytes())
        self.change("r", "next", "owner", "recover", "t", 2, 2, note="stopped")
        with closing(sqlite3.connect(self.db)) as db:
            self.assertEqual(db.execute("PRAGMA user_version").fetchone()[0], 4)
            validate_history(db)
        self.assertTrue(self.change("r", "write", "dev", "begin", "t")["replay"])

    def test_refuse_empty_file(self):
        self.db.write_bytes(b"")
        self.cli("plan_get_active", encode(dict(run="r")))
        self.assertEqual(self.db.read_bytes(), b"")

    def test_first_extended_run_is_atomic_and_fences_old_writers(self):
        step = dict(id="t", goal="test", checks=["check"])
        step["authority"] = dict(provider="factory", recipient="service")
        command = dict(
            run="guarded", request_id="open", role="owner", action="open",
            note="approved", steps=[step],
        )
        before = self.db.read_bytes()
        seal = history.seal

        def stop(db, version):
            seal(db, version)
            self.assertEqual(history.schema_version(db), 5)
            raise InterruptedError()

        with patch.object(history, "seal", stop), self.assertRaises(InterruptedError):
            self.change(**command)
        self.assertEqual(before, self.db.read_bytes())
        opened = self.change(**command)
        self.assertEqual(self.change(**command)["receipt"], opened)
        self.change("r", "next", "owner", "recover", "t", 2, 2, note="unrelated")
        with self.ws.connect() as db:
            self.assertEqual(history.schema_version(db), 5)
            validate_history(db)
        self.damage("PRAGMA user_version=4")
        with self.assertRaisesRegex(ValueError, "checksum"):
            self.op["handoffs"]("r")

    def test_import_preserves_contract_fence_and_prior_receipts(self):
        self.legacy()
        spec = dict(
            cases=["case"], expected=[0], reviewer="reader",
            primary="observations.json", review="findings.json",
        )
        step = dict(id="s", goal="test", checks=["check"], contracts={"check": spec})
        self.change("structured", "init", "owner", "open", steps=[step], note="approved")
        old = self.db.rename(self.db.with_name("pipeline.sqlite3"))
        original = old.read_bytes()
        ws = Workspace(self.root, self.root.parent / "import", migrate=True, legacy_dir=self.cache)
        self.assertEqual(old.read_bytes(), original)
        with ws.connect() as db:
            self.assertEqual(history.schema_version(db), 5)
            validate_history(db)
        replay = operations(ws)["plan_update_step"]("r", "write", "dev", "begin", "t")
        self.assertTrue(replay["replay"])
        with closing(sqlite3.connect(old)) as db, db:
            db.execute("PRAGMA user_version=4")
            db.execute("UPDATE integrity SET digest=?", (checksum(db, 4),))
        with self.assertRaisesRegex(ValueError, "history"):
            Workspace(self.root, self.root.parent / "bad", migrate=True, legacy_dir=self.cache)

    def test_raw_write_cannot_replace_checksum(self):
        with self.assertRaises(ValueError), self.ws.connect(True) as db:
            db.execute("DELETE FROM events")
        self.assertEqual(self.op["handoffs"]("r")["current_seq"], 2)

    def test_missing_database_does_not_consume_orphan_journal(self):
        self.db.unlink()
        journal = self.db.with_name(self.db.name + "-journal")
        journal.write_bytes(b"orphan")
        with self.assertRaises(ValueError):
            Workspace(self.root, self.cache)
        self.assertFalse(self.db.exists())
        self.assertEqual(journal.read_bytes(), b"orphan")

    def test_import_v1_validates_before_publication(self):
        self.legacy()
        original = self.db.read_bytes()
        self.damage("DELETE FROM requests WHERE id='ack'")
        source = self.db.rename(self.db.with_name("pipeline.sqlite3"))
        target = self.root.parent / "import"
        with self.assertRaises(ValueError):
            Workspace(self.root, target, migrate=True, legacy_dir=self.cache)
        self.assertFalse(list(target.rglob("*.sqlite3")))
        source.write_bytes(original)
        ws = Workspace(self.root, target, migrate=True, legacy_dir=self.cache)
        self.assertEqual(source.read_bytes(), original)
        with ws.connect() as db:
            self.assertEqual(db.execute("PRAGMA user_version").fetchone()[0], 4)
            validate_history(db)

    def make_v2(self):
        with closing(sqlite3.connect(self.db)) as db, db:
            db.execute("DROP TABLE deliveries")
            db.execute("PRAGMA user_version=2")
            db.execute("UPDATE integrity SET digest=?", (checksum(db, 2),))

    def test_v2_upgrade_only_on_successful_write(self):
        self.make_v2()
        before = self.db.read_bytes()
        self.assertTrue(self.change("r", "write", "dev", "begin", "t")["replay"])
        with self.assertRaises(ValueError):
            self.change("r", "next", "owner", "recover", "t", 1, 2, note="stale")
        self.assertEqual(self.db.read_bytes(), before)
        self.change("r", "next", "owner", "recover", "t", 2, 2, note="new writer")
        with closing(sqlite3.connect(self.db)) as db:
            self.assertEqual(db.execute("PRAGMA user_version").fetchone()[0], 4)
            validate_history(db)

    def test_import_v2_rejects_replaced_request_hash(self):
        self.make_v2()
        self.damage("UPDATE requests SET hash=? WHERE id='write'", "0" * 64)
        self.db.rename(self.db.with_name("pipeline.sqlite3"))
        target = self.root.parent / "import"
        with self.assertRaisesRegex(ValueError, "checksum"):
            Workspace(self.root, target, migrate=True, legacy_dir=self.cache)
        self.assertFalse(list(target.rglob("*.sqlite3")))

    def test_missing_or_changed_version_marker(self):
        original = self.db.read_bytes()
        for sql in [
            "DROP TABLE integrity",
            "DELETE FROM integrity",
            "PRAGMA user_version=1",
            "PRAGMA user_version=2",
            "PRAGMA user_version=3",
            "DROP TABLE deliveries",
        ]:
            with self.subTest(sql=sql):
                self.db.write_bytes(original)
                self.damage(sql)
                with self.assertRaises(ValueError):
                    self.op["handoffs"]("r")
