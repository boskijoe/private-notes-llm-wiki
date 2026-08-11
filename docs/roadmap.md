# Roadmap

## Development philosophy

- Build one phase at a time.
- Each phase ends with a working, testable feature and a Git commit.
- No phase introduces a new tool or framework without a clear reason.
- Complexity is added only when the simple version is working and tested.

---

## Phase 1 — Repo skeleton ✅

**Goal:** A clean, documented project structure ready for development.

Deliverables:
- `README.md`, `CLAUDE.md`, `.gitignore`, `.env.example`, `requirements.txt`
- Stub modules for all planned app files
- Three sample Markdown notes (fake, safe to commit)
- First Git commit pushed to private GitHub repo

---

## Phase 2 — Markdown file loader 🔜

**Goal:** Read `.md` files from a folder and return structured data.

Deliverables:
- `app/load_notes.py` — working `load_notes()` function
- Returns list of dicts: `{filename, path, content, word_count, frontmatter}`
- Test: run against `data/sample_notes/`, print results

---

## Phase 3 — Ollama connection

**Goal:** Send a prompt to local Ollama and get a text response.

Deliverables:
- `app/ollama_client.py` — working `generate()` function
- Handles connection errors gracefully
- Test: `python app/ollama_client.py` → prints a test response from the model

---

## Phase 4 — Note summarizer

**Goal:** Use Ollama to extract topics, key concepts, and a summary from one note.

Deliverables:
- `app/extract_concepts.py` — working `extract()` function
- Returns dict: `{summary, topics, concepts, entities}`
- Test: run against one sample note, print structured output

---

## Phase 5 — Wiki page generator

**Goal:** Use Ollama to generate a formatted wiki page from a note.

Deliverables:
- `app/generate_wiki_page.py` — working `generate_page()` function
- Outputs valid Markdown with wikilinks and backlinks
- Test: generate one page from a sample note, inspect output file

---

## Phase 6 — Full pipeline

**Goal:** Run the complete pipeline end to end on all sample notes.

Deliverables:
- `app/build_wiki.py` — orchestrates load → extract → generate → write
- Writes output to `WIKI_OUTPUT_PATH`
- Test: full build produces one wiki page per sample note

---

## Phase 7 — Simple search

**Goal:** Keyword search over generated wiki pages.

Deliverables:
- `app/query_wiki.py` — working `search()` function
- Test: `python app/query_wiki.py "python"` → prints matching pages

---

## Phase 8 — Privacy classifier

**Goal:** Tag each note as `public / internal / private` before any cloud call.

Deliverables:
- Privacy rules defined and tested
- Classifier blocks cloud calls for `private` notes

---

## Phase 9 — Evaluation set

**Goal:** Measure extraction quality with a small set of known examples.

Deliverables:
- `evals/` folder with test cases
- Scoring script

---

## Phase 10 — Cloud / model routing (optional)

**Goal:** For non-private notes, allow stronger cloud models when needed.

Deliverables:
- Router checks `USE_CLOUD` and note privacy level
- Falls back to Ollama for private notes
