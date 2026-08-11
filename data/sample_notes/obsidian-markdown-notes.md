---
title: Obsidian and Markdown Note-taking
tags: [obsidian, markdown, pkm, notes]
created: 2024-01-28
---

# Obsidian and Markdown Note-taking

Obsidian is a personal knowledge management (PKM) app that stores all notes as
plain Markdown files on your local machine. Because notes are plain text, they
are portable, future-proof, and easy to process with code.

## Why Obsidian

- Notes are plain `.md` files — no proprietary format.
- You own your data — stored locally, not in the cloud.
- Wikilinks (`[[Note Name]]`) create connections between ideas.
- A graph view visualises how notes relate to each other.

## Markdown basics

```markdown
# Heading 1
## Heading 2

**bold text**
*italic text*

- bullet item
- another item

[[Linked Note]]        <- Obsidian wikilink
[anchor text](url)     <- Standard Markdown link
```

## Frontmatter

Obsidian supports YAML frontmatter at the top of each file:

```yaml
---
title: My Note
tags: [topic1, topic2]
created: 2024-01-01
---
```

This metadata can be read programmatically — useful for filtering and
organising notes with code.

## Folder structure I use

```
vault/
├── 00-inbox/        # Unprocessed captures
├── 10-projects/     # Active work
├── 20-areas/        # Ongoing responsibilities
├── 30-resources/    # Reference material
└── 90-archive/      # Completed/old notes
```

## Related topics

- [[python-basics]] — Python can read .md files with pathlib and open()
- [[local-llms-ollama]] — LLMs can summarise and link these notes
- [[frontmatter-parsing]] — how to extract YAML metadata in Python

## Key insight

Because Obsidian notes are just files in a folder, any Python script can
read them directly — no special API or plugin needed. This is the foundation
of the LLM Wiki Assistant project.
