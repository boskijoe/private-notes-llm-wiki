"""
generate_wiki_page.py
---------------------
Phase 5 — Generate a formatted Markdown wiki page from a note and its concepts.

Inspired by Karpathy's LLM Wiki pattern:
  - The LLM writes and maintains the wiki layer.
  - Raw notes are immutable source-of-truth.
  - The wiki is a persistent, compounding artifact.
  - You browse in Obsidian; the LLM writes; the wiki grows.

What this module does:
  1. Takes a note dict and a concepts dict.
  2. Asks the LLM to write one key insight paragraph.
  3. Assembles a full wiki page in Python (reliable structure)
     with the LLM-written insight embedded inside it.
  4. Saves the page to WIKI_OUTPUT_PATH with a clean filename.

The page structure:
  - YAML frontmatter (title, tags, source, date)
  - Summary  ← from extract_concepts
  - Key Insight ← LLM-written synthesis paragraph
  - Key Concepts ← from extract_concepts
  - Entities & Tools ← from extract_concepts
  - Related Topics ← as Obsidian [[wikilinks]]
  - Source ← backlink to the original note file
"""

from datetime import date
from pathlib import Path

from app.config import WIKI_OUTPUT_PATH
from app.ollama_client import generate


# ── LLM prompt for synthesis ──────────────────────────────────────────────────

def build_insight_prompt(note_body: str, concepts: dict) -> str:
    """
    Ask the LLM for one short insight paragraph.

    We build most of the wiki page in Python (reliable, consistent).
    Only the insight section is LLM-generated — the part that benefits
    most from synthesis thinking.
    """
    topics_str = ", ".join(concepts.get("topics", ["this topic"]))
    return f"""You are writing a concise wiki entry about: {topics_str}.

Write ONE paragraph (3-4 sentences) capturing the most important insight
from the note below. Focus on why it matters or how the ideas connect.
Be direct. Do not repeat the summary sentence. No preamble.

Note:
{note_body}
"""


# ── Page assembler ────────────────────────────────────────────────────────────

def assemble_page(note: dict, concepts: dict, insight: str) -> str:
    """
    Assemble the complete wiki Markdown page.

    Building the page structure in Python keeps the format consistent
    across all generated pages regardless of model quality or mood.
    """
    today = date.today().isoformat()
    title = note["title"]
    tags = concepts.get("topics", note.get("tags", []))
    source_file = note["filename"]
    source_stem = Path(source_file).stem   # "python-basics" without .md

    # YAML tag list
    tags_yaml = ", ".join(f'"{t}"' for t in tags)

    # Bullet lists for concepts and entities
    concepts_bullets = "\n".join(f"- {c}" for c in concepts.get("concepts", []))
    entities_bullets = "\n".join(f"- {e}" for e in concepts.get("entities", []))

    # Obsidian wikilinks for related topics
    related_links = "\n".join(f"- [[{t}]]" for t in concepts.get("topics", []))

    page = f"""---
title: "{title}"
tags: [{tags_yaml}]
source: "{source_file}"
generated: "{today}"
type: wiki-page
---

# {title}

## Summary

{concepts.get("summary", "_No summary extracted._")}

## Key Insight

{insight.strip()}

## Key Concepts

{concepts_bullets if concepts_bullets else "_None extracted._"}

## Entities & Tools

{entities_bullets if entities_bullets else "_None extracted._"}

## Related Topics

{related_links if related_links else "_None extracted._"}

---

## Source

Generated from: [[{source_stem}]]
Original file: `{source_file}`
"""
    return page


# ── File saver ────────────────────────────────────────────────────────────────

def save_page(content: str, title: str) -> Path:
    """
    Save a wiki page to WIKI_OUTPUT_PATH.

    Converts the title to a safe filename:
      "Python Basics" → "python-basics.md"

    Creates WIKI_OUTPUT_PATH if it doesn't exist yet.
    Returns the path of the saved file.
    """
    WIKI_OUTPUT_PATH.mkdir(parents=True, exist_ok=True)

    filename = title.lower().replace(" ", "-").replace("/", "-") + ".md"
    output_path = WIKI_OUTPUT_PATH / filename
    output_path.write_text(content, encoding="utf-8")
    return output_path


# ── Main function ─────────────────────────────────────────────────────────────

def generate_page(note: dict, concepts: dict, client: str = "local") -> str:
    """
    Generate a full wiki page for a note.

    Parameters
    ----------
    note     : dict — from load_notes.load_notes()
    concepts : dict — from extract_concepts.extract()

    Returns
    -------
    str — complete Markdown wiki page content.
    """
    prompt = build_insight_prompt(note["body"], concepts)
    # Route to the right inference backend based on the privacy decision
    if client == "cloud":
        from app import cloud_client
        insight = cloud_client.generate(prompt)
    else:
        insight = generate(prompt)
    return assemble_page(note, concepts, insight)


# ── Run directly to test ──────────────────────────────────────────────────────

if __name__ == "__main__":
    from app.load_notes import load_notes
    from app.extract_concepts import extract

    notes = load_notes()
    if not notes:
        print("No notes found.")
    else:
        note = notes[0]
        print(f"Note      : {note['title']}")
        print(f"File      : {note['filename']}")
        print("-" * 50)

        print("Step 1/2  Extracting concepts...")
        concepts = extract(note)
        print(f"  Topics  : {concepts['topics']}")
        print(f"  Summary : {concepts['summary'][:70]}...")

        print("Step 2/2  Generating wiki page...")
        page_content = generate_page(note, concepts)

        saved = save_page(page_content, note["title"])

        print(f"\n✅ Saved to: {saved}")
        print(f"\n{'─' * 50}")
        print(page_content[:500])
        print("  ...")
