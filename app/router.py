"""
Model Router — Phase 10
========================
Decides which client (local Ollama or Ollama Cloud) should process a given note.

This is the single place where the routing decision is made.
Nothing else in the codebase needs to know about USE_CLOUD or note privacy —
they just call route() and get back "local" or "cloud".

The logic:

    USE_CLOUD=false (default)
        → always "local"
        → ollama runs on your machine, no network calls

    USE_CLOUD=true + note status is "private" or "internal"
        → always "local"
        → PRIVACY GATE: sensitive notes never leave your machine,
          regardless of what USE_CLOUD is set to

    USE_CLOUD=true + note status is "public"
        → "cloud"
        → Ollama Cloud handles the request (api.ollama.com)
        → data travels to Ollama's servers (zero data retention policy)

AIOS design note:
    This router is the right abstraction for a command-dispatching system.
    Today it chooses between two inference backends.
    In the future it can dispatch to specialist models, longer-context models,
    or different cloud providers — all behind the same route() call.
"""

from app.config import USE_CLOUD, OLLAMA_API_KEY


def route(note_status: str) -> str:
    """
    Decide which client should process a note based on its privacy status.

    Arguments:
        note_status: the string returned by privacy_classifier.classify()
                     one of: "public", "internal", "private"

    Returns:
        "local"  → use ollama_client.generate()   (runs on your machine)
        "cloud"  → use cloud_client.generate()     (runs on Ollama's servers)
    """

    # Rule 1: Cloud is disabled → always local.
    # This is the safe default — no accidental cloud calls.
    if not USE_CLOUD:
        return "local"

    # Rule 2: Private or internal notes → always local.
    # This gate holds even if USE_CLOUD=true.
    # "internal" = process locally but not as sensitive as "private"
    # "private"  = skip entirely (handled in build_wiki.py before route() is called)
    # We include "private" here as an extra safety net.
    if note_status in ("private", "internal"):
        return "local"

    # Rule 3: Cloud is enabled + note is public.
    # But only if an API key is actually configured — if not, fall back to local
    # with a warning rather than crashing.
    if not OLLAMA_API_KEY:
        print(
            "  [Router] WARNING: USE_CLOUD=true but OLLAMA_API_KEY is not set. "
            "Falling back to local. Get your key at ollama.com/settings/keys"
        )
        return "local"

    # All checks passed — route to cloud.
    return "cloud"


# -------------------------------------------------------------------
# Quick test — run with: python -m app.router
# -------------------------------------------------------------------
if __name__ == "__main__":
    print("=== Router test ===\n")

    test_cases = [
        ("public",   "Should route based on USE_CLOUD setting"),
        ("internal", "Should always be local (privacy gate)"),
        ("private",  "Should always be local (privacy gate)"),
    ]

    for status, description in test_cases:
        result = route(status)
        print(f"  status='{status}' → '{result}'   ({description})")

    print(f"\n  USE_CLOUD is currently: {USE_CLOUD}")
    print(f"  OLLAMA_API_KEY is:      {'set ✓' if OLLAMA_API_KEY else 'not set'}")
