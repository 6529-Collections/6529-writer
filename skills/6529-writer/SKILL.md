---
name: 6529-writer
description: Write or edit any text in a 6529 repository (docs, READMEs, comments, error messages, commit messages, PR descriptions, interface strings, Wave posts, Museum labels and essays) to the shared 6529 writing guide, and check it before handing over. Use whenever a task adds or changes prose.
---

# 6529 Writer

The repository follows 6529 Writer. Its rules decide how every text reads, and an untrue statement
fails a text outright.

## Before you write

1. Find the voice of the file you are writing: read `.6529-writer.json` at the repository root.
   `voices` maps paths to voices, `json` maps JSON fields to voices, and `default_voice` covers the
   rest (technical when unset).
2. Load the rules for that voice:

   ```bash
   6529-writer guide --voice <voice>
   ```

   If the command is missing, install the release the repository's workflow pins:
   `pip install "git+https://github.com/6529-Collections/6529-writer@<tag>"`.

## While you write

- Say only what is true, and check each fact against its source: code, chain, record, media.
  Never invent a fact to make a sentence specific; write `[fact: what is missing]` and say so in
  your hand-over.
- Run every command you write down. Give numbers with the conditions they came from.
- Open on a fact about the subject. No em dashes, no exclamation marks, no emoji.

## Before you hand over

```bash
6529-writer check --diff origin/main
```

Fix every strict hit. Read each flagged hit, and fix it or keep it for a reason you can state. Opt
out of a strict rule only when the rule is wrong for that line:
`<!-- writing: allow <rule>, <reason> -->`. Report the check's output in your hand-over, and do
not claim the text passes the language judge: only the judge grades it.
