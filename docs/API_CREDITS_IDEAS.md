# Optional API-Backed Ideas

NoteWeave's core remains dependency-free and local-first. API-backed features
can be explored as optional extensions.

## Candidate Features

- Suggest tags for notes that have no tags.
- Summarize long notes into short index snippets.
- Suggest repairs for broken links based on nearby filenames and titles.
- Generate semantic search metadata for static sites.
- Draft pull request summaries for documentation maintenance changes.

## Guardrails

- Keep API calls opt-in.
- Never send notes unless the user explicitly chooses an API-backed command.
- Preserve the existing local-only scanner as the default path.
- Store generated metadata in explicit output files, not hidden state.
