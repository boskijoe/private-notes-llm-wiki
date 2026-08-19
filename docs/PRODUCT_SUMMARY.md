# private-notes-llm-wiki

## Technical Product Summary — v1.0 (Phases 1–10 Complete)

---

## 1. Executive Summary

`private-notes-llm-wiki` is a local-first, privacy-preserving knowledge assistant that reads a personal Obsidian vault, processes each note through a local large language model, and produces a persistent Markdown wiki — a second, structured layer of knowledge that grows alongside the original notes without ever replacing them.

The core insight is that a knowledge worker already has raw material: years of Markdown notes, fleeting ideas, research fragments, and reference pages. The problem is not that the material is missing — it is that it is unlinked, unsummarized, and impossible to survey at a glance. Rather than building a chatbot that retrieves answers on demand, this system builds a wiki that the LLM maintains and the human browses. The wiki compounds over time: every new note that passes through the pipeline contributes a structured page to a growing, inter-linked knowledge base that can be opened in Obsidian and navigated like a reference library.

The system is designed specifically for one developer using Obsidian on a local machine. It runs entirely offline by default. No data leaves the machine unless the user explicitly enables cloud routing and the note passes the privacy classifier. The implementation is deliberately minimal: three third-party dependencies, no framework, no vector database, no containers.

---

## 2. The Core Problem

Personal knowledge management tools solve the capture problem well. Obsidian, Notion, Logseq, and similar apps make it easy to write notes. The harder problem is the accumulation problem: after several years of note-taking, a vault contains hundreds or thousands of loosely related files that are individually useful but collectively overwhelming.

Specific pain points this system addresses:

- **No overview layer.** You can find a note if you remember it exists. You cannot browse your knowledge the way you browse a well-organized wiki.
- **No synthesis across notes.** Related ideas are scattered. The connection between a note on Python list comprehensions and a note on data pipeline performance is visible only to the person who wrote both.
- **No automatic cross-linking.** Obsidian supports `[[wikilinks]]`, but writing them requires manual effort every time a new note is created.
- **No persistent extraction.** Asking an LLM to summarize a note is a one-shot interaction. The answer disappears. The wiki pattern solves this: the extraction result is saved as a file and accumulates.

What the system does not try to solve: it is not a search engine, not a question-answering system, and not a replacement for reading the original notes. It is a structured index and synthesis layer built on top of notes that already exist.

---

## 3. Target User

The system is built for a single specific profile:

- A developer or knowledge worker with an existing Obsidian vault
- Comfortable running Python scripts from a terminal
- Interested in local AI tools and personal automation
- Privacy-conscious: does not want personal notes processed by cloud services by default
- Working on a Mac (the development and test environment)

The CLAUDE.md file characterizes the developer explicitly as "Python beginner+ / early intermediate" and "GitHub beginner." This is reflected in the implementation style: every non-obvious line is commented, commands are explained before being run, and the codebase avoids abstractions that would require understanding how they work before using them.

---

## 4. Architectural Philosophy — The Karpathy LLM Wiki Pattern

The architecture follows Andrej Karpathy's LLM Wiki concept, which structures knowledge work into three distinct layers:

```
Layer 1 — Raw Sources
    Obsidian vault: .md files, immutable, owned by the user
    Written by the human. Never modified by the system.
    Ground truth. The system reads from here but never writes here.

Layer 2 — LLM-Maintained Wiki
    data/sample_wiki/ (or WIKI_OUTPUT_PATH from .env)
    Written by the system. Regenerated on each build.
    Structured Markdown pages: one per non-private note.
    Grows as new notes are added to the vault.
    Also contains index.md (catalog) and log.md (build history).

Layer 3 — Human Interface
    The user opens Layer 2 as an Obsidian vault.
    Browses the wiki using Obsidian's graph view and wikilinks.
    Reads the generated pages, follows [[links]] between topics.
    Does not interact with the LLM directly.
```

**Why this pattern and not retrieval-augmented generation (RAG)?**

RAG systems maintain a vector index of note content and retrieve relevant chunks when a user asks a question. This works well for question-answering, but it has two properties that make it a poor fit here:

1. RAG is reactive — it produces answers on demand. The wiki pattern is proactive — it builds a persistent artifact that exists and can be browsed at any time, even with Ollama offline.
2. RAG requires vector database infrastructure (Postgres + pgvector, Chroma, Pinecone, etc.) and an embedding model. This introduces significant operational complexity for a system that is supposed to run locally on a developer's laptop.

The wiki pattern trades query flexibility for simplicity, persistence, and browsability.

**Why not agents?**

Agent frameworks like LangChain introduce control flow that is determined by the LLM at runtime: the model decides which tools to call and in what order. This is appropriate for complex, open-ended tasks. For the well-defined pipeline of load → classify → extract → generate → save, deterministic Python code is simpler, faster, more testable, and easier to debug.

**Why not LangChain, LlamaIndex, or similar frameworks?**

These frameworks make easy things easier and hard things possible, but they also introduce layers of abstraction that make the code harder to read and extend. For a beginner-to-intermediate Python developer who needs to understand every part of the system, a 50-line module with explicit function calls is more valuable than a 5-line chain that hides what is happening. CLAUDE.md states this explicitly: "No premature complexity — no LangChain, RAG, Docker, Postgres, MCP, agents."

---

## 5. The Pipeline — What Actually Happens

The full pipeline lives in `app/build_wiki.py` and is orchestrated by the `build()` function. Running `python -m app.build_wiki` executes the following steps in sequence.

### Step 1 — Load Notes

```python
notes = load_notes(vault_path)
```

`load_notes()` (in `app/load_notes.py`) scans the vault directory recursively with `glob("**/*.md")`, reads each file with `utf-8` encoding, and splits each file into YAML frontmatter and body text using `parse_frontmatter()`.

Each note becomes a dict:

