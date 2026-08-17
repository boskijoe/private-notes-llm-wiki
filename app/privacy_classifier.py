"""
privacy_classifier.py — Phase 8

Inspects a note dict (from load_notes) and classifies it as "safe" or "private".

Classification checks, applied in priority order:
  1. Frontmatter tags  — user-controlled (tag: private, personal, confidential…)
  2. Regex patterns    — detects emails, phone numbers, SSN-like numbers, API keys
  3. Sensitive phrases — keyword matches for financial, medical, credential content

No LLM is used — all checks are deterministic and instant.

Usage (standalone test):
    python -m app.privacy_classifier
"""

import re  # Python's built-in regular expression module


# ─────────────────────────────────────────────────────────────────────────────
# Detection rules — edit these to tune the classifier
# ─────────────────────────────────────────────────────────────────────────────

# If any of these strings appear in a note's frontmatter `tags` list,
# the note is immediately classified as private.
PRIVATE_TAGS = {
    "private",
    "personal",
    "confidential",
    "secret",
    "sensitive",
    "no-cloud",
    "local-only",
}

# Regex patterns for structured sensitive data.
# Each entry is a tuple: (pattern_string, human_readable_label).
# re.search() scans the whole body — it doesn't need to match the whole line.
SENSITIVE_PATTERNS = [
    (
        r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b",
        "email address",
    ),
    (
        r"\b(\+?1[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}\b",
        "phone number",
    ),
    (
        r"\b\d{3}-\d{2}-\d{4}\b",
        "SSN-like number",
    ),
    (
        r"\b\d{4}[- ]?\d{4}[- ]?\d{4}[- ]?\d{4}\b",
        "credit-card-like number",
    ),
    (
        r"(?i)\b(password|passwd|pwd)\s*[:=]\s*\S+",
        "password assignment",
    ),
    (
        r"(?i)\b(api[_-]?key|access[_-]?token|secret[_-]?key)\s*[:=]\s*\S+",
        "API key or token",
    ),
    (
        r"(?i)bearer\s+[A-Za-z0-9\-._~+/]+=*",
        "bearer token",
    ),
]

# Plain-text phrases that suggest sensitive content.
# Checked case-insensitively against the lowercased note body.
SENSITIVE_KEYWORDS = [
    "social security",
    "bank account",
    "routing number",
    "date of birth",
    "driver license",
    "passport number",
    "medical record",
    "prescription",
    "diagnosis",
    "credit card",
]

# Notes that reference project-specific or company-internal context.
# Safe to process locally — should never be routed to cloud models.
INTERNAL_KEYWORDS = [
    "internal only",
    "company confidential",
    "do not share",
    "proprietary",
    "internal project",
    "team only",
]

# ─────────────────────────────────────────────────────────────────────────────
# Public API
# ─────────────────────────────────────────────────────────────────────────────

def classify(note: dict) -> dict:
    """
    Inspect a note dict and return a privacy classification.

    Arguments:
        note: a note dict as returned by load_notes.load_notes()

    Returns:
        {
            "status":  "safe" | "private",
            "reasons": list[str]
        }

        "reasons" is empty when status is "safe".
        It contains a short human-readable explanation when status is "private",
        e.g. ['frontmatter tag "private"'] or ['email address'].
    """
    reasons = []
    status  = "public"  # Default — overridden by whichever check fires first

    # Normalise the body to lowercase once — reused in checks 2 and 3
    body       = note.get("body", "")
    body_lower = body.lower()

    # Normalise tags to lowercase for case-insensitive comparison
    tags = [str(t).lower() for t in note.get("tags", [])]

    # ── Check 1: frontmatter tags ─────────────────────────────────────────────
    # This is the user's explicit signal that a note is private.
    # It always takes priority over automatic detection.
    for tag in tags:
        if tag in PRIVATE_TAGS:
            reasons.append(f'frontmatter tag "{tag}"')
            break  # One private tag is enough — stop checking tags

    # ── Check 2: regex patterns ───────────────────────────────────────────────
    # Only run if check 1 didn't already flag the note.
    if not reasons:
        for pattern, label in SENSITIVE_PATTERNS:
            # re.search() returns a match object (truthy) or None (falsy)
            if re.search(pattern, body):
                reasons.append(label)
                break  # First pattern match is enough — stop checking patterns

    # ── Check 3: sensitive keyword phrases ────────────────────────────────────
    # Only run if checks 1 and 2 didn't already flag the note.
    if not reasons:
        for keyword in SENSITIVE_KEYWORDS:
            if keyword in body_lower:
                reasons.append(f'keyword "{keyword}"')
                break  # First keyword match is enough

    # ── Check 4: internal keywords ────────────────────────────────────────────
    # Only runs if the note isn't already flagged as private.
    # "internal" means: process locally, never send to cloud.
    if not reasons:
        for keyword in INTERNAL_KEYWORDS:
            if keyword in body_lower:
                reasons.append(f'keyword "{keyword}"')
                status = "internal"   # Override before the return below
                break

    # Re-derive status now that check 4 may have set it
    if not reasons:
        status = "public"
    elif status != "internal":
        status = "private"

    return {"status": status, "reasons": reasons}


# ─────────────────────────────────────────────────────────────────────────────
# Standalone test — python -m app.privacy_classifier
# ─────────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    from app.load_notes import load_notes
    from app.config import VAULT_PATH

    print("=== Privacy Classifier Test ===\n")
    print(f"Vault: {VAULT_PATH}\n")

    notes = load_notes()

    if not notes:
        print("No notes found. Check your VAULT_PATH in .env")
    else:
        for i, note in enumerate(notes, start=1):
            result  = classify(note)
            title   = note.get("title", note["filename"])
            status  = result["status"].upper()
            icon = "✓" if status == "PUBLIC" else ("〜" if status == "INTERNAL" else "⚠")
            reasons = ", ".join(result["reasons"]) if result["reasons"] else "none"

            print(f"[{i}] {note['filename']}")
            print(f"    {icon} Status:  {status}")
            print(f"    Reasons: {reasons}")
            print()
