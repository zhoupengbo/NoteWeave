import tempfile
import unittest
from pathlib import Path

from noteweave.config import load_config
from noteweave.report import health_score, render_markdown_report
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
            self.assertEqual(result.notes[0].word_count, 11)

    def test_scan_notes_ignores_external_links(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            tmp_path = Path(directory)
            note = tmp_path / "links.md"
            note.write_text("# Links\n\n[OpenAI](https://openai.com)\n", encoding="utf-8")

            result = scan_notes(tmp_path)

            self.assertEqual(result.broken_links, [])

    def test_scan_notes_builds_backlinks_and_orphans(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            tmp_path = Path(directory)
            (tmp_path / "README.md").write_text("# Home\n\n[Topic](topic.md)\n", encoding="utf-8")
            (tmp_path / "topic.md").write_text("# Topic\n\n[Home](README.md)\n", encoding="utf-8")
            (tmp_path / "loose.md").write_text("# Loose\n\nNo incoming links.\n", encoding="utf-8")

            result = scan_notes(tmp_path)

            self.assertEqual(result.link_graph["README.md"], {"topic.md"})
            self.assertEqual(result.backlinks["topic.md"], {"README.md"})
            self.assertEqual(result.orphan_notes, ["loose.md"])

    def test_scan_notes_respects_exclude_patterns(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            tmp_path = Path(directory)
            (tmp_path / "keep.md").write_text("# Keep\n", encoding="utf-8")
            drafts = tmp_path / "drafts"
            drafts.mkdir()
            (drafts / "skip.md").write_text("# Skip\n", encoding="utf-8")

            result = scan_notes(tmp_path, exclude=["drafts/*"])

            self.assertEqual([note.relative_path for note in result.notes], ["keep.md"])

    def test_report_includes_health_findings(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            tmp_path = Path(directory)
            (tmp_path / "README.md").write_text("# Home\n\nTODO: finish\n[Missing](missing.md)\n", encoding="utf-8")

            result = scan_notes(tmp_path)
            score, findings = health_score(result, max_todos=0)
            report = render_markdown_report(result, max_todos=0)

            self.assertLess(score, 100)
            self.assertIn("broken local link", " ".join(findings))
            self.assertIn("## Broken Links", report)

    def test_load_config_reads_noteweave_section(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            tmp_path = Path(directory)
            config = tmp_path / "noteweave.toml"
            config.write_text(
                "[tool.noteweave]\nexclude = [\"drafts/*\"]\nmax_todos = 2\nfail_on_orphans = true\n",
                encoding="utf-8",
            )

            loaded = load_config(tmp_path)

            self.assertEqual(loaded.exclude, ["drafts/*"])
            self.assertEqual(loaded.max_todos, 2)
            self.assertTrue(loaded.fail_on_orphans)


if __name__ == "__main__":
    unittest.main()
