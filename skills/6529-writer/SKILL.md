---
name: 6529-writer
description: Write or edit any text in a 6529 repository (docs, READMEs, comments, error messages, commit messages, PR descriptions, interface strings, Wave posts, Museum labels and essays) to the shared 6529 writing guide, and check it before handing over. Use whenever a task adds or changes prose.
---

# 6529 Writer

6529 Writer, the writing guide that 6529 repositories share, applies to every text in this
repository. Its checker finds the faults a regular expression can find, and its language judge, a
language model, grades the rest. An untrue statement fails a text outright.

## Before you write

1. Find the voice of the file you are writing: read `.6529-writer.json` at the repository root.
   `voices` maps path patterns to voices, `json` maps the string fields of JSON files to voices,
   and `default_voice` covers the rest (technical when unset).
2. Load the rules for that voice, one of developer, solidity, technical, interface, editorial and
   curatorial:

   ```bash
   6529-writer guide --voice <voice>
   ```

   If the command is missing, find the release the repository pins. In a workflow under
   `.github/workflows/`, the tag follows the `@` in the `uses:` line that names
   `6529-Collections/6529-writer`, such as `v0.9.0`. A repository that runs only the pre-commit
   hooks gives the tag as `rev:` in `.pre-commit-config.yaml`. A repository that pins no release can
   use the latest one on the [releases
   page](https://github.com/6529-Collections/6529-writer/releases). The install needs Python 3.10 or
   later, git and pip. Install that release:

   ```bash
   pip install "git+https://github.com/6529-Collections/6529-writer@<tag>"
   ```

## While you write

- Say only what is true, and check each fact against its record: the code, the chain, the accession
  file, the vote, the media. Never invent a fact to make a sentence specific; write `[fact: what is
  missing]` and say so in your hand-over.
- Run every command you write down. Give numbers with the conditions they came from.
- Open on a fact about the subject. No em dashes, no exclamation marks, no emoji.

## Before you hand over

```bash
6529-writer check --diff origin/main
```

`--diff` reports only the hits on lines changed since the merge base with `origin/main`; give the
repository's default branch in its place. Fix every strict hit. Read each flagged hit, and fix it
or keep it for a reason you can state. Opt out of a strict rule only when the rule is wrong for
that line: `<!-- writing: allow <rule>: <reason> -->`.

Report the check's output in your hand-over. Do not claim the text passes the language judge: only
the judge grades it, from the prompt a person builds with `6529-writer judge prompt` and sends to a
model.
