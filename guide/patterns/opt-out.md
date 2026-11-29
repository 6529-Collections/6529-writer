# A malformed opt-out comment

> Rule `opt-out` · strict · all voices

An opt-out comment keeps a line a rule hits, and its reason is the record of why. A comment with no
reason, with a rule name the checker does not know, or without its closing `-->` keeps nothing and
records nothing, so it fails every strict run: a typo must not switch a rule off unnoticed.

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
known one but misspelled, gives no reason, or does not close.
