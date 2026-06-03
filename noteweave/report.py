from __future__ import annotations

from collections import Counter

from .model import ScanResult


def health_score(result: ScanResult, max_todos: int = 0, fail_on_orphans: bool = False) -> tuple[int, list[str]]:
    score = 100
    findings: list[str] = []

    if result.broken_links:
        penalty = min(40, len(result.broken_links) * 10)
        score -= penalty
        findings.append(f"{len(result.broken_links)} broken local link(s)")

    todo_overage = max(0, len(result.todos) - max_todos)
    if todo_overage:
        penalty = min(25, todo_overage * 3)
        score -= penalty
        findings.append(f"{len(result.todos)} TODO marker(s), threshold is {max_todos}")

    if fail_on_orphans and result.orphan_notes:
        penalty = min(20, len(result.orphan_notes) * 4)
        score -= penalty
        findings.append(f"{len(result.orphan_notes)} orphan note(s)")

    return max(score, 0), findings


def tag_counts(result: ScanResult) -> list[tuple[str, int]]:
    counts: Counter[str] = Counter()
    for note in result.notes:
        counts.update(note.tags)
    return sorted(counts.items(), key=lambda item: (-item[1], item[0]))


def render_markdown_report(result: ScanResult, max_todos: int = 0, fail_on_orphans: bool = False) -> str:
    score, findings = health_score(result, max_todos=max_todos, fail_on_orphans=fail_on_orphans)
    lines = [
        "# NoteWeave Report",
        "",
        "## Summary",
        "",
        f"- Notes: {len(result.notes)}",
        f"- Words: {result.total_words}",
        f"- Tags: {len(result.tags)}",
        f"- TODOs: {len(result.todos)}",
        f"- Broken links: {len(result.broken_links)}",
        f"- Orphan notes: {len(result.orphan_notes)}",
        f"- Health score: {score}/100",
        "",
    ]

    if findings:
        lines.extend(["## Findings", ""])
        lines.extend(f"- {finding}" for finding in findings)
        lines.append("")

    if result.broken_links:
        lines.extend(["## Broken Links", ""])
        for link in result.broken_links:
            lines.append(f"- `{link.path}:{link.line}` -> `{link.target}` ({link.reason})")
        lines.append("")

    if result.orphan_notes:
        lines.extend(["## Orphan Notes", ""])
        lines.extend(f"- `{path}`" for path in result.orphan_notes)
        lines.append("")

    tags = tag_counts(result)
    if tags:
        lines.extend(["## Tags", ""])
        lines.extend(f"- `#{tag}`: {count}" for tag, count in tags)
        lines.append("")

    if result.todos:
        lines.extend(["## TODOs", ""])
        for todo in result.todos:
            detail = f" - {todo.text}" if todo.text else ""
            lines.append(f"- `{todo.path}:{todo.line}`{detail}")
        lines.append("")

    lines.extend(["## Notes", ""])
    for note in result.notes:
        tags_text = ", ".join(f"#{tag}" for tag in note.tags) if note.tags else "-"
        lines.append(f"- `{note.relative_path}`: {note.title} ({note.word_count} words, tags: {tags_text})")

    return "\n".join(lines).rstrip() + "\n"
