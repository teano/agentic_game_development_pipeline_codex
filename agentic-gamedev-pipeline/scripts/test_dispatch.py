"""Finite stream tests, including a real killed writer and surviving senders."""

import io
import json
import subprocess
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch

from test_work_ledger import SCRIPT, Fixture
from ledger import dispatch
from ledger.history import validate_history
from ledger.inspection import reconcile_requests
from ledger.workspace import encode


def frame(command):
    return (encode(command) + "\n").encode()


class DispatchTests(Fixture):
    def setUp(self):
        super().setUp()
        self.cli = [
            sys.executable, "-I", "-B", str(SCRIPT), "--root", str(self.root),
            "--cache", str(self.cache), "dispatch", "--params", "-",
        ]
        steps = [dict(id=f"t{i}", goal="test", checks=["A"], areas=["Docs/plan.md"])
                 for i in range(28)]
        steps[2]["after"] = ["t1"]
        self.op["plan_update_step"]("r", "open", "owner", "open", note="approved", steps=steps)

    def begin(self, n):
        return dict(run="r", request_id=f"b{n}", task=f"t{n}", role="dev",
                    action="begin", generation=1, rev=0)

    def invoke(self, raw):
        result = subprocess.run(self.cli, input=raw, capture_output=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr)
        return [json.loads(row) for row in result.stdout.split(b"\n") if row]

    def test_fifo_across_limited_groups_and_incompatible_tasks(self):
        commands = [self.begin(i) for i in range(28)]
        commands.append(commands[0])
        commands.append(dict(commands[0], note="conflict"))
        commands.append(dict(commands[0], request_id="deliver", action="ack", rev=1, event=1))
        commands.append(dict(commands[0], request_id="stop", action="recover", rev=1,
                             role="owner", note="confirmed stopped"))
        groups = []
        writer = dispatch.dispatch_batch

        def record(ws, pending):
            rows = writer(ws, pending)
            groups.append(len(rows))
            return rows

        out = io.StringIO()
        with patch.object(dispatch, "dispatch_batch", record):
            dispatch.dispatch(self.ws, io.BytesIO(b"".join(map(frame, commands))), out)
        rows = [json.loads(line) for line in out.getvalue().splitlines()]
        self.assertEqual([r["line"] for r in rows], list(range(1, len(commands) + 1)))
        self.assertEqual([r["request_id"] for r in rows], [c["request_id"] for c in commands])
        self.assertEqual(groups[0], 2)  # t2 depends on t1.
        self.assertEqual(max(groups), 12)
        self.assertEqual([i for i, r in enumerate(rows) if "error" in r], [2, 29])
        self.assertTrue(rows[28]["result"]["replay"])
        self.assertEqual(rows[30]["result"]["acknowledged"], 1)
        self.assertEqual(rows[31]["result"]["generation"], 2)

    def test_bad_frames_and_out_of_scope_options_are_local(self):
        command = self.begin(0)
        raw = frame(command) + b'\xff\n{"a":1,"a":2}\n{"a":NaN}\n[]\n'
        raw += b" " * (dispatch.MAX_LINE + 1) + frame(self.begin(1))
        raw += frame(dict(self.begin(1), root="elsewhere"))
        raw += frame(dict(self.begin(1), role="owner", action="open"))
        raw += frame(dict(self.begin(1), generation=True))
        raw += frame(self.begin(3)) + frame(self.begin(1)).rstrip()
        rows = self.invoke(raw)
        self.assertEqual([r["line"] for r in rows], list(range(1, 12)))
        self.assertEqual([r["line"] for r in rows if "result" in r], [1, 10])
        self.assertEqual(reconcile_requests(self.ws, [self.begin(1)])["items"][0]["status"],
                         "missing")

    def test_writer_failure_cannot_publish_or_retry(self):
        out = io.StringIO()
        with patch.object(dispatch, "dispatch_batch", side_effect=OSError("commit")) as write:
            with self.assertRaisesRegex(OSError, "commit"):
                dispatch.dispatch(self.ws, io.BytesIO(frame(self.begin(0))), out)
        write.assert_called_once()
        self.assertEqual(out.getvalue(), "")

    def test_fragmented_utf8_and_prior_output_before_next_read(self):
        first = frame(self.begin(0))
        second = frame(dict(self.begin(1), request_id="я"))
        start = second.index("я".encode()) + 1
        out = io.StringIO()

        def chunks():
            yield first + second[:start]
            self.assertEqual(json.loads(out.getvalue())["request_id"], "b0")
            yield second[start:] + b"\n" + frame(self.begin(3))
            yield b""

        source = io.BytesIO()
        with patch.object(source, "read1", side_effect=chunks()):
            dispatch.dispatch(self.ws, source, out)
        rows = [json.loads(line) for line in out.getvalue().splitlines()]
        self.assertEqual([r["line"] for r in rows], [1, 2, 3, 4])
        self.assertEqual(rows[1]["request_id"], "я")
        self.assertIn("error", rows[2])
        self.assertEqual(rows[3]["result"]["seq"], 3)

    def test_killed_dispatcher_with_multiple_senders(self):
        # Originals survive outside the dispatcher. Lose the first response at
        # the transport boundary and block later writes before killing the child.
        originals = [self.begin(n) for n in (0, 1, 3, 4, 5)]
        with subprocess.Popen(self.cli, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE) as child:
            watchdog = threading.Timer(30, child.kill)
            watchdog.start()
            try:
                child.stdin.write(frame(originals[0]))
                child.stdin.flush()
                lost = json.loads(child.stdout.readline())  # No EOF or second command.
                guard = threading.Lock()
                barrier = threading.Barrier(len(originals) - 1, timeout=10)
                sent = []

                def send(command):
                    barrier.wait()
                    with guard:  # Whole frames share a single pipe.
                        child.stdin.write(frame(command))
                        child.stdin.flush()
                        sent.append(command)

                with self.ws.connect(write=True), ThreadPoolExecutor(len(originals) - 1) as pool:
                    list(pool.map(send, originals[1:]))
                    self.assertIsNone(child.poll())
                    child.kill()
                    self.assertNotEqual(child.wait(timeout=10), 0)
            finally:
                watchdog.cancel()
                if child.poll() is None:
                    child.kill()

        original_order = [originals[0], *sent]
        rows = reconcile_requests(self.ws, original_order)["items"]
        self.assertEqual([row["status"] for row in rows], ["found"] + ["missing"] * 4)
        self.assertEqual(rows[0]["receipt"], lost["result"])
        self.assertEqual(rows[0]["current"]["phase"], "WRITING")
        mismatch = reconcile_requests(self.ws, [dict(originals[0], rev=1)])["items"][0]
        self.assertEqual(mismatch["status"], "conflict")

        # Fixture authorizes unchanged missing commands only.
        retried = self.invoke(b"".join(map(frame, sent)))
        self.assertEqual([r["result"]["seq"] for r in retried], [2, 3, 4, 5])
        final = reconcile_requests(self.ws, original_order, full=True)
        self.assertEqual([r["status"] for r in final["items"]], ["found"] * 5)
        self.assertEqual(final["current_seq"], 5)
        with self.ws.connect() as db:
            validate_history(db)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM events").fetchone()[0], 5)
