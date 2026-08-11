---
title: Local LLMs with Ollama
tags: [llm, ollama, privacy, ai-tools]
created: 2024-02-03
---

# Local LLMs with Ollama

Ollama is a tool that lets you run large language models (LLMs) locally on
your own machine. No internet connection required once the model is downloaded.
No data is sent to external servers.

## Why run models locally?

- **Privacy** — your prompts and documents never leave your machine.
- **Cost** — no API fees after the initial download.
- **Control** — you choose the model, the version, and the settings.
- **Offline** — works without internet.

## Installing Ollama

Download from https://ollama.com and run the installer. Then pull a model:

```bash
ollama pull llama3
ollama pull mistral
```

## Running a model

```bash
# Interactive chat
ollama run llama3

# Or use the REST API (runs on port 11434 by default)
curl http://localhost:11434/api/generate \
  -d '{"model": "llama3", "prompt": "Summarize this text: ..."}'
```

## Calling Ollama from Python

```python
import requests

response = requests.post(
    "http://localhost:11434/api/generate",
    json={"model": "llama3", "prompt": "Hello!", "stream": False}
)
print(response.json()["response"])
```

## Model comparison

| Model | Size | Good for |
|-------|------|----------|
| llama3 | 8B | General tasks, summarization |
| mistral | 7B | Reasoning, instruction following |
| phi3 | 3.8B | Fast, lightweight tasks |

## Related topics

- [[python-basics]] — Python fundamentals needed to call the API
- [[privacy-rules]] — when and why to keep data local
- [[prompt-engineering]] — writing good prompts for LLMs

## Notes

The Ollama API returns streaming JSON by default. Setting `"stream": false`
makes it return a single complete response — easier for simple scripts.
