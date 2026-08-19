# CLAUDE.md — private-notes-llm-wiki
## Persistent context for Claude Code sessions
### Version: v1.0 — Phases 1–10 complete (2026-08-19)

This file tells Claude Code how to assist with this project.
Read it before making any changes.

---

## Project overview

A local-first, privacy-preserving LLM wiki assistant that reads an Obsidian/Markdown
vault, classifies each note for privacy, routes it to the appropriate inference backend,
and generates a structured linked wiki as Markdown output.
Follows Karpathy's 3-layer LLM Wiki pattern: immutable raw notes → LLM-maintained wiki
pages → human browses in Obsidian.
Everything runs offline by default.
Cloud routing (Ollama Cloud) is opt-in via `USE_CLOUD=true` in `.env` and is gated by
the privacy classifier — private and internal notes never leave the machine.

---

## Developer profile

- Python beginner+ / early intermediate
- GitHub beginner (familiar with add / commit / push)
- Terminal basics only
- Familiar with Markdown and Obsidian
- Local LLMs beginner (Ollama with llama3.2:1b)

**Always explain commands before asking the developer to run them.**
**Prefer simple, readable code over clever abstractions.**
**Comment every non-obvious line of code.**
**Describe what a file does before writing it.**

---

## Workflow conventions

- Run modules with `python -m app.module_name` — NEVER `python app/module.py`
- Activate venv first: `source .venv/bin/activate` (venv lives at `.venv/`)
- Start Ollama in a separate terminal tab: `ollama serve`
- One Git commit per phase — no exceptions
- Test before committing

---

## Tech stack

| Item | Detail |
|------|--------|
| Language | Python 3.11+ |
| Virtual env | `.venv/` — activate with `source .venv/bin/activate` |
| LLM (local) | Ollama — model `llama3.2:1b` |
| LLM (cloud) | Ollama Cloud — model `gemma4:cloud` (free tier, opt-in) |
| Notes format | Markdown (.md) with YAML frontmatter |
| Output format | Markdown wiki pages |
| Config | python-dotenv + `.env` file |
| Dependencies | python-dotenv, requests, pyyaml (3 total — keep it that way) |
| Install | `pip install -r requirements.txt` |
| Version control | Git + private GitHub repo |

---

## Folder conventions

| Path | Purpose |
|------|---------|
| `app/` | All runnable Python source code |
| `data/sample_notes/` | Fake notes for dev — OK to commit |
| `data/sample_wiki/` | Generated wiki output — do NOT commit (gitignored) |
| `docs/` | Human-readable project documentation |
| `evals/` | Evaluation scripts and gold standard JSON — OK to commit |
| `tests/` | Simple test scripts |
| `.env` | Local secrets and paths — NEVER commit |

---

## Complete module inventory

### `app/config.py`
Loads all settings from `.env` and exposes them as module-level constants.
Every other module imports from here — never read `os.environ` directly elsewhere.

```python
# Constants exposed:
VAULT_PATH       : Path   # vault folder (falls back to data/sample_notes/)
WIKI_OUTPUT_PATH : Path   # wiki output folder
OLLAMA_BASE_URL  : str    # http://localhost:11434
OLLAMA_MODEL     : str    # llama3.2:1b
CLOUD_BASE_URL   : str    # https://api.ollama.com
CLOUD_MODEL      : str    # gemma4:cloud
OLLAMA_API_KEY   : str    # from ollama.com/settings/keys (empty = not set)
USE_CLOUD        : bool   # False by default
LOG_LEVEL        : str    # INFO by default
```

Test: `python -m app.config`

---

### `app/load_notes.py`
Scans the vault recursively for `.md` files, parses YAML frontmatter, and
returns a list of structured note dicts. Pure reader — no classification here.

```python
def load_notes(vault_path=None) -> list[dict]
# Each dict: {filename, path, raw, body, frontmatter, title, tags, word_count}
```

Test: `python -m app.load_notes`

---

### `app/ollama_client.py`
Sends prompts to local Ollama (`localhost:11434`) and returns text responses.
Handles connection errors, timeouts, and all exceptions — never raises.

```python
def generate(prompt: str, model: str = None) -> str
# Returns response text, or an error string starting with "❌"
```

