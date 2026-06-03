from __future__ import annotations

import re
from fnmatch import fnmatch
from pathlib import Path
from urllib.parse import unquote

from .model import BrokenLink, Note, ScanResult, Todo

HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*$")
LINK_RE = re.compile(r"(?<!!)\[[^\]]+\]\(([^)]+)\)")
TAG_RE = re.compile(r"(?<!\w)#([A-Za-z0-9_-]+)")
TODO_RE = re.compile(r"^\s*(?:[-*]\s*)?(?:TODO|FIXME|NOTE)\b:?\s*(.*)$", re.IGNORECASE)
WORD_RE = re.compile(r"[A-Za-z0-9_]+|[\u4e00-\u9fff]")


def scan_notes(root: str | Path, exclude: list[str] | None = None) -> ScanResult:
    base = Path(root).expanduser().resolve()
    if not base.exists():
        raise FileNotFoundError(f"notes path does not exist: {base}")
    if not base.is_dir():
        raise NotADirectoryError(f"notes path is not a directory: {base}")

    patterns = exclude or []
    notes = [
        _parse_note(path, base)
        for path in sorted(base.rglob("*.md"))
        if not _is_excluded(path, base, patterns)
    ]
    broken_links = _check_links(notes, base)
    return ScanResult(root=base, notes=notes, broken_links=broken_links)


def _parse_note(path: Path, base: Path) -> Note:
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    headings: list[str] = []
    tags: list[str] = []
    todos: list[Todo] = []
    links: list[tuple[int, str]] = []
    summary = ""

    for number, line in enumerate(lines, start=1):
        heading = HEADING_RE.match(line)
        if heading:
            headings.append(heading.group(2).strip())

        for tag in TAG_RE.findall(line):
            if tag not in tags:
                tags.append(tag)

        todo = TODO_RE.search(line)
        if todo:
            todos.append(Todo(_relative(path, base), number, todo.group(1).strip()))

        for target in LINK_RE.findall(line):
            links.append((number, target.strip()))

        if not summary and line.strip() and not line.lstrip().startswith("#"):
            summary = line.strip()

    title = headings[0] if headings else path.stem.replace("-", " ").replace("_", " ").title()
    return Note(
        path=path,
        relative_path=_relative(path, base),
        title=title,
        headings=headings,
        tags=tags,
        summary=summary,
        todos=todos,
        links=links,
        word_count=len(WORD_RE.findall(text)),
    )


def _check_links(notes: list[Note], base: Path) -> list[BrokenLink]:
    broken: list[BrokenLink] = []
    for note in notes:
        for line, raw_target in note.links:
            target = raw_target.split("#", 1)[0].strip()
            if not target or _is_external(target):
                continue

            decoded = unquote(target)
            candidate = (note.path.parent / decoded).resolve()
            if base not in candidate.parents and candidate != base:
                broken.append(BrokenLink(note.relative_path, line, raw_target, "link escapes notes root"))
                continue

            if not candidate.exists():
                broken.append(BrokenLink(note.relative_path, line, raw_target, "target does not exist"))

    return broken


def _is_external(target: str) -> bool:
    lowered = target.lower()
    return lowered.startswith(("http://", "https://", "mailto:", "tel:"))


def _relative(path: Path, base: Path) -> str:
    return path.relative_to(base).as_posix()


def _is_excluded(path: Path, base: Path, patterns: list[str]) -> bool:
    relative = _relative(path, base)
    return any(fnmatch(relative, pattern) for pattern in patterns)
