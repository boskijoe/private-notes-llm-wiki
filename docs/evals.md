# Evaluation Set — Scoring Rubric

## What it measures

The evaluation set measures how accurately `extract_concepts.py` identifies the key ideas in each note. Each of the three public sample notes has a hand-crafted gold standard in `evals/gold/*.json` that defines the expected topics and summary keywords. The eval runner calls `extract()` on each note (which calls the local Ollama model), then scores the result using two pure-Python metrics: **topic match** — the fraction of expected topics that appear in the extracted topics list, using case-insensitive substring matching to handle small wording variations — and **keyword overlap** — the fraction of expected keywords that appear anywhere in the extracted summary string. The final per-note score is a simple average of those two values, expressed as a percentage.

## Baseline target

Given that `llama3.2:1b` is a small model that can be inconsistent, the project targets **≥ 60% overall average** as a passing baseline. Scores below 60% suggest the extraction prompt or the gold standards need revision. Scores above 80% indicate the model is reliably capturing the core ideas from the notes.

## Scoring cheat-sheet

| Metric | Formula | What it catches |
|--------|---------|----------------|
| Topic match | `matched_topics / expected_topics` | Whether the right subjects were identified |
| Keyword overlap | `keywords_in_summary / total_keywords` | Whether the summary stays on topic |
| Total score | `(topic_match + keyword_overlap) / 2` | Composite quality signal |

Matching is case-insensitive and uses substring comparison in both directions (e.g. expected `"llm"` matches actual `"local llms"`).

## Running the evals

```bash
# 1. Activate your virtual environment
source .venv/bin/activate

# 2. Make sure Ollama is running (in a separate terminal tab)
ollama serve

# 3. Run the eval suite
python -m evals.run_evals
```

The runner will print a per-note breakdown and an overall average.  
Scores vary run-to-run because `llama3.2:1b` is non-deterministic — track the trend, not individual runs.

## Files

| File | Purpose |
|------|---------|
| `evals/gold/python-basics.json` | Expected extraction for `python-basics.md` |
| `evals/gold/local-llms-ollama.json` | Expected extraction for `local-llms-ollama.md` |
| `evals/gold/obsidian-markdown-notes.json` | Expected extraction for `obsidian-markdown-notes.md` |
| `evals/run_evals.py` | Loads gold, runs extract(), scores, prints report |

## What is NOT in the eval set

The `private-test-note.md` is intentionally excluded: it is skipped by the privacy classifier before extraction, so there is nothing to score against.

## Updating gold standards

If you change the sample notes or the extraction prompt, update the relevant JSON file in `evals/gold/` by hand. Gold standards are intentional and human-curated — do not generate them automatically.
