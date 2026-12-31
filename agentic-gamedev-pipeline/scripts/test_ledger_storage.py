"""Local ledger folder boundaries in disposable repositories."""

import stat
import subprocess
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from ledger import storage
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

    def test_only_disappearing_sidecars_are_retried(self):
        def regular(links, attr=0):
            return SimpleNamespace(st_mode=stat.S_IFREG, st_nlink=links, st_file_attributes=attr)

        for suffix in storage.SIDECARS:
            path = self.root / (storage.DATABASE + suffix)
            with patch.object(Path, "lstat", side_effect=[regular(0), FileNotFoundError()]):
                self.assertFalse(storage.check_entry(path, optional=True))
            with patch.object(Path, "lstat", side_effect=[regular(0), regular(1)]):
                self.assertTrue(storage.check_entry(path, optional=True))
            with patch.object(Path, "lstat", return_value=regular(0)) as stat_call:
                with self.assertRaises(ValueError):
                    storage.check_entry(path, optional=True)
                self.assertEqual(stat_call.call_count, 3)
            for unsafe in (regular(2), regular(0, stat.FILE_ATTRIBUTE_REPARSE_POINT)):
                with patch.object(Path, "lstat", side_effect=[unsafe, regular(1)]) as stat_call:
                    with self.assertRaises(ValueError):
                        storage.check_entry(path, optional=True)
                    self.assertEqual(stat_call.call_count, 1)
        with patch.object(Path, "lstat", side_effect=[regular(0), regular(1)]):
            with self.assertRaises(ValueError):
                storage.check_entry(self.root / storage.DATABASE, optional=True)

    def test_git_never_inherits_input(self):
        with patch.object(
            storage.subprocess, "run", return_value=SimpleNamespace(returncode=0, stdout=b"")
        ) as run:
            storage._git(self.root, "ls-files")
            self.assertEqual(run.call_args.kwargs["stdin"], subprocess.DEVNULL)
