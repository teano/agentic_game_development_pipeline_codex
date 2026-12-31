"""C42/C43 regressions using the public operations on disposable workspaces."""

import json
import os
import sqlite3
import unittest
from contextlib import closing
from unittest.mock import patch

from ledger import operations
from ledger.workspace import Workspace, digest, encode
from test_decision import machine
from test_work_ledger import Fixture


class CurrentTests(Fixture):
    def plan(self, graph, areas=None):
        steps = []
        self.graph = graph
        self.snapshots = {}
        self.files = {}
        self.result = {}
        self.change = self.op["plan_update_step"]
        self.queue = self.op["plan_get_active"]
        for name, after in graph.items():
            paths = [f"Game/{name}.py", f"Game/{name}.cfg"]
            self.files[name] = paths
            for path in paths:
                self.write(path, "10")
            self.result[name] = dict(rev=0, generation=1, candidate="")
            steps.append(
                dict(
                    id=name,
                    after=after,
                    areas=(areas or {}).get(name, paths),
                    goal="Increment and cap at ten",
                    checks=["cap"],
                )
            )
        self.change(
            "r",
            "open",
            "owner",
            "open",
            steps=steps,
            note="Approved",
            plan="Docs/plan.md",
            plan_sha=digest(b"# Plan"),
        )

    def act(self, name, action, **params):
        task = self.result[name]
        role = {"begin": "dev", "submit": "dev", "retest": "dev", "review": "qa"}.get(
            action, "owner"
        )
        if action == "submit":
            params.setdefault("files", self.files[name])
        if action in ("review", "accept", "return"):
            params["observed"] = task["candidate"]
        if action == "accept":
            source = f"Proof/{name}-raw.txt"
            self.write(source, "counter reached 10")
            params.update(
                trial=task["trial"],
                basis={source: digest(b"counter reached 10")},
                proof_sha=self.queue("r", name)["items"][0]["proof_sha"],
                reports=[machine("cap", 10, 10, source, trial=task["trial"])],
            )
        if action in ("submit", "retest") and self.graph[name]:
            params["snapshot_sha"] = self.snapshots.get(name, "0" * 64)
        self.result[name] = self.change(
            "r",
            name + str(task["rev"]),
            role,
            action,
            name,
            task["rev"],
            task["generation"],
            note=action,
            **params,
        )

        if action == "begin" and self.graph[name] and not self.result[name].get("unscoped"):
            result = self.result[name]
            snapshot = self.op["input_snapshot"]("r", name, result["rev"], result["generation"])
            self.snapshots[name] = snapshot["snapshot_sha"]

    def reports(self, name, fail=False):
        task = self.result[name]
        facts = dict(expected=10, actual=11 if fail else 10)
        path = f"Proof/{name}-{task['attempt']}.json"
        self.write(
            path,
            json.dumps(
                dict(
                    id="cap",
                    candidate=task["candidate"],
                    trial=task["trial"],
                    total=1,
                    failed=int(fail),
                    completed=True,
                    **facts,
                )
            ),
        )
        return [
            dict(
                id="cap",
                status="FAIL" if fail else "PASS",
                automated=True,
                observation=facts,
                files=[path],
            )
        ]

    def submit(self, name):
        self.act(name, "begin")
        self.act(name, "submit")

    def finish(self, name):
        self.submit(name)
        self.act(name, "review", reports=self.reports(name))
        self.act(name, "accept")

    def test_incomplete_files_and_extra_inputs_stay_pinned(self):
        self.plan({"omit": []})
        self.act("omit", "begin")
        with self.assertRaisesRegex(ValueError, "Incomplete candidate"):
            self.act("omit", "submit", files=["Game/omit.py"])
        self.write("shared.cfg", "extra")
        self.act("omit", "submit", files=self.files["omit"] + ["shared.cfg"])
        self.act("omit", "return")
        self.act("omit", "begin")
        with self.assertRaisesRegex(ValueError, "Incomplete candidate"):
            self.act("omit", "submit")
        self.write("shared.cfg", "fixed")
        self.act("omit", "submit", files=self.files["omit"] + ["shared.cfg"])

    def test_directory_coverage_at_open_submit_review_retest_and_accept(self):
        config = self.write("Game/Data/values", "10")
        self.plan({"a": []}, {"a": ["Game"]})
        self.act("a", "begin")
        config.unlink()
        with self.assertRaisesRegex(ValueError, "Incomplete candidate"):
            self.act("a", "submit")
        self.write("Game/Data/values", "10")
        self.files["a"].append("Game/Data/values")
        self.write("Game/Data/extra", "8")
        with self.assertRaisesRegex(ValueError, "Incomplete candidate"):
            self.act("a", "submit")
        self.files["a"].append("Game/Data/extra")
        self.act("a", "submit")
        added = self.write("Game/new", "unexpected")
        with self.assertRaises(ValueError):
            self.act("a", "review", reports=self.reports("a"))
        self.act("a", "recover")
        self.assertEqual(self.result["a"]["phase"], "REPAIR")
        with self.assertRaises(ValueError):
            self.act("a", "retest")
        added.unlink()
        self.act("a", "retest")
        self.act("a", "review", reports=self.reports("a"))
        self.write("Game/new", "unexpected")
        with self.assertRaises(ValueError):
            self.act("a", "accept")
        added.unlink()
        self.act("a", "accept")
        self.assertTrue(self.queue("r")["ready"])
        self.write("Game/Data/other", "10")
        self.assertEqual(self.queue("r")["stale"], ["a"])
        (self.root / "Game/Data/other").unlink()
        config.unlink()
        self.assertFalse(self.op["evidence_summary"]("r", "a")["current"])

    def test_new_path_and_scope_guards(self):
        self.plan({"a": []}, {"a": ["Game/new"]})
        self.act("a", "begin")
        with self.assertRaisesRegex(ValueError, "Missing declared area"):
            self.act("a", "submit")
        self.write("Game/new", "10")
        self.act("a", "submit", files=["Game/new"])
        scoped = operations(Workspace(self.root, self.cache, includes=["Game"]))
        with self.assertRaisesRegex(ValueError, "scope"):
            scoped["plan_update_step"](
                "s",
                "start",
                "owner",
                "open",
                note="approved",
                steps=[dict(id="a", goal="test", checks=["cap"], areas=["Docs"])],
            )
        os.link(self.root / "Game/new", self.root / "Game/alias")
        self.assertEqual(self.queue("r")["stale"], ["a"])

    def test_stale_ancestors_block_every_handoff_except_independent_work(self):
        graph = {
            "a": [],
            "b": ["a"],
            "c": ["b"],
            "d": ["a"],
            "free": [],
            "repair": ["a"],
            "writing": ["b"],
            "qa": ["b"],
            "hold": ["a"],
        }
        self.plan(graph)
        self.finish("a")
        self.finish("b")
        self.submit("repair")
        self.act("repair", "review", reports=self.reports("repair", fail=True))
        self.act("writing", "begin")
        self.submit("qa")
        self.submit("hold")
        self.act("hold", "review", reports=self.reports("hold"))
        before = self.queue("r")["seq"]
        self.write("Game/a.cfg", "8")
        queue = self.queue("r")
        self.assertEqual(queue["stale_prerequisites"], ["a"])
        self.assertEqual(set(queue["affected"]), set(graph) - {"free"})
        self.assertEqual([row["task"] for row in queue["items"]], ["free"])
        self.assertEqual(self.queue("r", "c")["items"][0]["blocked_by"], ["a"])
        for task, action in [
            ("c", "begin"),
            ("d", "begin"),
            ("repair", "begin"),
            ("repair", "retest"),
            ("writing", "submit"),
            ("qa", "review"),
            ("hold", "accept"),
            ("hold", "return"),
            ("b", "return"),
            ("qa", "recover"),
        ]:
            args = dict(reports=self.reports("qa")) if action == "review" else {}
            with (
                self.subTest(task=task, action=action),
                self.assertRaisesRegex(ValueError, "task blocked"),
            ):
                self.act(task, action, **args)
        self.assertEqual(self.queue("r")["seq"], before)
        self.finish("free")
        self.assertEqual(self.queue("r")["total"], 0)
        self.assertFalse(self.queue("r")["ready"])
        self.write("Game/a.cfg", "10")
        self.act("repair", "begin")
        self.act("c", "begin")

    def test_final_scan_checks_all_branches_even_on_empty_pages(self):
        graph = {"a": [], "b": ["a"], "c": ["b"], "d": [], "e": ["d"], "f": []}
        self.plan(graph)
        for name in graph:
            self.finish(name)
        self.assertTrue(self.queue("r")["ready"])
        proof = self.root / "Proof/d-1.json"
        original = proof.read_bytes()
        self.write("Game/a.cfg", "8")
        self.write("Proof/d-1.json", "changed")
        self.write("Game/e.cfg", "8")
        queue = self.queue("r", offset=20, limit=1)
        self.assertEqual(queue["total"], 0)
        self.assertFalse(queue["ready"])
        self.assertEqual(queue["stale"], ["a", "d", "e"])
        self.assertEqual(queue["affected"], ["a", "b", "c", "d", "e"])
        self.assertTrue(self.queue("r", "d")["items"][0]["current"])
        self.assertTrue(self.op["evidence_summary"]("r", "c")["affected"])
        self.assertFalse(self.op["evidence_summary"]("r", "f")["affected"])
        proof.write_bytes(original)
        self.write("Game/a.cfg", "10")
        self.write("Game/e.cfg", "10")
        self.assertTrue(self.queue("r")["ready"])
        self.write("Docs/plan.md", "# New")
        self.assertEqual(self.queue("r")["affected"], list(graph))
        self.assertFalse(self.queue("r")["ready"])

    def test_shared_input_requires_reconciliation_before_resuming(self):
        self.plan({"a": [], "b": ["a"], "c": []})
        self.finish("a")
        for name in ("b", "c"):
            self.files[name].append("Game/a.cfg")
            self.act(name, "begin")
        self.write("Game/a.cfg", "10\n")
        for name in ("b", "c"):
            with self.assertRaisesRegex(ValueError, "new authorized run"):
                self.act(name, "submit")
        self.write("Game/a.cfg", "10")
        for name in ("b", "c"):
            self.act(name, "submit")
            self.act(name, "review", reports=self.reports(name))
            self.act(name, "accept")
        self.assertTrue(self.queue("r")["ready"])

    def test_proof_only_drift_after_submit_reaches_indirect_qa(self):
        self.plan({"a": [], "b": ["a"], "c": ["b"]})
        self.finish("a")
        self.finish("b")
        self.submit("c")
        reports = self.reports("c")
        proof = self.root / "Proof/a-1.json"
        original = proof.read_bytes()
        proof.unlink()
        self.assertTrue(self.queue("r", "a")["items"][0]["current"])
        self.assertEqual(self.queue("r")["affected"], ["a", "b", "c"])
        self.assertEqual(self.op["handoffs"]("r", "qa")["items"], [])
        with self.assertRaisesRegex(ValueError, "Stale delivery"):
            self.change("r", "ack", "qa", "ack", "c", 2, event=self.result["c"]["seq"])
        self.assertEqual(
            self.op["evidence_summary"]("r", "a", detail=True)["checks"]["cap"]["status"],
            "STALE",
        )
        with self.assertRaisesRegex(ValueError, "task blocked"):
            self.act("c", "review", reports=reports)
        proof.write_bytes(original)
        self.assertEqual(self.op["handoffs"]("r", "qa")["items"][0]["task"], "c")
        self.act("c", "review", reports=reports)
        self.act("c", "accept")
        self.assertTrue(self.queue("r")["ready"])

    def test_unscoped_ancestor_is_visible_in_deliveries_replays_and_new_work(self):
        self.plan({"a": [], "b": ["a"]}, {"a": []})
        self.finish("a")
        with self.assertRaisesRegex(ValueError, "unscoped prerequisite"):
            self.act("b", "begin")
        # A previous writer could start this task. Replay its historical receipt only.
        from ledger.current import Audit

        def former_policy(*args, **kwargs):
            audit = Audit(*args, **kwargs)
            audit.invalid_suppliers.clear()
            return audit

        with patch("ledger.workflow.Audit", former_policy):
            self.act("b", "begin")
        self.assertEqual(self.result["b"]["unscoped"], ["a"])
        self.assertEqual(self.op["handoffs"]("r", "dev")["unscoped"], ["a"])
        self.assertEqual(self.op["evidence_summary"]("r", "b")["unscoped"], ["a"])
        self.write("Game/a.py", "changed")
        replay = self.change("r", "b0", "dev", "begin", "b", note="begin")
        self.assertEqual(replay["receipt"], self.result["b"])
        self.assertEqual(replay["current"]["blocked_by"], ["a"])
        self.assertTrue(replay["current"]["affected"])
        self.assertEqual(replay["unscoped"], ["a"])
        self.assertFalse(replay["ready"])
        deliveries = self.op["handoffs"]("r", "dev")
        self.assertEqual(deliveries["items"], [])
        self.assertEqual(deliveries["affected"], ["a", "b"])
        self.assertFalse(self.op["handoffs"]("r")["items"][-1]["current"])
        self.write("Game/a.py", "10")
        with self.assertRaisesRegex(ValueError, "Unscoped"):
            self.op["input_snapshot"]("r", "b", 1, 1)
        with self.assertRaisesRegex(ValueError, "unscoped prerequisite"):
            self.act("b", "submit")
        queue = self.queue("r")
        self.assertEqual(queue["unscoped"], ["a"])
        self.assertEqual(queue["total"], 0)
        self.assertFalse(queue["ready"])

    def test_ack_requires_a_real_event_number(self):
        self.plan({"a": []})
        self.act("a", "begin")
        for invalid in [True, 1.0, -1, 2**63]:
            with self.assertRaises(ValueError):
                self.change("r", "ack", "dev", "ack", "a", 1, event=invalid)
        self.change("r", "ack", "dev", "ack", "a", 1, event=1)

    def test_case_only_rename_of_extra_input_breaks_readiness(self):
        self.plan({"a": []})
        path = self.write("extra.cfg", "10")
        self.files["a"].append("extra.cfg")
        self.finish("a")
        self.assertTrue(self.queue("r")["ready"])
        path.rename(self.root / "Extra.cfg")
        self.assertFalse(self.queue("r")["ready"])
        self.assertEqual(self.queue("r")["stale"], ["a"])

    def test_file_cannot_replace_the_declared_directory_or_any_ancestor(self):
        self.write("Input/Data/cfg", "10")
        self.plan({"a": [], "b": []}, {"a": ["Input/Data"]})
        self.files["a"].append("Input/Data/cfg")
        self.finish("a")
        self.act("b", "begin")
        for path in ("Input/Data", "Input"):
            directory = self.root / path
            moved = directory.rename(self.root / "backup")
            self.write(path, "8")
            with (
                self.subTest(path=path),
                self.assertRaisesRegex(ValueError, "Shared input changed"),
            ):
                self.act("b", "submit", files=self.files["b"] + [path])
            directory.unlink()
            moved.rename(directory)
        self.act("b", "submit")

    def test_conflicting_shared_input_blocks_retest_and_review(self):
        self.plan({"a": [], "b": [], "c": []})
        self.write("Game/a.cfg", "8")
        for name in ("b", "c"):
            self.files[name].append("Game/a.cfg")
            self.submit(name)
        self.act("b", "return")
        self.write("Game/a.cfg", "10")
        self.finish("a")
        self.write("Game/a.cfg", "8")
        seq = self.queue("r")["seq"]
        self.assertIn("c", self.queue("r")["stale"])
        self.assertEqual(self.op["handoffs"]("r", "qa")["items"], [])
        with self.assertRaisesRegex(ValueError, "Shared input changed"):
            self.act("b", "retest")
        with self.assertRaisesRegex(ValueError, "Shared input changed"):
            self.act("c", "review", reports=self.reports("c"))
        self.assertEqual(self.queue("r")["seq"], seq)

    @unittest.skipUnless(os.name == "nt", "Windows aliases")
    def test_renamed_extra_input_cannot_be_superseded_in_an_independent_branch(self):
        self.plan({"a": [], "b": [], "c": ["b"]})
        path = self.write("extra.cfg", "10")
        self.files["a"].append("extra.cfg")
        self.finish("a")
        path.rename(self.root / "Extra.cfg").write_bytes(b"8")
        self.files["b"].append("Extra.cfg")
        self.act("b", "begin")
        with self.assertRaisesRegex(ValueError, "Shared input changed"):
            self.act("b", "submit")
        with self.assertRaisesRegex(ValueError, "task blocked"):
            self.act("c", "begin")

    def test_import_legacy_areas_and_unstructured_hold(self):
        self.plan({"a": [], "b": []}, {"b": ["InformationalArea"]})
        self.submit("a")
        self.act("a", "review", reports=self.reports("a"))
        self.act("b", "begin")
        # Convert only this disposable fixture to the former advisory-areas format.
        source = self.ws.store / "ledger.sqlite3"
        with closing(sqlite3.connect(source)) as db, db:
            db.execute("DROP TABLE integrity")
            db.execute("DROP TABLE deliveries")
            db.execute("PRAGMA user_version=1")
            state = json.loads(db.execute("SELECT body FROM runs").fetchone()[0])
            event = json.loads(db.execute("SELECT body FROM events WHERE seq=3").fetchone()[0])
            for task in state["tasks"].values():
                del task["baseline"]
            state["tasks"]["a"]["areas"] = ["Game"]
            del state["tasks"]["a"]["proof"]["cap"]["machine"]
            del event["checks"]["cap"]["machine"]
            db.execute("UPDATE runs SET body=?", (encode(state),))
            db.execute("UPDATE events SET body=? WHERE seq=3", (encode(event),))
        source.rename(self.ws.store / "pipeline.sqlite3")
        self.op = operations(
            Workspace(self.root, self.temp / "new", migrate=True, legacy_dir=self.cache)
        )
        self.change = self.op["plan_update_step"]
        self.queue = self.op["plan_get_active"]
        old = self.op["handoffs"]("r", "owner")["items"][0]
        self.assertIn("return for retest", old["next"])
        self.assertEqual(old["next"], self.queue("r", "a")["items"][0]["next"])
        with self.assertRaisesRegex(ValueError, "Return for retest"):
            self.act("a", "accept")
        self.act("a", "return")
        self.act("a", "retest")
        self.act("a", "review", reports=self.reports("a"))
        self.act("a", "accept")
        self.act("b", "submit")
        self.assertEqual(self.result["b"]["unscoped"], ["a", "b"])
        self.assertFalse(self.queue("r")["ready"])