```python
{
    "filename"    : "python-basics.md",
    "path"        : Path("/full/path/to/python-basics.md"),
    "raw"         : "full file text including frontmatter",
    "body"        : "note content with frontmatter removed",
    "frontmatter" : {"title": "Python Basics", "tags": ["python", "programming"], ...},
    "title"       : "Python Basics",       # from frontmatter, or filename stem
    "tags"        : ["python", "programming", "learning"],  # from frontmatter, or []
    "word_count"  : 312,                   # word count of body only, not frontmatter
}
```

`load_notes()` is a pure reader. It does not classify, filter, or modify notes. Privacy logic is deliberately kept out of this module to maintain clean layer separation.

### Step 2 — Privacy Classification

```python
privacy = classify(note)
if privacy["status"] == "private":
    skipped += 1
    continue
```

`classify()` (in `app/privacy_classifier.py`) runs four checks in priority order against the note dict. It returns:

```python
{
    "status":  "public" | "internal" | "private",
    "reasons": ["frontmatter tag \"private\""]  # empty list if public
}
```

Private notes are `continue`d immediately — they never reach the LLM. Internal notes proceed to the router but are locked to local inference.

### Step 3 — Routing

```python
destination = route(privacy["status"])
```

`route()` (in `app/router.py`) returns `"local"` or `"cloud"` based on two config values and the note's privacy status. This is the single decision point for which inference backend handles the note. Nothing downstream needs to know about `USE_CLOUD` or the privacy level — they just receive `client="local"` or `client="cloud"`.

### Step 4 — Concept Extraction

```python
concepts = extract(note, client=destination)
```

`extract()` (in `app/extract_concepts.py`) builds a structured prompt, sends it to the appropriate inference backend, and parses the labelled response.

It returns:

```python
{
    "summary"  : "A 2-sentence summary of the note.",
    "topics"   : ["python", "programming", "learning"],
    "concepts" : ["dynamic typing", "function definition", "control flow"],
    "entities" : ["Python", "Guido van Rossum"],
}
```

The prompt uses an explicit labelled format (`SUMMARY:`, `TOPICS:`, `CONCEPTS:`, `ENTITIES:`) rather than JSON. The parser reads the response line by line, looking for these labels, and splits comma-separated values into lists. Missing or malformed lines produce empty strings or empty lists rather than errors.

### Step 5 — Wiki Page Generation

```python
page_content = generate_page(note, concepts, client=destination)
```

`generate_page()` (in `app/generate_wiki_page.py`) uses a hybrid approach:

- **LLM task:** Write one "Key Insight" paragraph synthesizing the note's ideas. The prompt specifies exactly 3–4 sentences, no preamble, no repetition of the summary.
- **Python task:** Assemble everything else — the YAML frontmatter block, all section headings, the bullet lists for concepts and entities, the Obsidian wikilinks for related topics, and the backlink to the source note.

This split is deliberate. The LLM contributes synthesis where synthesis is valuable. Python handles structure where consistency is critical.

The assembled page looks like:

```markdown
---
title: "Python Basics"
tags: ["python", "programming", "learning"]
source: "python-basics.md"
generated: "2026-08-19"
type: wiki-page
---

# Python Basics

## Summary

[LLM-extracted 2-sentence summary]

## Key Insight

[LLM-written 3–4 sentence synthesis paragraph]

## Key Concepts

- dynamic typing
- function definition
- control flow

## Entities & Tools

- Python
- Guido van Rossum

## Related Topics

- [[python]]
- [[programming]]
- [[learning]]

---

## Source

Generated from: [[python-basics]]
Original file: `python-basics.md`
```

### Step 6 — Save Page

```python
saved_path = save_page(page_content, title)
```

`save_page()` converts the title to a slug (`"Python Basics"` → `"python-basics.md"`), creates `WIKI_OUTPUT_PATH` if it does not exist, and writes the file with `utf-8` encoding. Returns the `Path` of the saved file.

### Step 7 — Build Index

After all notes are processed, `generate_index()` creates `index.md` — a catalog entry for every generated page with title, summary blockquote, and tag list. The slug logic in `generate_index()` exactly mirrors the slug logic in `save_page()` to ensure links are correct.

### Step 8 — Append to Build Log

`append_log()` writes one timestamped line to `log.md`:

```
## [2026-08-19] build | 3 notes processed
```

If `log.md` does not exist, it is created with a header. Subsequent builds append — never overwrite. This gives a complete build history in a single file.

### Fault Isolation

Each of steps 4, 5, and 6 runs inside its own `try/except Exception` block. If any step fails for a given note, that note increments the `failed` counter and the loop `continue`s to the next note. A single bad note — a malformed response from the LLM, a disk write error — does not abort the entire build.

---

## 6. Privacy Model — The Non-Negotiable Core

Privacy is enforced at two levels: the classification gate and the routing gate. Together they implement a strict information flow policy.

### 6.1 Three Privacy Levels

| Status | Meaning | What happens |
|--------|---------|-------------|
| `public` | No sensitive content detected | Proceeds to extract and generate. May route to cloud if USE_CLOUD=true. |
| `internal` | Contains internal/company-sensitive keywords | Proceeds to extract and generate. Always routed to local Ollama. Never leaves the machine. |
| `private` | Explicitly tagged private, or contains PII or credential patterns | Skipped entirely. No LLM call is made. No wiki page is generated. |

### 6.2 The Four Classification Tiers

`classify()` runs four checks in strict priority order. The first check to fire sets the status; subsequent checks are skipped.

**Check 1 — Frontmatter tags (highest priority)**

If any tag in the note's frontmatter matches the `PRIVATE_TAGS` set, the note is immediately classified private:

```python
PRIVATE_TAGS = {
    "private", "personal", "confidential",
    "secret", "sensitive", "no-cloud", "local-only",
}
```

This is the user's explicit signal. It always overrides automatic detection.

**Check 2 — Regex patterns**

Seven regex patterns scan the note body for structured sensitive data:

```
email address          — standard email format
phone number           — US formats with optional country code
SSN-like number        — NNN-NN-NNNN pattern
credit-card-like number — 16-digit groups
password assignment    — password: or passwd= style
API key or token       — api_key=, access_token=, secret_key=
bearer token           — Authorization: Bearer ...
```

