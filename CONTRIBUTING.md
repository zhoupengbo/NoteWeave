# Contributing to NoteWeave

Thanks for considering a contribution. NoteWeave is built for small Markdown
knowledge bases, so changes should keep the tool easy to run and easy to read.

## Development Setup

Use Python 3.9 or newer:

```bash
python3 -m noteweave --help
python3 -m unittest discover -s tests -p "test_*.py" -v
```

No third-party packages are required for runtime or tests.

## Design Principles

- Keep the core CLI dependency-free.
- Prefer readable output over clever formatting.
- Make maintenance problems actionable: include path, line, target, and reason.
- Avoid network calls in the core scanner.
- Keep examples small enough that new contributors can understand them quickly.

## Good First Contributions

- Improve Markdown parsing for more link styles.
- Add report sections for duplicate titles or empty notes.
- Add more examples under `examples/notes`.
- Improve README examples and troubleshooting.
- Add tests for edge cases.

## Pull Request Checklist

- Run the unit tests.
- Run `python3 -m noteweave scan examples/notes`.
- Update README or examples if user-facing behavior changed.
- Keep changes focused and explain the maintenance problem being solved.
