# CLAUDE.md — Instructions for Claude Code

This file tells Claude Code how to assist with this project.
Read it before making any changes.

---

## What this project is

A **local-first, privacy-preserving LLM assistant** that:
- Reads Markdown notes from an Obsidian vault
- Extracts concepts, topics, and summaries using a local LLM (Ollama)
- Generates linked Markdown wiki pages
- Keeps all private data on the local machine

---

## Developer profile

- Python beginner+ / early intermediate
- GitHub beginner
- Terminal basics only
- Familiar with Markdown and Obsidian
- Local LLMs beginner (Ollama)
- Learning Claude Code for the first time

**Always explain commands before asking the developer to run them.**
**Prefer simple, readable code over clever abstractions.**

---

## Guiding principles

1. **Smallest useful step first** — never skip ahead to complex features.
2. **Explain before implementing** — always describe what a file or function does before writing it.
3. **Privacy is non-negotiable** — never write code that sends real private notes to cloud APIs.
4. **No premature complexity** — no LangChain, no RAG, no Docker, no Postgres, no MCP, no agents until the basic pipeline works end to end.
5. **One milestone = one Git commit** — each phase ends with a commit.
6. **Test on sample notes** — all development uses `data/sample_notes/`. Real vault path comes from `.env`.

---

## Tech stack (current)

| Layer | Tool |
|-------|------|
| Language | Python 3.11+ |
| LLM | Ollama (local) — `llama3` or `mistral` |
| Notes format | Markdown (.md) |
| Output format | Markdown wiki pages |
| Config | python-dotenv + `.env` file |
| Version control | Git + private GitHub repo |

---

## Folder conventions

| Path | Purpose |
|------|---------|
| `app/` | All runnable Python source code |
| `data/sample_notes/` | Fake notes for safe development — OK to commit |
| `data/sample_wiki/` | Generated wiki output — do NOT commit |
| `docs/` | Human-readable project documentation |
| `tests/` | Simple test scripts (no framework yet) |
| `.env` | Local secrets and paths — NEVER commit |

---

## Privacy rules (enforced in code)

- `VAULT_PATH` (real notes) comes from `.env` only — never hardcoded.
- `data/sample_notes/` contains only fake, non-sensitive notes.
- `data/sample_wiki/` is in `.gitignore`.
- No function should POST raw note content to an external URL unless
  it is explicitly behind a `USE_CLOUD=true` flag in `.env`.

---

## Current phase

**Phase 1 — Repo skeleton** ✅ Complete

**Phase 2 — Markdown file loader** 🔜 Next
Goal: `app/load_notes.py` reads all `.md` files from a folder,
returns a list of dicts with `{filename, path, content, word_count}`.

---

## How to run (sample notes only)

```bash
source .venv/bin/activate
python app/load_notes.py
```

---

## Commands Claude Code should know

```bash
# Activate virtual environment
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Run any app module
python app/<module>.py

# Stage and commit
git add -A
git commit -m "Phase N: description"
git push
```

---

## What NOT to do

- Do not use `langchain`, `llama_index`, `haystack`, or similar frameworks yet.
- Do not use Docker.
- Do not connect to any Postgres or vector database.
- Do not add async code until the sync version works.
- Do not hardcode any real file paths from the developer's machine.
- Do not send content from `VAULT_PATH` to any external API.