Matching is case-insensitive via `re.search()`, which scans the full body.

**Check 3 — Sensitive keyword phrases**

Ten plain-text phrases are checked against the lowercased body:

```
social security, bank account, routing number, date of birth,
driver license, passport number, medical record,
prescription, diagnosis, credit card
```

**Check 4 — Internal keywords**

Six phrases flag a note as `internal` (not `private` — the note is still processed, but local-only):

```
internal only, company confidential, do not share,
proprietary, internal project, team only
```

### 6.3 The Routing Gate

Even after classification, `router.py` applies an independent gate before any inference call:

```python
def route(note_status: str) -> str:
    if not USE_CLOUD:          # Rule 1: cloud is off by default
        return "local"
    if note_status in ("private", "internal"):  # Rule 2: privacy gate
        return "local"
    if not OLLAMA_API_KEY:     # Rule 3: missing key → graceful fallback
        print("WARNING: USE_CLOUD=true but OLLAMA_API_KEY is not set.")
        return "local"
    return "cloud"             # Rule 4: all checks passed
```

The rules are sequential and additive. `USE_CLOUD=true` alone is not sufficient to send a note to cloud inference — the note must also be classified `public` and an API key must be present.

### 6.4 The Guarantee

The combination of build_wiki.py's `continue` for private notes and router.py's hard `"private"|"internal"` gate means:

- A note tagged `private` reaches **zero** downstream functions. `classify()` fires, the status is checked, `continue` is called, and the loop advances. `extract()` is never called, `generate_page()` is never called, `save_page()` is never called. No file is created.
- A note classified `internal` reaches `extract()` and `generate_page()`, but `route()` returns `"local"` regardless of `USE_CLOUD`, so `ollama_client.generate()` handles both LLM calls locally. The note body never leaves the machine.
- A note classified `public` with `USE_CLOUD=false` (the default) goes to local Ollama only.
- A note classified `public` with `USE_CLOUD=true` and `OLLAMA_API_KEY` set goes to Ollama Cloud. The cloud_client.py docstring notes that Ollama operates a zero data retention policy, but the user's text does leave the machine.

The `VAULT_PATH` variable comes from `.env` only — never hardcoded. `data/sample_wiki/` is in `.gitignore`. `.env` is never committed.

---

## 7. Data Flow Diagram

```
  ┌─────────────────────────────────────────┐
  │  Obsidian Vault  (VAULT_PATH from .env) │
  │  Layer 1 — raw Markdown notes           │
  │  Immutable. System reads, never writes. │
  └─────────────────────┬───────────────────┘
                        │ glob("**/*.md")
                        ▼
              ┌──────────────────┐
              │  load_notes.py   │
              │  parse_frontmatter()          │
              │  Returns: list[note_dict]     │
              └────────┬─────────┘
                       │ note_dict per file
                       ▼
           ┌───────────────────────┐
           │  privacy_classifier.py│
           │  classify(note)       │
           │  Returns: {status,    │
           │            reasons}   │
           └────┬──────────┬───────┘
                │ private  │ public | internal
                ▼          ▼
           [SKIP]   ┌─────────────┐
            continue│  router.py  │
                    │  route(status)           │
                    │  Returns: "local"|"cloud" │
                    └─────┬───────┘
                          │ destination
               ┌──────────┴──────────┐
               │                     │
               ▼                     ▼
  ┌────────────────────┐  ┌─────────────────────┐
  │  ollama_client.py  │  │  cloud_client.py     │
  │  generate(prompt)  │  │  generate(prompt)    │
  │  → localhost:11434 │  │  → api.ollama.com    │
  │  llama3.2:1b       │  │  gemma4:cloud        │
  └────────┬───────────┘  └──────────┬──────────┘
           └──────────┬──────────────┘
                      │ LLM response text
                      ▼
          ┌──────────────────────────┐
          │  extract_concepts.py     │
          │  extract(note, client)   │
          │  build_prompt()          │
          │  parse_response()        │
          │  Returns: concepts_dict  │
          │  {summary, topics,       │
          │   concepts, entities}    │
          └──────────┬───────────────┘
                     │ concepts_dict
                     ▼
         ┌───────────────────────────┐
         │  generate_wiki_page.py    │
         │  generate_page(note,      │
         │    concepts, client)      │
         │  build_insight_prompt()   │
         │  → LLM: Key Insight para  │
         │  assemble_page()          │
         │  → Python: full Markdown  │
         │  save_page()              │
         └──────────┬────────────────┘
                    │ Path object
                    ▼
  ┌─────────────────────────────────────────┐
  │  WIKI_OUTPUT_PATH / (title-slug).md     │
  │  Layer 2 — LLM-maintained wiki          │
  │  One .md file per non-private note      │
  │  + index.md  (catalog)                  │
  │  + log.md    (build history)            │
  └─────────────────────────────────────────┘
                    │
                    ▼
  ┌─────────────────────────────────────────┐
  │  Human browses wiki in Obsidian         │
  │  Layer 3 — knowledge interface          │
  │  Graph view, wikilinks, search          │
  └─────────────────────────────────────────┘
```

---

## 8. Module Inventory

### 8.1 `app/config.py` — Configuration Loader

**What it does:** Loads all settings from the `.env` file and exposes them as module-level constants. Every other module imports from here instead of reading `os.environ` directly.

**Key constants:**

```python
VAULT_PATH      : Path    # Where notes are read from
WIKI_OUTPUT_PATH: Path    # Where wiki pages are written
OLLAMA_BASE_URL : str     # Ollama server address (default: http://localhost:11434)
OLLAMA_MODEL    : str     # Local model name (default: "llama3")
CLOUD_BASE_URL  : str     # Ollama Cloud endpoint (default: https://api.ollama.com)
CLOUD_MODEL     : str     # Cloud model name (default: "gemma4:cloud")
OLLAMA_API_KEY  : str     # Ollama Cloud API key (default: "" = not set)
USE_CLOUD       : bool    # Cloud routing toggle (default: False)
LOG_LEVEL       : str     # Logging level (default: "INFO")
```

