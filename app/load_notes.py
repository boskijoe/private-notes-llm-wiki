"""
load_notes.py
-------------
Phase 2 — Read all .md files from the vault folder.
Returns a list of dicts: {filename, path, content, word_count}.

Status: STUB — not yet implemented.
"""

from app.config import VAULT_PATH


def load_notes(vault_path=None):
    """Load all Markdown notes from vault_path. Returns list of note dicts."""
    raise NotImplementedError("Phase 2: load_notes() not yet implemented.")


if __name__ == "__main__":
    print("load_notes.py — Phase 2 (not yet implemented).")
    print(f"Will read from: {VAULT_PATH}")
