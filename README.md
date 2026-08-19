# Private Notes / LLM Wiki Assistant

> Turn your Markdown notes into a structured, linked, private wiki — powered by local AI.

A local-first tool that reads your Obsidian or Markdown notes, extracts topics and
concepts using a local LLM (Ollama), and generates a growing, interlinked wiki.
All private data stays on your machine by default. Cloud inference is available as
an opt-in only for notes you explicitly mark as public.

---

## Architecture

This project implements the **Karpathy LLM Wiki pattern** — a three-layer approach
to knowledge management where the LLM writes and the human browses:

```
Layer 1 — Raw notes (immutable)
    Your Obsidian vault or any folder of .md files.
    These are never modified. They are the source of truth.

Layer 2 — LLM-maintained wiki (generated)
    build_wiki.py processes each note through the pipeline
    and writes a structured Markdown wiki page per note.
    The wiki compounds over time as you add new notes.

Layer 3 — Human browser
    You open the wiki folder in Obsidian and browse.
    Wikilinks and backlinks connect pages automatically.
    The LLM writes; you read and navigate.
```

**Pipeline diagram:**

```
┌─────────────────┐                                    ┌──────────────────┐
│  Obsidian Vault │                                    │  data/wiki/      │
│  (your notes)   │──┐                             ┌──│  *.md wiki pages │
│  Layer 1        │  │                             │  │  index.md        │
└─────────────────┘  │  ┌──────────────────────┐  │  │  log.md          │
                      └─▶│   build_wiki.py      │──┘  └────────┬─────────┘
                         │                      │              │
                         │  load               │              │
                         │    → classify       │              ▼
                         │    → route    ──────│──▶  ┌────────────────┐
                         │    → extract        │     │   Obsidian     │
                         │    → generate       │     │  (browse wiki) │
                         │    → save           │     │   Layer 3      │
                         └──────────┬──────────┘     └────────────────┘
                                    │
                       ┌────────────┴────────────┐
                       │   Local Ollama           │
                       │   (or Ollama Cloud       │
                       │    for public notes,     │
                       │    if USE_CLOUD=true)    │
                       └─────────────────────────┘
```

---

## How it works

When you run `python -m app.build_wiki`, the pipeline executes these steps for
every note in your vault:

### 1. Load — `load_notes.py`

Scans the vault folder recursively for `.md` files. For each file, it parses
the YAML frontmatter block at the top (title, tags, dates) and returns a
structured dict with the title, tags, body text (frontmatter stripped), and
word count. Files with no frontmatter are handled gracefully — the filename
is used as the title.

### 2. Classify — `privacy_classifier.py`

Every note is inspected by the privacy classifier before any LLM call. The
classifier is pure Python (no network calls, no model). It returns one of three
statuses:

- `private` — skip this note entirely. No LLM call, no file written.
- `internal` — process locally only. Never routed to cloud.
- `public` — safe to process; may route to cloud if `USE_CLOUD=true`.

