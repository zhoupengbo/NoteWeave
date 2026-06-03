from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from .config import load_config
from .report import health_score, render_html_report, render_markdown_report
from .scanner import scan_notes


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="noteweave",
        description="Scan Markdown notes, build indexes, and catch maintenance drift.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    scan_parser = subparsers.add_parser("scan", help="print a summary of a notes directory")
    scan_parser.add_argument("path", help="directory containing Markdown notes")
    scan_parser.add_argument("--config", help="optional noteweave.toml path")

    index_parser = subparsers.add_parser("index", help="write a JSON index")
    index_parser.add_argument("path", help="directory containing Markdown notes")
    index_parser.add_argument("--output", "-o", required=True, help="output JSON path")
    index_parser.add_argument("--config", help="optional noteweave.toml path")

    links_parser = subparsers.add_parser("links", help="check local Markdown links")
    links_parser.add_argument("path", help="directory containing Markdown notes")
    links_parser.add_argument("--config", help="optional noteweave.toml path")

    todos_parser = subparsers.add_parser("todos", help="list TODO, FIXME, and NOTE markers")
    todos_parser.add_argument("path", help="directory containing Markdown notes")
    todos_parser.add_argument("--config", help="optional noteweave.toml path")

    doctor_parser = subparsers.add_parser("doctor", help="run repository health checks")
    doctor_parser.add_argument("path", help="directory containing Markdown notes")
    doctor_parser.add_argument("--config", help="optional noteweave.toml path")

    report_parser = subparsers.add_parser("report", help="write a Markdown maintenance report")
    report_parser.add_argument("path", help="directory containing Markdown notes")
    report_parser.add_argument("--output", "-o", required=True, help="output Markdown path")
    report_parser.add_argument("--format", choices=["markdown", "html"], default="markdown", help="report format")
    report_parser.add_argument("--config", help="optional noteweave.toml path")

    init_parser = subparsers.add_parser("init", help="write a starter noteweave.toml")
    init_parser.add_argument("path", help="directory where noteweave.toml should be written")
    init_parser.add_argument("--force", action="store_true", help="overwrite an existing config")

    args = parser.parse_args(argv)

    if args.command == "scan":
        return _scan(args.path, args.config)
    if args.command == "index":
        return _index(args.path, args.output, args.config)
    if args.command == "links":
        return _links(args.path, args.config)
    if args.command == "todos":
        return _todos(args.path, args.config)
    if args.command == "doctor":
        return _doctor(args.path, args.config)
    if args.command == "report":
        return _report(args.path, args.output, args.format, args.config)
    if args.command == "init":
        return _init(args.path, args.force)
    return 2


def _scan(path: str, config_path: str | None = None) -> int:
    config = load_config(path, config_path)
    result = scan_notes(path, exclude=config.exclude, min_words=config.min_words)
    heading_count = sum(len(note.headings) for note in result.notes)
    print(f"Found {len(result.notes)} Markdown files")
    print(f"Headings: {heading_count}")
    print(f"Words: {result.total_words}")
    print(f"Tags: {', '.join(result.tags) if result.tags else '-'}")
    print(f"TODOs: {len(result.todos)}")
    print(f"Broken links: {len(result.broken_links)}")
    print(f"Orphan notes: {len(result.orphan_notes)}")
    print(f"Quality issues: {len(result.quality_issues)}")
    return 1 if result.broken_links else 0


def _index(path: str, output: str, config_path: str | None = None) -> int:
    config = load_config(path, config_path)
    result = scan_notes(path, exclude=config.exclude, min_words=config.min_words)
    payload: dict[str, Any] = {
        "root": str(result.root),
        "notes": [
            {
                "path": note.relative_path,
                "title": note.title,
                "headings": note.headings,
                "tags": note.tags,
                "summary": note.summary,
                "todo_count": len(note.todos),
                "word_count": note.word_count,
                "outgoing_links": sorted(result.link_graph[note.relative_path]),
                "backlinks": sorted(result.backlinks[note.relative_path]),
                "quality_issues": [
                    {
                        "code": issue.code,
                        "severity": issue.severity,
                        "message": issue.message,
                    }
                    for issue in result.quality_issues
                    if issue.path == note.relative_path
                ],
            }
            for note in result.notes
        ],
        "orphan_notes": result.orphan_notes,
        "duplicate_titles": result.duplicate_titles,
        "broken_links": [
            {
                "path": link.path,
                "line": link.line,
                "target": link.target,
                "reason": link.reason,
            }
            for link in result.broken_links
        ],
    }
    Path(output).write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote {output}")
    return 1 if result.broken_links else 0


def _links(path: str, config_path: str | None = None) -> int:
    config = load_config(path, config_path)
    result = scan_notes(path, exclude=config.exclude, min_words=config.min_words)
    if not result.broken_links:
        print("No broken local links found")
        return 0
    for link in result.broken_links:
        print(f"{link.path}:{link.line}: {link.target} ({link.reason})")
    return 1


def _todos(path: str, config_path: str | None = None) -> int:
    config = load_config(path, config_path)
    result = scan_notes(path, exclude=config.exclude, min_words=config.min_words)
    if not result.todos:
        print("No TODO markers found")
        return 0
    for todo in result.todos:
        detail = f" - {todo.text}" if todo.text else ""
        print(f"{todo.path}:{todo.line}{detail}")
    return 0


def _doctor(path: str, config_path: str | None = None) -> int:
    config = load_config(path, config_path)
    result = scan_notes(path, exclude=config.exclude, min_words=config.min_words)
    score, findings = health_score(
        result,
        max_todos=config.max_todos,
        fail_on_orphans=config.fail_on_orphans,
        fail_on_quality_issues=config.fail_on_quality_issues,
    )
    print(f"Health score: {score}/100")
    if not findings:
        print("No maintenance findings")
    else:
        for finding in findings:
            print(f"- {finding}")
    if result.broken_links:
        return 1
    if len(result.todos) > config.max_todos:
        return 1
    if config.fail_on_orphans and result.orphan_notes:
        return 1
    if config.fail_on_quality_issues and result.quality_issues:
        return 1
    return 0


def _report(path: str, output: str, output_format: str, config_path: str | None = None) -> int:
    config = load_config(path, config_path)
    result = scan_notes(path, exclude=config.exclude, min_words=config.min_words)
    if output_format == "html":
        content = render_html_report(
            result,
            max_todos=config.max_todos,
            fail_on_orphans=config.fail_on_orphans,
            fail_on_quality_issues=config.fail_on_quality_issues,
        )
    else:
        content = render_markdown_report(
            result,
            max_todos=config.max_todos,
            fail_on_orphans=config.fail_on_orphans,
            fail_on_quality_issues=config.fail_on_quality_issues,
        )
    Path(output).write_text(content, encoding="utf-8")
    print(f"Wrote {output}")
    return 1 if result.broken_links else 0


def _init(path: str, force: bool = False) -> int:
    root = Path(path)
    root.mkdir(parents=True, exist_ok=True)
    config_path = root / "noteweave.toml"
    if config_path.exists() and not force:
        print(f"{config_path} already exists; use --force to overwrite")
        return 1
    config_path.write_text(
        "[tool.noteweave]\n"
        "exclude = [\"drafts/*\", \"archive/*.md\", \"generated/*\"]\n"
        "max_todos = 5\n"
        "min_words = 20\n"
        "fail_on_orphans = false\n"
        "fail_on_quality_issues = false\n",
        encoding="utf-8",
    )
    print(f"Wrote {config_path}")
    return 0
