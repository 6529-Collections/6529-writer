# A malformed opt-out comment

> Rule `opt-out` · strict · all voices

An opt-out comment keeps a line a rule hits, and its reason is the record of why. A malformed
comment keeps nothing and records nothing: one with no reason, one with a rule name the checker
fails to recognize, and one that lacks its closing `-->`. Each gives a strict hit, which fails a
full check, and a changed-lines check when the change touches the comment's line, so a typo never
switches a rule off unnoticed.

Ask: Which rule does the line break on purpose, and what is the reason?

| | Example |
| --- | --- |
| Flag | `<!-- writing: allow defensive-heading -->` |
| Better | `<!-- writing: allow defensive-heading: the page exists to compare the two designs -->` |
| Keep | An opt-out quoted in a code span, as in this table, which is an example and not an opt-out. |

The form is `<!-- writing: allow RULE[, RULE]: reason -->`. The older form, with a comma before the
reason, still works. A comment on lines of its own covers the block after it; a comment inside a
block covers that block.

The checker matches: a `writing: allow` comment that names no known rule, names a rule close to a
known one but misspelled, gives no reason, or does not close. An empty entry in its rule list
(`banned,, flagged`) is malformed too.