**Design decisions:** `VAULT_PATH` has a safe development fallback — if `VAULT_PATH` is not set in `.env`, it falls back to `data/sample_notes/`. This means the system works out of the box for development without requiring a real vault to be configured. The `USE_CLOUD` boolean is derived by checking if the string value equals `"true"` (case-insensitive), which prevents common `.env` mistakes like `USE_CLOUD=True` or `USE_CLOUD=1`.

**Run directly:** `python -m app.config` prints a formatted config check showing all values and a count of `.md` files found at `VAULT_PATH`.

---

### 8.2 `app/load_notes.py` — Markdown File Loader

**What it does:** Scans the vault directory recursively, reads every `.md` file, parses YAML frontmatter, and returns a list of structured note dicts.

**Key function:**

```python
def load_notes(vault_path=None) -> list[dict]
```

**Design decisions:** `load_notes()` is a pure reader. The CLAUDE.md constraint is explicit: "Do not put the privacy classifier inside `load_notes.py` — it is a pure reader." This keeps the module single-responsibility and testable in isolation. `glob("**/*.md")` with `sorted()` makes the scan order alphabetical and deterministic across runs. The `word_count` field counts words in the body only, not the frontmatter, which keeps it meaningful for actual content density.

`parse_frontmatter()` handles three edge cases cleanly: no frontmatter at all (returns `{}, full_text`), a malformed opening `---` with no closing `---` (treats as no frontmatter), and invalid YAML content (prints a warning and returns `{}` — never crashes).

---

### 8.3 `app/ollama_client.py` — Local Inference Client

**What it does:** Sends prompts to the Ollama REST API running on localhost and returns text responses.

**Key function:**

```python
def generate(prompt: str, model: str = None) -> str
```

**API call details:** POSTs to `{OLLAMA_BASE_URL}/api/generate` with `{"model": ..., "prompt": ..., "stream": False}`. `stream: False` forces Ollama to return a single complete response instead of a token stream, which simplifies parsing. Timeout is 60 seconds.

**Error handling:** Three error cases are handled explicitly — `ConnectionError` (Ollama is not running), `Timeout` (model is slow or prompt is too long), and a catch-all `Exception`. All error cases return an error string rather than raising, which means the calling code does not need to wrap `generate()` in a try/except.

**Design decisions:** "Do not put a cloud gate inside `ollama_client.py` — it handles text prompts, not note routing." This module is intentionally dumb: it takes a string, returns a string. Routing decisions happen above it in `router.py`.

---

### 8.4 `app/privacy_classifier.py` — Privacy Gate

**What it does:** Inspects a note dict and returns a privacy classification without making any LLM calls. All checks are deterministic and instant.

**Key function:**

```python
def classify(note: dict) -> dict
# Returns: {"status": "public"|"internal"|"private", "reasons": list[str]}
```

**Design decisions:** The four-tier structure is ordered by precision. Tag-based classification (Check 1) is the most precise because it reflects explicit user intent. Regex-based classification (Check 2) catches structured sensitive data that a user might forget to tag. Keyword-based classification (Checks 3 and 4) catches domain-specific sensitive phrases.

Each check only runs if the previous check did not fire. This avoids redundant work and produces clean single-reason outputs.

The `status` variable is initialized to `"public"` at the start of `classify()` before any checks run. This prevents the `UnboundLocalError` bug that would occur if the function reached the return statement without explicitly setting `status` through all code paths. This was a real bug encountered during Phase 8 development.

`INTERNAL_KEYWORDS` produces `status = "internal"` rather than `"private"`. Internal notes are processed locally (they may be useful for building the wiki) but must never be sent to a cloud model. The distinction between `internal` and `private` encodes a policy: private notes are sensitive enough to skip entirely, internal notes are safe for local processing.

---

### 8.5 `app/router.py` — Inference Backend Router

**What it does:** Given a note's privacy status, decides which inference backend should process it. Returns `"local"` or `"cloud"`.

**Key function:**

```python
def route(note_status: str) -> str
# note_status: "public" | "internal" | "private"
# Returns: "local" | "cloud"
```

**The four rules (in order):**

1. `USE_CLOUD=false` → always `"local"`. Cloud is opt-in, off by default.
2. `note_status in ("private", "internal")` → always `"local"`. Privacy gate, enforced even if USE_CLOUD is true.
3. `OLLAMA_API_KEY` not set → `"local"` with a printed warning. Prevents silent failures.
4. All checks passed → `"cloud"`.

**Design decisions:** This is explicitly "the single place where the routing decision is made." By concentrating the decision here, the rest of the codebase stays ignorant of cloud configuration. `extract_concepts.py` and `generate_wiki_page.py` receive a `client` string and act on it; they do not read `USE_CLOUD` or check privacy status.

The router's docstring includes an AIOS design note: "This router is the right abstraction for a command-dispatching system. Today it chooses between two inference backends. In the future it can dispatch to specialist models, longer-context models, or different cloud providers — all behind the same `route()` call."

---

### 8.6 `app/extract_concepts.py` — Concept Extractor

**What it does:** Builds a structured extraction prompt from a note's body, sends it to the appropriate LLM backend, and parses the labelled response into a concepts dict.

**Key functions:**

```python
def build_prompt(note_body: str) -> str
def parse_response(response: str) -> dict
def extract(note: dict, client: str = "local") -> dict
```

**The prompt format:**

```
Reply in EXACTLY this format — no extra text, no extra lines:
SUMMARY: [2-sentence summary of the main idea]
TOPICS: [3-5 main topics, comma-separated]
CONCEPTS: [3-5 key concepts or ideas, comma-separated]
ENTITIES: [tools, people, or technologies mentioned, comma-separated]
```

**Why labelled format over JSON?** Small models like `llama3.2:1b` are unreliable JSON generators. They frequently produce malformed JSON with missing closing braces, incorrect quoting, or additional commentary around the JSON block. A rigid labelled line format is much easier for a small model to follow and much easier to parse deterministically: split on `\n`, look for the known prefix, take everything after the colon. This is the key prompt engineering decision of the extraction layer.

