"""
extract_concepts.py
-------------------
Phase 4 — Use the local LLM to extract structured information from a note.

What this module does:
  1. Takes a note dict (from load_notes.py).
  2. Builds a prompt asking Ollama to analyse the note.
  3. Parses the response into a structured dict.

Returns a concepts dict:
  {
    "summary"  : "A 2-sentence summary of the note.",
    "topics"   : ["python", "programming", "learning"],
    "concepts" : ["dynamic typing", "functions", "control flow"],
    "entities" : ["Python", "Guido van Rossum"],
  }
"""

from app.ollama_client import generate
from app.load_notes import load_notes


# ── Prompt builder ────────────────────────────────────────────────────────────

def build_prompt(note_body: str) -> str:
    """
    Build the extraction prompt.

    We use a rigid labelled format (SUMMARY:, TOPICS:, etc.) because small
    models like llama3.2:1b are much more reliable with explicit labels
    than with JSON or free-form text.
    """
    return f"""Read the note below and extract key information.

Reply in EXACTLY this format — no extra text, no extra lines:
SUMMARY: [2-sentence summary of the main idea]
TOPICS: [3-5 main topics, comma-separated]
CONCEPTS: [3-5 key concepts or ideas, comma-separated]
ENTITIES: [tools, people, or technologies mentioned, comma-separated]

Note:
{note_body}
"""


# ── Response parser ───────────────────────────────────────────────────────────

def parse_response(response: str) -> dict:
    """
    Parse the LLM's labelled response into a structured dict.

    Handles missing or malformed lines gracefully — returns empty
    values instead of crashing.
    """
    result = {
        "summary"  : "",
        "topics"   : [],
        "concepts" : [],
        "entities" : [],
    }

    for line in response.splitlines():
        line = line.strip()
        if line.startswith("SUMMARY:"):
            result["summary"] = line[len("SUMMARY:"):].strip()
        elif line.startswith("TOPICS:"):
            raw = line[len("TOPICS:"):].strip()
            result["topics"] = [t.strip() for t in raw.split(",") if t.strip()]
        elif line.startswith("CONCEPTS:"):
            raw = line[len("CONCEPTS:"):].strip()
            result["concepts"] = [c.strip() for c in raw.split(",") if c.strip()]
        elif line.startswith("ENTITIES:"):
            raw = line[len("ENTITIES:"):].strip()
            result["entities"] = [e.strip() for e in raw.split(",") if e.strip()]

    return result


# ── Main function ─────────────────────────────────────────────────────────────

def extract(note: dict, client: str = "local") -> dict:
    """
    Extract concepts and summary from a note dict.

    Parameters
    ----------
    note : dict
        A note dict from load_notes.load_notes().

    Returns
    -------
    dict
        Concepts dict: {summary, topics, concepts, entities}.
    """
    prompt = build_prompt(note["body"])
    # Route to the right inference backend based on the privacy decision
    if client == "cloud":
        from app import cloud_client
        response = cloud_client.generate(prompt)
    else:
        response = generate(prompt)
    return parse_response(response)


# ── Run directly to test ──────────────────────────────────────────────────────

if __name__ == "__main__":
    notes = load_notes()
    if not notes:
        print("No notes found.")
    else:
        note = notes[0]
        print(f"Extracting from: {note['title']}")
        print("-" * 50)

        concepts = extract(note)

        print(f"Summary  : {concepts['summary']}")
        print(f"Topics   : {concepts['topics']}")
        print(f"Concepts : {concepts['concepts']}")
        print(f"Entities : {concepts['entities']}")
        print("-" * 50)
        print("✅ extract_concepts.py working.")
