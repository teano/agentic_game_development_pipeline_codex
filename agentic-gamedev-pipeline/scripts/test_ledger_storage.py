"""Local ledger folder boundaries in disposable repositories."""

import subprocess
import tempfile
import unittest
from pathlib import Path

from ledger.workspace import Workspace


class StorageTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def test_never_hide_unowned_notes(self):
        state = self.root / ".gamedev-pipeline"
        state.mkdir()
        (state / "notes.md").write_text("mine")
        with self.assertRaisesRegex(ValueError, "hide"):
            Workspace(self.root)
        self.assertFalse((state / ".gitignore").exists())

    def test_git_case_alias_in_nested_project(self):
        subprocess.run(["git", "-C", self.root, "init", "-q"], check=True)
        folder = self.root / "Src"
        folder.mkdir()
        ws = Workspace(folder)
        name = "src/.gamedev-pipeline/" + ws.key + "/ledger.sqlite3"
        git = ["git", "-C", self.root]
        oid = (
            subprocess.check_output(git + ["hash-object", "-w", "--stdin"], input=b"tracked")
            .strip()
            .decode()
        )
        subprocess.run(
            git + ["update-index", "--add", "--cacheinfo", "100644", oid, name.upper()], check=True
        )
        with self.assertRaisesRegex(ValueError, "untracked"):
            with ws.connect():
                self.fail()