See the [Privacy model](#privacy-model) section for the full classification logic.

### 3. Route — `router.py`

The router reads the note's privacy status and the `USE_CLOUD` environment flag,
then returns `"local"` or `"cloud"`. This is the single place in the codebase
where the routing decision is made — every other module just receives the result.

### 4. Extract — `extract_concepts.py`

Builds a structured prompt and sends it to the chosen backend. The prompt asks
for a response in a rigid labelled format that small models handle reliably:

```
SUMMARY: [2-sentence summary]
TOPICS: [3-5 topics, comma-separated]
CONCEPTS: [3-5 key concepts, comma-separated]
ENTITIES: [tools, people, technologies, comma-separated]
```

The response is parsed line by line into a Python dict. Missing or malformed
lines return empty values instead of crashing.

### 5. Generate — `generate_wiki_page.py`

Asks the LLM to write one key insight paragraph for the note. Python then
assembles the full wiki page: YAML frontmatter (title, tags, source file, date),
a Summary section, the LLM-written Key Insight paragraph, bullet lists of
concepts and entities, Obsidian wikilinks for related topics, and a backlink to
the original source note.

Building the page structure in Python (not the LLM) keeps the format consistent
across every page, regardless of model quality.

### 6. Save — `generate_wiki_page.py / save_page()`

The assembled Markdown is written to `WIKI_OUTPUT_PATH` with a clean, slugified
filename derived from the note title (e.g. `"Python Basics"` → `python-basics.md`).
The output directory is created automatically if it doesn't exist.

### 7. Index and log — `build_wiki.py`

After all notes are processed, two meta-files are updated:

- `index.md` — a catalog of every wiki page, with title, one-line summary, and tags.
- `log.md` — a timestamped build history. Each run appends one line; previous
  runs are never overwritten.

---

## Privacy model

Privacy is enforced in code, not just in policy. The classifier runs before any
LLM call. There is no code path where a private or internal note reaches a model.

### Three levels

| Status | Meaning | What happens |
|--------|---------|-------------|
| `private` | Contains personal or sensitive data | Skipped entirely — no LLM call of any kind |
| `internal` | Contains internal-project language | Processed by local Ollama only — never routed to cloud |
| `public` | No sensitive signals detected | Processed locally by default; cloud opt-in available |

### What the classifier checks

Three detection passes run in priority order. The first pass that fires sets
the status; later passes are skipped.

**Pass 1 — Frontmatter tags (highest priority)**

If a note's `tags:` field in YAML frontmatter contains any of these strings,
it is immediately classified `private`:

```
private, personal, confidential, secret, sensitive, no-cloud, local-only
```

This is the simplest and most reliable control. You decide by tagging your notes.

**Pass 2 — Regex patterns**

The note body is scanned for structured sensitive data:

- Email addresses
- Phone numbers (US format and international)
- SSN-like numbers (`###-##-####`)
- Credit card-like numbers (16-digit sequences)
- Password assignments (`password: xxx`, `pwd=xxx`)
- API keys and access tokens (`api_key=xxx`, `access_token=xxx`)
- Bearer tokens

**Pass 3 — Sensitive keyword phrases**

The note body is scanned for plain-text phrases such as:
`"social security"`, `"bank account"`, `"routing number"`, `"date of birth"`,
`"medical record"`, `"prescription"`, `"credit card"`, and similar.

**Pass 4 — Internal content**

If none of the above fire, a fourth pass checks for internal-project phrases:
`"internal only"`, `"company confidential"`, `"do not share"`, `"proprietary"`,
`"team only"`. These classify the note as `internal` (local-only, not skipped).

### The cloud gate

`USE_CLOUD` defaults to `false`. All processing is local by default.

When `USE_CLOUD=true`:
- `private` notes — still skipped entirely (never changes)
- `internal` notes — still local only (never changes)
- `public` notes — routed to Ollama Cloud **only if** `OLLAMA_API_KEY` is set.
  If the key is missing, the router warns and falls back to local.

Ollama Cloud's zero-data-retention policy means prompts are not logged or used
for training — but your text does leave your machine. That is why the privacy
gate exists.

---

## Installation

### Prerequisites

- Python 3.11+
- [Ollama](https://ollama.com) installed and running locally
- Git

### Steps

```bash
# 1. Clone the repo
git clone <your-repo-url>
cd private-notes-llm-wiki

# 2. Create and activate a virtual environment
python -m venv .venv
source .venv/bin/activate       # Windows: .venv\Scripts\activate

# 3. Install dependencies
#    Three packages only: requests, pyyaml, python-dotenv
pip install -r requirements.txt

# 4. Copy the env template and fill in your values
cp .env.example .env
# Open .env — set VAULT_PATH to your notes folder.
# Leave it blank to use the built-in sample notes.

# 5. Pull the default model (or whichever model you prefer)
ollama pull llama3.2:1b
```

After setup, verify everything loads:

```bash
python -m app.config
```

You should see your vault path, model name, and "Found N .md file(s)".

---

## Configuration

All settings live in `.env`. Copy `.env.example` to get started.
Every variable has a safe default — the project works out of the box.

| Variable | Default | Purpose |
|----------|---------|---------|
| `VAULT_PATH` | *(empty → `data/sample_notes/`)* | Path to your Markdown notes folder |
| `WIKI_OUTPUT_PATH` | `data/sample_wiki/` | Where generated wiki pages are saved |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Local Ollama API endpoint |
| `OLLAMA_MODEL` | `llama3` | Local model name (e.g. `llama3.2:1b`) |
| `USE_CLOUD` | `false` | Set `true` to allow cloud routing for public notes |
| `OLLAMA_API_KEY` | *(empty)* | Ollama Cloud API key — [ollama.com/settings/keys](https://ollama.com/settings/keys) |
| `CLOUD_MODEL` | `gemma4:cloud` | Cloud model to use when `USE_CLOUD=true` |
| `CLOUD_BASE_URL` | `https://api.ollama.com` | Ollama Cloud API base URL |
| `LOG_LEVEL` | `INFO` | Verbosity: `DEBUG`, `INFO`, `WARNING`, `ERROR` |

**Key defaults to know:**

- `VAULT_PATH` being blank means `data/sample_notes/` is used automatically. You can
  try the full pipeline without pointing at your real vault.
- `USE_CLOUD=false` means zero network calls are made to any external service.
  The whole pipeline runs on your machine.
- `OLLAMA_MODEL=llama3` is the config default. You may want to change this to the
  exact model you pulled, e.g. `llama3.2:1b`.

---

## Usage

### Run the full pipeline

```bash
# Terminal 1 — start Ollama (keep this running in the background)
ollama serve

# Terminal 2 — run the wiki build
source .venv/bin/activate
python -m app.build_wiki
```

Expected output:

```
Loading notes from: /path/to/your/notes
Found 4 note(s). Starting wiki build...

[1/4] Local LLMs with Ollama
  ✓ Concepts extracted
  ✓ Wiki page saved → data/sample_wiki/local-llms-with-ollama.md
[2/4] Obsidian and Markdown Note-taking
  ✓ Concepts extracted
  ✓ Wiki page saved → data/sample_wiki/obsidian-and-markdown-note-taking.md
[3/4] Private Test Note
  ⚠ Skipped (private) — frontmatter tag "private"
[4/4] Python Basics
  ✓ Concepts extracted
  ✓ Wiki page saved → data/sample_wiki/python-basics.md

✓ index.md updated (3 entries)
✓ log.md updated

✅ Build complete. 3 pages generated in data/sample_wiki
```

### Search the wiki

Search runs over the generated wiki pages — no model needed.

```bash
python -m app.query_wiki "ollama"
python -m app.query_wiki local llm      # multiple words become one phrase
```

Results are ranked by match frequency and include a snippet from the first
matching line in each page.

### Run evaluations

Evaluations measure how accurately `extract_concepts.py` captures each note's
key ideas, compared to hand-crafted gold standards in `evals/gold/`.

```bash
# Requires Ollama running — evals call extract(), which calls the model
python -m evals.run_evals
```

Two metrics are reported per note:

- **Topic match** — fraction of expected topics found in the extracted list
  (case-insensitive substring comparison to handle small wording variations)
- **Keyword overlap** — fraction of expected keywords found anywhere in the summary

Target: ≥ 60% overall average. Scores vary run-to-run because `llama3.2:1b` is
non-deterministic — track the trend across multiple runs, not individual results.

### Test individual modules

Each module is independently runnable for quick diagnostics:

```bash
python -m app.config                # verify all config vars load correctly
python -m app.load_notes            # scan vault, print note titles and word counts
python -m app.ollama_client         # send a test prompt to local Ollama
python -m app.extract_concepts      # extract concepts from the first vault note
python -m app.generate_wiki_page    # generate one wiki page end-to-end
python -m app.privacy_classifier    # classify every note in the vault and print status
python -m app.query_wiki "python"   # search existing wiki output
python -m app.router                # print routing decisions for each privacy level
python -m app.cloud_client          # test Ollama Cloud (needs API key + USE_CLOUD=true)
```

---

## Module reference

| Module | Phase | Purpose | Key function |
|--------|-------|---------|-------------|
| `app/config.py` | 1 | Loads `.env`, exposes all settings as module-level constants | — |
| `app/load_notes.py` | 2 | Reads `.md` files, parses YAML frontmatter, returns note dicts | `load_notes(vault_path=None) -> list[dict]` |
| `app/ollama_client.py` | 3 | Sends prompts to local Ollama REST API | `generate(prompt, model=None) -> str` |
| `app/extract_concepts.py` | 4 | Extracts summary, topics, concepts, entities via LLM | `extract(note, client="local") -> dict` |
| `app/generate_wiki_page.py` | 5 | Assembles and saves full Markdown wiki pages | `generate_page(note, concepts, client="local") -> str` |
| `app/build_wiki.py` | 6 | Full pipeline orchestrator — load → classify → route → extract → generate → save | `build(vault_path=None) -> dict` |
| `app/query_wiki.py` | 7 | Keyword search over wiki output, ranked by frequency | `search(query, wiki_path=None) -> list[dict]` |
| `app/privacy_classifier.py` | 8 | Tags notes `public` / `internal` / `private` using rules, not a model | `classify(note) -> dict` |
| `evals/run_evals.py` | 9 | Loads gold standards, runs `extract()`, scores and prints report | `run_all()` |
| `app/router.py` | 10 | Decides which inference backend handles a note | `route(note_status) -> "local"\|"cloud"` |
| `app/cloud_client.py` | 10 | Sends prompts to Ollama Cloud API with Bearer auth | `generate(prompt, model=None) -> str` |

---

## Project structure

```
private-notes-llm-wiki/
├── app/                              # All Python source code
│   ├── config.py                     # Loads .env, exposes constants
│   ├── load_notes.py                 # Reads .md files from vault
│   ├── ollama_client.py              # Local Ollama REST client
│   ├── extract_concepts.py           # LLM concept + summary extraction
│   ├── generate_wiki_page.py         # Wiki page assembly and file saving
│   ├── privacy_classifier.py         # Rule-based privacy tagger (no LLM)
│   ├── build_wiki.py                 # Full pipeline orchestrator
│   ├── query_wiki.py                 # Keyword search over wiki output
│   ├── router.py                     # Local vs. cloud routing decision
│   └── cloud_client.py               # Ollama Cloud API client
│
├── data/
│   ├── sample_notes/                 # Four fake notes — safe to commit
│   │   ├── local-llms-ollama.md      # About running LLMs locally with Ollama
│   │   ├── obsidian-markdown-notes.md # About Obsidian and note-taking
│   │   ├── private-test-note.md      # Tagged "private" — skipped by pipeline
│   │   └── python-basics.md          # About Python fundamentals
│   └── sample_wiki/                  # [gitignored] Generated output
│       ├── *.md                      # One page per processed note
│       ├── index.md                  # Auto-generated catalog of all pages
│       └── log.md                    # Timestamped build history
│
├── docs/
│   ├── roadmap.md                    # Phase-by-phase development plan
│   └── evals.md                      # Evaluation scoring rubric
│
├── evals/
│   ├── gold/                         # Hand-crafted expected outputs
│   │   ├── python-basics.json
│   │   ├── local-llms-ollama.json
│   │   └── obsidian-markdown-notes.json
│   └── run_evals.py                  # Loads gold, runs extract(), scores, reports
│
├── .env                              # [gitignored] Your local secrets and paths
├── .env.example                      # Template — copy to .env and fill in
├── .gitignore
├── requirements.txt                  # Three dependencies: requests, pyyaml, python-dotenv
├── CLAUDE.md                         # Instructions for Claude Code
└── README.md                         # This file
```

---

## Roadmap

Phases 1–10 are complete. The core pipeline — load, classify, route, extract, generate, search, evaluate — is fully working.

| Phase | What was built |
|-------|---------------|
| 1 | Repo skeleton, folder structure, sample notes, first commit |
| 2 | Markdown loader with YAML frontmatter parsing |
| 3 | Local Ollama REST client with error handling |
| 4 | LLM concept extraction (summary, topics, concepts, entities) |
| 5 | Wiki page generator with wikilinks, backlinks, YAML frontmatter |
| 6 | Full pipeline orchestrator with index and build log |
| 7 | Keyword search over wiki output, ranked by frequency |
| 8 | Rule-based privacy classifier (tags, regex, keyword phrases) |
| 9 | Evaluation set with gold standards and scoring script |
| 10 | Cloud routing with privacy gate (Ollama Cloud API) |

**What comes next:** deeper Obsidian integration — auto-syncing generated pages
into the vault, bi-directional link tracking between source notes and wiki pages,
and gradually expanding to real vault content as the privacy controls mature.

---

## Principles

These are non-negotiable design constraints, not preferences:

- **Privacy-first** — private and internal notes never reach any external API.
  The classifier runs before any LLM call, in every code path. No exceptions.

- **Local-first** — the full pipeline works with no internet connection. Cloud
  routing is opt-in, off by default, and gated behind an explicit API key and
  a `USE_CLOUD=true` flag you must set yourself.

- **Composable** — every module is independently runnable and testable. You can
  call `load_notes()`, `classify()`, `extract()`, or `search()` in isolation
  without running the full pipeline.

- **Incremental** — one phase = one working feature = one Git commit. No phase
  introduced complexity before the simpler version was working and tested.

- **No framework sprawl** — the only dependencies are `requests`, `pyyaml`, and
  `python-dotenv`. No LangChain, no vector databases, no Docker, no async code.

---

*Private project — not for public distribution.*
