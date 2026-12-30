"""Exercise an isolated bundle and a private link directory."""
import os
from pathlib import Path
import tempfile
import shutil
import unittest
from unittest.mock import patch

from link_skills import SOURCE, link, sync


class LinkTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dest = Path(tmp.name) / "Навыки тест"
        self.source = Path(tmp.name) / "пакет в копии"
        shutil.copytree(SOURCE, self.source)

    def test_installed_mcp_locations(self):
        target = self.source.parent
        launcher = Path("scripts/gamedev_mcp.py")
        (target / launcher.parent).mkdir()
        shutil.copyfile(SOURCE.parent / launcher, target / launcher)
        sync(self.source, self.dest, apply=True)
        guide = self.dest / "gamedev-pipeline" / "references" / "project-mcp.md"
        text = guide.read_text(encoding="utf-8")
        self.assertIn("https://github.com/teano/gamedev-mcp", text)
        self.assertIn(launcher.as_posix(), text)
        self.assertTrue((guide.resolve().parents[3] / launcher).samefile(target / launcher))
        self.assertFalse((target / "pipeline_mcp").exists())

    def test_check_install_and_repeat(self):
        first = sync(self.source, self.dest)
        self.assertFalse(self.dest.exists())
        self.assertEqual(set(first.values()), {"missing"})
        after = sync(self.source, self.dest, apply=True)
        self.assertEqual(set(after.values()), {"linked"})
        self.assertEqual(after, sync(self.source, self.dest, apply=True))
        for name in after:
            self.assertTrue((self.dest / name / "SKILL.md").samefile(self.source / name / "SKILL.md"))
        for lead in ("gamedev-dev-lead", "gamedev-qa-lead"):
            self.assertTrue((self.dest / "gamedev-refinement" / ".." / lead / "SKILL.md").is_file())

    def test_upgrade_adds_only_refactoring_to_existing_links(self):
        new = self.source / "gamedev-refactoring"
        parked = self.source.parent / "incoming"
        new.rename(parked)
        previous = sync(self.source, self.dest, apply=True)
        self.assertEqual(set(previous.values()), {"linked"})
        parked.rename(new)
        self.assertEqual(sync(self.source, self.dest), {**previous, new.name: "missing"})
        with patch("link_skills.link", wraps=link) as create:
            upgraded = sync(self.source, self.dest, apply=True)
            create.assert_called_once_with(new.resolve(), (self.dest.resolve() / new.name))
        self.assertEqual(upgraded, {**previous, new.name: "linked"})
        for name in upgraded:
            self.assertTrue((self.dest / name).samefile(self.source / name))

    def test_conflict_blocks_changes_and_preserves_neighbors(self):
        self.dest.mkdir()
        (self.dest / "gamedev-dev-lead").mkdir()
        other = self.dest / "other"
        other.write_text("unchanged", encoding="utf-8")
        states = sync(self.source, self.dest, apply=True)
        self.assertEqual(states["gamedev-dev-lead"], "conflict")
        self.assertFalse(os.path.lexists(self.dest / "gamedev-qa-lead"))
        self.assertEqual(other.read_text(encoding="utf-8"), "unchanged")

    def test_incomplete_package_is_not_partially_linked(self):
        bad = self.dest.parent / "broken"
        (bad / "gamedev-invalid").mkdir(parents=True)
        with self.assertRaises(ValueError):
            sync(bad, self.dest, apply=True)
        self.assertFalse(self.dest.exists())


if __name__ == "__main__":
    unittest.main()
