"""Rollback, delayed responses and revocation on disposable checkouts."""

from contextlib import contextmanager
from dataclasses import replace
from unittest.mock import patch

from ledger import assignment, authority, batch, delivery, history, storage, workflow
from ledger.workspace import Rejected, Workspace, encode, fingerprint
from test_work_ledger import Fixture


class AuthorityTests(Fixture):
    def setUp(self):
        super().setUp()
        contract = dict(provider="lead", recipient="target")
        steps = [
            dict(
                id="A",
                goal="test",
                checks=["case"],
                areas=["A"],
                authority=contract,
                suites={"case": dict(cases=["one"], expected=[1])},
            ),
            dict(id="B", goal="other", checks=["case"], areas=["B"]),
        ]
        workflow.change(self.ws, "r", "open", "owner", "open", note="approved", steps=steps)
        self.command = dict(
            run="r", request_id="start", task="A", rev=0, generation=1, role="dev", action="begin"
        )
        self.p = self.expected(self.command, effect="effect1")
        self.permission = authority.Grant(self.p, True, True)
        self.effect = None
        self.locked = False
        self.guard = self.wrap(self.p)

    def state(self):
        with self.ws.connect() as db:
            history.validate_history(db)
            return workflow.load(db, "r")["tasks"]["A"]

    def expected(self, cmd, effect=None):
        return authority.permit(
            self.ws,
            "r",
            "A",
            self.state(),
            version="v1",
            actor="worker",
            action=cmd["action"],
            key=fingerprint(workflow.request_body(self.ws, cmd)),
            effect=effect,
        )

    def wrap(self, p):
        return authority.Guarded(self.ws, [p], {"lead": self}, {"target": self})

    @contextmanager
    def hold(self, run, task):
        self.assertFalse(self.locked)
        self.locked = True
        try:
            yield
        finally:
            self.locked = False

    def current(self, run, task):
        self.assertEqual((run, task), ("r", "A"))
        return self.permission

    def outcome(self, key):
        self.assertEqual(key, "effect1")
        return self.effect

    def test_explicit_access_continuation_and_effect(self):
        self.assertFalse(authority.access(self.ws, "r", "A", self.state()))
        self.assertTrue(authority.access(self.guard, "r", "A", self.state()))
        self.assertFalse(authority.status(self.guard, "r", "A", self.state()))
        self.effect = authority.Outcome(self.p, "confirmed")
        self.assertTrue(authority.status(self.guard, "r", "A", self.state()))
        for change in (dict(access=False), dict(proceed=False), dict(access=1), dict(proceed=1)):
            self.permission = replace(authority.Grant(self.p, True, True), **change)
            with self.assertRaises(Rejected):
                workflow.change(self.guard, **self.command)
            self.assertTrue(self.guard.confirmed(self.p))
        self.assertEqual(self.state()["phase"], "READY")

    def test_issue_replace_late_outcome_and_independent_resume(self):
        other = dict(self.command, request_id="other", task="B")
        refs = delivery.prepare_delivery(self.guard, [self.command, other])["items"]
        for ref in refs:
            path = "Docs/" + ref["request_id"] + ".json"
            self.write(
                path, encode(dict(delivery=ref["delivery"], authorized=True, effect="confirmed"))
            )
            ref["approval"] = path
        rows = delivery.resume_delivery(self.guard, refs)["items"]
        self.assertIn("error", rows[0])
        self.assertEqual(rows[1]["status"], "found")
        self.assertEqual(self.state()["rev"], 0)
        self.effect = authority.Outcome(self.p, "confirmed")
        for changed in (
            dict(version="v2"),
            dict(actor="second"),
            dict(actor="second", version="v2"),
        ):
            new = replace(self.p, **changed)
            self.permission = authority.Grant(new, True, True)
            for view in (self.guard, self.wrap(new)):
                self.assertIn("error", delivery.resume_delivery(view, refs[:1])["items"][0])
            self.effect = authority.Outcome(new, "confirmed")
            with self.assertRaisesRegex(Rejected, "Obsolete delivery"):
                workflow.change(self.wrap(new), **self.command)
            self.effect = authority.Outcome(self.p, "confirmed")
        self.assertEqual(self.state()["rev"], 0)

    def test_original_and_receiver_rechecked_at_commit(self):
        self.effect = authority.Outcome(self.p, "confirmed")
        original = history.seal
        for revoke in ("issuer", "recipient"):
            self.permission = authority.Grant(self.p, True, True)
            self.effect = authority.Outcome(self.p, "confirmed")

            def change(db, version):
                self.assertTrue(self.locked)
                original(db, version)
                if revoke == "issuer":
                    self.permission = replace(self.permission, proceed=False)
                else:
                    self.effect = None

            with patch.object(history, "seal", change), self.assertRaises(Rejected):
                workflow.change(self.guard, **self.command)
            self.assertFalse(self.locked)
            self.assertEqual(self.state()["rev"], 0)

    def test_rollback_to_issued_and_to_found_after_replacement(self):
        ref = delivery.prepare_delivery(self.guard, [self.command])["items"][0]
        path = self.ws.store / storage.DATABASE
        pending = path.read_bytes()
        self.effect = authority.Outcome(self.p, "confirmed")
        workflow.change(self.guard, **self.command)
        done = path.read_bytes()
        command = dict(
            self.command,
            role="owner",
            action="recover",
            note="replacement",
            rev=1,
            request_id="renew",
        )
        recover = self.expected(command)
        self.permission = authority.Grant(recover, True, True)
        workflow.change(self.wrap(recover), **command)
        self.assertEqual(self.state()["generation"], 2)
        self.permission = authority.Grant(
            self.expected(dict(command, generation=2, rev=2)), True, True
        )
        path.write_bytes(done)
        self.ws = Workspace(self.root, self.cache, create=False)
        old = self.wrap(self.p)
        row = delivery.reconcile_delivery(old, [ref])["items"][0]
        self.assertEqual(row["status"], "found")
        self.assertFalse(row["event_current"])
        path.write_bytes(pending)
        with self.assertRaises(Rejected):
            workflow.change(old, **self.command)
        self.assertEqual(self.state()["phase"], "READY")

    def test_missing_source_and_wrong_command(self):
        other = dict(self.command, task="B", request_id="b")
        rows = batch.batch_update(self.ws, [self.command, other])["items"]
        self.assertIn("error", rows[0])
        self.assertIn("result", rows[1])
        self.effect = authority.Outcome(self.p, "confirmed")
        with self.assertRaises(Rejected):
            workflow.change(self.guard, **dict(self.command, note="different"))
        with patch.object(self, "current", side_effect=TimeoutError), self.assertRaises(Rejected):
            workflow.change(self.guard, **self.command)
        with patch.object(self, "outcome", side_effect=TimeoutError), self.assertRaises(Rejected):
            workflow.change(self.guard, **self.command)
        self.assertEqual(self.state()["rev"], 0)

    def test_delivery_metadata_only_after_revocation(self):
        cmd = dict(self.command, note="private note")
        p = self.expected(cmd)
        view = self.wrap(p)
        self.permission = authority.Grant(p, True, True)
        ref = delivery.prepare_delivery(view, [cmd])["items"][0]
        self.permission = replace(self.permission, access=False)
        for result in (
            delivery.reconcile_delivery(view, [ref]),
            delivery.resume_delivery(view, [dict(ref, approval="Docs/denied.json")]),
        ):
            self.assertNotIn("private note", encode(result))
            self.assertFalse(result["items"][0]["access"])
        self.assertEqual(self.state()["rev"], 0)

    def test_unknown_and_mismatched_results(self):
        for result, message in (
            (None, "UNKNOWN"),
            (authority.Outcome(self.p, "unknown"), "UNKNOWN"),
            (authority.Outcome(self.p, "failed"), "STOP"),
            (authority.Outcome(replace(self.p, version="old"), "confirmed"), "STOP"),
        ):
            self.effect = result
            with self.assertRaisesRegex(Rejected, message):
                workflow.change(self.guard, **self.command)
        self.assertEqual(self.state()["rev"], 0)

    def test_qa_claim_and_publish_are_separate_checks(self):
        self.effect = authority.Outcome(self.p, "confirmed")
        workflow.change(self.guard, **self.command)
        self.write("A/x", "source")
        submit = dict(
            self.command, action="submit", rev=1, request_id="send", files=["A/x"], note="work"
        )
        p = self.expected(submit)
        self.permission = authority.Grant(p, True, True)
        workflow.change(self.wrap(p), **submit)
        task = self.state()
        qa = authority.permit(
            self.ws,
            "r",
            "A",
            task,
            version="v2",
            actor="qa2",
            action="qa",
            key=task["assignment"],
            effect=None,
        )
        guard = self.wrap(qa)
        self.permission = authority.Grant(qa, True, True)
        job = assignment.snapshot(guard, "r", "A")
        ticket = "d" * 64
        assignment.claim(guard, job, ticket)
        assignment.ensure_current(guard, job, ticket, "stage")
        changed = replace(qa, version="v3", actor="qa3")
        self.permission = authority.Grant(changed, True, True)
        with self.assertRaises(Rejected):
            assignment.ensure_current(self.wrap(changed), job, ticket, "stage")
        with self.assertRaises(Rejected):
            assignment.seal(self.wrap(changed), job, ticket, [dict(id="case", status="BLOCKED")])
        self.permission = authority.Grant(qa, True, True)
        self.permission = replace(self.permission, access=False)
        with self.assertRaises(Rejected):
            assignment.ensure_current(guard, job, ticket, "stage")
        self.permission = replace(self.permission, access=True, proceed=False)
        with self.assertRaises(Rejected):
            assignment.seal(guard, job, ticket, [dict(id="case", status="BLOCKED")])
        self.assertNotIn("pins", self.state()["dispatch"])
