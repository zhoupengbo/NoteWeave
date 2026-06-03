from __future__ import annotations

import re
from fnmatch import fnmatch
from pathlib import Path
from urllib.parse import unquote

from .model import BrokenLink, Note, QualityIssue, ScanResult, Todo, normalize_local_target

HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*$")
LINK_RE = re.compile(r"(?<!!)\[[^\]]+\]\(([^)]+)\)")
REFERENCE_LINK_RE = re.compile(r"(?<!!)\[[^\]]+\]\[([^\]]*)\]")
REFERENCE_DEF_RE = re.compile(r"^\s*\[([^\]]+)\]:\s*(\S+)")
TAG_RE = re.compile(r"(?<!\w)#([A-Za-z0-9_-]+)")
TODO_RE = re.compile(r"^\s*(?:[-*]\s*)?(?:TODO|FIXME|NOTE)\b:?\s*(.*)$", re.IGNORECASE)
WORD_RE = re.compile(r"[A-Za-z0-9_]+|[\u4e00-\u9fff]")


def scan_notes(root: str | Path, exclude: list[str] | None = None, min_words: int = 0) -> ScanResult:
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
    quality_issues = _quality_issues(notes, min_words=min_words)
    return ScanResult(root=base, notes=notes, broken_links=broken_links, quality_issues=quality_issues)


def _parse_note(path: Path, base: Path) -> Note:
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    headings: list[str] = []
    anchors: set[str] = set()
    tags: list[str] = []
    todos: list[Todo] = []
    links: list[tuple[int, str]] = []
    reference_defs: dict[str, str] = {}
    pending_references: list[tuple[int, str]] = []
    summary = ""

    for number, line in enumerate(lines, start=1):
        heading = HEADING_RE.match(line)
        if heading:
            heading_text = heading.group(2).strip()
            headings.append(heading_text)
            anchors.add(_slug(heading_text))

        reference_def = REFERENCE_DEF_RE.match(line)
        if reference_def:
            reference_defs[reference_def.group(1).strip().lower()] = reference_def.group(2).strip()

        for tag in TAG_RE.findall(line):
            if tag not in tags:
                tags.append(tag)

        todo = TODO_RE.search(line)
        if todo:
            todos.append(Todo(_relative(path, base), number, todo.group(1).strip()))

        for target in LINK_RE.findall(line):
            links.append((number, target.strip()))

        for reference in REFERENCE_LINK_RE.findall(line):
            key = reference.strip().lower()
            if key:
                pending_references.append((number, key))

        if not summary and line.strip() and not line.lstrip().startswith("#"):
            summary = line.strip()

    title = headings[0] if headings else path.stem.replace("-", " ").replace("_", " ").title()
    for number, key in pending_references:
        if key in reference_defs:
            links.append((number, reference_defs[key]))

    return Note(
        path=path,
        relative_path=_relative(path, base),
        title=title,
        headings=headings,
        anchors=anchors,
        tags=tags,
        summary=summary,
        todos=todos,
        links=links,
        word_count=len(WORD_RE.findall(text)),
    )


def _check_links(notes: list[Note], base: Path) -> list[BrokenLink]:
    broken: list[BrokenLink] = []
    note_by_path = {note.relative_path: note for note in notes}
    for note in notes:
        for line, raw_target in note.links:
            if _is_external(raw_target):
                continue
            normalized = normalize_local_target(note.path, base, raw_target)
            if normalized is None:
                continue
            relative, anchor = normalized
            if not relative:
                if anchor and anchor not in note.anchors:
                    broken.append(BrokenLink(note.relative_path, line, raw_target, "anchor does not exist"))
                continue

            decoded = unquote(raw_target.split("#", 1)[0].strip())
            candidate = (note.path.parent / decoded).resolve()
            if base not in candidate.parents and candidate != base:
                broken.append(BrokenLink(note.relative_path, line, raw_target, "link escapes notes root"))
                continue

            if not candidate.exists():
                broken.append(BrokenLink(note.relative_path, line, raw_target, "target does not exist"))
                continue

            target_note = note_by_path.get(relative) if relative else note
            if anchor and target_note and anchor not in target_note.anchors:
                broken.append(BrokenLink(note.relative_path, line, raw_target, "anchor does not exist"))

    return broken


def _is_external(target: str) -> bool:
    lowered = target.lower()
    return lowered.startswith(("http://", "https://", "mailto:", "tel:"))


def _relative(path: Path, base: Path) -> str:
    return path.relative_to(base).as_posix()


def _is_excluded(path: Path, base: Path, patterns: list[str]) -> bool:
    relative = _relative(path, base)
    return any(fnmatch(relative, pattern) for pattern in patterns)


def _quality_issues(notes: list[Note], min_words: int = 0) -> list[QualityIssue]:
    issues: list[QualityIssue] = []
    title_map: dict[str, list[str]] = {}
    for note in notes:
        title_map.setdefault(note.title.lower(), []).append(note.relative_path)
        if note.word_count == 0:
            issues.append(QualityIssue("empty-note", note.relative_path, "note has no readable words", "error"))
        elif min_words and note.word_count < min_words:
            issues.append(
                QualityIssue(
                    "short-note",
                    note.relative_path,
                    f"note has {note.word_count} words, below configured minimum {min_words}",
                )
            )
        if not note.headings:
            issues.append(QualityIssue("missing-heading", note.relative_path, "note has no Markdown heading"))

    for title, paths in title_map.items():
        if len(paths) > 1:
            for path in paths:
                issues.append(QualityIssue("duplicate-title", path, f"title is duplicated across: {', '.join(paths)}"))

    return issues


def _slug(value: str) -> str:
    cleaned = value.strip().lower()
    cleaned = "".join(char if char.isalnum() else "-" for char in cleaned)
    return "-".join(part for part in cleaned.split("-") if part)