**The `client` parameter** defaults to `"local"`, which means all existing callers (including `if __name__ == "__main__"` test blocks) continue to work without changes.

---

### 8.7 `app/generate_wiki_page.py` — Wiki Page Generator

**What it does:** Generates a complete, formatted Markdown wiki page from a note dict and its concepts dict. Uses the LLM for one specific task (writing a synthesis paragraph) and Python for everything else (page structure, formatting, wikilinks).

**Key functions:**

```python
def build_insight_prompt(note_body: str, concepts: dict) -> str
def assemble_page(note: dict, concepts: dict, insight: str) -> str
def save_page(content: str, title: str) -> Path
def generate_page(note: dict, concepts: dict, client: str = "local") -> str
```

**The hybrid generation approach:** `generate_page()` calls `build_insight_prompt()` first to produce the prompt, then routes to the appropriate backend to get the insight text, then calls `assemble_page()` to build the complete page. Only the insight paragraph is LLM-generated. The YAML frontmatter, all section headings, bullet lists, wikilinks, and backlinks are built by `assemble_page()` in Python.

This approach is explicitly justified in the module docstring: building the page structure in Python "keeps the format consistent across all generated pages regardless of model quality or mood." An unreliable model response affects at most one section of the page; the rest is always well-formed.

**Slug generation in `save_page()`:** Titles are lowercased, spaces become hyphens, forward slashes become hyphens, and the `.md` extension is appended. The same algorithm runs in `build_wiki.py`'s `generate_index()` to ensure that index links point to the correct files.

**Bug history:** During Phase 10 development, a partially applied patch left `generate_page()` in a broken state: the routing code referenced `prompt` before it was defined, and referenced `ollama_client` as a module name when only `generate` was imported from it. Both would have raised `NameError` at runtime. The fix added `prompt = build_insight_prompt(...)` before the routing block and used `generate(prompt)` (the directly imported function) for the local branch.

---

### 8.8 `app/build_wiki.py` — Pipeline Orchestrator

**What it does:** Full pipeline orchestrator. Runs every note through load → classify → route → extract → generate → save, then writes `index.md` and appends to `log.md`.

**Key function:**

```python
def build(vault_path=None) -> dict
# Returns: {"processed": int, "skipped": int, "failed": int, "pages": list[Path]}
```

**Fault isolation pattern:** Each of the three potentially-failing steps (extract, generate, save) is wrapped in its own `try/except`:

```python
try:
    concepts = extract(note, client=destination)
except Exception as e:
    print(f"  ✗ Concept extraction failed: {e}")
    failed += 1
    continue
```

A single note causing an error increments `failed` and moves to the next note. The build never aborts on a per-note error. This is the correct behavior for a batch processing pipeline — partial output is better than no output.

**Design decisions:** The privacy classifier is called here (in the orchestrator) rather than in `load_notes.py`. This is layer separation: the loader is a pure reader; the orchestrator decides what to do with what was loaded.

---

### 8.9 `app/query_wiki.py` — Wiki Search

**What it does:** Keyword search over all generated wiki pages, ranked by the number of matches in each file.

**Key function:**

```python
def search(query: str, wiki_path=None) -> list[dict]
# Returns: list of {title, filename, snippet, score} sorted by score descending
```

**Scoring:** `score = content.lower().count(query_lower)`. No ranking algorithm, no TF-IDF, no embedding similarity — just occurrence count. For a local wiki with tens of pages and keyword-based lookup, this is sufficient and immediately understandable.

**Snippet extraction:** The `_find_snippet()` helper skips the YAML frontmatter block before searching for the first matching line, so the title line (which often contains the search term) does not win trivially. Lines longer than 120 characters are truncated with ellipsis centered on the match position.

**Exclusions:** `index.md` and `log.md` are excluded from search results. They are meta-files, not content pages.

---

### 8.10 `app/cloud_client.py` — Ollama Cloud Client

**What it does:** Sends prompts to Ollama's cloud inference service at `api.ollama.com`. Functionally identical to `ollama_client.py` except for the base URL and the `Authorization: Bearer` header.

**Key function:**

```python
def generate(prompt: str, model: str = None) -> str
```

**Guard behavior:** If `OLLAMA_API_KEY` is not set, returns an error string immediately without making a network call. This prevents the calling code from hanging on a request that will fail with a 401.

**Error handling:** Three explicit HTTP errors are handled with user-actionable messages — 401 (bad key), 429 (rate limit with explanation that the free tier has a session limit and a suggestion to retry in 5 hours), and generic HTTP errors with the status code. Timeout is 120 seconds (versus 60 for local Ollama) because cloud inference can be slower.

**Privacy note (from docstring):** "Data sent here travels to Ollama's servers. Ollama says prompts are never logged or trained on (zero data retention policy), but your text does leave your machine. That's why the privacy gate exists."

---

### 8.11 `evals/run_evals.py` — Evaluation Runner

See Section 9 (Evaluation System) for full detail.

---

## 9. Evaluation System

### 9.1 Purpose

The evaluation system measures how accurately `extract_concepts.py` identifies key ideas from notes. It exists because the extraction quality is non-trivial to assess visually — a summary might look reasonable but miss the topics that matter for cross-linking. The eval system gives a quantitative signal: "how often does the LLM's extraction agree with what a human reader considers important?"

Evals are also regression detection: if a new prompt or a different model changes extraction quality, the score will move.

### 9.2 Gold Standard Format

Each note has one JSON file in `evals/gold/`:

```json
{
  "note": "python-basics.md",
  "expected": {
    "summary_keywords": ["python", "programming", "variables", "functions"],
    "topics":           ["Python", "Programming", "Variables", "Functions", "Control Flow"],
    "concepts":         ["variable assignment", "function definition", "loops", "data types"]
  }
}
```

The three fields:
- `summary_keywords` — words that should appear in the LLM's summary. Tests whether the summary stays on topic.
- `topics` — the high-level subjects the LLM should identify. Tests the topic extraction.
- `concepts` — specific ideas the LLM should find. Used as context in the gold file but not currently scored in `run_evals.py` (the scoring functions check `topics` and `summary_keywords`).