Test: `python -m app.ollama_client`

---

### `app/extract_concepts.py`
Builds a structured extraction prompt, calls the appropriate LLM backend,
and parses the labelled response into a concepts dict.

```python
def extract(note: dict, client: str = "local") -> dict
# Returns: {summary: str, topics: list, concepts: list, entities: list}
# client="local" → ollama_client.generate()
# client="cloud" → cloud_client.generate()
```

Prompt format uses explicit labels (`SUMMARY:`, `TOPICS:`, etc.) — not JSON.
Test: `python -m app.extract_concepts`

---

### `app/generate_wiki_page.py`
Generates a complete Markdown wiki page. Hybrid approach: LLM writes one
"Key Insight" paragraph; Python assembles all structure (frontmatter, headings,
wikilinks, bullets, backlink). Saves the page to `WIKI_OUTPUT_PATH`.

```python
def generate_page(note: dict, concepts: dict, client: str = "local") -> str
def save_page(content: str, title: str) -> Path
# Title slug: "Python Basics" → "python-basics.md"
```

Test: `python -m app.generate_wiki_page`

---

### `app/privacy_classifier.py`
Four-tier rule-based classifier. No LLM — all checks are deterministic.
Returns one of three statuses. Runs before every LLM call.

```python
def classify(note: dict) -> dict
# Returns: {"status": "public" | "internal" | "private", "reasons": list[str]}
```

Four checks in priority order (first match wins):
1. Frontmatter tags: `private`, `personal`, `confidential`, `secret`, `sensitive`, `no-cloud`, `local-only`
2. Regex patterns: email, phone, SSN-like, credit-card-like, password assignment, API key/token, bearer token
3. Sensitive keyword phrases: social security, bank account, medical record, credit card, etc.
4. Internal keywords: `internal only`, `company confidential`, `proprietary`, etc. → status `internal` (not private)

`private` → note is skipped entirely in `build_wiki.py` (no LLM call, no page).
`internal` → note is processed locally only (router always returns `"local"`).
`public` → note may route to cloud if `USE_CLOUD=true`.

Test: `python -m app.privacy_classifier`

---

### `app/build_wiki.py`
Full pipeline orchestrator: load → classify → route → extract → generate → save → index → log.
Each step is wrapped in its own `try/except` so one bad note doesn't abort the build.

```python
def build(vault_path=None) -> dict
# Returns: {"processed": int, "skipped": int, "failed": int, "pages": list[Path]}
```

Also generates `index.md` (catalog) and appends to `log.md` (build history).
Test: `python -m app.build_wiki`

---

### `app/query_wiki.py`
Keyword search over all generated wiki pages, ranked by occurrence count.
Skips `index.md` and `log.md`. Extracts snippet from body (not frontmatter).

```python
def search(query: str, wiki_path=None) -> list[dict]
# Returns: [{title, filename, snippet, score}] sorted by score descending
```

Test: `python -m app.query_wiki "search term"`

---

### `app/cloud_client.py`
Sends prompts to Ollama Cloud (`api.ollama.com`). Same API format as local Ollama —
only differences are the base URL and an `Authorization: Bearer` header.
Only called by `extract_concepts.py` and `generate_wiki_page.py` when `client="cloud"`.

```python
def generate(prompt: str, model: str = None) -> str
# Guards: returns error string if OLLAMA_API_KEY is not set (no network call made).
# Handles: ConnectionError, Timeout (120s), HTTP 401, HTTP 429.
```

Test: `python -m app.cloud_client` (requires `OLLAMA_API_KEY` set in `.env`)

---

### `app/router.py`
Single decision point for inference routing. Returns `"local"` or `"cloud"`.
Nothing downstream needs to know about `USE_CLOUD` or privacy status.

```python
def route(note_status: str) -> str
# note_status: "public" | "internal" | "private"
# Returns:     "local"  | "cloud"

# Decision rules (in order):
# 1. USE_CLOUD=false → always "local"
# 2. note_status in ("private", "internal") → always "local" (privacy gate)
# 3. OLLAMA_API_KEY not set → "local" with warning
# 4. All passed → "cloud"
```

Test: `python -m app.router`

---

