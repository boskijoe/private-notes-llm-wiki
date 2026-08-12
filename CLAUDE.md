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

Architectural north star: Karpathy's LLM Wiki pattern.
  Layer 1 — Raw sources (immutable `.md` notes in vault)
  Layer 2 — LLM-maintained wiki (generated pages in `data/sample_wiki/`)
  Layer 3 — Human browses in Obsidian; LLM writes; wiki compounds over time

---

## Developer profile

- Python beginner+ / early intermediate
- GitHub beginner
- Terminal basics only
- Familiar with Markdown and Obsidian
- Local LLMs beginner (Ollama with llama3.2:1b)

**Always explain commands before asking the developer to run them.**
**Prefer simple, readable code over clever abstractions.**
**Comment every non-obvious line of code.**

---

## Guiding principles

1. **Smallest useful step first** — never skip ahead.
2. **Explain before implementing** — describe what a file does before writing it.
3. **Privacy is non-negotiable** — never send real notes to cloud APIs.
4. **No premature complexity** — no LangChain, RAG, Docker, Postgres, MCP, agents.
5. **One milestone = one Git commit** — each phase ends with a commit.
6. **Test on sample notes** — all development uses `data/sample_notes/`.
7. **Run as module** — always `python -m app.module_name`, never `python app/module.py`.

---

## Tech stack

| Layer | Tool |
|-------|------|
| Language | Python 3.11+ |
| Virtual env | `.venv/` — activate with `source .venv/bin/activate` |
| LLM | Ollama local — model `llama3.2:1b` |
| Notes format | Markdown (.md) with YAML frontmatter |
| Output format | Markdown wiki pages |
| Config | python-dotenv + `.env` file |
| Dependencies | python-dotenv, requests, pyyaml |
| Version control | Git + private GitHub repo |

---

## Folder conventions

| Path | Purpose |
|------|---------|
| `app/` | All runnable Python source code |
| `data/sample_notes/` | Fake notes for dev — OK to commit |
| `data/sample_wiki/` | Generated wiki output — do NOT commit (gitignored) |
| `docs/` | Human-readable project documentation |
| `tests/` | Simple test scripts |
| `.env` | Local secrets and paths — NEVER commit |

---

## Privacy rules (enforced in code)

- `VAULT_PATH` comes from `.env` only — never hardcoded.
- `data/sample_notes/` contains only fake, non-sensitive notes.
- `data/sample_wiki/` is in `.gitignore`.
- No function should POST raw note content to an external URL unless
  it is explicitly behind `USE_CLOUD=true` in `.env`.

---

## Module status

| Module | Status | What it does |
|--------|--------|--------------|
| `config.py` | ✅ Done | Loads .env, exposes VAULT_PATH, OLLAMA_MODEL, etc. |
| `load_notes.py` | ✅ Done | Reads all .md files, parses frontmatter, returns note dicts |
| `ollama_client.py` | ✅ Done | POSTs to Ollama API, returns text response |
| `extract_concepts.py` | ✅ Done | Extracts summary/topics/concepts/entities via LLM |
| `generate_wiki_page.py` | ✅ Done | Generates + saves Markdown wiki pages |
| `build_wiki.py` | 🔜 Phase 6 | Full pipeline over all notes + index.md + log.md |
| `query_wiki.py` | ⬜ Phase 7 | Keyword search over wiki output |

---

## Current phase

**Phase 6 — Full pipeline (`build_wiki.py`)** 🔜

Goal: `python -m app.build_wiki` processes all notes, generates all wiki pages,
writes `index.md` (page catalog) and appends to `log.md`.

---

## How to run

```bash
source .venv/bin/activate
python -m app.config           # verify paths
python -m app.load_notes       # test note loading
python -m app.ollama_client    # test Ollama connection (ollama serve must be running)
python -m app.extract_concepts # test concept extraction
python -m app.generate_wiki_page  # test wiki page generation
python -m app.build_wiki       # Phase 6: run full pipeline
```

---

## Git workflow

```bash
git add -A
git commit -m "Phase N: short description"
git push
```

---

## What NOT to do

- Do not use `langchain`, `llama_index`, `haystack`, or similar frameworks.
- Do not use Docker.
- Do not connect to Postgres or any vector database.
- Do not add async code until sync version works.
- Do not hardcode any real file paths.
- Do not send content from `VAULT_PATH` to any external API.
- Do not run with `python app/module.py` — always use `python -m app.module`.
