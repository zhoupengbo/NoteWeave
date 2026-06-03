from dataclasses import dataclass, field
from pathlib import Path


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


@dataclass
class Note:
    path: Path
    relative_path: str
    title: str
    headings: list[str] = field(default_factory=list)
    tags: list[str] = field(default_factory=list)
    summary: str = ""
    todos: list[Todo] = field(default_factory=list)
    links: list[tuple[int, str]] = field(default_factory=list)


@dataclass
class ScanResult:
    root: Path
    notes: list[Note]
    broken_links: list[BrokenLink]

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
