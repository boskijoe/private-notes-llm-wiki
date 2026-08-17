"""
Phase 9 — Evaluation Set
========================
Measures how accurately extract_concepts.py captures each note's key ideas.

HOW IT WORKS
    1. Load hand-crafted gold standards from evals/gold/*.json
    2. Load the corresponding notes from the vault
    3. Run extract() on each note  ← calls Ollama (model must be running)
    4. Score the result against the gold standard using pure Python string matching
    5. Print a per-note breakdown and an overall average

The SCORING step is pure Python — no LLM involved in the comparison itself.

RUN WITH
    source .venv/bin/activate
    # In a separate tab: ollama serve
    python -m evals.run_evals
"""

import json
from pathlib import Path

# Import our existing app modules.
# This works because python -m puts the project root on sys.path.
from app.load_notes import load_notes
from app.extract_concepts import extract


# ---------------------------------------------------------------------------
# load_gold
# ---------------------------------------------------------------------------

def load_gold(gold_dir) -> list:
    """
    Load all JSON gold standard files from the given directory.

    Each file describes what the ideal extraction looks like for one note:
        {
          "note": "python-basics.md",
          "expected": {
            "summary_keywords": ["python", "variables", ...],
            "topics":           ["Python", "Variables", ...],
            "concepts":         ["variable assignment", ...]
          }
        }

    Returns a list of those dicts, sorted by filename for consistent ordering.
    """
    gold_path = Path(gold_dir)

    # glob("*.json") finds every .json file directly inside gold_dir.
    # sorted() makes the run order predictable (alphabetical by filename).
    gold_files = sorted(gold_path.glob("*.json"))

    gold_list = []
    for filepath in gold_files:
        with open(filepath, "r", encoding="utf-8") as f:
            data = json.load(f)   # parse JSON file into a Python dict
            gold_list.append(data)

    return gold_list


# ---------------------------------------------------------------------------
# score_extraction
# ---------------------------------------------------------------------------

def score_extraction(actual: dict, expected: dict) -> dict:
    """
    Compare extract() output to the gold standard expected values.

    Arguments
    ---------
    actual   : dict returned by extract() — keys: summary, topics, concepts, entities
    expected : dict from the gold JSON "expected" field
                 keys: summary_keywords, topics, concepts

    Returns
    -------
    {
      "topic_match":       float,  # fraction of expected topics found in actual (0.0–1.0)
      "keyword_overlap":   float,  # fraction of expected keywords found in actual summary
      "total_score":       float,  # simple average of the two metrics
      "topics_matched":    int,    # raw count — used for the printed "3/5" style report
      "topics_expected":   int,
      "keywords_matched":  int,
      "keywords_expected": int,
    }

    Why substring matching for topics?
        The LLM might return "Language Models" while we expect "LLM", or
        "Python Programming" while we expect "Python". Checking whether either
        string is contained in the other handles most of these variations
        without being so loose that unrelated words match.

    Why simple keyword-in-summary for keyword_overlap?
        The summary is free-form text. Checking for keyword presence (not
        exact phrase match) is the right level of strictness for a 1b model.
    """

    # --- Score 1: Topic match -------------------------------------------
    # Normalise everything to lowercase before comparing.
    expected_topics = [t.lower().strip() for t in expected.get("topics", [])]
    actual_topics   = [t.lower().strip() for t in actual.get("topics",   [])]

    matched_topics = 0
    for exp_t in expected_topics:
        for act_t in actual_topics:
            # Accept a match if either string is a substring of the other.
            # e.g.  exp "python" matches act "python programming"  ✓
            #       exp "llm"    matches act "local llms"          ✓
            if exp_t in act_t or act_t in exp_t:
                matched_topics += 1
                break   # count this expected topic as matched at most once

    # Guard against dividing by zero if gold topics list is somehow empty.
    topic_match = matched_topics / len(expected_topics) if expected_topics else 0.0

    # --- Score 2: Keyword overlap ----------------------------------------
    summary_keywords = [kw.lower().strip() for kw in expected.get("summary_keywords", [])]
    actual_summary   = actual.get("summary", "").lower()

    # For each expected keyword, check whether it appears anywhere in the summary.
    matched_kw = sum(1 for kw in summary_keywords if kw in actual_summary)

    keyword_overlap = matched_kw / len(summary_keywords) if summary_keywords else 0.0

    # --- Total score: simple average ------------------------------------
    total_score = (topic_match + keyword_overlap) / 2

    return {
        "topic_match":       round(topic_match,     4),
        "keyword_overlap":   round(keyword_overlap, 4),
        "total_score":       round(total_score,     4),
        # Raw counts for the "3/5" style printed lines
        "topics_matched":    matched_topics,
        "topics_expected":   len(expected_topics),
        "keywords_matched":  matched_kw,
        "keywords_expected": len(summary_keywords),
    }