### `evals/run_evals.py`
Loads hand-crafted gold standards from `evals/gold/*.json`, calls `extract()` on each
corresponding note (Ollama must be running), scores the result, and prints a report.

```python
def run_all() -> None
def score_extraction(actual: dict, expected: dict) -> dict
# Returns: {topic_match, keyword_overlap, total_score, topics_matched,
#           topics_expected, keywords_matched, keywords_expected}
```

Scoring:
- `topic_match` = fraction of expected topics found in actual (substring, both directions)
- `keyword_overlap` = fraction of expected keywords present in actual summary
- `total_score` = `(topic_match + keyword_overlap) / 2`

Target: ≥ 60% overall average. Above 80% = reliable. Below 60% = revise prompt or gold.

Test: `python -m evals.run_evals`

---

## Privacy rules (non-negotiable — always enforce)

1. `VAULT_PATH` comes from `.env` only — never hardcoded.
2. `data/sample_notes/` contains only fake, non-sensitive notes — safe to commit.
3. `data/sample_wiki/` is in `.gitignore` — never committed.
4. No module POSTs note content to an external URL unless `USE_CLOUD=true` is explicitly
   set in `.env` AND the note is classified `public`.
5. `classify()` runs before every LLM call — private note content never touches any model,
   local or cloud. Private notes are `continue`d in `build_wiki.py` before `extract()` is called.
6. `internal` and `private` notes always route to local Ollama regardless of `USE_CLOUD`
   setting — this is enforced in `router.py` as Rule 2 and cannot be overridden by config.

---

## Accumulated design decisions

These are locked. Do not change them without understanding why they exist.

### Core pipeline

1. **Smallest useful step first.** Never implement phase N+1 until phase N is committed and tested.
2. **Explain before implementing.** Describe what a file does before writing it.
3. **One milestone = one Git commit.** Each phase ends with a commit.
4. **Test on sample notes.** All development uses `data/sample_notes/` — never the real vault.
5. **Run as module.** `python -m app.module_name` puts the project root on `sys.path` so
   `from app.X import Y` works correctly. Direct `python app/module.py` breaks imports.

### Extraction and prompt design

6. **Labelled LLM output over JSON.** The extraction prompt uses `SUMMARY:`, `TOPICS:`,
   `CONCEPTS:`, `ENTITIES:` labels instead of JSON. `llama3.2:1b` frequently produces
   malformed JSON; a labelled line format is easier for a small model to follow and trivial
   to parse with `str.startswith()`. Missing labels produce empty strings/lists, not crashes.

7. **Hybrid wiki page generation.** `generate_page()` calls the LLM once — for the "Key
   Insight" paragraph only. Everything else (frontmatter, headings, bullet lists, wikilinks,
   backlinks) is assembled by `assemble_page()` in Python. This keeps page structure
   consistent regardless of model quality.

### Layer separation

8. **Classifier in `build_wiki.py`, not `load_notes.py`.** `load_notes.py` is a pure
   reader — its only job is to find files and return structured dicts. Classification is a
   separate concern and belongs in the orchestrator that decides what to do with loaded notes.

9. **Cloud gate in `router.py`, not `ollama_client.py`.** `ollama_client.py` takes a
   string and returns a string — it has no knowledge of cloud configuration or privacy
   levels. Routing is a separate concern with a dedicated module.

### Stability and fault tolerance

10. **`status = "public"` initialized before all checks in `classify()`.** Without the
    initial value, reaching the return statement through a code path that skips all
    assignments raises `NameError`. The default makes the safe case explicit.

11. **Per-note `try/except + continue` for fault isolation.** Each of the three fallible
    steps in `build()` (extract, generate, save) is individually wrapped. A single bad
    note increments `failed` and the loop continues — one error never aborts the full build.

### Evaluation (Phase 9)

12. **Gold standards in `evals/gold/*.json` are hand-crafted — never auto-generate them.**
    Gold standards encode human judgment about what matters in a note. Auto-generating them
    from the same model being evaluated creates circular validation.

13. **`run_evals.py` calls `extract()` (needs Ollama running); the scoring comparison is
    pure Python.** This separation means the scoring logic can be tested and reasoned about
    independently of the LLM.

