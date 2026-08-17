"""
build_wiki.py — Phase 6

Full pipeline orchestrator. Processes every note in the vault through:
    load_notes → extract_concepts → generate_wiki_page → save_page

After processing all notes it also:
    - Writes index.md  (a catalog of every wiki page)
    - Appends an entry to log.md  (a timestamped build history)

Usage:
    python -m app.build_wiki
"""

import datetime      # For the date stamp in the log entry
from pathlib import Path  # For all file-system operations

# Import only what we built in earlier phases — no new dependencies
from app.config import WIKI_OUTPUT_PATH        # Where wiki pages are saved
from app.load_notes import load_notes          # Reads .md files from the vault
from app.extract_concepts import extract       # Calls LLM to pull out topics/concepts
from app.generate_wiki_page import generate_page, save_page  # Builds + saves wiki page
from app.privacy_classifier import classify  # Phase 8: skip private notes
from app.router import route

# ─────────────────────────────────────────────────────────────────────────────
# Main pipeline
# ─────────────────────────────────────────────────────────────────────────────

def build(vault_path=None) -> dict:
    """
    Full pipeline: load → extract → generate → save, for every note in the vault.

    Arguments:
        vault_path: Path to the notes folder. If None, uses VAULT_PATH from config.

    Returns:
        A dict with three keys:
            processed  — how many notes succeeded end-to-end
            failed     — how many notes hit an error and were skipped
            pages      — list of Path objects for every saved wiki file
    """

    # ── 1. Load every Markdown note from the vault ───────────────────────────
    notes = load_notes(vault_path)
    total = len(notes)
    print(f"Found {total} note(s). Starting wiki build...\n")

    processed = 0           # Incremented each time a note is fully saved
    failed = 0              # Incremented whenever any stage errors out
    skipped   = 0   # Notes intentionally blocked by the privacy classifier
    pages = []              # Grows as pages are saved; returned at the end
    notes_with_concepts = []  # Paired (note, concepts) for building the index

    for i, note in enumerate(notes, start=1):
        # `title` comes from frontmatter if present, otherwise from the filename
        title = note.get("title", note["filename"])
        print(f"[{i}/{total}] {title}")

        # ── Privacy check — must pass before any LLM processing ──────────────
        privacy = classify(note)
        if privacy["status"] == "private":
            reasons = ", ".join(privacy["reasons"])
            print(f"  ⚠ Skipped (private) — {reasons}")
            skipped += 1
            continue  # Do not extract, generate, or save this note

        # Ask the router which inference backend should handle this note
        destination = route(privacy["status"])

        # ── 2. Extract concepts with the local LLM ───────────────────────────
        try:
            concepts = extract(note, client=destination)
            print(f"  ✓ Concepts extracted")
        except Exception as e:
            # A single bad note should not kill the whole build.
            # Print the error and move on to the next note.
            print(f"  ✗ Concept extraction failed: {e}")
            failed += 1
            continue   # Skip the rest of this loop iteration

        # ── 3. Generate the full wiki page content ───────────────────────────
        try:
            page_content = generate_page(note, concepts, client=destination)
        except Exception as e:
            print(f"  ✗ Page generation failed: {e}")
            failed += 1
            continue

        # ── 4. Save the page to WIKI_OUTPUT_PATH ─────────────────────────────
        try:
            saved_path = save_page(page_content, title)
            print(f"  ✓ Wiki page saved → {saved_path}")
            pages.append(saved_path)
            processed += 1
        except Exception as e:
            print(f"  ✗ Save failed: {e}")
            failed += 1
            continue

        # Only add to the index list once the page is confirmed saved
        notes_with_concepts.append((note, concepts))

    print()  # Blank line between per-note output and the summary lines

    # ── 5. Write index.md ─────────────────────────────────────────────────────
    if notes_with_concepts:
        index_content = generate_index(notes_with_concepts)
        index_path = Path(WIKI_OUTPUT_PATH) / "index.md"
        # mkdir with exist_ok=True means: create the folder if missing, or do
        # nothing if it already exists — never raises an error either way
        index_path.parent.mkdir(parents=True, exist_ok=True)
        index_path.write_text(index_content, encoding="utf-8")
        print(f"✓ index.md updated ({len(notes_with_concepts)} entries)")

    # ── 6. Append a timestamped line to log.md ───────────────────────────────
    today = datetime.date.today().isoformat()   # "2026-08-12" format
    log_entry = f"## [{today}] build | {processed} notes processed"
    append_log(log_entry)
    print(f"✓ log.md updated")

    # ── Final summary ─────────────────────────────────────────────────────────
    print(f"\n✅ Build complete. {processed} pages generated in {WIKI_OUTPUT_PATH}")
    if failed > 0:
        print(f"   ⚠  {failed} note(s) had errors — check the output above")

    return {"processed": processed, "skipped": skipped, "failed": failed, "pages": pages}


