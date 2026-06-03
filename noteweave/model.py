from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import unquote


@dataclass(frozen=True)
class Todo:
    path: str
    line: int
    text: str


@dataclass(frozen=True)
class BrokenLink:
    path: str
    line: int
    target: str
    reason: str


@dataclass(frozen=True)
class QualityIssue:
    code: str
    path: str
    message: str
    severity: str = "warning"


@dataclass
class Note:
    path: Path
    relative_path: str
    title: str
    headings: list[str] = field(default_factory=list)
    anchors: set[str] = field(default_factory=set)
    tags: list[str] = field(default_factory=list)
    summary: str = ""
    todos: list[Todo] = field(default_factory=list)
    links: list[tuple[int, str]] = field(default_factory=list)
    word_count: int = 0


@dataclass
class ScanResult:
    root: Path
    notes: list[Note]
    broken_links: list[BrokenLink]
    quality_issues: list[QualityIssue] = field(default_factory=list)

    @property
    def todos(self) -> list[Todo]:
        return [todo for note in self.notes for todo in note.todos]

    @property
    def tags(self) -> list[str]:
        seen: set[str] = set()
        ordered: list[str] = []
        for note in self.notes:
            for tag in note.tags:
                if tag not in seen:
                    seen.add(tag)
                    ordered.append(tag)
        return ordered

    @property
    def total_words(self) -> int:
        return sum(note.word_count for note in self.notes)

    @property
    def link_graph(self) -> dict[str, set[str]]:
        existing_paths = {note.relative_path for note in self.notes}
        graph: dict[str, set[str]] = {note.relative_path: set() for note in self.notes}
        for note in self.notes:
            for _, raw_target in note.links:
                normalized = normalize_local_target(note.path, self.root, raw_target)
                if normalized is None:
                    continue
                relative, _ = normalized
                if not relative:
                    continue
                if relative in existing_paths:
                    graph[note.relative_path].add(relative)
        return graph

    @property
    def backlinks(self) -> dict[str, set[str]]:
        backlinks: dict[str, set[str]] = {note.relative_path: set() for note in self.notes}
        for source, targets in self.link_graph.items():
            for target in targets:
                backlinks[target].add(source)
        return backlinks

    @property
    def orphan_notes(self) -> list[str]:
        backlinks = self.backlinks
        return [
            note.relative_path
            for note in self.notes
            if not backlinks[note.relative_path] and note.relative_path.lower() != "readme.md"
        ]

    @property
    def duplicate_titles(self) -> dict[str, list[str]]:
        seen: dict[str, list[str]] = {}
        for note in self.notes:
            key = note.title.lower()
            seen.setdefault(key, []).append(note.relative_path)
        return {title: paths for title, paths in seen.items() if len(paths) > 1}


def _is_external_target(target: str) -> bool:
    lowered = target.lower()
    return lowered.startswith(("http://", "https://", "mailto:", "tel:"))


def normalize_local_target(source: Path, root: Path, raw_target: str) -> tuple[str, str] | None:
    target = raw_target.strip()
    if not target or _is_external_target(target):
        return None
    target_path, _, anchor = target.partition("#")
    if not target_path:
        return ("", _slug(anchor))
    normalized = (source.parent / unquote(target_path)).resolve()
    try:
        relative = normalized.relative_to(root).as_posix()
    except ValueError:
        return (f"../{normalized.name}", _slug(anchor))
    return (relative, _slug(anchor))


def _slug(value: str) -> str:
    cleaned = value.strip().lower()
    cleaned = "".join(char if char.isalnum() else "-" for char in cleaned)
    return "-".join(part for part in cleaned.split("-") if part)
