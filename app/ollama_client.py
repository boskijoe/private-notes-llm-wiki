"""
ollama_client.py
----------------
Phase 3 — Send prompts to the local Ollama API and return text responses.
No data leaves the machine.
"""

import requests
from app.config import OLLAMA_BASE_URL, OLLAMA_MODEL


def generate(prompt: str, model: str = None) -> str:
    """
    Send a prompt to Ollama and return the text response.

    Parameters
    ----------
    prompt : str
        The text to send to the model.
    model : str, optional
        Model name. Defaults to OLLAMA_MODEL from .env.

    Returns
    -------
    str
        The model's response, or an error message if something went wrong.
    """
    if model is None:
        model = OLLAMA_MODEL

    try:
        response = requests.post(
            f"{OLLAMA_BASE_URL}/api/generate",
            json={
                "model": model,
                "prompt": prompt,
                "stream": False,   # get one complete response, not a stream
            },
            timeout=60,            # wait up to 60 seconds
        )
        response.raise_for_status()
        return response.json()["response"].strip()

    except requests.exceptions.ConnectionError:
        return "❌ Cannot connect to Ollama. Run: ollama serve"
    except requests.exceptions.Timeout:
        return "❌ Ollama timed out. Try a shorter prompt."
    except Exception as e:
        return f"❌ Error: {e}"


if __name__ == "__main__":
    print(f"Model : {OLLAMA_MODEL}")
    print(f"URL   : {OLLAMA_BASE_URL}")
    print("-" * 50)

    test_prompt = "In one sentence, what is a Markdown file?"
    print(f"Prompt: {test_prompt}\n")

    reply = generate(test_prompt)
    print(f"Reply : {reply}")

    print("-" * 50)
    print("✅ ollama_client.py working.")
