# Architecture

## Overview

The LLM Wiki Assistant is a local pipeline that transforms raw Markdown notes
into a structured, cross-linked wiki. Every stage runs on the developer's
machine. No note content is transmitted to external services by default.

## Data flow

```
[Obsidian Vault / .md files]
         │
         ▼
  load_notes.py          ← reads files, returns list of note dicts
         │
         ▼
  extract_concepts.py    ← calls Ollama locally, extracts topics + summary
         │
         ▼
  generate_wiki_page.py  ← calls Ollama locally, writes wiki Markdown
         │
         ▼
  [data/sample_wiki/]    ← output: linked .md wiki pages
         │
         ▼
  query_wiki.py          ← keyword search over output pages
```

## Key design decisions

| Decision | Rationale |
|----------|-----------|
| Markdown input & output | Plain text, no vendor lock-in, works with Obsidian |
| Ollama for LLM calls | Fully local, no API key, no cost, privacy-safe |
| `.env` for vault path | Real notes path never hardcoded or committed |
| No framework yet | Simple scripts are easier to debug and understand |
| One file per phase | Each module has a single responsibility |

## Future layers (not built yet)

- **Phase 8** — Privacy classifier: tag notes before any cloud call.
- **Phase 9** — Evaluation set: measure quality of extractions.
- **Phase 10** — Cloud routing: send only non-private notes to stronger models
  when USE_CLOUD=true.
- **Later** — Vector search / RAG for semantic retrieval.
