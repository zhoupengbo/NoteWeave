# NoteWeave

NoteWeave is a small, dependency-free command line tool for keeping Markdown
knowledge bases tidy. It scans a notes directory, builds a searchable index,
checks local Markdown links, reports unfinished TODO items, and generates a
maintenance report that helps a note repository stay useful over time.

The project is intentionally simple: plain Python, readable output, and no
runtime dependencies. It is meant for personal notes, team runbooks, learning
journals, and public documentation repositories that grow one file at a time.

## Features

- Build an index of Markdown files with titles, headings, tags, and summaries.
- Check relative Markdown links and report broken local references.
- List TODO markers so unfinished work does not disappear inside old notes.
- Detect orphan notes that have no incoming links.
- Build a simple link graph with backlinks and outgoing links.
- Find duplicate titles, missing headings, empty notes, and short notes.
- Validate heading anchors in local Markdown links.
- Read inline links and reference-style Markdown links.
- Generate Markdown health reports for repository maintenance.
- Generate simple HTML reports for local review or CI artifacts.
- Create starter configuration with `noteweave init`.
- Use optional `noteweave.toml` settings for excludes and health thresholds.
- Export the index as JSON for search pages, static sites, or automation.
- Run without network access or third-party packages.

## Installation

Clone the repository and run the CLI with Python 3.9 or newer:

```bash
python3 -m noteweave --help
```

Create a starter config:

```bash
python3 -m noteweave init .
```

## Usage

Scan a notes folder and print a summary:

```bash
python3 -m noteweave scan examples/notes
```

Write a JSON index:

```bash
python3 -m noteweave index examples/notes --output notes-index.json
```

Check local Markdown links:

```bash
python3 -m noteweave links examples/notes
```

List TODO items:

```bash
python3 -m noteweave todos examples/notes
```

Run repository health checks:

```bash
python3 -m noteweave doctor examples/notes
```

Generate a Markdown report:

```bash
python3 -m noteweave report examples/notes --output noteweave-report.md
```

Generate an HTML report:

```bash
python3 -m noteweave report examples/knowledge-base --format html --output noteweave-report.html
```

## Example Output

```text
Found 3 Markdown files
Headings: 5
Words: 85
Tags: python, cli, runbook
TODOs: 2
Broken links: 0
Orphan notes: 0
Quality issues: 0
```

`doctor` turns the same scan into a quick maintenance gate:

```text
Health score: 94/100
- 2 TODO marker(s), threshold is 0
```

`doctor` exits with a non-zero status when broken links are present, TODOs exceed
the configured threshold, or orphan checks are enabled and fail. This makes it
useful for CI while still keeping the human-readable output short.

## Configuration

Create `noteweave.toml` in the notes root to exclude generated files or tune
health checks:

```toml
[tool.noteweave]
exclude = ["drafts/*", "archive/*.md"]
max_todos = 5
min_words = 20
fail_on_orphans = true
fail_on_quality_issues = true
```

The core scanner and configuration reader work with Python 3.9+.

## JSON Index

The JSON index includes enough metadata to build lightweight search pages or
automation:

```json
{
  "notes": [
    {
      "path": "python.md",
      "title": "Python Notes",
      "tags": ["python", "cli"],
      "todo_count": 1,
      "word_count": 36,
      "outgoing_links": [],
      "backlinks": ["README.md"]
    }
  ],
  "orphan_notes": ["runbook.md"],
  "duplicate_titles": {},
  "broken_links": []
}
```

## Why This Exists

Markdown notes are easy to start and surprisingly hard to maintain. Over time,
links rot, titles drift, and useful knowledge becomes difficult to rediscover.
NoteWeave keeps the maintenance loop small enough to run locally before every
commit.

The long-term goal is to make small public knowledge bases easier to maintain
without forcing users into a heavyweight documentation platform. NoteWeave is a
good fit for:

- Engineering notebooks and learning notes.
- Team runbooks and operational playbooks.
- Public Markdown documentation repositories.
- Personal blogs that keep source notes in Git.
- Small open-source projects that want searchable docs without a full site.

## Roadmap

- Better Markdown link parsing for reference-style links and image assets.
- Optional semantic index generation for users who want AI-assisted search.
- Report templates for GitHub Actions summaries.
- Tag normalization suggestions.
- Optional API-backed summary and tag suggestion commands.
- Static HTML report themes.

## Contributing

Contributions are welcome. Good first issues include improving Markdown parsing,
adding output formats, expanding tests, or documenting real-world note workflows.

Please keep the tool lightweight and friendly to small open-source repositories.
See [CONTRIBUTING.md](CONTRIBUTING.md) for setup and development notes.

## License

MIT