Gold standards are hand-crafted. They represent a human reader's judgment of what matters in each note and should never be generated automatically.

The three notes covered: `python-basics.md`, `local-llms-ollama.md`, `obsidian-markdown-notes.md`. The `private-test-note.md` is intentionally excluded — it is blocked by the privacy classifier before extraction, so there is nothing to score.

### 9.3 Scoring Metrics

`score_extraction(actual, expected)` computes two metrics:

**Topic match:**
```
matched_topics / len(expected_topics)
```
For each expected topic, the function checks whether it appears as a substring of any actual topic, or any actual topic appears as a substring of it. This bidirectional substring matching handles phrasing variations: expected `"llm"` matches actual `"local llms"`, expected `"Language Models"` matches actual `"LLM"`.

**Keyword overlap:**
```
keywords_in_summary / len(summary_keywords)
```
For each expected keyword, checks whether it appears anywhere in the actual summary string. Case-insensitive. This is appropriate for free-form text: you cannot expect the exact phrase, but you can expect the word to appear somewhere.

**Total score:**
```
(topic_match + keyword_overlap) / 2
```
Simple average. No weighting.

### 9.4 Baseline Target

The target is **≥ 60% overall average** across all evaluated notes. This accounts for the inherent non-determinism of `llama3.2:1b`, which can produce different outputs on consecutive runs. Scores above 80% indicate the model is reliably capturing the core ideas.

The eval runner prints a per-note breakdown:

```
[1] python-basics.md
    Extracting... (calling Ollama, may take a few seconds)
    Topic match:     4/5  (80.0%)
    Keyword overlap: 3/4  (75.0%)
    Score:           77.5%

Overall average: 71.2%
```

### 9.5 Running Evals

```bash
source .venv/bin/activate
# In a separate tab: ollama serve
python -m evals.run_evals
```

Scores vary run-to-run because `llama3.2:1b` is non-deterministic. Track the trend over multiple runs, not individual results.

---

## 10. Configuration Surface

All configuration lives in `.env`. Copy `.env.example` to `.env` and fill in your values. Never commit `.env`.

| Variable | Default | Purpose | Required? |
|----------|---------|---------|-----------|
| `VAULT_PATH` | _(empty)_ | Path to your Obsidian vault. If empty, falls back to `data/sample_notes/` | Optional — falls back to sample notes |
| `WIKI_OUTPUT_PATH` | `data/sample_wiki/` | Where generated wiki pages are written | Optional |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama server address | Optional — change only if Ollama runs on a different port |
| `OLLAMA_MODEL` | `llama3` | Local model name for Ollama | Optional — change to use a different local model |
| `USE_CLOUD` | `false` | Enable cloud routing for public notes | Optional — leave false for fully local operation |
| `OLLAMA_API_KEY` | _(empty)_ | Ollama Cloud API key from ollama.com/settings/keys | Required only if `USE_CLOUD=true` |
| `CLOUD_MODEL` | `gemma4:cloud` | Cloud model to use via Ollama Cloud | Optional — change to use a different cloud model |
| `CLOUD_BASE_URL` | `https://api.ollama.com` | Ollama Cloud API endpoint | Optional — change only if the endpoint changes |
| `LOG_LEVEL` | `INFO` | Logging verbosity: DEBUG, INFO, WARNING, ERROR | Optional |

**Minimum configuration for fully local operation:** Only `VAULT_PATH` needs to be set (and even that is optional if using sample notes).

**Configuration for cloud routing:** Set `USE_CLOUD=true` and `OLLAMA_API_KEY=your_key`. Get a free key at `ollama.com/settings/keys`. Leave `CLOUD_MODEL` and `CLOUD_BASE_URL` at their defaults unless you have a specific reason to change them.

Verify configuration at any time:

```bash
python -m app.config
```

---

## 11. Design Decisions — The Accumulated Decision Log

These are the architectural choices that are locked in and why. Understanding them prevents well-intentioned changes from breaking the system's invariants.

### Labelled LLM output format over JSON

The extraction prompt uses `SUMMARY:`, `TOPICS:`, `CONCEPTS:`, `ENTITIES:` labels instead of asking the LLM to return JSON.

**Why:** `llama3.2:1b` is a small model. In testing, it produced malformed JSON approximately 30–40% of the time — missing closing braces, extra text before or after the JSON block, inconsistent quoting. A labelled line format is easier for a small model to follow and trivial to parse with `str.startswith()` and `str.split(",")`. The parser handles missing labels gracefully (empty string or list) rather than crashing on a `json.JSONDecodeError`.

### Hybrid wiki page generation

`generate_page()` calls the LLM once — for the "Key Insight" paragraph only. Everything else (frontmatter, section headings, bullet lists, wikilinks, backlinks) is built in Python by `assemble_page()`.

**Why:** Page structure needs to be consistent across every generated page regardless of how the LLM is feeling on a given call. If the LLM generates the whole page, formatting will vary — sometimes it will include sections, sometimes not; sometimes it will use different heading levels. By constraining the LLM to a single focused task (write one synthesis paragraph) and handling structure in Python, every wiki page has the same reliable shape. The LLM contributes synthesis where synthesis adds value.

### Privacy classifier in `build_wiki.py`, not `load_notes.py`

`classify()` is called in the orchestrator, not in the loader.

**Why:** `load_notes.py` is a pure reader. Its job is to find files and return their content as structured dicts. If classification were embedded in the loader, the module would have two responsibilities (reading and classifying), and testing either in isolation would be harder. Calling `classify()` in `build_wiki.py` makes the separation clear: load everything, then decide what to do with what you loaded.

### Cloud gate in `router.py`, not `ollama_client.py`

`ollama_client.py` is not aware of cloud configuration or privacy levels.

