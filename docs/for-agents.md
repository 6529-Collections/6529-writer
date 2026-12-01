# Writing in a 6529 repository: for agents

You are an agent about to write or edit text in a 6529 repository: a page, a comment, an error
message, a commit message, a label in the 6529 Network Museum. The repository follows 6529
Writer, the writing guide that 6529 repositories share, with a checker for the faults a regular
expression can find.

Steps 1, 2 and 4 use the `6529-writer` command. It needs Python 3.10 or later, Git and pip.
Install the release the repository pins, with that release's tag in place of `TAG`:

```bash
pip install "git+https://github.com/6529-Collections/6529-writer@TAG"
6529-writer --version
```

The tag is the one after `@` where the repository's workflow calls `6529-Collections/6529-writer`.
The install worked when `6529-writer --version` prints `6529-writer` and the release's version.

1. Find the voice. `.6529-writer.json`, at the repository root, maps each path, and each JSON
   field, to one of six voices: developer, solidity, technical, interface, editorial, curatorial.
   Without a config, the voice is technical. `6529-writer scope FILE` prints the voice a full
   check gives that file, or why it skips the file.
2. Read the rules for that voice before you write, with that voice in place of `curatorial`:

   ```bash
   6529-writer guide --voice curatorial
   ```

   The command prints the core guide, the voice's page and every pattern that runs in the voice,
   as one Markdown text. Without the command installed, read `guide/core.md`,
   `guide/voices/<voice>.md` and the pattern pages in `6529-Collections/6529-writer`, at the
   release that the repository you write in pins. For the solidity voice, read
   `guide/voices/developer.md` before `guide/voices/solidity.md`: the command prints both.
3. Write only what is true. Check every fact against its source: the code, the chain, the record,
   the media. Run every command you write down. Never invent a fact to make a sentence specific;
   write `[fact: what is missing]` and tell the person you hand over to.
4. Check your change, with the repository's default branch in place of `main`:

   ```bash
   6529-writer check --diff origin/main
   ```

   The check prints each hit on a line you changed as `file:line: rule: text`, with `(strict)`
   after the rule when the rule is strict. Fix every strict hit. Read every flagged hit and fix
   it, or keep it for a reason you can state. Opt out of a strict rule only when the rule is wrong
   for the line, with an HTML comment that names the rule and the reason, a colon between them:
   `<!-- writing: allow <rule>: <reason> -->`. With no strict hit left, the check exits with
   status 0, and its output no longer ends with a line such as
   `2 hits in strict rules (banned, ids)`.
5. Put the check's output in your hand-over. Do not report the text as passing the language
   judge, the language model that grades a text from 1 to 10: the check does not run it.
