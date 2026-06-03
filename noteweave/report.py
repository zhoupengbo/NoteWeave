from __future__ import annotations

from collections import Counter
from html import escape

from .model import ScanResult


def health_score(
    result: ScanResult,
    max_todos: int = 0,
    fail_on_orphans: bool = False,
    fail_on_quality_issues: bool = False,
) -> tuple[int, list[str]]:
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

    if result.duplicate_titles:
        duplicate_count = sum(len(paths) for paths in result.duplicate_titles.values())
        score -= min(15, duplicate_count * 3)
        findings.append(f"{duplicate_count} note(s) with duplicate titles")

    if fail_on_quality_issues and result.quality_issues:
        score -= min(25, len(result.quality_issues) * 4)
        findings.append(f"{len(result.quality_issues)} configured quality issue(s)")

    return max(score, 0), findings


def tag_counts(result: ScanResult) -> list[tuple[str, int]]:
    counts: Counter[str] = Counter()
    for note in result.notes:
        counts.update(note.tags)
    return sorted(counts.items(), key=lambda item: (-item[1], item[0]))


def render_markdown_report(
    result: ScanResult,
    max_todos: int = 0,
    fail_on_orphans: bool = False,
    fail_on_quality_issues: bool = False,
) -> str:
    score, findings = health_score(
        result,
        max_todos=max_todos,
        fail_on_orphans=fail_on_orphans,
        fail_on_quality_issues=fail_on_quality_issues,
    )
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
        f"- Quality issues: {len(result.quality_issues)}",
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

    if result.quality_issues:
        lines.extend(["## Quality Issues", ""])
        for issue in result.quality_issues:
            lines.append(f"- `{issue.path}` [{issue.severity}] {issue.code}: {issue.message}")
        lines.append("")

    if result.duplicate_titles:
        lines.extend(["## Duplicate Titles", ""])
        for title, paths in result.duplicate_titles.items():
            joined = ", ".join(f"`{path}`" for path in paths)
            lines.append(f"- `{title}`: {joined}")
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


def render_html_report(
    result: ScanResult,
    max_todos: int = 0,
    fail_on_orphans: bool = False,
    fail_on_quality_issues: bool = False,
) -> str:
    score, findings = health_score(
        result,
        max_todos=max_todos,
        fail_on_orphans=fail_on_orphans,
        fail_on_quality_issues=fail_on_quality_issues,
    )
    cards = [
        ("Notes", str(len(result.notes))),
        ("Words", str(result.total_words)),
        ("Tags", str(len(result.tags))),
        ("TODOs", str(len(result.todos))),
        ("Broken links", str(len(result.broken_links))),
        ("Quality issues", str(len(result.quality_issues))),
        ("Health", f"{score}/100"),
    ]
    card_html = "\n".join(
        f'<section class="metric"><span>{escape(label)}</span><strong>{escape(value)}</strong></section>'
        for label, value in cards
    )
    findings_html = _list_html(findings)
    issues_html = _list_html(
        f"{issue.path} [{issue.severity}] {issue.code}: {issue.message}" for issue in result.quality_issues
    )
    broken_html = _list_html(
        f"{link.path}:{link.line} -> {link.target} ({link.reason})" for link in result.broken_links
    )
    notes_html = _list_html(
        f"{note.relative_path}: {note.title} ({note.word_count} words)" for note in result.notes
    )
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>NoteWeave Report</title>
  <style>
    body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; margin: 2rem; color: #202124; }}
    main {{ max-width: 960px; margin: 0 auto; }}
    .grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(130px, 1fr)); gap: .75rem; }}
    .metric {{ border: 1px solid #d8dee4; border-radius: 8px; padding: .8rem; background: #f6f8fa; }}
    .metric span {{ display: block; color: #57606a; font-size: .85rem; }}
    .metric strong {{ display: block; font-size: 1.4rem; margin-top: .2rem; }}
    section {{ margin-top: 1.5rem; }}
    li {{ margin: .35rem 0; }}
  </style>
</head>
<body>
<main>
  <h1>NoteWeave Report</h1>
  <div class="grid">
    {card_html}
  </div>
  <section><h2>Findings</h2>{findings_html}</section>
  <section><h2>Quality Issues</h2>{issues_html}</section>
  <section><h2>Broken Links</h2>{broken_html}</section>
  <section><h2>Notes</h2>{notes_html}</section>
</main>
</body>
</html>
"""


def _list_html(items: object) -> str:
    values = list(items)
    if not values:
        return "<p>None</p>"
    return "<ul>" + "".join(f"<li>{escape(str(item))}</li>" for item in values) + "</ul>"
