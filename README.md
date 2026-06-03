# NoteWeave

NoteWeave is a small, dependency-free command line tool for keeping Markdown
knowledge bases tidy. It scans a notes directory, builds a searchable index,
checks local Markdown links, and reports unfinished TODO items.

The project is intentionally simple: plain Python, readable output, and no
runtime dependencies. It is meant for personal notes, team runbooks, learning
journals, and public documentation repositories that grow one file at a time.

## Features

- Build an index of Markdown files with titles, headings, tags, and summaries.
- Check relative Markdown links and report broken local references.
- List TODO markers so unfinished work does not disappear inside old notes.
- Export the index as JSON for search pages, static sites, or automation.
- Run without network access or third-party packages.

## Installation

Clone the repository and run the CLI with Python 3.9 or newer:

```bash
python3 -m noteweave --help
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

## Example Output

```text
Found 3 Markdown files
Headings: 12
Tags: python, runbook, markdown
TODOs: 2
Broken links: 0
```

## Why This Exists

Markdown notes are easy to start and surprisingly hard to maintain. Over time,
links rot, titles drift, and useful knowledge becomes difficult to rediscover.
NoteWeave keeps the maintenance loop small enough to run locally before every
commit.

## Contributing

Contributions are welcome. Good first issues include improving Markdown parsing,
adding output formats, expanding tests, or documenting real-world note workflows.

Please keep the tool lightweight and friendly to small open-source repositories.

## License

MIT
