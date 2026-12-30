"""Integration and contract tests on disposable checkouts only."""

import asyncio
import json
import os
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

BUNDLE = Path(__file__).resolve().parents[1]
SCRIPT = BUNDLE / "scripts/gamedev_mcp.py"
sys.path.insert(0, str(BUNDLE))
from pipeline_mcp.tools import operations
from pipeline_mcp.workspace import Workspace, digest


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

    def cli(self, action):
        return subprocess.run(
            [
                sys.executable,
                "-I",
                str(SCRIPT),
                "--root",
                str(self.root),
                "--cache",
                str(self.cache),
                action,
            ],
            capture_output=True,
            encoding="utf8",
        )


class MapTests(Fixture):
    def test_graph(self):
        self.write("Assets/Core/Core.asmdef", '{"name":"Core"}')
        self.write("Assets/UI/UI.asmdef", '{"name":"UI","references":["Core"]}')
        p = "Assets/Core/Box.cs"
        self.write(p, "namespace X; public partial class Box { public int Get(int a)=>a; }")
        self.write(
            "Assets/Core/Other.cs",
            "namespace X; public partial class Box { public void Open() {} }",
        )
        self.write("Assets/UI/Game.cs", 'class Game { void Start(){ Resources.Load("View"); } }')
        self.write(p + ".meta", "guid: " + "a" * 32)
        prefab = "Assets/Resources/View.prefab"
        self.write(
            prefab,
            "--- !u!1 &42\n  m_Name: Board\n--- !u!114 &99\n  m_GameObject: {fileID: 42}\n"
            "  m_Script: {fileID: 11500000, guid: " + "a" * 32 + ", type: 3}",
        )
        self.write(prefab + ".meta", "guid: " + "b" * 32)
        self.write(
            "Assets/Launch.unity",
            "  m_SourcePrefab: {fileID: 100, guid: " + "b" * 32 + ", type: 3}",
        )
        m = self.op["repo_map"]
        self.assertIn("Core", [x["module"] for x in m()["items"]])
        self.assertTrue(any(x["kind"] == "assembly" for x in m("dependencies")["items"]))
        links = m("links", path=p)["items"]
        self.assertEqual({"partial_hint", "serialized"}, {z["kind"] for z in links})
        self.assertEqual(m("symbols", focus="X.Box")["items"][0]["owner"], "X.Box")
        self.assertTrue(any(x.get("known") for x in m("objects", path=prefab)["items"]))
        self.assertTrue(
            {"Assets/UI/Game.cs", "Assets/Launch.unity"}
            <= {r["path"] for r in m("impact", path=p, depth=2)["items"]}
        )
        self.assertTrue(any(z["kind"] == "resource_hint" for z in m("links", path=prefab)["items"]))
        self.write("Assets/Collision.cs.meta", "guid: " + "a" * 32)
        self.write("Assets/Collision.cs", "class Collision {}")
        self.op["refresh_index"]()
        self.assertIn("ambiguous_serialized", [x["kind"] for x in m("links", path=prefab)["items"]])
        self.assertFalse(any(z["kind"] == "serialized" for z in m("links", path=p)["items"]))

    def test_incremental(self):
        f = self.write("src/a.py", "def f(): return 42")
        m = self.op["repo_map"]
        r = self.op["refresh_index"]
        a = r()
        self.assertEqual(r()["changed"], 0)
        self.assertEqual(m("files", limit=1)["next"], 1)
        self.write("src/a.py", "def g(): return 42")
        with self.assertRaises(ValueError):
            self.op["read_source"]("src/a.py", sha=digest(b"def f(): return 42"))
        self.assertEqual(r(True)["changed"], 1)
        with self.assertRaises(ValueError):
            m(version=a["version"])
        self.assertEqual(m("symbols")["items"][0]["name"], "g")
        f.unlink()
        self.assertEqual(r()["removed"], 1)
        self.assertEqual(m("symbols")["items"], [])
        self.write("src/bad.cs", "class Broken {")
        self.write("src/bad.py", "not python ***")
        self.assertEqual(r()["warnings"], 2)
        self.assertEqual(len(m("gaps")["items"]), 2)

    def test_language_adapters(self):
        self.write("A/x.tsx", "export function Box(){return <i/>}")
        self.write("A/y.ts", "import {Box} from './x'; export const foo = () => Box();")
        self.write("A/z.js", "function hello(){return 2}")
        self.write("A/a.py", "from .b import Pi\nclass A:\n    def hello(self): pass")
        self.write("A/b.py", "Pi=3")
        self.write("A/a.cs", "namespace X { class Same {} }")
        self.write("B/b.cs", "namespace Y; class Same {}")
        self.write("B/c.cs", "class Use { Same data; }")
        m = self.op["repo_map"]
        self.assertEqual(self.op["refresh_index"]()["warnings"], 0)
        self.assertEqual({x["owner"] for x in m("symbols", "Same")["items"]}, {"X.Same", "Y.Same"})
        self.assertTrue(
            any(x["kind"] == "ambiguous_type_hint" for x in m("links", path="B/c.cs")["items"])
        )
        self.assertEqual(len(self.op["trace_terms"](["hello"])["items"]), 2)
        self.assertIn("A/x.tsx", [z["dst"] for z in m("links", path="A/y.ts")["items"]])
        self.assertIn("A/b.py", [z["dst"] for z in m("links", path="A/a.py")["items"]])
        self.assertIn("foo", [z["name"] for z in self.op["inspect_skeleton"]("A/y.ts")["items"]])

    def test_scope_and_isolation(self):
        self.write("Other/Test.cs", "class Test {}")
        self.write("Docs/.env", "ignored")
        self.write("Library/Cached.cs", "class Cached {}")
        self.write("Nested/.git", "gitdir: x")
        self.write("Nested/x.cs", "class Nested {}")
        x = Workspace(self.root, self.cache, ["Docs"])
        self.assertNotEqual(x.key, self.ws.key)
        self.assertEqual(operations(x)["refresh_index"]()["files"], 1)
        self.assertEqual(self.op["refresh_index"]()["files"], 2)
        for k in [
            "Other/Test.cs",
            "Docs/../Other/Test.cs",
            "/etc/passwd",
            "Docs/.env",
            "C:/foo",
            "Docs/x:y",
        ]:
            with self.assertRaises(ValueError):
                x.read(k)
        with self.assertRaises(ValueError):
            self.ws.read("Nested/x.cs")
        with self.assertRaises(ValueError):
            Workspace(self.root, self.root / "state")
        self.assertNotIn("patch_byte_range", self.op)

    def test_link(self):
        target = self.temp / "external.cs"
        target.write_text("class Escape {}")
        link = self.root / "Link.cs"
        try:
            os.link(target, link)
        except OSError:
            self.skipTest("no hardlink support")
        with self.assertRaises(ValueError):
            self.ws.read("Link.cs")
        self.assertEqual(self.op["refresh_index"]()["files"], 1)

    def test_partial_consumers_and_test_hints(self):
        self.write("src/Foo.cs", "namespace N; partial class Foo {}")
        self.write("src/Bar.cs", "namespace N; partial class Foo { public int value; }")
        self.write("test/Thing.cs", "class Uses { N.Foo f; }")
        m = self.op["repo_map"]
        self.assertEqual(m("tests")["items"][0]["path"], "test/Thing.cs")
        for part in ["Foo", "Bar"]:
            self.assertIn(
                "test/Thing.cs", [e["path"] for e in m("impact", path=f"src/{part}.cs")["items"]]
            )

    def test_patch(self):
        p = "g.py"
        f = self.write(p, "# ё\r\ndef f(): return 1\r\n")
        x = operations(Workspace(self.root, self.cache, edits=True))
        part = x["read_source"](p, symbol="f")
        self.assertEqual(part["first"], 2)
        with self.assertRaises(UnicodeDecodeError):
            x["patch_byte_range"](p, part["sha"], 3, 4, "a")
        x["patch_byte_range"](p, part["sha"], part["start"], part["stop"], "def f(): return 2")
        self.assertEqual(f.read_bytes(), "# ё\r\ndef f(): return 2\r\n".encode())
        with self.assertRaises(ValueError):
            x["patch_byte_range"](p, part["sha"], 0, 1, "!")

    def test_scope_config_and_large_text(self):
        self.write("project/Root.asmdef", '{"name":"Main"}')
        self.write("project/Root.asmdef.meta", "guid: " + "c" * 32)
        self.write("vendor/Part.asmref", '{"reference":"GUID:' + "c" * 32 + '"}')
        self.write("vendor/Test.cs", "class Test {void Go(){} void Go(int a){} }")
        self.write("project/Payload.asset", b"\x00binary")
        self.write("project/index.html", '<script src="client.js"></script>')
        self.write("project/client.js", "function setup(){}")
        m = self.op["repo_map"]
        self.assertEqual(m("symbols", path="vendor/Test.cs")["module"], "Main")
        self.assertEqual(m("entrypoints")["items"][0]["name"], "setup")
        self.assertIn(
            "project/client.js", [a["dst"] for a in m("links", path="project/index.html")["items"]]
        )
        self.assertTrue(m("gaps")["items"])
        with self.assertRaises(ValueError):
            self.op["read_source"]("vendor/Test.cs", symbol="Go")

    def test_rt_update_and_deletion(self):
        self.write("Root/Widgets.cs", "public class One{}")
        p = self.write("Root/Main.cs", "public class Main { One instance; }")
        self.op["refresh_index"]()
        self.assertEqual(
            self.op["repo_map"]("impact", path="Root/Widgets.cs")["items"][0]["path"],
            "Root/Main.cs",
        )
        p.rename(p.with_name("Moved.cs"))
        stats = self.op["refresh_index"]()
        self.assertEqual((stats["changed"], stats["removed"]), (1, 1))
        self.assertEqual(
            self.op["repo_map"]("impact", path="Root/Widgets.cs")["items"][0]["path"],
            "Root/Moved.cs",
        )

    def test_exact_spans(self):
        f = self.write("mini.cs", "class Test { int A, B; void Play(){ Draw(); } void Update(){} }")
        op = operations(Workspace(self.root, self.cache, edits=True))
        part = op["read_source"]("mini.cs", symbol="Play")
        self.assertEqual(part["text"], "void Play(){ Draw(); }")
        self.assertEqual(op["trace_terms"](["Draw"])["items"][0]["inside"], "Test.Play")
        self.assertEqual(op["read_source"]("mini.cs", symbol="B")["text"], "B")
        op["patch_byte_range"]("mini.cs", part["sha"], part["start"], part["stop"], "void Play(){}")
        self.assertEqual(f.read_text(), "class Test { int A, B; void Play(){} void Update(){} }")
        self.write(
            "lines.py", "\ufeff# header\x0c\r\ndef first(): return 1\r\ndef second():\r\n    pass"
        )
        op["refresh_index"]()
        self.assertEqual(
            op["read_source"]("lines.py", symbol="first")["text"], "def first(): return 1"
        )
        self.assertTrue(op["read_source"]("lines.py", symbol="second", count=1)["truncated"])

    def test_dependencies_and_incomplete_assets(self):
        self.write("tp/a.py", "from . import core\nfrom .sub import util\nclass Shared: pass")
        self.write("tp/core.py", "print(1)")
        self.write("tp/sub/util.py", "print(2)")
        self.write("tp/sub/__init__.py", "")
        self.write("foo.ts", "// import './other'\nexport const g=1")
        self.write("other.ts", "export const x=1")
        self.write(
            "foo.cs", 'class Uses { Shared s; void Load(){ Resources.LoadAll<Sprite>("Cards"); } }'
        )
        self.write("Assets/Resources/Cards/a.png", "unread")
        self.write("Assets/Resources/Cards/b.png", "unread")
        self.write("Assets/damaged.asmdef", r'{"name":"\uDEAD"}')
        guid = "d" * 32
        self.write("foo.cs.meta", "guid: " + guid)
        self.write(
            "foo.prefab",
            "--- !u!114 &123\n  m_Script: {fileID: 1, guid: " + guid + "}\n"
            "--- !u!114 &124\n  m_Script: {fileID: 1, guid: " + guid + "}\n  - {fileID: 999}",
        )
        m = self.op["repo_map"]
        self.assertEqual(self.op["refresh_index"]()["warnings"], 1)
        for p in ("tp/core.py", "tp/sub/util.py"):
            self.assertIn("tp/a.py", [x["path"] for x in m("impact", path=p)["items"]])
        self.assertEqual(m("impact", path="other.ts")["items"], [])
        self.assertEqual(m("impact", path="tp/a.py")["items"], [])
        links = m("links", path="foo.cs")["items"]
        self.assertEqual(sum(r["kind"] == "resource_hint" for r in links), 2)
        self.assertEqual(sum(r["kind"] == "serialized" for r in links), 2)
        self.assertTrue(any("999" in r["warning"] for r in m("gaps")["items"]))

    def test_checkout_replaced(self):
        old = self.ws.key
        self.root.rename(self.temp / "old")
        self.root.mkdir()
        with self.assertRaises(ValueError):
            self.op["workspace_status"]()
        self.assertNotEqual(old, Workspace(self.root, self.cache).key)

    @unittest.skipUnless(os.name == "nt", "Windows alternate streams and attributes")
    def test_windows_files(self):
        import ctypes

        f = self.write("Src/Case.cs", "class Case {}")
        stream = Path(str(f) + ":Extra")
        stream.write_bytes(b"persist")
        scoped = Workspace(self.root, self.cache, ["src"], edits=True)
        self.assertEqual(scoped.key, Workspace(self.root, self.cache, ["Src"]).key)
        op = operations(scoped)
        self.assertEqual(op["refresh_index"]()["files"], 1)
        op["patch_byte_range"]("Src/Case.cs", digest(f.read_bytes()), 6, 10, "New")
        self.assertEqual(stream.read_bytes(), b"persist")
        directory = str(f.parent)
        archive = ctypes.windll.kernel32.GetFileAttributesW(directory)
        self.assertTrue(ctypes.windll.kernel32.SetFileAttributesW(directory, archive | 2))
        try:
            self.assertEqual(op["refresh_index"]()["files"], 0)
            with self.assertRaises(ValueError):
                scoped.read("Src/Case.cs")
        finally:
            ctypes.windll.kernel32.SetFileAttributesW(directory, archive)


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
            dict(id=c, status="PASS", observation="observed " + c, files=["proof/result.txt"])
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
                "run", "release", "owner", "accept", "one", 3, note="review", observed="old"
            )
        self.change("run", "release", "owner", "accept", "one", 3, note="review", observed=rev)
        self.assertEqual(self.active("run")["items"][0]["task"], "two")
        self.assertEqual(self.op["task_context"]("run", "one")["maps"][0]["items"][0]["name"], "f")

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
        self.reports[0]["status"] = "FAIL"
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
        r = self.reports[0]
        r.update(automated=True, files=["proof/status.json"])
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
            self.change("run", "accept", "owner", "accept", "one", 3, note="ready", observed=v)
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
        self.reports[1].update(status="NOT_RUN", files=[])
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
from pipeline_mcp import workflow
from pipeline_mcp.workspace import Workspace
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
        self.change("run", "ok", "owner", "accept", "one", 3, observed=v, note="reviewed")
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
        self.reports[0].update(automated=True, status="BLOCKED", files=[])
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

    def test_context_after_submission(self):
        self.op["refresh_index"](True)
        self.write(self.path, "def g(): pass")
        self.submit()
        ctx = self.op["task_context"]("run", "one")
        self.assertEqual(ctx["maps"][0]["items"][0]["name"], "g")


