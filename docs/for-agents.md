# Writing in a 6529 repository: for agents

You are an agent about to write or edit text in a 6529 repository: a page, a comment, an error
message, a commit message, a Museum label. The repository follows 6529 Writer.

1. Find the voice. `.6529-writer.json` maps each path, and each JSON field, to one of six voices:
   developer, solidity, technical, interface, editorial, curatorial. Without a config, the voice
   is technical.
2. Read the rules for that voice before you write:

   ```bash
   6529-writer guide --voice curatorial
   ```

   Without the command installed, read `guide/core.md`, `guide/voices/<voice>.md` and the pattern
   pages in this repository at the release the repository pins. For the solidity voice, read
   `guide/voices/developer.md` before `guide/voices/solidity.md`: the command prints both.
3. Write only what is true. Check every fact against its source: the code, the chain, the record,
   the media. Run every command you write down. Never invent a fact to make a sentence specific;
   write `[fact: what is missing]` and tell the person you hand over to.
4. Check your change:

   ```bash
   6529-writer check --diff origin/main
   ```

   Fix every strict hit. Read every flagged hit and fix it, or keep it for a reason you can state.
   Opt out of a strict rule only when the rule is wrong for the line, with the reason in the
   comment: `<!-- writing: allow <rule>, <reason> -->`.
5. Report what the check printed, with its output, in your hand-over. Do not report the text as
   passing the language judge: only the judge grades it.
