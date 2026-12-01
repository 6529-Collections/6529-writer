# A commit's first line

> Rule `commit-subject` · flagged · developer

A commit's first line names the area, then what changed, in at most 72 characters: "verify: say whether the digest covers the whole file or one member". "Update files" and "Fix stuff" tell a reader of the log nothing they can check.

Ask: Which area changed, and what does it do now that it did not before?

| | Example |
| --- | --- |
| Flag | "Update files" |
| Better | "verify: report which JSON member matched" |
| Keep | "Merge commits, reverts and fixup commits, which Git writes." |

The Better row follows the commit style of 6529 Provenance.

The checker matches, run by `6529-writer commit-msg`, a first line that:

- is over 72 characters;
- has no "area: " at its start;
- says only "update", "fix", "refactor" or the like;
- holds an emoji, as the [emoji](emoji.md) rule finds them, flags and keycaps included, or an
  emoji code such as ":sparkles:";
- ends with a period.