class ProtocolTests(Fixture):
    def test_real_stdio(self):
        from mcp import ClientSession, StdioServerParameters
        from mcp.client.stdio import stdio_client

        async def run():
            params = StdioServerParameters(
                command=sys.executable,
                args=["-I", str(SCRIPT), "--root", str(self.root), "--cache", str(self.cache)],
                cwd=str(self.temp),
            )
            async with stdio_client(params) as (rd, wr):
                async with ClientSession(rd, wr) as s:
                    await s.initialize()
                    self.assertEqual(set(self.op), {z.name for z in (await s.list_tools()).tools})

                    async def call(name, **args):
                        resp = await s.call_tool(name, args)
                        self.assertFalse(resp.isError, resp.content)
                        return json.loads(resp.content[0].text)

                    self.assertEqual((await call("workspace_status"))["project"], self.ws.key[:16])
                    self.assertEqual((await call("refresh_index", strict=True))["files"], 1)
                    self.assertEqual((await call("repo_map"))["items"][0]["module"], "Docs")
                    await call(
                        "plan_update_step",
                        run="example",
                        request_id="init",
                        role="owner",
                        action="open",
                        note="approved",
                        steps=[dict(id="a", goal="demo", checks=["case"])],
                    )
                    self.assertEqual((await call("plan_get_active", run="example"))["total"], 1)
                    self.assertTrue(
                        (await s.call_tool("read_source", {"path": "../private.py"})).isError
                    )

        asyncio.run(run())
        self.assertEqual(
            json.loads(self.cli("workspace_status").stdout)["project"], self.ws.key[:16]
        )


if __name__ == "__main__":
    unittest.main()
