# The language judge

The judge is a language model that grades text on [the rubric](rubric.md) with
[the grading prompt](prompt.md), the core guide, the voice's guide page and graded examples from
the calibration set. The checker finds what a regular expression can find. The judge grades what it
cannot: whether a sentence is true, whether a claim overstates, whether a label reads like a
museum's. A text passes at 8, and an untrue statement caps it at 1.

6529 Writer ships the judge's files and two commands: one builds a prompt, and one scores a model's
grades against the calibration set. It runs no model itself. A person sends the prompt to a model
and checks the facts the answer rests on. The rubric, the prompt and the calibration set change
only in a 6529 Writer release, so a repository that pins a release pins the judge too. Rubric 1.0
ships with 6529 Writer 0.7.0.

## Build a prompt for a text

```bash
6529-writer judge prompt --voice curatorial --source records/accessions/lot.json records/accessions/label.md
```

The command prints one Markdown prompt. It holds:

- the grading instructions, the rubric and the core guide;
- the voice page, with the developer page under solidity;
- up to six graded examples from the calibration set;
- each source given with `--source`, and each text with line numbers.

Send it to any capable model. The prompt carries text only: for a text that describes artwork, give the model the image
or frames as well, or check those lines against the media yourself.

A replacement the model writes with a `[fact: ...]` mark is a draft: it passes only once a person
fills each mark from the record.

## Check that a model grades like the judge

The calibration set, `calibration/passages.jsonl`, holds 129 graded texts in the six voices. Before
a person relies on a model as the judge, check that the model gives the same grades in the voices
that matter:

```bash
6529-writer judge calibration --voice solidity > calibration-prompt.md
# send calibration-prompt.md to the model; save its answer, one JSON line per passage, as grades.jsonl
6529-writer judge score grades.jsonl --voice solidity
```

The calibration prompt shows each passage under an ID that says nothing of its grade, in an order
shuffled with a recorded seed, and asks for one line per passage: `{"id": "c0123456789", "grade": 6}`.

For the whole set and for each voice, `judge score` prints:

- the mean distance from the reference grades;
- the share of passages on the same side of the pass mark;
- the passages the model passed or failed against the reference.

A model is calibrated when, in every voice scored, the mean distance is at most 1.0 and at least
90% of passages fall on the same side of 8, and every truth control gets 1.

The command exits 0 when the model is calibrated, and 1 when its grades are valid but miss the
bar. A file that leaves out a scored passage gets 1: the model is not calibrated on a passage it
did not grade. The command exits 2 when the grades file is malformed:

- a line lacks `id` or `grade`, or has another field;
- an ID is repeated, or names no scored passage;
- a grade is not a whole number from 1 to 10.

Run it again when you change the model or the 6529 Writer release.

## What the calibration set holds, and who graded it

| Voice | Passages | Grades | Disputed | Prompt examples | Graded by |
| --- | --- | --- | --- | --- | --- |
| curatorial | 38 | 1 to 9 | 12 | 4 | The language judge, in its reviews of Museum pull requests on 29 November 2026; one grade by 6529 Writer |
| developer | 19 | 2 to 10 | 3 | 3 | 6529 Writer, on rubric 1.0 |
| solidity | 19 | 1 to 9 | 0 | 4 | 6529 Writer, on rubric 1.0 |
| technical | 17 | 4 to 9 | 2 | 3 | 6529 Writer, on rubric 1.0 |
| interface | 19 | 2 to 9 | 2 | 4 | 6529 Writer, on rubric 1.0 |
| editorial | 17 | 3 to 9 | 3 | 3 | 6529 Writer, on rubric 1.0 |

The curatorial passages are texts the judge graded on Museum pull requests, with its reasons and
replacements. The 91 passages of the other voices are real texts from public 6529 repositories:
commit messages, comments, errors, NatSpec, documentation, site strings, release notes and
governance records. 6529 Writer graded them on 29 November 2026, on rubric 1.0, because the owner
delegated the grading. No person has reviewed those grades yet; each passage says who graded it in
its `graded_by` field.

Each passage has a status:

- **agreed**: scored. Either no second opinion exists, or each one is within one point and on the
  same side of 8.
- **disputed**: a second opinion, in `opinions`, differs by two or more or falls on the other side
  of 8. A disputed passage stays in the file for a person to rule on, and stays out of the score
  and out of the examples. The 37 second opinions come from Codex's review of release 0.2.0.

On 1 December 2026 the owner ruled on the 22 passages those opinions had left disputed, so every
passage in release 0.7.0 is agreed. Each ruling in `calibration/rulings.jsonl` gives the grade and
the evidence. Codex's grade won 18 of them, and 6529 Writer's first grade won 4.

A passage whose grade rests on a fact outside the text carries that fact as `context`, and the
calibration prompt shows it to the model. A passage graded 1 with its context is a truth control,
and a calibrated model must give it 1. There are four:

- a solidity passage whose NatSpec names two mappings the contract does not have;
- a curatorial heading that dates *Chromie Squiggle #6529* 2020, where the Museum's accession
  certificate dates it 2021;
- a curatorial note that says the Museum's register lists a proposal as open, where the register
  records it as participatory;
- a technical README that says a deploy helper runs from anywhere in the repository, where the
  helper stops outside three named folders.

The curatorial set leaves out the judge's other grade-1 passages: each grade of 1 rests on a
record, a page or a template the set does not hold.

Prompt examples are passages marked `example`. They are never scored, so a model is not graded on
a passage its prompt already showed it.

## How a grade changes

A grade in the set is never edited in place. A person who disagrees with one adds a ruling to
`calibration/rulings.jsonl`, with the new grade, who ruled and the evidence, in a pull request.
`tools/build_calibration.py` applies it in the next release, and the passage keeps the earlier
grade, grader and reason in its `history`. A second opinion goes to `calibration/opinions.jsonl`
the same way, and turns the passage disputed until a ruling settles it.

## In CI

No CI runs the judge yet. [The integration spec](../docs/judge-integration.md) proposes how the
6529 review bot would run it. The bot would load these files from a pinned release and grade the
text a pull request changes. It would post the grade with replacements, and set a commit status
that passes at 8. The bot has not changed.
