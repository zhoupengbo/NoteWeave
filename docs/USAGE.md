# Usage Guide

This guide shows how NoteWeave fits into a lightweight documentation workflow.

## Create a Config

```bash
python3 -m noteweave init .
```

Edit `noteweave.toml` to tune TODO thresholds, excludes, and quality checks.

## Run a Local Scan

```bash
python3 -m noteweave scan examples/knowledge-base
```

Use this when you want a quick inventory of notes, tags, TODOs, broken links,
or quality issues.

## Generate Reports

```bash
python3 -m noteweave report examples/knowledge-base --output report.md
python3 -m noteweave report examples/knowledge-base --format html --output report.html
```

Markdown reports are useful in pull requests. HTML reports are better for local
review or attaching to CI artifacts.

## Use in CI

```bash
python3 -m noteweave doctor examples/knowledge-base --config noteweave.toml
```

`doctor` exits non-zero when the configured quality gate fails.
