# 🗂️ Private Notes / LLM Wiki Assistant

A local-first AI assistant that turns your Markdown / Obsidian notes into a
structured, linked, private wiki — without sending your private data to cloud
services.

---

## What it does

- Reads Markdown notes from an Obsidian vault (or any folder of `.md` files)
- Extracts topics, concepts, and summaries using a local LLM (Ollama)
- Generates linked Markdown wiki pages
- Preserves backlinks to source notes
- Runs entirely on your machine by default

---

## Project status

| Phase | Description | Status |
|-------|-------------|--------|
| 1 | Repo setup | ✅ Done |
| 2 | Markdown file loader | 🔜 Next |
| 3 | Ollama connection | ⬜ Planned |
| 4 | Note summarizer | ⬜ Planned |
| 5 | Wiki page generator | ⬜ Planned |
| 6 | Backlinks & source refs | ⬜ Planned |
| 7 | Simple query/search | ⬜ Planned |
| 8 | Privacy classification | ⬜ Planned |
| 9 | Evaluation set | ⬜ Planned |
| 10 | Optional cloud routing | ⬜ Planned |

---

## Quick start

### 1. Prerequisites

- Python 3.11+
- [Ollama](https://ollama.com) installed and running locally
- A folder of Markdown notes (or use `data/sample_notes/`)

### 2. Clone and set up

```bash
git clone https://github.com/YOUR_USERNAME/private-notes-llm-wiki.git
cd private-notes-llm-wiki
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env               # then edit .env with your paths
```

### 3. Run on sample notes (safe — no private data)

```bash
python app/load_notes.py
```

---

## Privacy rules

- **Never commit your real vault** to this repo.
- Your private notes folder is in `.gitignore`.
- Only `data/sample_notes/` (fake notes) are tracked by Git.
- Cloud AI tools may assist in building the system, but raw private notes
  are never uploaded to them.

See [`docs/privacy.md`](docs/privacy.md) for the full privacy policy.

---

## Folder structure

```
private-notes-llm-wiki/
├── app/                  # All Python source code
│   ├── config.py         # Paths, model settings, env loading
│   ├── load_notes.py     # Read .md files from vault
│   ├── ollama_client.py  # Talk to local Ollama API
│   ├── extract_concepts.py   # LLM concept/entity extraction
│   ├── generate_wiki_page.py # LLM wiki page generation
│   ├── build_wiki.py     # Orchestrate full wiki build
│   └── query_wiki.py     # Simple search/query interface
├── data/
│   ├── sample_notes/     # Fake notes for development (tracked by Git)
│   └── sample_wiki/      # Generated wiki pages (not tracked by Git)
├── docs/
│   ├── architecture.md   # System design
│   ├── privacy.md        # Privacy rules
│   ├── roadmap.md        # Project phases
│   └── evals.md          # Evaluation criteria
├── tests/                # Test scripts
├── .env.example          # Template for environment variables
├── requirements.txt      # Python dependencies
├── CLAUDE.md             # Instructions for Claude Code
└── README.md             # This file
```

---

## License

Private project. Not for public distribution.
