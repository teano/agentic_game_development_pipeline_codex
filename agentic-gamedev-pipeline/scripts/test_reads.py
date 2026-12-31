"""Cross-check grouped views against public reads on disposable ledgers."""

import json
import os
import sqlite3
import subprocess
import sys
import unittest
from collections import Counter
from contextlib import closing
from unittest.mock import patch

import test_inspection
from ledger import history, reads
from ledger.workspace import Rejected
from test_work_ledger import SCRIPT, Fixture


class ReadTests(Fixture):
    plan = test_inspection.InspectionTests.plan
    submit = test_inspection.InspectionTests.submit
    finish = test_inspection.InspectionTests.finish

    def compare(self, queries):
        results = []
        for query in queries:
            operation = "role_inbox" if "role" in query else "inspect_tasks"
            results.append(self.op[operation](**query))
        rows = self.op["read_batch"](queries)["items"]
        self.assertEqual([row["query"] for row in rows], queries)
        self.assertEqual([row["result"] for row in rows], results)
        return [row["result"] for row in rows]

    def test_scopes_and_role_pages_do_not_mix_even_after_drift(self):
        self.plan({"a": [], "b": ["a"], "c": ["a"], "d": ["b", "c"], "x": [], "y": []})
        for name in "abc":
            self.finish(name)
        _, d = self.submit("d")
        self.submit("x")
        self.change("r", "start-y", "dev", "begin", "y")
        queries = [
            dict(run="r", role="qa", limit=1),
            dict(run="r", tasks=["d", "b"]),
            dict(run="r", role="dev"),
            dict(run="r", tasks=["x"]),
            dict(run="r", role="qa", after=d["seq"]),
            dict(run="r", role="owner"),
            dict(run="r"),
        ]
        self.compare(queries)
        self.write("Proof/a.json", "{}")
        self.write("Game/c/unlisted", "extra")
        qa, branch, dev, other, tail, owner, full = self.compare(queries)
        self.assertEqual([r["task"] for r in branch["ancestors"]], ["a", "c"])
        self.assertEqual(branch["ancestors"][0]["exceptions"]["cap"]["status"], "STALE")
        self.assertEqual(branch["ancestors"][1]["added_inputs"], ["Game/c/unlisted"])
        self.assertTrue(branch["items"][0]["current"])
        self.assertFalse(qa["items"][0]["current"])
        self.assertTrue(qa["items"][0]["inputs_current"])
        self.assertEqual(qa["items"][0]["blocked_by"], ["a", "c"])
        self.assertTrue(qa["has_more"])
        self.assertEqual(qa["next_after"], d["seq"])
        self.assertEqual(tail["items"][0]["task"], "x")
        self.assertEqual(dev["items"][0]["task"], "y")
        self.assertEqual(owner["items"], [])
        self.assertFalse(full["ready"])
        for partial in (qa, branch, dev, other, tail, owner):
            self.assertEqual(partial["scope"], "ancestors")
            self.assertTrue({"ready", "affected", "stale"}.isdisjoint(partial))

    def test_only_page_and_selected_branches_once_with_final_check(self):
        self.plan({"a": [], "b": ["a"], "c": ["a"], "x": []})
        self.finish("a")
        for task in "bcx":
            self.submit(task)
        queries = [dict(run="r", tasks=["c"]), dict(run="r", role="qa", limit=1)] * 12
        with (
            patch.object(history, "verify", wraps=history.verify) as verify,
            patch.object(self.ws, "read_digest", wraps=self.ws.read_digest) as read,
        ):
            rows = reads.read_batch(self.ws, queries)["items"]
        self.assertEqual(verify.call_count, 1)
        paths = [
            "Docs/plan.md",
            "Proof/a.json",
            "Proof/a-raw.txt",
            "Game/a/source",
            "Game/b/source",
            "Game/c/source",
        ]
        self.assertEqual(Counter(call.args[0] for call in read.call_args_list), Counter(paths * 2))
        rows[0]["result"]["ancestors"][0]["files"].clear()
        rows[0]["query"]["tasks"].clear()
        self.assertTrue(rows[2]["result"]["ancestors"][0]["files"])
        self.assertEqual(rows[2]["query"]["tasks"], ["c"])
        self.assertEqual(queries[0]["tasks"], ["c"])

    def test_ack_and_same_size_change_do_not_reuse_prior_state(self):
        self.plan({"a": [], "b": []})
        _, first = self.submit("a")
        self.submit("b")
        queries = [dict(run="r", role="qa", limit=1), dict(run="r", tasks=["a"])]
        page, branch = self.compare(queries)
        self.change("r", "acked", "qa", "ack", "a", 2, event=first["seq"])
        path = self.root / "Game/a/source"
        before = path.stat()
        path.write_bytes(b"11")
        os.utime(path, ns=(before.st_atime_ns, before.st_mtime_ns))
        after, stale = self.compare(queries)
        self.assertEqual(page["current_seq"], after["current_seq"])
        self.assertEqual(after["items"][0]["task"], "b")
        self.assertTrue(stale["items"][0]["acknowledged"])
        self.assertTrue(stale["items"][0]["stale"])
        self.assertFalse(branch["items"][0]["stale"])

    def test_recheck_files_and_areas_before_return(self):
        self.plan({"a": []})
        self.submit("a")
        queries = [dict(run="r", tasks=["a"]), dict(run="r", role="qa")]
        original = self.ws.hash_file

        def changed(path):
            return "0" * 64 if path == "Game/a/source" else original(path)

        with patch.object(self.ws, "hash_file", side_effect=changed):
            with self.assertRaisesRegex(Rejected, "Game/a/source"):
                reads.read_batch(self.ws, queries)

        def extra(path):
            self.write("Game/a/late", "late")
            return original(path)

        with patch.object(self.ws, "hash_file", side_effect=extra):
            with self.assertRaisesRegex(Rejected, "Game/a/late"):
                reads.read_batch(self.ws, queries)
        self.compare(queries)

    @unittest.skipUnless(os.name == "nt", "Windows sharing denial")
    def test_input_held_until_final_check(self):
        self.plan({"a": []})
        self.submit("a")
        path = self.root / "Game/a/source"
        denied = []
        original = self.ws.hash_file

        def attempt(rel):
            if rel == "Game/a/source":
                with self.assertRaises(PermissionError):
                    path.write_bytes(b"11")
                denied.append(rel)
            return original(rel)

        with patch.object(self.ws, "hash_file", side_effect=attempt):
            reads.read_batch(self.ws, [dict(run="r", tasks=["a"])])
        self.assertEqual(denied, ["Game/a/source"])
        path.write_bytes(b"11")

    def test_invalid_queries_and_history_damage_reject_group(self):
        self.plan({"a": []})
        self.submit("a")
        good = dict(run="r", tasks=["a"])
        for invalid in (
            None,
            {},
            dict(good, run="other"),
            dict(good, role="dev"),
            dict(good, action="ack"),
            dict(good, tasks=None),
            dict(good, tasks=[]),
            dict(good, tasks=["a", "a"]),
            dict(good, tasks=["missing"]),
            dict(run="r", role="admin"),
            dict(run="r", role="qa", after=True),
            dict(run="r", role="qa", after=2**64),
            dict(run="r", role="qa", limit=41),
            dict(run="r", after=0),
        ):
            with self.subTest(invalid=invalid), self.assertRaises(Rejected):
                reads.read_batch(self.ws, [good, invalid])
        for batch in ([], [good] * 25, good):
            with self.assertRaises(Rejected):
                reads.read_batch(self.ws, batch)
        with closing(sqlite3.connect(self.ws.store / "ledger.sqlite3")) as db, db:
            db.execute("UPDATE events SET acked=1")
        with self.assertRaisesRegex(Rejected, "checksum"):
            reads.read_batch(self.ws, [good, dict(run="r", role="owner")])

    def test_cli_distinct_queries_and_incomplete_checks(self):
        self.plan({str(i): [] for i in range(24)}, [f"case{i}" for i in range(14)])
        self.submit("0")
        items = [dict(run="r", tasks=[str(i)]) for i in range(24)]
        expected = self.compare(items)
        command = [
            sys.executable,
            "-IB",
            SCRIPT,
            "--root",
            self.root,
            "--cache",
            self.cache,
            "read_batch",
            "--params",
            "-",
        ]
        proc = subprocess.run(
            command,
            input=json.dumps(dict(items=items)),
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=30,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        results = [row["result"] for row in json.loads(proc.stdout)["items"]]
        self.assertEqual(results, expected)
        self.assertEqual(results[0]["items"][0]["exceptions"]["case13"]["status"], "NOT_RUN")


if __name__ == "__main__":
    unittest.main()