14. **Topic matching uses substring in both directions.** `exp_t in act_t or act_t in exp_t`
    handles model phrasing variations without being so loose that unrelated words match.
    Example: expected `"llm"` matches actual `"local llms"`.

### Cloud routing (Phase 10)

15. **`cloud_client.py` is the same Ollama `/api/generate` API, not a different provider.**
    The only differences from `ollama_client.py` are the base URL (`api.ollama.com`) and
    an `Authorization: Bearer` header. This means the payload format, response format, and
    error handling patterns are identical.

16. **`router.py` is the ONLY place where the routing decision is made.** `extract()` and
    `generate_page()` receive `client=` and act on it without checking `USE_CLOUD` or
    privacy status. Centralizing this prevents the decision from fragmenting across modules.

17. **`client="local"` default on `extract()` and `generate_page()`.** All existing call
    sites — including module `__main__` test blocks — continue to work without changes.
    The default makes local-only usage the safe path.

18. **`config.py` pre-loaded with Phase 10 vars.** `CLOUD_BASE_URL`, `CLOUD_MODEL`, and
    `OLLAMA_API_KEY` are already defined in `config.py`. New sessions do not need to add
    them — they just need to set values in `.env`.

19. **The router is designed to extend.** Today it chooses between two inference backends.
    In the future it can dispatch to specialist models, longer-context models, or additional
    providers — all behind the same `route()` call and `client=` parameter pattern.

---

## Current state

```
v1.0 COMPLETE — all 10 phases committed and pushed.

Phase 1:  Repo skeleton (README, CLAUDE.md, .gitignore, .env.example, requirements.txt)
Phase 2:  load_notes.py — Markdown + YAML frontmatter parser
Phase 3:  ollama_client.py — local Ollama REST client
Phase 4:  extract_concepts.py — LLM concept extraction with labelled prompt format
Phase 5:  generate_wiki_page.py — hybrid wiki page generator (LLM insight + Python structure)
Phase 6:  build_wiki.py — full pipeline orchestrator with index.md and log.md
Phase 7:  query_wiki.py — keyword search over wiki output
Phase 8:  privacy_classifier.py — 4-tier rule-based classifier (tags → regex → keywords → internal)
Phase 9:  evals/ — hand-crafted gold standards + two-metric scoring script
Phase 10: cloud_client.py + router.py — Ollama Cloud routing gate for public notes

Next direction: Obsidian vault integration and AI-OS command system.
```

---

## How to run

```bash
source .venv/bin/activate
ollama serve                          # separate terminal tab — needed for LLM calls

python -m app.config                  # verify paths and config values
python -m app.load_notes              # test note loading
python -m app.ollama_client           # test local Ollama connection
python -m app.extract_concepts        # test concept extraction
python -m app.generate_wiki_page      # test wiki page generation
python -m app.privacy_classifier      # test privacy classification
python -m app.router                  # test routing logic
python -m app.build_wiki              # run full pipeline
python -m app.query_wiki "term"       # search wiki output

python -m app.cloud_client            # test Ollama Cloud (needs OLLAMA_API_KEY in .env)

python -m evals.run_evals             # score extraction quality against gold standards
```

---

## Git workflow

```bash
git add -A
git commit -m "Phase N: short description"
git push origin main
```

---

## Constraints (always active)

- Do not use `langchain`, `llama_index`, `haystack`, or similar frameworks.
- Do not use Docker, Postgres, or any vector database.
- Do not add RAG — use keyword search for now.
- Do not add async code until the sync version is proven.
- Do not hardcode any real file paths.
- Do not send content from `VAULT_PATH` to any external API without the full gate:
  `USE_CLOUD=true` AND note classified `public` AND `OLLAMA_API_KEY` set.
- Do not run with `python app/module.py` — always use `python -m app.module`.
- Do not put the privacy classifier inside `load_notes.py` — it is a pure reader.
- Do not put a cloud gate inside `ollama_client.py` — it handles text prompts, not routing.
- Do not auto-generate gold standards in `evals/gold/` — they must be hand-crafted.
- Do not add agents or autonomous planning — deterministic pipeline only.

Deferred (not rejected — revisit when the simple version stops being sufficient):
  MCP, Obsidian plugin API, SQLite logging, Dataview, file-change watching,
  incremental builds, vector search, web interface.
