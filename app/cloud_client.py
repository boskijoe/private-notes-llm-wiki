"""
Ollama Cloud client — Phase 10
===============================
Sends prompts to Ollama's cloud inference service (api.ollama.com).

The API is IDENTICAL to local Ollama — same JSON payload, same response format.
The only differences from ollama_client.py:
  1. Base URL points to api.ollama.com instead of localhost
  2. Requests include an Authorization header with your Ollama API key

How to get your API key:
  1. Go to ollama.com/settings/keys
  2. Create a key (free account is fine)
  3. Add it to .env as OLLAMA_API_KEY=your_key_here

This module is ONLY called by build_wiki.py when:
  - USE_CLOUD=true in .env
  - The note's privacy status is "public"

Private and internal notes never reach this module — the router gates them.

Privacy note:
  Data sent here travels to Ollama's servers. Ollama says prompts are never
  logged or trained on (zero data retention policy), but your text does leave
  your machine. That's why the privacy gate exists.
"""

import requests
from app.config import CLOUD_BASE_URL, CLOUD_MODEL, OLLAMA_API_KEY


def generate(prompt: str, model: str = None) -> str:
    """
    Send a prompt to an Ollama cloud model and return the response text.

    Arguments:
        prompt: the text to send to the model
        model:  optional model override (e.g. "gpt-oss:20b-cloud")
                defaults to CLOUD_MODEL from .env (e.g. "gemma4:cloud")

    Returns:
        The model's response as a plain string.
        On any error, returns an error string — never raises.
    """
    # Use the configured cloud model if no override is provided
    model_name = model or CLOUD_MODEL

    # Guard: if no API key is set, we can't authenticate with Ollama Cloud.
    # Return a clear error so build_wiki.py can handle it gracefully.
    if not OLLAMA_API_KEY:
        return (
            "[Cloud Error: OLLAMA_API_KEY is not set in .env. "
            "Get your key at ollama.com/settings/keys]"
        )

    # The endpoint path is the same as local Ollama — only the base URL differs
    url = f"{CLOUD_BASE_URL}/api/generate"

    # The Authorization header is required for Ollama Cloud.
    # Local Ollama (localhost) ignores auth headers, so this pattern is safe.
    headers = {
        "Authorization": f"Bearer {OLLAMA_API_KEY}",
        "Content-Type":  "application/json",
    }

    # Same payload structure as ollama_client.py
    payload = {
        "model":  model_name,
        "prompt": prompt,
        "stream": False,       # we want the full response in one reply
    }

    try:
        # Cloud inference can be slower than local — use a longer timeout.
        # 120 seconds (2 minutes) is generous for large models.
        response = requests.post(url, json=payload, headers=headers, timeout=120)

        # raise_for_status() turns 4xx / 5xx HTTP codes into exceptions
        # so we catch them in the except block below.
        response.raise_for_status()

        # The response JSON has the same shape as local Ollama:
        # {"model": "...", "response": "the model's text", ...}
        return response.json()["response"].strip()

    except requests.ConnectionError:
        return "[Cloud Error: Could not connect to api.ollama.com — check internet connection]"

    except requests.Timeout:
        return "[Cloud Error: Request timed out after 120s — the cloud model may be busy]"

    except requests.HTTPError as e:
        # 401 = bad API key, 403 = plan limit, 429 = rate limit
        status = e.response.status_code if e.response is not None else "unknown"
        if status == 401:
            return "[Cloud Error: Invalid OLLAMA_API_KEY — check ollama.com/settings/keys]"
        if status == 429:
            return "[Cloud Error: Rate limit hit — free tier session limit reached, try again in 5h]"
        return f"[Cloud Error: HTTP {status} — {e}]"

    except Exception as e:
        return f"[Cloud Error: {e}]"


# -------------------------------------------------------------------
# Quick test — run with: python -m app.cloud_client
# Requires OLLAMA_API_KEY set in .env and USE_CLOUD=true
# -------------------------------------------------------------------
if __name__ == "__main__":
    print("Testing Ollama Cloud connection...")
    print(f"  Model:    {CLOUD_MODEL}")
    print(f"  Base URL: {CLOUD_BASE_URL}")
    print(f"  API key:  {'set ✓' if OLLAMA_API_KEY else 'NOT SET ✗'}\n")

    result = generate("In one sentence, what is Python?")
    print("Response:", result)
