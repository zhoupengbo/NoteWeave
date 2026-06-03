import tempfile
import unittest
from pathlib import Path

from noteweave.scanner import scan_notes


class ScannerTest(unittest.TestCase):
    def test_scan_notes_extracts_metadata(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            tmp_path = Path(directory)
            note = tmp_path / "hello.md"
            note.write_text(
                "# Hello\n\nA short summary. #python\n\nTODO: write more\n[Missing](missing.md)\n",
                encoding="utf-8",
            )

            result = scan_notes(tmp_path)

            self.assertEqual(len(result.notes), 1)
            self.assertEqual(result.notes[0].title, "Hello")
            self.assertEqual(result.notes[0].summary, "A short summary. #python")
            self.assertEqual(result.tags, ["python"])
            self.assertEqual(len(result.todos), 1)
            self.assertEqual(len(result.broken_links), 1)

    def test_scan_notes_ignores_external_links(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            tmp_path = Path(directory)
            note = tmp_path / "links.md"
            note.write_text("# Links\n\n[OpenAI](https://openai.com)\n", encoding="utf-8")

            result = scan_notes(tmp_path)

            self.assertEqual(result.broken_links, [])


if __name__ == "__main__":
    unittest.main()