# ---------------------------------------------------------------------------
# run_all
# ---------------------------------------------------------------------------

def run_all() -> None:
    """
    Main evaluation runner.

    Steps
    -----
    1. Load all gold standard files from evals/gold/
    2. Load all vault notes with load_notes()
    3. For each gold file: find the note → run extract() → score → print
    4. Print the overall average score at the end
    """
    gold_dir = Path("evals/gold")   # relative to the project root

    # Safety check: warn clearly if the gold folder is missing.
    if not gold_dir.exists():
        print(f"ERROR: Gold standard directory not found: {gold_dir}")
        print("Make sure you are running from the project root.")
        return

    # Load every gold standard file.
    gold_standards = load_gold(gold_dir)

    if not gold_standards:
        print("No .json files found in evals/gold/  — nothing to evaluate.")
        return

    # Load all notes from the vault (uses VAULT_PATH from .env, or the default).
    all_notes = load_notes()

    # Build a lookup dict so we can find each note by filename in one step.
    # Key:   note filename, e.g. "python-basics.md"
    # Value: the full note dict (body, frontmatter, tags, etc.)
    notes_by_filename = {note["filename"]: note for note in all_notes}

    print("=== Evaluation Report ===\n")

    all_total_scores = []   # collect per-note scores → used for the overall average

    for i, gold in enumerate(gold_standards, start=1):
        note_filename = gold["note"]
        expected      = gold["expected"]

        # Look up the note by its filename.
        note = notes_by_filename.get(note_filename)

        if note is None:
            # The gold file references a note that isn't in the vault — skip with warning.
            print(f"[{i}] {note_filename}")
            print(f"    WARNING: note not found in vault — skipping\n")
            continue

        # Run concept extraction.
        # This calls Ollama — make sure `ollama serve` is running.
        # If Ollama is not running, extract() returns empty strings/lists (it never raises).
        # The scores will show as 0% in that case — which is a valid signal.
        print(f"[{i}] {note_filename}")
        print(f"    Extracting... (calling Ollama, may take a few seconds)")
        actual = extract(note)

        # Score this note's extraction against its gold standard.
        scores = score_extraction(actual, expected)

        # Format the numbers as clean percentages for printing.
        topic_pct   = round(scores["topic_match"]     * 100, 1)
        keyword_pct = round(scores["keyword_overlap"] * 100, 1)
        total_pct   = round(scores["total_score"]     * 100, 1)

        m_t  = scores["topics_matched"]     # e.g. 3
        e_t  = scores["topics_expected"]    # e.g. 5
        m_kw = scores["keywords_matched"]   # e.g. 3
        e_kw = scores["keywords_expected"]  # e.g. 4

        print(f"    Topic match:     {m_t}/{e_t}  ({topic_pct}%)")
        print(f"    Keyword overlap: {m_kw}/{e_kw}  ({keyword_pct}%)")
        print(f"    Score:           {total_pct}%\n")

        all_total_scores.append(scores["total_score"])

    # Print the overall average across all successfully evaluated notes.
    if all_total_scores:
        overall_pct = round(sum(all_total_scores) / len(all_total_scores) * 100, 1)
        print(f"Overall average: {overall_pct}%")
    else:
        print("No notes were scored.")


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------
# This block runs when you execute:   python -m evals.run_evals
# It does NOT run when another module does:   from evals.run_evals import ...
if __name__ == "__main__":
    run_all()
