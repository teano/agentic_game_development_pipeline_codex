#!/usr/bin/env python3
"""Contract tests for the evidence reader. No third-party dependencies."""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


BUNDLE = Path(__file__).resolve().parents[1]
PROGRAM = BUNDLE / "skills/gamedev-pipeline/scripts/note_window.py"


class NoteWindowTests(unittest.TestCase):
    def setUp(self) -> None:
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.note = Path(directory.name) / "Журнал β.md"
        self.original = (
            "# Кандидат\r\nПервая проверка ABCD\r\n\r\n## Повтор\nИтог abcd precise \n"
            "Принято ABCD\nНи разу ABCD\nStraße schließen"
        ).encode("utf-8-sig")
        self.note.write_bytes(self.original)

    def call(self, *args: str, ok: bool = True) -> str:
        result = subprocess.run(
            [sys.executable, "-B", "-X", "utf8", str(PROGRAM), str(self.note), *args],
            capture_output=True,
            encoding="utf-8",
            timeout=8,
        )
        self.assertEqual(result.returncode == 0, ok, result.stderr)
        self.assertEqual(self.note.read_bytes(), self.original)
        return result.stdout

    def test_large_note_duplicate_terms_and_selected_rows(self):
        self.original = ("# heading" + chr(0x2028) + "row A" + chr(10)
                         + "row B" + chr(10) + ("entry" + chr(10)) * 10000).encode("utf-8-sig")
        self.note.write_bytes(self.original)
        result = self.call("ENTRY", "entry", "--outline", "--limit", "1", "--lines", "3", "2", "3")
        self.assertEqual(result.splitlines(), [
            "1 # heading", "ENTRY (10000)", "10003 entry", "entry (10000)",
            "10003 entry", "3 row B", "2 row A", "3 row B"])
        self.assertIn("4 entry", self.call("entry", "--head", "--limit", "1"))

    def test_latest_by_default(self) -> None:
        out = self.call("abcd")
        self.assertIn("abcd (4)", out)
        self.assertNotIn("Первая", out)
        self.assertIn("5 Итог", out)
        self.assertIn("7 Ни разу", out)

    def test_earliest_match(self) -> None:
        self.assertIn("2 Первая", self.call("abcd", "--head", "--limit", "1"))

    def test_multiple_literals(self) -> None:
        out = self.call("повтор", "ПРИНЯТО")
        self.assertIn("4 ## Повтор", out)
        self.assertIn("6 Принято ABCD", out)

    def test_headings(self) -> None:
        self.assertEqual(self.call("--outline").splitlines(), ["1 # Кандидат", "4 ## Повтор"])

    def test_full_lines(self) -> None:
        self.assertIn("2 Первая проверка ABCD", self.call("--lines", "2", "5"))

    def test_excerpt_marks_omissions(self) -> None:
        self.assertIn("5 …abcd…", self.call("abcd", "--radius", "0"))

    def test_folded_offsets(self) -> None:
        out = self.call("strasse", "schliessen", "--radius", "0")
        self.assertIn("8 Straße…", out)
        self.assertIn("8 …schließen", out)

    def test_does_not_interpret_regex(self) -> None:
        self.assertEqual(self.call(".*").strip(), ".* (0)")

    def test_errors(self) -> None:
        for arguments in ([], [""], ["--lines", "0"], ["--lines", "9"],
                          ["a", "--radius", "-1"], ["a", "--limit", "0"]):
            with self.subTest(arguments=arguments):
                self.call(*arguments, ok=False)

    def test_invalid_line_prevents_partial_output(self) -> None:
        self.assertEqual(self.call("ABCD", "--lines", "2", "9", ok=False), "")


if __name__ == "__main__":
    unittest.main()