# ─────────────────────────────────────────────────────────────────────────────
# Index generator
# ─────────────────────────────────────────────────────────────────────────────

def generate_index(notes_with_concepts: list) -> str:
    """
    Build the text content for index.md.

    Each entry looks like:
        ## [Title](slug.md)
        > One-line summary from the LLM
        Tags: tag1, tag2

    Arguments:
        notes_with_concepts: list of (note_dict, concepts_dict) pairs
                             — built up inside build() as pages are saved

    Returns:
        A single string that can be written directly to index.md
    """
    # Collect lines; we'll join them with newlines at the end
    lines = [
        "# Wiki Index",
        "",
        "Auto-generated catalog of all wiki pages.",
        # isoformat() gives "YYYY-MM-DD", which is easy to read and sort
        f"Last updated: {datetime.date.today().isoformat()}",
        "",
        "---",
        "",
    ]

    for note, concepts in notes_with_concepts:
        title = note.get("title", note["filename"])

        # ── Reproduce save_page()'s slugification exactly ────────────────────
        # This is critical: the link in index.md must point to the real filename.
        # If the slug logic here differs from save_page(), links will be broken.
        slug = title.lower().replace(" ", "-")
        # Keep only letters, digits, and hyphens — strip everything else
        slug = "".join(c for c in slug if c.isalnum() or c == "-")
        filename = f"{slug}.md"

        # Pull values with safe fallbacks in case the LLM returned nothing
        summary = concepts.get("summary", "No summary available.")
        tags = note.get("tags", [])
        # Join tags as "tag1, tag2" or show an em-dash if the note has no tags
        tags_str = ", ".join(tags) if tags else "—"

        # Markdown link: [Title](filename.md) opens as a wikilink in Obsidian
        lines.append(f"## [{title}]({filename})")
        lines.append(f"> {summary}")      # Blockquote for the summary
        lines.append(f"Tags: {tags_str}")
        lines.append("")                  # Blank line separates entries

    return "\n".join(lines)


# ─────────────────────────────────────────────────────────────────────────────
# Log writer
# ─────────────────────────────────────────────────────────────────────────────

def append_log(entry: str) -> None:
    """
    Append one line to log.md in WIKI_OUTPUT_PATH.

    Creates log.md (with a header) on the very first run.
    On every subsequent run, adds to the end — never overwrites.
    """
    log_path = Path(WIKI_OUTPUT_PATH) / "log.md"

    # Ensure the output directory exists before trying to write into it
    log_path.parent.mkdir(parents=True, exist_ok=True)

    # If this is the first ever build, create the file with a section header
    if not log_path.exists():
        log_path.write_text("# Build Log\n\n", encoding="utf-8")

    # Open in append mode ("a"): the file pointer starts at the end of the file.
    # Python will add our line after whatever is already there.
    with open(log_path, "a", encoding="utf-8") as f:
        f.write(entry + "\n")


# ─────────────────────────────────────────────────────────────────────────────
# Entry point
# ─────────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    # This block only runs when you call: python -m app.build_wiki
    # Importing here (rather than at the top) keeps the module lightweight
    # when it's imported by other scripts that don't need VAULT_PATH directly.
    from app.config import VAULT_PATH
    print(f"Loading notes from: {VAULT_PATH}")
    build()
