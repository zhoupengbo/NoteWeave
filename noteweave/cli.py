from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from .scanner import scan_notes


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="noteweave",
        description="Scan Markdown notes, build indexes, and catch maintenance drift.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    scan_parser = subparsers.add_parser("scan", help="print a summary of a notes directory")
    scan_parser.add_argument("path", help="directory containing Markdown notes")

    index_parser = subparsers.add_parser("index", help="write a JSON index")
    index_parser.add_argument("path", help="directory containing Markdown notes")
    index_parser.add_argument("--output", "-o", required=True, help="output JSON path")

    links_parser = subparsers.add_parser("links", help="check local Markdown links")
    links_parser.add_argument("path", help="directory containing Markdown notes")

    todos_parser = subparsers.add_parser("todos", help="list TODO, FIXME, and NOTE markers")
    todos_parser.add_argument("path", help="directory containing Markdown notes")

    args = parser.parse_args(argv)

    if args.command == "scan":
        return _scan(args.path)
    if args.command == "index":
        return _index(args.path, args.output)
    if args.command == "links":
        return _links(args.path)
    if args.command == "todos":
        return _todos(args.path)
    return 2


def _scan(path: str) -> int:
    result = scan_notes(path)
    heading_count = sum(len(note.headings) for note in result.notes)
    print(f"Found {len(result.notes)} Markdown files")
    print(f"Headings: {heading_count}")
    print(f"Tags: {', '.join(result.tags) if result.tags else '-'}")
    print(f"TODOs: {len(result.todos)}")
    print(f"Broken links: {len(result.broken_links)}")
    return 1 if result.broken_links else 0


def _index(path: str, output: str) -> int:
    result = scan_notes(path)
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
            }
            for note in result.notes
        ],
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


def _links(path: str) -> int:
    result = scan_notes(path)
    if not result.broken_links:
        print("No broken local links found")
        return 0
    for link in result.broken_links:
        print(f"{link.path}:{link.line}: {link.target} ({link.reason})")
    return 1


def _todos(path: str) -> int:
    result = scan_notes(path)
    if not result.todos:
        print("No TODO markers found")
        return 0
    for todo in result.todos:
        detail = f" - {todo.text}" if todo.text else ""
        print(f"{todo.path}:{todo.line}{detail}")
    return 0
