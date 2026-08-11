# Privacy Policy

This document defines the privacy rules for the LLM Wiki Assistant project.

## The core rule

> **Private note content must never be sent to an external API unless the user
> has explicitly set `USE_CLOUD=true` and the note has passed the privacy
> classifier (Phase 8).**

## What "private" means here

Any file inside `VAULT_PATH` is considered private by default. This includes:
- Personal journal entries
- Financial notes
- Health notes
- Business strategy
- Passwords or credentials accidentally captured in notes

`data/sample_notes/` contains **fake notes created for development only**.
These are safe to commit to GitHub.

## Enforcement points

| Layer | Rule |
|-------|------|
| `.gitignore` | `VAULT_PATH` folders are excluded from Git |
| `config.py` | `VAULT_PATH` comes from `.env` only — never hardcoded |
| `ollama_client.py` | Default is local Ollama; cloud requires `USE_CLOUD=true` |
| Phase 8 classifier | Will tag each note as `public / internal / private` |
| Phase 10 router | Only `public` notes may go to cloud models |

## Development rule

When asking Claude Code or any cloud AI tool for help:
- Share code, not note content.
- If you need to show an example, use `data/sample_notes/`.
- Never paste or upload real vault content into a chat window.

## GitHub rule

This is a **private** GitHub repository. Even so:
- `.env` is in `.gitignore`.
- Real vault paths and note content are never committed.
- Only sample data is in the repo.
