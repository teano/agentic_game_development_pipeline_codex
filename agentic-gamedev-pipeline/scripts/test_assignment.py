"""Exercise the actual store and public transition protocol on disposable checkouts."""

import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import nullcontext
from types import SimpleNamespace
from unittest.mock import patch

from ledger import assignment, authority, operations, workflow
from ledger.history import validate_history
from ledger.workspace import Workspace, digest, encode, fingerprint
from test_decision import machine
from test_work_ledger import Fixture


class AssignmentTests(Fixture):
    ticket = digest(b"worker")

    def start(self, ws=None, *, simple=False, run="run", extra=False):
        self.ws = ws or self.ws
        self.change = operations(self.ws)["plan_update_step"]
        self.run = run
        self.input = "Docs/plan.md"
        step = dict(id="task", checks=["cap"], areas=[self.input], goal="Test cases")
        if not simple:
            step["suites"] = {"cap": dict(cases=["min", "max"], expected=[0, 10])}
        if extra:
            step["checks"].append("other")
            step["suites"]["other"] = dict(cases=["one"], expected=[1])
        self.change(run, "open", "owner", "open", steps=[step], note="approved")
        self.change(run, "begin", "dev", "begin", "task")
        self.t = self.change(
            run, "submit", "dev", "submit", "task", 1, files=[self.input], note="v1"
        )
        return assignment.snapshot(self.ws, run, "task")

    def act(self, action, reports=None):
        t = self.t
        args = dict(
            run=self.run,
            request_id=str(t["rev"]),
            role="qa" if action == "review" else "owner",
            action=action,
            task="task",
            rev=t["rev"],
            generation=t["generation"],
            note=action,
            reports=reports,
            observed=t["candidate"],
        )
        if action == "accept":
            args["trial"] = t["trial"]
            if t["phase"] == "HOLD":
                self.write("original.txt", "min 0 max 10")
                args.update(
                    basis={"original.txt": digest(b"min 0 max 10")},
                    proof_sha=workflow.active(self.ws, self.run, "task")["items"][0]["proof_sha"],
                    reports=[
                        machine(
                            "cap",
                            [0, 10],
                            [0, 10],
                            "original.txt",
                            trial=t["trial"],
                            cases=["min", "max"],
                        )
                    ],
                )
        self.t = self.change(**args)
        self.last = args
        return self.t

    def audit(self):
        with self.ws.connect() as db:
            validate_history(db)

    def test_shared_input_rechecks_access_before_capture_and_each_handoff(self):
        area = "Docs/plan.md"
        protected = dict(
            id="A", goal="private", checks=["cap"], areas=["Docs"],
            authority=dict(provider="lead", recipient="target"),
        )
        shared = dict(
            id="B", goal="reuse", checks=["cap"], areas=[area],
            suites={"cap": dict(cases=["one"], expected=[1])},
        )
        workflow.change(
            self.ws, "r", "open", "owner", "open", steps=[protected, shared], note="approved"
        )
        with self.ws.connect() as db:
            owner = workflow.load(db, "r")["tasks"]["A"]
        permit = authority.permit(
            self.ws, "r", "A", owner, version="v1", actor="qa", action="read",
            key=digest(b"read"), effect=None,
        )
        allowed = True
        provider = SimpleNamespace(
            hold=lambda *_: nullcontext(),
            current=lambda *_: authority.Grant(permit, allowed, False),
        )
        view = authority.Guarded(self.ws, [permit], {"lead": provider}, {})
        workflow.change(view, "r", "begin", "dev", "begin", "B")
        workflow.change(view, "r", "send", "dev", "submit", "B", 1, files=[area], note="work")
        job = assignment.snapshot(view, "r", "B")
        for ticket in (None, self.ticket):
            if ticket:
                assignment.claim(view, job, ticket)
            allowed = False
            with self.assertRaisesRegex(ValueError, "access denied"):
                with assignment.hold_current(view, job, ticket, "stage"):
                    self.fail("Revoked input was exposed")
            allowed = True
            assignment.ensure_current(view, job, ticket, "stage")
        self.audit()

    def receipt(self, job, *, status="PASS", **values):
        data = dict(
            id="cap",
            assignment=job["assignment"],
            candidate=job["candidate"],
            trial=job["trial"],
            cases=["min", "max"],
            total=2,
            failed=0,
            expected=[0, 10],
            actual=[0, 10],
            completed=True,
        )
        data.update(values)
        raw = encode(data).encode()
        self.write("proof.json", raw)
        return [dict(id="cap", status=status, files=["proof.json"], sha256=digest(raw))]

    def test_legacy_first_generation_requires_recovery_before_review_or_accept(self):
        def old_issue(ws, run, name, t, action, previous):
            if action == "submit":
                t["trial"] = fingerprint([run, name, t["candidate"], t["attempt"]])

        self.change = self.op["plan_update_step"]
        for run in ("qa", "hold"):
            self.run = run
            step = dict(id="task", checks=["cap"], areas=["Docs/plan.md"], goal="Test cases")
            # Produce the former event format only while constructing the fixture.
            with patch.object(assignment, "issue", old_issue), patch.object(assignment, "guard"):
                self.change(run, "o", "owner", "open", steps=[step], note="approved")
                self.change(run, "b", "dev", "begin", "task")
                self.t = self.change(
                    run, "s", "dev", "submit", "task", 1, files=["Docs/plan.md"], note="v1"
                )
                old = self.t["trial"]
                self.write(
                    run + ".json",
                    encode(
                        dict(
                            id="cap",
                            trial=old,
                            candidate=self.t["candidate"],
                            completed=True,
                            total=1,
                            failed=0,
                        )
                    ),
                )
                report = [dict(id="cap", status="PASS", files=[run + ".json"])]
                if run == "hold":
                    self.act("review", report)
            self.audit()
            with self.assertRaisesRegex(ValueError, "must recover"):
                self.act("review", report) if run == "qa" else self.act("accept")
            self.assertNotEqual(self.act("recover")["trial"], old)
            with self.assertRaises(ValueError):
                self.act("review", report)
            self.audit()

    def test_open_rejects_bad_suites(self):
        for suites in (
            {},
            {"other": dict(cases=["one"], expected=[0])},
            {"cap": dict(cases=["one", "one"], expected=[0, 0])},
            {"cap": dict(cases=["one", "two"], expected=[0])},
            {"cap": dict(cases=["one"], expected=[0.0])},
            {"cap": dict(cases=["one"], expected=["a" * 524288])},
        ):
            with self.assertRaises(ValueError):
                self.op["plan_update_step"](
                    "r",
                    "o",
                    "owner",
                    "open",
                    note="approved",
                    steps=[dict(id="task", checks=["cap"], suites=suites, goal="Check cap")],
                )

    def test_strict_runner_crash_replay_and_recover_from_hold(self):
        job = self.start(Workspace(self.root))
        reports = self.receipt(job)
        with self.assertRaises(ValueError):
            self.act("review", reports)
        assignment.claim(self.ws, job, self.ticket)
        self.audit()
        with self.assertRaisesRegex(ValueError, "Unfinished"):
            self.act("review", [dict(id="cap", status="BLOCKED", observation="pending")])
        with self.assertRaises(ValueError):
            assignment.seal(self.ws, job, digest(b"other"), reports)
        with self.assertRaises(ValueError):
            assignment.seal(self.ws, job, self.ticket, reports * 2)
        assignment.seal(self.ws, job, self.ticket, reports)
        self.audit()
        self.change = operations(Workspace(self.root))["plan_update_step"]
        with self.assertRaises(ValueError):
            assignment.seal(self.ws, job, self.ticket, reports)
        with self.assertRaises(ValueError):
            self.act("review", [dict(reports[0], sha256="0" * 64)])
        hold = self.act("review", reports)
        self.assertEqual(hold["phase"], "HOLD")
        review = self.last
        current = self.act("recover")
        self.assertEqual(current["phase"], "QA")
        self.assertNotEqual(job["trial"], current["trial"])
        self.assertNotEqual(job["assignment"], current["assignment"])
        prior = self.change(**review)
        self.assertTrue(prior["replay"])
        self.assertEqual(prior["receipt"], hold)
        self.assertEqual(prior["current"]["assignment"], current["assignment"])
        with self.assertRaises(ValueError):
            self.act("accept")
        with self.assertRaises(ValueError):
            self.act("review", reports)
        with self.assertRaises(ValueError):
            self.act("review", self.receipt(current))
        self.audit()

    def test_mixed_review_preserves_history_and_never_omits_a_pin(self):
        for second in ("FAIL", "BLOCKED"):
            job = self.start(run=second, extra=True)
            assignment.claim(self.ws, job, self.ticket)
            reports = self.receipt(job)
            blocked = dict(id="other", status="BLOCKED", observation="no environment")
            if second == "FAIL":
                raw = encode(
                    dict(
                        id="other",
                        candidate=job["candidate"],
                        trial=job["trial"],
                        assignment=job["assignment"],
                        completed=True,
                        cases=["one"],
                        total=1,
                        expected=1,
                        actual=0,
                        failed=1,
                    )
                ).encode()
                self.write("other.json", raw)
                reports.append(
                    dict(id="other", status="FAIL", files=["other.json"], sha256=digest(raw))
                )
            else:
                reports.append(blocked)
            assignment.seal(self.ws, job, self.ticket, reports)
            with self.assertRaisesRegex(ValueError, "Missing sealed"):
                self.act("review", reports[1:])
            if second == "FAIL":
                with self.assertRaisesRegex(ValueError, "Changed QA status"):
                    self.act("review", [reports[0], blocked])
                self.assertEqual(self.act("review", reports)["phase"], "REPAIR")
            else:
                self.assertEqual(self.act("review", reports)["phase"], "QA")
                (event,) = operations(self.ws)["handoffs"](second, "qa", detail=True)["items"]
                self.assertEqual(event["reviewed_assignment"], job["assignment"])
                self.assertNotEqual(event["assignment"], job["assignment"])
                self.assertEqual(event["checks"]["cap"]["status"], "PASS")
                self.assertEqual(
                    operations(self.ws)["evidence_summary"](second, "task")["checks"],
                    dict(cap="NOT_RUN", other="BLOCKED"),
                )
            self.audit()

    def test_setup_failure_blocks_relabelling_then_same_generation_retry(self):
        job = self.start()
        blocked = [dict(id="cap", status="BLOCKED", observation="setup failed")]
        assignment.claim(self.ws, job, self.ticket)
        assignment.seal(self.ws, job, self.ticket, blocked)
        with self.assertRaises(ValueError):
            self.act("review", self.receipt(job))
        self.act("review", blocked)
        self.audit()
        new = assignment.snapshot(self.ws, "run", "task")
        self.assertEqual(job["generation"], new["generation"])
        self.assertNotEqual(job["assignment"], new["assignment"])
        (event,) = operations(self.ws)["handoffs"]("run", "qa", detail=True)["items"]
        self.assertEqual(event["assignment"], new["assignment"])
        self.assertEqual(event["reviewed_assignment"], job["assignment"])
        self.assertEqual(event["reviewed_trial"], job["trial"])
        assignment.claim(self.ws, new, self.ticket)
        reports = self.receipt(new)
        assignment.seal(self.ws, new, self.ticket, reports)
        self.act("review", reports)
        self.assertEqual(self.act("accept")["phase"], "ACCEPTED")
        self.audit()

    def test_no_partial_or_replaced_expectations_even_with_fresh_pin(self):
        for i, patch in enumerate(
            (
                dict(total=1, expected=0, actual=0, cases=["min"]),
                dict(cases=["max", "min"]),
                dict(cases=["min", "min"]),
                dict(expected=[False, 10], actual=[False, 10]),
                dict(expected=[0, 11], actual=[0, 11]),
                dict(assignment="0" * 64),
            )
        ):
            with self.subTest(patch=patch):
                job = self.start(run=f"r{i}")
                assignment.claim(self.ws, job, self.ticket)
                reports = self.receipt(job, **patch)
                assignment.seal(self.ws, job, self.ticket, reports)
                with self.assertRaises(ValueError):
                    self.act("review", reports)
        self.audit()

    def test_no_manual_fallback_or_repacked_failure(self):
        job = self.start()
        assignment.claim(self.ws, job, self.ticket)
        failed = self.receipt(job, status="FAIL", failed=1, actual=[0, 11])
        assignment.seal(self.ws, job, self.ticket, failed)
        with self.assertRaises(ValueError):
            self.act("review", self.receipt(job))
        with self.assertRaises(ValueError):
            self.act("review", [dict(id="cap", status="BLOCKED", observation="lost")])
        self.write("proof.txt", "10")
        with self.assertRaises(ValueError):
            self.act(
                "review",
                [
                    dict(
                        id="cap",
                        status="PASS",
                        observation="10",
                        expected=10,
                        actual=10,
                        files=["proof.txt"],
                    )
                ],
            )
        self.assertEqual(
            self.act("review", self.receipt(job, status="FAIL", failed=1, actual=[0, 11]))["phase"],
            "REPAIR",
        )
        self.audit()

    def test_racing_claims_then_timeout(self):
        job = self.start()

        def dispatch(i):
            ticket = digest(str(i).encode())
            try:
                assignment.claim(self.ws, job, ticket)
            except ValueError:
                return None
            return ticket

        with ThreadPoolExecutor(4) as pool:
            (winner,) = filter(None, pool.map(dispatch, range(4)))
        self.act("recover")
        with self.assertRaises(ValueError):
            assignment.seal(self.ws, job, winner, self.receipt(job))
        self.audit()

    def test_simple_check_rejects_twin_checkout_and_old_machine_receipt(self):
        first = self.start(simple=True)
        other = self.temp / "other"
        (other / "Docs").mkdir(parents=True)
        (other / self.input).write_bytes((self.root / self.input).read_bytes())
        new = self.start(Workspace(other, self.cache), simple=True)
        self.assertEqual(new["candidate"], first["candidate"])
        self.assertNotEqual(new["trial"], first["trial"])
        alias = other / "receipt.json"
        report = [dict(id="cap", status="PASS", files=["receipt.json"])]
        for job in (first, new):
            if job is new:
                self.act("recover")
            alias.write_text(
                encode(
                    dict(
                        id="cap",
                        trial=job["trial"],
                        candidate=job["candidate"],
                        total=1,
                        failed=0,
                        completed=True,
                    )
                )
            )
            with self.assertRaises(ValueError):
                self.act("review", report)
        self.audit()


if __name__ == "__main__":
    unittest.main()
