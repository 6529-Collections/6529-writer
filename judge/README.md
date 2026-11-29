# The language judge

The judge is a language model that grades text on [the rubric](rubric.md) with
[the grading prompt](prompt.md), the voice's guide page and graded examples from the calibration
set. The checker finds what a regular expression can find. The judge grades what it cannot: whether
a sentence is true, whether a claim overstates, whether a label reads like a museum's. A text
passes at 8, and an untrue statement caps it at 1.

The rubric, the prompt and the calibration set change only in a 6529 Writer release, so a
repository that pins a release pins the judge too. Rubric 1.0 ships with 6529 Writer 0.2.0.

## Build a prompt for a text

```bash
6529-writer judge prompt --voice curatorial --source records/accessions/lot.json records/accessions/label.md
```

The command prints one Markdown prompt: the grading instructions, the rubric, the voice page, six
graded examples from the calibration set, each source given with `--source`, and each text with
line numbers. Send it to any capable model. The prompt carries text only: for a text that describes artwork,
give the model the image or frames as well, or check those lines against the media yourself.

## Check that a model grades like the judge

The calibration set, `calibration/passages.jsonl`, holds 129 graded texts in the six voices, each
with its grade, the reason and who gave it. Before a repository relies on a model as its judge,
check that the model gives the same grades in the repository's voices:

```bash
6529-writer judge calibration --voice solidity > calibration-prompt.md
# send calibration-prompt.md to the model; save its answer, one JSON line per passage, as grades.jsonl
6529-writer judge score grades.jsonl --voice solidity
```

`judge score` prints the mean distance from the agreed grades and the share of passages on the
same side of the pass mark, for the whole set and for each voice. A model is calibrated when the
mean distance is at most 1.0 and at least 90% of passages fall on the same side of 8, with no
passage missing; the command exits 1 otherwise. Without `--voice` it scores the whole set. Run it
again when you change the model or the 6529 Writer release.

## What the calibration set holds, and who graded it

| Voice | Passages | Grades | Graded by |
| --- | --- | --- | --- |
| curatorial | 38 | 2 to 9 | The language judge, in its reviews of Museum pull requests on 29 November 2026 |
| developer | 19 | 2 to 10 | 6529 Writer, on rubric 1.0 |
| solidity | 19 | 1 to 9 | 6529 Writer, on rubric 1.0 |
| technical | 17 | 4 to 9 | 6529 Writer, on rubric 1.0 |
| interface | 19 | 2 to 9 | 6529 Writer, on rubric 1.0 |
| editorial | 17 | 3 to 9 | 6529 Writer, on rubric 1.0 |

The curatorial passages are texts the judge graded on Museum pull requests, with its reasons and
replacements. The 91 passages of the other voices are real texts from public 6529 repositories:
commit messages, comments, errors, NatSpec, documentation, site strings, release notes and
governance records. 6529 Writer graded them on 29 November 2026, on rubric 1.0, because the owner
delegated the grading. No person has reviewed those grades yet; each passage says so in its
`graded_by` field. A person who disagrees with a grade changes it in a pull request that gives the
reason, and the change ships in the next release.

A passage whose grade rests on a fact outside the text carries that fact as `context`, and the
calibration prompt shows it to the model. One solidity passage is graded 1 that way: its NatSpec
names two mappings the contract does not have. The curatorial set leaves out its grade-1 passages,
because each was graded 1 for an untrue statement whose record is not in the set.

`tools/build_calibration.py` chooses the curatorial passages from the test set, the same way each
time, and appends the other voices from `calibration/voices.jsonl`.

## In CI

The 6529 review bot runs the judge on a pull request as [the integration spec](../docs/judge-integration.md)
describes. It loads these files from a pinned release and grades the text the pull request changes.
It posts the grade with exact replacements, and sets a check that passes at 8.
