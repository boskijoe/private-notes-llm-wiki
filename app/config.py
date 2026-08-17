"""
config.py
---------
Loads settings from the .env file and exposes them as module-level constants.

Every other module should import from here instead of reading os.environ directly.
This keeps all configuration in one place and makes it easy to change later.

Usage:
    from app.config import VAULT_PATH, OLLAMA_MODEL
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Load the .env file from the project root (one level up from app/)
PROJECT_ROOT = Path(__file__).parent.parent
load_dotenv(PROJECT_ROOT / ".env")

# ── Note sources ──────────────────────────────────────────────────────────────

# Path to the user's real Obsidian vault.
# Falls back to sample notes if not set — safe for development.
_raw_vault = os.getenv("VAULT_PATH", "").strip()
VAULT_PATH: Path = Path(_raw_vault) if _raw_vault else PROJECT_ROOT / "data" / "sample_notes"

# Where generated wiki pages are written
_raw_wiki = os.getenv("WIKI_OUTPUT_PATH", "data/sample_wiki/").strip()
WIKI_OUTPUT_PATH: Path = PROJECT_ROOT / _raw_wiki

# ── Ollama ────────────────────────────────────────────────────────────────────

OLLAMA_BASE_URL: str = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_MODEL: str = os.getenv("OLLAMA_MODEL", "llama3")

# --- Phase 10: Cloud routing ---
CLOUD_BASE_URL = os.getenv("CLOUD_BASE_URL", "https://api.ollama.com")
CLOUD_MODEL    = os.getenv("CLOUD_MODEL", "gemma4:cloud")
OLLAMA_API_KEY = os.getenv("OLLAMA_API_KEY", "")   # from ollama.com/settings/keys

# ── Privacy gate ──────────────────────────────────────────────────────────────

# When False (default), all LLM calls go to Ollama only.
# Set USE_CLOUD=true in .env to allow cloud fallback (Phase 10 only).
USE_CLOUD: bool = os.getenv("USE_CLOUD", "false").lower() == "true"

# ── Logging ───────────────────────────────────────────────────────────────────

LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO").upper()


# ── Sanity check (run this file directly to verify config) ───────────────────

if __name__ == "__main__":
    print("=== Config check ===")
    print(f"  VAULT_PATH       : {VAULT_PATH}")
    print(f"  WIKI_OUTPUT_PATH : {WIKI_OUTPUT_PATH}")
    print(f"  OLLAMA_BASE_URL  : {OLLAMA_BASE_URL}")
    print(f"  OLLAMA_MODEL     : {OLLAMA_MODEL}")
    print(f"  USE_CLOUD        : {USE_CLOUD}")
    print(f"  LOG_LEVEL        : {LOG_LEVEL}")
    print(f"CLOUD_BASE_URL: {CLOUD_BASE_URL}")
    print(f"CLOUD_MODEL:    {CLOUD_MODEL}")
    print(f"OLLAMA_API_KEY: {'set ✓' if OLLAMA_API_KEY else 'not set'}")

    if not VAULT_PATH.exists():
        print(f"\n⚠️  VAULT_PATH does not exist yet: {VAULT_PATH}")
    else:
        md_files = list(VAULT_PATH.glob("**/*.md"))
        print(f"\n✅  Found {len(md_files)} .md file(s) in vault path.")