**Why:** `ollama_client.py` takes a string and returns a string. Adding cloud routing logic to it would mean it needs to know about `USE_CLOUD`, `privacy_classifier`, and `cloud_client` — all concerns that belong above it in the stack. CLAUDE.md states explicitly: "Do not put a cloud gate inside `ollama_client.py` — it handles text prompts, not note routing." The router is the single decision point; everything downstream is ignorant of the routing decision.

### `status = "public"` initialized before all checks in `classify()`

The first line of `classify()` initializes `status = "public"` before any of the four detection checks run.

**Why:** This prevents an `UnboundLocalError`. The variable `status` is only assigned in the conditional blocks for `internal` classification (Check 4) and in the final re-derivation block. Without the initial value, if Python ever evaluated the return statement through a code path that skipped all assignments, it would raise `NameError: name 'status' is not defined`. The initial value makes the default explicit and prevents the bug.

### Per-note `try/except + continue` for fault isolation

Each of the three fallible steps in the `build()` loop (extract, generate, save) is individually wrapped in `try/except`.

**Why:** The pipeline processes every note in the vault. A single bad note — one that causes an LLM error, a disk write failure, or an unexpected response format — should not abort the entire build. Wrapping each step individually means: (a) if extraction fails, the generation and save steps for that note are skipped cleanly, (b) if generation fails, the save step is skipped, (c) all other notes in the vault are unaffected. The `failed` counter tracks how many notes were dropped, and the final summary reports it.

### Three-dependency constraint

`requirements.txt` lists exactly three packages: `python-dotenv`, `requests`, `pyyaml`.

**Why:** Every additional dependency is a maintenance burden, a compatibility risk, and a cognitive overhead for a beginner developer. The three chosen dependencies each cover exactly one unavoidable need: loading `.env` files, making HTTP requests, and parsing YAML. All other functionality is implemented with Python's standard library.

### `python -m app.module_name` convention

All modules are run as `python -m app.module_name`, never as `python app/module.py`.

**Why:** Running with `-m` puts the project root on `sys.path`, which makes the `from app.X import Y` import style work correctly from any working directory. Running with a direct path does not set up `sys.path` the same way and breaks inter-module imports.

---

## 12. Limitations and What Is Explicitly Out of Scope

These are not gaps or bugs. They are deliberate choices.

### No vector search or semantic retrieval

`query_wiki.py` uses keyword occurrence count, not embedding similarity.

**Why by design:** Vector search requires an embedding model, a vector store (Chroma, Pinecone, pgvector, etc.), and an index that must be rebuilt when wiki pages are updated. For a local wiki with tens of pages, this complexity is not justified. Keyword search is fast, readable, and produces useful results for the primary use case (finding pages by known topic words).

**What would need to change to add it:** An embedding model (e.g., `nomic-embed-text` via Ollama), a vector store integration, an index-building step in `build_wiki.py`, and a new search function that computes query embeddings and finds nearest neighbors.

### No incremental builds

Every `build()` call re-processes every note in the vault. There is no caching, no change detection, and no delta updates.

**Why by design:** Incremental builds require tracking which notes have changed (file modification timestamps or content hashes), which pages are stale, and what the dependency graph looks like. For the current scale (4 sample notes, tens of real notes), full rebuilds complete in minutes and the added complexity is not worth it.

**What would need to change to add it:** A build state file (JSON or SQLite) tracking note hashes and their last processed timestamp, and a modified `build()` that skips unchanged notes.

### No live vault watching

There is no file watcher that automatically rebuilds when a note is saved.

**Why by design:** File watching requires a background process (using `watchdog` or similar) and complicates the operational model. The current model is explicit: run `build()` when you want to update the wiki.

### No Obsidian plugin integration

The system does not install into Obsidian as a plugin or communicate with Obsidian through its API.

**Why by design:** An Obsidian plugin requires TypeScript development and Obsidian plugin API knowledge, which is outside the current scope. The system works with Obsidian by writing files to a folder that Obsidian treats as a vault.

### No async code

All LLM calls are synchronous. Notes are processed one at a time.

**Why by design:** Async code is meaningfully more complex than sync code — `async/await`, event loops, concurrent error handling. CLAUDE.md explicitly prohibits async until the sync version is working and tested. For the current scale, sequential processing is sufficient.

### No Docker, no Postgres, no vector database

**Why by design:** Docker adds a mandatory operational step before the system can run. Postgres adds a required service and a schema. A vector database adds both. These are appropriate for production systems serving multiple users. For a single-developer local tool, they add friction without adding value.

### Deferred parking lot

These capabilities are explicitly deferred, not rejected:

- **RAG / semantic search** — deferred until the wiki is large enough that keyword search fails meaningfully
- **LangChain or LlamaIndex** — deferred indefinitely; the current pipeline is too simple to need them
- **MCP (Model Context Protocol)** — noted in CLAUDE.md as prohibited
- **Agents / autonomous task planning** — deferred; deterministic pipeline is sufficient
- **Multi-user access** — out of scope; this is a single-developer tool
- **Web interface** — out of scope; Obsidian is the browser

---

## 13. Roadmap — Where This Goes Next

### Completed Phases (1–10)

| Phase | Deliverable | Status |
|-------|-------------|--------|
| 1 | Repo skeleton: README, CLAUDE.md, .gitignore, .env.example, requirements.txt, stub modules, sample notes | ✅ Complete |
| 2 | `app/load_notes.py` — reads `.md` files, parses frontmatter, returns note dicts | ✅ Complete |
| 3 | `app/ollama_client.py` — sends prompts to local Ollama, returns text responses | ✅ Complete |
| 4 | `app/extract_concepts.py` — extracts summary/topics/concepts/entities via LLM | ✅ Complete |
| 5 | `app/generate_wiki_page.py` — generates + saves Markdown wiki pages | ✅ Complete |
| 6 | `app/build_wiki.py` — full pipeline orchestrator: load → classify → extract → generate → save → index → log | ✅ Complete |
| 7 | `app/query_wiki.py` — keyword search over wiki output, ranked by occurrence count | ✅ Complete |
| 8 | `app/privacy_classifier.py` — 4-tier classifier (tags → regex → keywords → internal), 3 privacy levels | ✅ Complete |
| 9 | `evals/run_evals.py` — gold standards for 3 notes, 2-metric scoring (topic_match + keyword_overlap) | ✅ Complete |
| 10 | `app/router.py` + `app/cloud_client.py` — cloud routing via Ollama Cloud for public notes | ✅ Complete |

