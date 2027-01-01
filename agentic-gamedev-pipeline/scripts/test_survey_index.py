"""Exercise the advisory survey without requiring an installed server."""

import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import survey_index as index


class SurveyTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        base = Path(tmp.name).resolve()
        self.root, self.cache = base / "source", base / "cache"
        self.root.mkdir()
        self.status = dict(
            format=1, map_format=2, product_edits=False, root=str(self.root),
            scope=[], storage_mode="external", project="root-key",
        )
        self.pages = [
            dict(view=view, columns=[], rows=[], warnings=0, unresolved=0)
            for view in index.VIEWS
        ]
        self.batch = dict(project="root-key", version="current", results=self.pages)

    def invoke(self):
        with patch.object(index, "ask", side_effect=[self.status, self.batch]) as ask:
            report = index.survey(self.root, self.cache, "scope")
        self.assertEqual([x.args[2] for x in ask.call_args_list], ["workspace_status", "map_batch"])
        return json.loads(report)

    def test_bad_inputs_do_not_launch_or_create_storage(self):
        for root, cache, ctx in (
            (Path("relative"), self.cache, "a"), (self.root, Path("relative"), "a"),
            (self.root, self.root, "a"), (self.root, self.root / "new" / "inside", "a"),
            (self.root, self.cache, " "), (self.root, self.cache, "x" * 161),
        ):
            with self.subTest(root=root, cache=cache, ctx=ctx), patch.object(index, "ask") as ask:
                with self.assertRaises(ValueError):
                    index.survey(root, cache, ctx)
                ask.assert_not_called()
        self.assertFalse(self.cache.exists())
        self.assertEqual(list(self.root.iterdir()), [])

    @unittest.skipUnless(os.name == "nt", "Windows extended paths")
    def test_windows_alias_on_either_side(self):
        alias = Path("\\\\?\\" + str(self.root))
        for root, path in [(alias, self.root), (self.root, alias)]:
            with patch.object(index, "ask") as ask, self.assertRaises(ValueError):
                index.survey(root, path / "new" / "inside", "scope")
            ask.assert_not_called()
        self.assertEqual(list(self.root.iterdir()), [])

    def test_cache_link_into_source(self):
        alias = self.cache.parent / "alias"
        try:
            alias.symlink_to(self.root, target_is_directory=True)
        except OSError as exc:
            if os.name != "nt" or exc.winerror != 1314:
                raise
            # A local directory junction needs no symlink privilege.
            subprocess.run(
                ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command",
                 "New-Item -ItemType Junction -Path $env:SURVEY_ALIAS "
                 "-Target $env:SURVEY_ROOT -ErrorAction Stop | Out-Null"],
                env=dict(os.environ, SURVEY_ALIAS=str(alias), SURVEY_ROOT=str(self.root)),
                check=True, timeout=30, capture_output=True,
            )
            self.assertTrue(alias.is_junction())
        with patch.object(index, "ask") as ask, self.assertRaises(ValueError):
            index.survey(self.root, alias / "new", "scope")
        ask.assert_not_called()

    def test_status_is_a_precondition(self):
        for key, value in (
            ("format", 2), ("map_format", 1), ("product_edits", True),
            ("scope", ["Sub"]), ("root", str(self.cache)), ("storage_mode", "project"),
        ):
            status = dict(self.status, **{key: value})
            with self.subTest(key=key), patch.object(index, "ask", return_value=status) as call:
                with self.assertRaises(ValueError):
                    index.survey(self.root, self.cache, "scope")
                self.assertEqual(call.call_count, 1)

    def test_incomplete_or_wrong_snapshot_is_not_a_valid_report(self):
        for field, value in (("project", "different"), ("version", ""), ("results", self.pages[:-1])):
            with self.subTest(field=field), patch.dict(self.batch, {field: value}):
                with self.assertRaises(ValueError):
                    self.invoke()
        self.pages[-1]["view"] = "modules"
        with self.assertRaises(ValueError):
            self.invoke()

    def test_keep_distinct_owners_and_diagnostics(self):
        types = self.pages[1]
        types.update(columns=index.VIEWS["types"][2].split(), rows=[
            ["Twin", unit, "file.cs", 1, 2, 0, True, True] for unit in ("A", "B")
        ])
        self.pages[2].update(
            columns=index.VIEWS["prefabs"][2].split(),
            rows=[["Unread.prefab", 0, 0, 1, "no readable objects"]],
        )
        self.pages[4].update(columns=["path", "line", "name"],
                             rows=[["a.cs", 7, "Awake"], ["a.cs", 10, "Start"]])
        report = self.invoke()
        self.assertEqual(report["version"], "current")
        for i in [1, 2, 4]:
            self.assertEqual(report["views"][i]["rows"], self.pages[i]["rows"])

    def test_bound_and_signal_truncation_even_without_next(self):
        self.pages[3].update(
            columns=["name", "consumers", "occurrences"], rows=[["你" * 100, 8, 8]] * 48,
            truncated=True, next=None, page_rows=60, omitted=1, unresolved=31,
        )
        report = self.invoke()
        shared = report["views"][3]
        self.assertTrue(shared["truncated"])
        self.assertEqual(len(shared["rows"]) + shared["clipped"], 48)
        self.assertEqual(shared["unresolved"], 31)
        self.assertEqual(shared["omitted"], 1)
        self.assertLessEqual(len(index.encode(report)), index.MAX_CHARS)
        self.assertNotIn("ticket", shared)

    def test_bad_rows_do_not_produce_a_partial_report(self):
        self.pages[5].update(columns=["path"], rows=[["bad", 7]])
        with self.assertRaises(ValueError):
            self.invoke()

    @unittest.skipUnless(importlib.util.find_spec("pipeline_mcp"), "optional GameDev MCP")
    def test_real_cli_in_unicode_checkout(self):
        path = self.root / "你好.cs"
        path.write_text("public class Owner { public void Awake() {} }", encoding="utf-8")
        args = [sys.executable, "-IB", index.__file__, "--root", self.root, "--cache",
                self.cache, "--context", "isolated"]
        result = subprocess.run(args, capture_output=True, timeout=60, check=True)
        report = json.loads(result.stdout)
        self.assertEqual([v["view"] for v in report["views"]], list(index.VIEWS))
        self.assertIn(path.name, str(report))
        self.assertEqual(list(self.root.iterdir()), [path])


if __name__ == "__main__":
    unittest.main()
