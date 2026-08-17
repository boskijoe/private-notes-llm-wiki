"""
query_wiki.py — Phase 7

Keyword search over all wiki pages in WIKI_OUTPUT_PATH.
Results are ranked by how many times the query appears in each file.

Usage:
    python -m app.query_wiki "search term"
    python -m app.query_wiki ollama
    python -m app.query_wiki local llm      ← multiple words joined into one phrase
"""

import sys          # To read the query from the command line (sys.argv)
from pathlib import Path  # For file-system operations

from app.config import WIKI_OUTPUT_PATH  # Where generated wiki pages live


# ─────────────────────────────────────────────────────────────────────────────
# Public API
# ─────────────────────────────────────────────────────────────────────────────

def search(query: str, wiki_path=None) -> list[dict]:
    """
    Keyword search over all .md files in WIKI_OUTPUT_PATH.

    Arguments:
        query:     The term to search for (case-insensitive).
        wiki_path: Optional path override. Defaults to WIKI_OUTPUT_PATH from config.

    Returns:
        A list of result dicts, sorted by score (highest first):
        [
            {
                "title":    str,   # page title from frontmatter
                "filename": str,   # e.g. "python-basics.md"
                "snippet":  str,   # the first matching line, trimmed to ~120 chars
                "score":    int,   # total number of times the query appears
            },
            ...
        ]
        Empty list if nothing matches or the folder doesn't exist yet.
    """
    # Resolve which folder to search
    search_path = Path(wiki_path) if wiki_path else Path(WIKI_OUTPUT_PATH)

    # Guard: give the user a helpful message if the wiki hasn't been built yet
    if not search_path.exists():
        print(f"Wiki output folder not found: {search_path}")
        print("Run `python -m app.build_wiki` first to generate pages.")
        return []

    query_lower = query.lower()  # Normalise once; reuse in every comparison

    # These are meta-files, not content pages — exclude them from search
    skip_files = {"index.md", "log.md"}

    results = []

    # sorted() makes the scan order predictable (alphabetical by filename)
    for md_file in sorted(search_path.glob("*.md")):
        if md_file.name in skip_files:
            continue

        content = md_file.read_text(encoding="utf-8")

        # Score = total occurrences of the query string in the whole file.
        # .count() is case-sensitive, so we compare lowercase to lowercase.
        score = content.lower().count(query_lower)

        if score == 0:
            continue  # No match — skip to the next file

        title   = _extract_title(content, md_file.name)
        snippet = _find_snippet(content, query_lower)

        results.append({
            "title":    title,
            "filename": md_file.name,
            "snippet":  snippet,
            "score":    score,
        })

    # Sort descending: the file with the most matches comes first
    results.sort(key=lambda r: r["score"], reverse=True)

    return results


# ─────────────────────────────────────────────────────────────────────────────
# Helpers (private — prefixed with _ to signal "internal use only")
# ─────────────────────────────────────────────────────────────────────────────

def _extract_title(content: str, filename: str) -> str:
    """
    Read the title from the YAML frontmatter block at the top of the page.

    Wiki pages start like this:
        ---
        title: Python Basics
        date: 2026-08-13
        ...
        ---

    Falls back to a cleaned-up version of the filename if no title is found.
    """
    if content.startswith("---"):
        # Find the closing "---" that ends the frontmatter.
        # We start searching from index 3 to skip past the opening "---".
        end_of_frontmatter = content.find("---", 3)

        if end_of_frontmatter != -1:
            frontmatter_block = content[3:end_of_frontmatter]
            for line in frontmatter_block.splitlines():
                if line.startswith("title:"):
                    # "title: Python Basics" → strip "title:" → "Python Basics"
                    return line[len("title:"):].strip()

    # Fallback: "python-basics.md" → "Python Basics"
    return Path(filename).stem.replace("-", " ").title()


def _find_snippet(content: str, query_lower: str) -> str:
    """
    Return the first non-trivial line in the BODY of the file that contains
    the query. The YAML frontmatter block at the top is skipped entirely —
    otherwise the title line (which often contains the query) would always
    win, which isn't useful.

    Long lines are trimmed to ~120 chars with an ellipsis so the terminal
    output stays readable.
    """
    MAX_LEN = 120

    # ── Strip the frontmatter before searching ────────────────────────────────
    # Wiki pages start with a "---" block containing metadata.
    # We don't want to match inside it — skip to the body content.
    body = content
    if content.startswith("---"):
        # Find the closing "---" (start looking at index 3 to skip the opening one)
        end_of_frontmatter = content.find("---", 3)
        if end_of_frontmatter != -1:
            # Everything after the closing "---" is the actual page content
            body = content[end_of_frontmatter + 3:]

    # ── Search the body lines for the first match ─────────────────────────────
    for line in body.splitlines():
        stripped = line.strip()

        if not stripped:  # Skip blank lines
            continue

        if query_lower in stripped.lower():
            if len(stripped) <= MAX_LEN:
                return stripped

            # Line is long — centre the visible window around the first match
            pos   = stripped.lower().find(query_lower)
            start = max(0, pos - 40)
            end   = min(len(stripped), pos + 80)

            prefix = "…" if start > 0 else ""
            suffix = "…" if end < len(stripped) else ""
            return f"{prefix}{stripped[start:end]}{suffix}"

    return "(no snippet)"


# ─────────────────────────────────────────────────────────────────────────────
# Terminal output
# ─────────────────────────────────────────────────────────────────────────────

def print_results(query: str, results: list[dict]) -> None:
    """
    Pretty-print the search results to the terminal.
    """
    if not results:
        print(f'\nNo matches found for "{query}".')
        print("Tip: try a shorter or more general keyword.")
        return

    count = len(results)
    label = "page" if count == 1 else "pages"
    print(f'\n🔍 Results for "{query}" — {count} {label} matched:\n')

    for rank, result in enumerate(results, start=1):
        # rank.  Title
        #        File:    filename.md
        #        Matches: N
        #        Snippet: ...
        print(f'  {rank}. {result["title"]}')
        print(f'     File:    {result["filename"]}')
        print(f'     Matches: {result["score"]}')
        print(f'     Snippet: {result["snippet"]}')
        print()  # Blank line between results for readability


# ─────────────────────────────────────────────────────────────────────────────
# Entry point
# ─────────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    # sys.argv is the list of words you typed after `python -m app.query_wiki`.
    # sys.argv[0] is always the module name itself, so the query starts at [1].
    if len(sys.argv) < 2:
        print("Usage:   python -m app.query_wiki <search term>")
        print('Example: python -m app.query_wiki "ollama"')
        print('Example: python -m app.query_wiki local llm')
        sys.exit(1)  # Exit with code 1 signals "something went wrong"

    # Join all extra words so `query_wiki local llm` searches for "local llm"
    query = " ".join(sys.argv[1:])

    results = search(query)
    print_results(query, results)