### Architectural Foundation for Future Phases

The router abstraction (`route()` → `"local"|"cloud"`) was explicitly designed to extend. The `router.py` docstring calls it "the right abstraction for a command-dispatching system" and notes that it can dispatch to specialist models, longer-context models, or different cloud providers in the future — all without changing any call site.

This points toward an AIOS (AI Operating System) direction: treating the wiki builder not as a single-purpose script but as a dispatch layer that can route different types of notes or tasks to different model backends. A legal note might go to a model with specific legal knowledge; a technical note might go to a coding-specialized model; a long note might go to a longer-context model.

### Nearest Next Direction: Obsidian Integration

The most natural extension of the current system is deeper Obsidian integration:

- **Auto-sync:** Watch the vault for new or modified notes and trigger incremental rebuilds automatically
- **Bi-directional link tracking:** Track which wiki pages reference which source notes and update links when source notes are renamed
- **Obsidian plugin:** Expose build/search/classify actions through Obsidian's command palette without needing a terminal

This direction extends the existing architecture without requiring new dependencies or changing the privacy model.

---

## 14. Sample Notes Reference

The four sample notes in `data/sample_notes/` are the development test set. They are safe to commit (fake, non-sensitive) and cover the classifier's three privacy levels:

| File | Title | Tags | Privacy classification |
|------|-------|------|----------------------|
| `python-basics.md` | Python Basics | python, programming, learning | `public` |
| `local-llms-ollama.md` | Local LLMs with Ollama | llm, ollama, privacy, ai-tools | `public` |
| `obsidian-markdown-notes.md` | Obsidian and Markdown Note-taking | obsidian, markdown, pkm, notes | `public` |
| `private-test-note.md` | Private Test Note | private, personal | `private` (tag + email + phone) |

The `private-test-note.md` hits three detection tiers simultaneously: the `private` frontmatter tag (Check 1), an email address `jane.doe@example.com` (Check 2 regex), and a phone number `555-867-5309` (Check 2 regex). In practice Check 1 fires first and the note is classified private before the regex checks run.

---

## 15. Project File Structure

```
private-notes-llm-wiki/
│
├── app/                         # All runnable Python source code
│   ├── config.py                # Loads .env, exposes constants
│   ├── load_notes.py            # Reads .md files, parses frontmatter
│   ├── ollama_client.py         # POSTs to local Ollama API
│   ├── extract_concepts.py      # LLM extraction: summary, topics, concepts, entities
│   ├── generate_wiki_page.py    # Hybrid wiki page generation
│   ├── privacy_classifier.py    # 4-tier privacy classification
│   ├── build_wiki.py            # Full pipeline orchestrator
│   ├── query_wiki.py            # Keyword search over wiki output
│   ├── router.py                # Routes notes to local or cloud inference
│   └── cloud_client.py          # Sends prompts to Ollama Cloud
│
├── evals/                       # Evaluation scripts and gold standards (committable)
│   ├── gold/
│   │   ├── python-basics.json
│   │   ├── local-llms-ollama.json
│   │   └── obsidian-markdown-notes.json
│   └── run_evals.py             # Loads gold, runs extract(), scores, prints report
│
├── data/
│   ├── sample_notes/            # Fake notes for development (committable)
│   │   ├── python-basics.md
│   │   ├── local-llms-ollama.md
│   │   ├── obsidian-markdown-notes.md
│   │   └── private-test-note.md
│   └── sample_wiki/             # Generated wiki output — gitignored, never committed
│       ├── python-basics.md
│       ├── local-llms-ollama.md
│       ├── obsidian-markdown-notes.md
│       ├── index.md             # Auto-generated catalog
│       └── log.md               # Build history (append-only)
│
├── docs/                        # Human-readable project documentation
│   ├── evals.md                 # Scoring rubric and eval instructions
│   ├── roadmap.md               # Phase-by-phase development plan
│   └── PRODUCT_SUMMARY.md       # This document
│
├── tests/                       # Simple test scripts (currently placeholder)
│
├── .venv/                       # Python virtual environment — gitignored
├── .env                         # Local secrets and paths — NEVER committed, gitignored
├── .env.example                 # Template for .env — safe to commit
├── .gitignore
├── requirements.txt             # Three dependencies: python-dotenv, requests, pyyaml
├── README.md                    # Project overview and usage guide
└── CLAUDE.md                    # Claude Code instructions and project context
```

---

## 16. Principles

The five non-negotiable principles embedded in the codebase:

1. **Privacy first.** The classifier runs before any LLM call. Private notes reach zero LLM functions. The `VAULT_PATH` is never hardcoded. No content goes to a cloud model unless `USE_CLOUD=true` AND the note is classified `public` AND an API key is present. All three conditions must be true simultaneously.

2. **Smallest useful step first.** Each phase delivered one working, testable feature. No phase assumed the previous phase worked perfectly. The eval system (Phase 9) was built specifically to verify that earlier phases produce quality output.

3. **Readable over clever.** Every non-obvious line has a comment. Functions do one thing. The extraction prompt format was chosen because a beginner can read the parser and understand exactly what it does. The routing logic is four sequential if-statements, not a decision matrix.

4. **Fail gracefully, not silently.** The LLM clients never raise — they return error strings. The pipeline never aborts on a single note failure. The classifier always returns a dict even if all checks fail (it returns `"public"` as the safe default). The router always returns a string. Nothing in the system produces an unhandled exception that would leave the user with no output and no explanation.

5. **Local by default.** `USE_CLOUD` defaults to `false`. The `VAULT_PATH` defaults to `data/sample_notes/`. Ollama runs on `localhost`. The system is designed to work entirely offline with no external accounts required. Cloud capability is additive and opt-in, not assumed.
