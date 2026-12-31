"""Real lock contention, killed writers and ordered ready groups on disposable ledgers."""

import io
import json
import sqlite3
import subprocess
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing, nullcontext
from unittest.mock import Mock, patch

from ledger import authority, delivery, dispatch, history, storage, workflow, writer
from ledger.inspection import reconcile_requests
from ledger.workspace import Workspace, encode, fingerprint
from test_work_ledger import BUNDLE, Fixture


class WriterTests(Fixture):
    def setUp(self):
        super().setUp()
        self.ws = Workspace(self.root, self.cache, ["Docs"])
        tasks = [
            dict(id=f"t{i}", checks=["A"], goal="test", areas=["Docs/plan.md"]) for i in range(27)
        ]
        tasks[26]["after"] = ["t0"]
        workflow.change(self.ws, "r", "open", "owner", "open", note="approved", steps=tasks)
        self.cmd = [
            dict(
                run="r",
                request_id=f"id-{i}",
                task=t["id"],
                rev=0,
                generation=1,
                role="dev",
                action="begin",
            )
            for i, t in enumerate(tasks)
        ]

    def count(self):
        with self.ws.connect(write=True) as db:
            history.validate_history(db)
            return db.execute("SELECT COUNT(*) FROM events").fetchone()[0]

    def test_ready_cli_24_senders_and_unfilled_tail(self):
        ready = threading.Barrier(24, timeout=15)
        items = []
        guard = threading.Lock()

        def send(cmd):
            ready.wait()
            with guard:
                items.append(cmd)

        with ThreadPoolExecutor(24) as pool:
            list(pool.map(send, self.cmd[:24]))
        items += [self.cmd[26], self.cmd[24], dict(items[0], note="conflict"), self.cmd[25]]
        args = writer._args(self.ws)
        args[-3] = "write_ready"
        result = subprocess.run(
            args, input=encode(dict(items=items)).encode(), capture_output=True, timeout=25
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        rows = json.loads(result.stdout)["items"]
        self.assertEqual([r["request_id"] for r in rows], [c["request_id"] for c in items])
        self.assertEqual([r["line"] for r in rows], list(range(1, 29)))
        self.assertEqual([r["line"] for r in rows if "error" in r], [25, 27])
        self.assertEqual([r["result"]["seq"] for r in rows if "result" in r], list(range(1, 27)))
        self.assertEqual(self.count(), 26)

    def test_ready_file_boundary_does_not_split_group(self):
        with tempfile.TemporaryFile() as f:
            for cmd in self.cmd[:24]:
                f.write((encode(dict(cmd, note="🟢" * 800)) + "\n").encode())
            self.assertGreater(f.tell(), 65536)
            f.seek(0)
            out = io.StringIO()
            with patch.object(delivery, "_save", wraps=delivery._save) as save:
                dispatch.dispatch(self.ws, f, out)
            self.assertEqual(save.call_count, 2)
            self.assertEqual(
                [json.loads(r)["result"]["seq"] for r in out.getvalue().splitlines()],
                list(range(1, 25)),
            )

    def test_bad_path_null_and_oversize_are_local(self):
        workflow.change(self.ws, **self.cmd[1])
        broken = dict(
            self.cmd[1],
            action="submit",
            request_id="bad",
            rev=1,
            note="done",
            files=["Docs/" + "a" * 1000],
        )
        huge = dict(self.cmd[3], note="x" * dispatch.MAX_LINE)
        items = [self.cmd[0], broken, None, huge, self.cmd[2]]
        rows = writer.write_ready(self.ws, items)["items"]
        self.assertEqual([r["request_id"] for r in rows], ["id-0", "bad", None, "id-3", "id-2"])
        self.assertEqual([r["line"] for r in rows if "result" in r], [1, 5])
        self.assertIn("1 MiB", rows[3]["error"])
        self.assertEqual(self.count(), 3)

    def test_busy_before_begin_retries_only_lock_then_proceeds_once(self):
        self.ws.lock_timeout = 0.12
        observed = []
        connect = sqlite3.connect

        class ReleaseAfterBusy(sqlite3.Connection):
            def execute(self, sql, *args):
                try:
                    return super().execute(sql, *args)
                except sqlite3.OperationalError as err:
                    observed.append((sql, err.sqlite_errorcode))
                    blocker.rollback()
                    raise

        with closing(connect(self.ws.store / storage.DATABASE)) as blocker:
            blocker.execute("BEGIN IMMEDIATE")
            with (
                patch.object(
                    sqlite3, "connect", lambda *a, **k: connect(*a, **k, factory=ReleaseAfterBusy)
                ),
                patch.object(workflow, "write", wraps=workflow.write) as effect,
            ):
                delivery.saved_batch(self.ws, self.cmd[:1])
                self.assertEqual(effect.call_count, 1)
        self.assertEqual(observed, [("BEGIN IMMEDIATE", sqlite3.SQLITE_BUSY)])
        self.assertEqual(self.count(), 1)

    def test_busy_after_write_never_reenters_transition(self):
        out = io.StringIO()
        original_save = delivery._save
        with closing(sqlite3.connect(self.ws.store / storage.DATABASE)) as reader:

            def block_commit(*args, **kwargs):
                saved = original_save(*args, **kwargs)
                reader.execute("BEGIN")
                reader.execute("SELECT * FROM runs").fetchone()
                return saved

            with (
                patch.object(delivery, "_save", block_commit),
                patch.object(dispatch, "LOCK_TIMEOUT", 0.1),
                patch.object(workflow, "write", wraps=workflow.write) as write,
            ):
                dispatch.dispatch(self.ws, io.BytesIO((encode(self.cmd[0]) + "\n").encode()), out)
            self.assertEqual(write.call_count, 1)
        row = json.loads(out.getvalue())
        self.assertIn("SQLITE_BUSY", row["error"])
        self.assertIn("delivery", row)
        self.assertEqual(row["request_id"], "id-0")
        self.assertEqual(self.count(), 0)

    def test_busy_exhaustion_and_unknown_read(self):
        with self.ws.connect(write=True):
            started = time.monotonic()
            rows = writer.write_ready(self.ws, self.cmd[:2], timeout=10)["items"]
            self.assertLess(time.monotonic() - started, 9)
        self.assertTrue(all("SQLITE_BUSY" in r["error"] and r["status"] == "missing" for r in rows))
        with closing(sqlite3.connect(self.ws.store / storage.DATABASE)) as blocker:
            blocker.execute("BEGIN EXCLUSIVE")
            with (
                patch.object(dispatch, "LOCK_TIMEOUT", 0.1),
                patch.object(writer, "_run", return_value=[]),
            ):
                row = writer.write_ready(self.ws, self.cmd[:1])["items"][0]
            self.assertEqual(row["status"], "unknown")
            self.assertIn("reconcile_error", row)
        self.assertEqual(self.count(), 0)

    def test_hang_and_lost_reply_stop_before_reconciling(self):
        program = """
import os, sys, time
sys.path.insert(0, sys.argv.pop(1))
stage, marker = sys.argv.pop(1), sys.argv.pop(1)
import work_ledger
from ledger import dispatch
commit = dispatch.dispatch_batch
def interrupt(ws, items):
    with open(marker, 'ab') as log:
        log.write(b'1')
    if stage == 'hang':
        with ws.connect(write=True):
            time.sleep(60)
    commit(ws, items)
    os._exit(47)
dispatch.dispatch_batch = interrupt
work_ledger.main()
"""
        args = writer._args(self.ws)
        marker = self.temp / "attempts"
        for stage, status in [("hang", "missing"), ("lost", "found")]:
            child = args[:3] + ["-c", program, str(BUNDLE), stage, str(marker)] + args[4:]
            started = time.monotonic()
            with patch.object(writer, "_args", return_value=child):
                rows = writer.write_ready(self.ws, self.cmd[:13], timeout=2)["items"]
            self.assertLess(time.monotonic() - started, 10)
            self.assertEqual([r["status"] for r in rows], [status] * 12 + ["missing"])
            self.assertTrue(all("result" not in r and "error" in r for r in rows))
            self.assertEqual(self.count(), 0 if stage == "hang" else 12)
        self.assertEqual(marker.read_bytes(), b"11")
        checked = reconcile_requests(self.ws, self.cmd[:12])["items"]
        self.assertEqual([r["receipt"] for r in rows[:12]], [r["receipt"] for r in checked])

    def test_wrong_reply_or_scope_cannot_authorize_retry(self):
        first = writer.write_ready(self.ws, self.cmd[:1])["items"][0]
        with patch.object(writer, "_run", return_value=[dict(first, line=2)]) as run:
            row = writer.write_ready(self.ws, [dict(self.cmd[0], note="changed")])["items"][0]
            self.assertEqual(row["status"], "conflict")
            self.assertNotIn("receipt", row)
            self.assertEqual(run.call_count, 1)
        with patch.object(self.ws, "store_identity", (1, 2, 3)):
            row = writer.write_ready(self.ws, self.cmd[1:2])["items"][0]
            self.assertEqual(row["status"], "unknown")
            self.assertIn("Writer scope changed", row["error"])
        self.assertEqual(self.count(), 1)

    def test_receipt_requires_access_after_lost_reply(self):
        task = dict(
            id="t0",
            checks=["case"],
            goal="test",
            areas=["Docs/plan.md"],
            authority=dict(provider="lead", recipient="target"),
        )
        workflow.change(self.ws, "s", "open", "owner", "open", note="approved", steps=[task])
        cmd = dict(self.cmd[0], run="s", note="protected")
        with self.ws.connect() as db:
            current = workflow.load(db, "s")["tasks"]["t0"]
        grant = authority.permit(
            self.ws,
            "s",
            "t0",
            current,
            version="v1",
            actor="dev",
            action="begin",
            key=fingerprint(workflow.request_body(self.ws, cmd)),
            effect=None,
        )
        provider = Mock()
        provider.current.return_value = authority.Grant(grant, True, True)
        provider.hold.return_value = nullcontext()
        guarded = authority.Guarded(self.ws, [grant], {"lead": provider}, {})
        with self.assertRaisesRegex(ValueError, "trusted host"):
            writer.write_ready(guarded, [cmd])
        output = io.StringIO()
        dispatch.dispatch(guarded, io.BytesIO((encode(cmd) + "\n").encode()), output)
        self.assertIn("result", json.loads(output.getvalue()))
        workflow.change(self.ws, **self.cmd[0])
        with patch.object(writer, "_run", return_value=[]):
            protected, visible = writer.write_ready(self.ws, [cmd, self.cmd[0]])["items"]
        self.assertEqual(protected["status"], "unknown")
        self.assertNotIn("receipt", protected)
        self.assertEqual(visible["status"], "found")
        self.assertEqual(self.count(), 2)

    def test_bounds(self):
        for items, timeout in [([], 1), (self.cmd * 2, 1), (self.cmd, True), (self.cmd, 601)]:
            with self.assertRaises(ValueError):
                writer.write_ready(self.ws, items, timeout)
        self.assertEqual(self.count(), 0)
