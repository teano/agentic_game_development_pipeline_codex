"""Regression tests for targeted reads and delivery recovery on disposable checkouts."""

import json
import sqlite3
import subprocess
import sys
import unittest
from contextlib import closing
from unittest.mock import patch

from ledger import inspection
from ledger.workspace import digest
from test_decision import machine
from test_work_ledger import SCRIPT, Fixture


class InspectionTests(Fixture):
    def plan(self, graph, checks=None):
        steps = []
        for name, after in graph.items():
            self.write(f"Game/{name}/source", "10")
            steps.append(
                dict(
                    id=name,
                    after=after,
                    areas=[f"Game/{name}"],
                    goal=name,
                    checks=checks or ["cap"],
                )
            )
        self.graph = graph
        self.change = self.op["plan_update_step"]
        self.opening = dict(
            run="r",
            request_id="start",
            role="owner",
            action="open",
            steps=steps,
            plan="Docs/plan.md",
            plan_sha=digest(b"# Plan"),
            note="approved",
        )
        self.change(**self.opening)

    def submit(self, name):
        self.change("r", name + "-begin", "dev", "begin", name)
        command = dict(
            run="r",
            request_id=name,
            role="dev",
            action="submit",
            task=name,
            rev=1,
            files=[f"Game/{name}/source"],
            note="submitted",
        )
        if self.graph[name]:
            command["snapshot_sha"] = self.op["input_snapshot"]("r", name, 1, 1)["snapshot_sha"]
        return command, self.change(**command)

    def finish(self, name, basis=None):
        _, submitted = self.submit(name)
        path = f"Proof/{name}.json"
        candidate = submitted["candidate"]
        self.write(
            path,
            json.dumps(
                dict(
                    id="cap",
                    expected=10,
                    actual=10,
                    trial=submitted["trial"],
                    candidate=candidate,
                    completed=True,
                    total=1,
                    failed=0,
                )
            ),
        )
        self.change(
            "r",
            name + "-qa",
            "qa",
            "review",
            name,
            2,
            observed=candidate,
            reports=[dict(id="cap", status="PASS", files=[path])],
            note="matched",
        )
        command = dict(
            run="r",
            request_id=name + "-ok",
            role="owner",
            action="accept",
            task=name,
            rev=3,
            observed=candidate,
            note="accepted",
            trial=submitted["trial"],
        )
        raw = f"Proof/{name}-raw.txt"
        self.write(raw, "count 10")
        sources = {raw: digest(b"count 10"), **(basis or {})}
        card = self.op["plan_get_active"]("r", name)["items"][0]
        command.update(
            basis=sources,
            proof_sha=card["proof_sha"],
            reports=[machine("cap", 10, 10, *sources, trial=submitted["trial"])],
        )
        if basis is not None:
            command.update(generation=1)
            return command, self.op["batch_update"]([command])["items"][0]["result"]
        return command, self.change(**command)

    def test_selective_read_diamond_and_global_status(self):
        self.plan({"a": [], "b": ["a"], "c": ["a"], "d": ["b", "c"], "x": []})
        for name in "abcdx":
            self.finish(name)
        self.assertTrue(inspection.inspect_tasks(self.ws, "r")["ready"])
        self.write("Game/x/source", "11")
        with patch.object(self.ws, "read_digest", wraps=self.ws.read_digest) as read:
            narrow = inspection.inspect_tasks(self.ws, "r", ["d", "b"])
        self.assertEqual(read.call_count, 13)  # plan plus input, receipt and basis per task
        self.assertEqual(narrow["scope"], "ancestors")
        self.assertTrue({"ready", "affected", "stale"}.isdisjoint(narrow))
        self.assertEqual([r["task"] for r in narrow["ancestors"]], ["a", "c"])
        self.assertEqual([r["task"] for r in narrow["items"]], ["d", "b"])
        original = self.op["plan_get_active"]("r", "d")["items"][0]
        self.assertEqual(original, {key: narrow["items"][0][key] for key in original})
        whole = inspection.inspect_tasks(self.ws, "r")
        self.assertFalse(whole["ready"])
        self.assertEqual(whole["stale"], ["x"])
        self.assertEqual(whole["items"][-1]["changed_inputs"], ["Game/x/source"])
        self.write("Game/a/added", "unexpected")
        self.write("Proof/b.json", "{}")
        stale = inspection.inspect_tasks(self.ws, "r", ["d"])
        self.assertIn("Game/a/added", stale["ancestors"][0]["inventory_error"])
        check = stale["ancestors"][1]["exceptions"]["cap"]
        self.assertEqual(check["status"], "STALE")
        self.assertIn("Proof/b.json", check["files"])
        self.assertEqual(stale["items"][0]["blocked_by"], ["a", "b"])

    def test_lists_every_added_input_separately_from_changed_inputs(self):
        self.plan({"a": []})
        self.submit("a")
        added = [f"Game/a/nested/{i}" for i in range(6)]
        for path in reversed(added):
            self.write(path, "new")
        card = self.op["inspect_tasks"]("r", ["a"])["items"][0]
        self.assertTrue(card["stale"])
        self.assertEqual(card["changed_inputs"], [])
        self.assertEqual(card["added_inputs"], added)
        self.write("Game/a/source", "11")
        stopped = self.op["role_inbox"]("r", "qa")["items"][0]
        self.assertFalse(stopped["current"])
        self.assertEqual(stopped["changed_inputs"], ["Game/a/source"])
        self.assertEqual(stopped["added_inputs"], added)

    def test_inbox_keeps_stopped_deliveries_and_safe_continuation(self):
        self.plan({"a": [], "b": ["a"], "c": [], "d": []})
        self.finish("a")
        _, b = self.submit("b")
        _, c = self.submit("c")
        self.change("r", "tail", "dev", "begin", "d")
        proof = self.root / "Proof/a.json"
        original = proof.read_bytes()
        proof.write_bytes(b"{}")
        page = inspection.role_inbox(self.ws, "r", "qa", limit=1)
        self.assertNotIn("ready", page)
        self.assertTrue(page["has_more"])
        self.assertEqual(page["next_after"], b["seq"])
        self.assertLess(page["next_after"], page["current_seq"])
        self.assertFalse(page["items"][0]["current"])
        self.assertEqual(page["items"][0]["blocked_by"], ["a"])
        with self.assertRaises(ValueError):
            self.change("r", "ack", "qa", "ack", "b", 2, event=b["seq"])
        with patch.object(self.ws, "read_digest", wraps=self.ws.read_digest) as read:
            last = inspection.role_inbox(self.ws, "r", "qa", page["next_after"], 1)
        self.assertEqual(read.call_count, 2)
        self.assertEqual(last["next_after"], c["seq"])
        self.assertFalse(last["has_more"])
        proof.write_bytes(original)
        empty = inspection.role_inbox(self.ws, "r", "qa", last["next_after"])
        self.assertEqual(empty["items"], [])
        self.assertEqual(empty["next_after"], last["next_after"])
        fresh = inspection.role_inbox(self.ws, "r", "qa")
        self.assertTrue(fresh["items"][0]["current"])
        self.assertEqual(fresh["current_seq"], page["current_seq"])

    def test_ack_and_reassignment_are_distinct_from_the_receipt(self):
        self.plan({"a": [], "b": []})
        submit, result = self.submit("a")
        self.submit("b")
        ack = dict(
            run="r", request_id="ack", role="qa", action="ack", task="a", rev=2, event=result["seq"]
        )
        delivered = self.change(**ack)
        self.assertNotEqual(delivered["seq"], ack["event"])
        first = inspection.reconcile_requests(self.ws, [self.opening, submit, ack])
        self.assertNotIn("ready", first)
        self.assertIsNone(first["items"][0]["current"])
        for row in first["items"][1:]:
            self.assertTrue(row["acknowledged"] and row["event_current"])
            self.assertEqual(row["event"], result["seq"])
        self.assertEqual(first["items"][2]["receipt"], delivered)
        self.assertEqual(
            [r["task"] for r in inspection.role_inbox(self.ws, "r", "qa")["items"]], ["b"]
        )
        self.assertFalse(inspection.role_inbox(self.ws, "r", "dev")["items"])
        self.change("r", "recover", "owner", "recover", "a", 2, note="stopped")
        renewed = inspection.inspect_tasks(self.ws, "r", ["a"])["items"][0]
        self.assertFalse(renewed["acknowledged"])
        self.assertEqual(renewed["generation"], 2)
        for row in inspection.reconcile_requests(self.ws, [submit, ack])["items"]:
            self.assertTrue(row["acknowledged"])
            self.assertFalse(row["event_current"])
            self.assertEqual(row["current"]["generation"], 2)
        self.assertEqual(first["items"][1]["receipt"], result)

    def test_single_audit_matches_replay_even_after_drift_or_return(self):
        self.plan({"a": [], "b": []})
        a, accepted = self.finish("a")
        b, _ = self.finish("b")
        database = self.ws.store / "ledger.sqlite3"
        before = database.read_bytes()
        with patch.object(self.ws, "read_digest", wraps=self.ws.read_digest) as read:
            result = inspection.reconcile_requests(
                self.ws,
                [a, b, dict(a, request_id="absent"), dict(self.opening, note="different")],
                full=True,
            )
        self.assertEqual(read.call_count, 7)
        self.assertEqual(database.read_bytes(), before)
        self.assertTrue(result["ready"])
        self.assertEqual(
            [row["status"] for row in result["items"]], ["found", "found", "missing", "conflict"]
        )
        self.assertNotIn("receipt", result["items"][-1])
        self.write("Proof/a.json", "{}")
        replay = self.change(**a)
        stale = inspection.reconcile_requests(self.ws, [a], full=True)
        self.assertFalse(stale["ready"])
        self.assertFalse(stale["items"][0]["event_current"])
        self.assertEqual(stale["items"][0]["current"], replay["current"])
        self.change(
            "r", "return", "owner", "return", "a", 4, observed=a["observed"], note="review again"
        )
        row = inspection.reconcile_requests(self.ws, [a])["items"][0]
        self.assertEqual(row["receipt"], accepted)
        self.assertEqual(row["current"]["phase"], "REPAIR")
        self.assertFalse(row["event_current"])

    def test_unmatched_requests_do_not_expand_scope_or_authorize_a_retry(self):
        self.plan({"a": [], "b": []})
        a, _ = self.finish("a")
        b, _ = self.finish("b")
        self.write("Game/b/source", "11")
        commands = [a, dict(b, observed="wrong"), dict(b, request_id="never-sent")]
        with patch.object(self.ws, "read_digest", wraps=self.ws.read_digest) as read:
            local = self.op["reconcile_requests"](commands)
        paths = {call.args[0] for call in read.call_args_list}
        self.assertEqual(
            paths, {"Docs/plan.md", "Game/a/source", "Proof/a.json", "Proof/a-raw.txt"}
        )
        self.assertNotIn("ready", local)
        self.assertTrue(local["items"][0]["event_current"])
        self.assertEqual(local["items"][1]["status"], "conflict")
        self.assertEqual(local["items"][2]["status"], "missing")
        self.assertEqual(self.op["inspect_tasks"]("r")["stale"], ["b"])
        self.write("Docs/plan.md", "replaced")
        result = self.op["reconcile_requests"](commands)
        self.assertFalse(result["plan_current"])
        self.assertFalse(result["items"][0]["event_current"])

    def test_last_blocked_check_and_inventory_references(self):
        checks = [f"case{i}" for i in range(67)]
        self.plan({"a": []}, checks)
        _, submitted = self.submit("a")
        reports = [dict(id=key, status="NOT_RUN", observation="waiting") for key in checks]
        reports[-1].update(status="BLOCKED", observation="device unavailable")
        self.change(
            "r",
            "qa",
            "qa",
            "review",
            "a",
            2,
            observed=submitted["candidate"],
            reports=reports,
            note="waiting",
        )
        row = inspection.role_inbox(self.ws, "r", "qa")["items"][0]
        issue = row["exceptions"]["case66"]
        self.assertEqual(issue["observation"], "device unavailable")
        self.assertEqual(issue["status"], "BLOCKED")
        locator = row["locator"].copy()
        evidence = self.op[locator.pop("operation")]("r", offset=issue["offset"], **locator)
        self.assertEqual(evidence["checks"]["case66"]["status"], "BLOCKED")

    def test_cli_batch_identity_and_withdrawn_basis(self):
        self.plan({"a": [], "b": []})
        path = "Docs/decision.md"
        self.write(path, "approved")
        command, accepted = self.finish("a", {path: digest(b"approved")})
        self.submit("b")
        self.write(path, "withdrawn")
        for operation, params in (
            ("inspect_tasks", dict(run="r", tasks=["a"])),
            ("role_inbox", dict(run="r", role="qa")),
            ("reconcile_requests", dict(items=[command], full=True)),
        ):
            result = subprocess.run(
                [
                    sys.executable,
                    "-IB",
                    SCRIPT,
                    "--root",
                    self.root,
                    "--cache",
                    self.cache,
                    operation,
                    "--params",
                    "-",
                ],
                input=json.dumps(params),
                text=True,
                encoding="utf-8",
                capture_output=True,
                timeout=20,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(result.stdout), self.op[operation](**params))
        card = self.op["inspect_tasks"]("r", ["a"])["items"][0]
        self.assertFalse(card["basis_current"])
        self.assertEqual(card["basis"], command["basis"])
        row = self.op["reconcile_requests"]([command])["items"][0]
        self.assertEqual(row["receipt"], accepted)
        self.assertFalse(row["event_current"])
        del command["basis"]
        row = self.op["reconcile_requests"]([command])["items"][0]
        self.assertEqual(row["status"], "conflict")

    def test_reject_bad_queries_and_history_damage(self):
        self.plan({"a": []})
        a, _ = self.submit("a")
        for tasks in ([], ["a", "a"], ["unknown"], "a"):
            with self.assertRaises(ValueError):
                inspection.inspect_tasks(self.ws, "r", tasks)
        for items in ([], [a, a], [a, dict(a, run="other")], [dict(a, rev=True)]):
            with self.assertRaises(ValueError):
                inspection.reconcile_requests(self.ws, items)
        for after in (-1, True, 3):
            with self.assertRaises(ValueError):
                inspection.role_inbox(self.ws, "r", "qa", after)
        with closing(sqlite3.connect(self.ws.store / "ledger.sqlite3")) as db, db:
            db.execute("UPDATE events SET acked=1")
        for read, args in (
            (inspection.inspect_tasks, ("r", ["a"])),
            (inspection.role_inbox, ("r", "qa")),
            (inspection.reconcile_requests, ([a],)),
        ):
            with self.assertRaisesRegex(ValueError, "checksum"):
                read(self.ws, *args)


if __name__ == "__main__":
    unittest.main()
