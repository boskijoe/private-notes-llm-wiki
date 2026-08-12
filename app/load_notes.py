"""
load_notes.py
-------------
Phase 2 — Read all .md files from the vault folder.

What this module does:
  1. Scans a folder for all .md files (subfolders included).
  2. Parses the YAML frontmatter block at the top of each Obsidian note.
  3. Returns a list of note dicts — one per file — with structured data.

Each note dict contains:
  {
    "filename"    : "python-basics.md",
    "path"        : Path("/full/path/to/python-basics.md"),
    "raw"         : "full file text including frontmatter",
    "body"        : "note content with frontmatter removed",
    "frontmatter" : {"title": "Python Basics", "tags": [...], ...},
    "title"       : "Python Basics",     <- from frontmatter, or filename
    "tags"        : ["python", "llm"],   <- from frontmatter, or []
    "word_count"  : 312,                 <- word count of body only
  }

Usage:
  # Import in another module
  from app.load_notes import load_notes
  notes = load_notes()

  # Or run directly to test
  python app/load_notes.py
"""

import yaml
from pathlib import Path

from app.config import VAULT_PATH


# ── Frontmatter parser ────────────────────────────────────────────────────────

def parse_frontmatter(text: str) -> tuple:
    """
    Split a Markdown file into (frontmatter_dict, body_text).

    Obsidian frontmatter looks like this at the top of a file:

        ---
        title: My Note
        tags: [python, learning]
        created: 2024-01-15
        ---

        # Rest of the note content starts here...

    If no frontmatter block is found, returns ({}, full_text).
    If the YAML is invalid, returns ({}, full_text) and prints a warning.
    """
    # Frontmatter must start at the very first character
    if not text.startswith("---"):
        return {}, text

    # Find the closing --- (search after the opening ---)
    close = text.find("\n---", 3)
    if close == -1:
        # No closing ---, treat as no frontmatter
        return {}, text

    yaml_block = text[3:close].strip()
    body = text[close + 4:].strip()   # skip past \n---

    try:
        metadata = yaml.safe_load(yaml_block) or {}
    except yaml.YAMLError as e:
        print(f"  ⚠️  YAML parse error: {e}")
        metadata = {}

    return metadata, body


# ── Main loader ───────────────────────────────────────────────────────────────

def load_notes(vault_path=None) -> list:
    """
    Load all .md files from vault_path.

    Parameters
    ----------
    vault_path : str or Path, optional
        Folder to scan. Defaults to VAULT_PATH from config (which itself
        defaults to data/sample_notes/ if VAULT_PATH is not set in .env).

    Returns
    -------
    list of dict
        One dict per .md file found. See module docstring for dict shape.
        Returns an empty list if the folder doesn't exist or has no .md files.
    """
    if vault_path is None:
        vault_path = VAULT_PATH

    vault_path = Path(vault_path)

    if not vault_path.exists():
        print(f"❌  Vault path does not exist: {vault_path}")
        return []

    # glob("**/*.md") finds .md files in this folder AND any subfolders
    md_files = sorted(vault_path.glob("**/*.md"))

    if not md_files:
        print(f"⚠️  No .md files found in: {vault_path}")
        return []

    notes = []

    for file_path in md_files:
        raw = file_path.read_text(encoding="utf-8")
        frontmatter, body = parse_frontmatter(raw)

        note = {
            "filename"    : file_path.name,
            "path"        : file_path,
            "raw"         : raw,
            "body"        : body,
            "frontmatter" : frontmatter,
            # Fall back to the filename (without .md) if no title in frontmatter
            "title"       : frontmatter.get("title", file_path.stem),
            # Fall back to empty list if no tags in frontmatter
            "tags"        : frontmatter.get("tags", []),
            # Count words in body only (not frontmatter)
            "word_count"  : len(body.split()),
        }

        notes.append(note)

    return notes


# ── Run directly to test ──────────────────────────────────────────────────────

if __name__ == "__main__":
    print(f"Loading notes from: {VAULT_PATH}")
    print("-" * 50)

    notes = load_notes()

    if not notes:
        print("No notes found. Check your VAULT_PATH in .env.")
    else:
        print(f"Found {len(notes)} note(s):\n")
        for note in notes:
            print(f"  📄  {note['title']}")
            print(f"      File      : {note['filename']}")
            print(f"      Tags      : {note['tags']}")
            print(f"      Words     : {note['word_count']}")
            # Show just the first 80 characters of the body as a preview
            preview = note["body"][:80].replace("\n", " ").strip()
            print(f"      Preview   : {preview}...")
            print()

    print("-" * 50)
    print("✅  load_notes.py complete.")
