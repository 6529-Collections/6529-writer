# The language judge

The judge is a language model that grades text on [the rubric](rubric.md) with
[the grading prompt](prompt.md), the voice's guide page and graded examples from the calibration
set. The checker finds what a regular expression can find. The judge grades what it cannot: whether
a sentence is true, whether a claim overstates, whether a label reads like a museum's. A text
passes at 8, and an untrue statement caps it at 1.

The rubric, the prompt and the calibration set change only in a 6529 Writer release, so a
repository that pins a release pins the judge too. Rubric 1.0 ships with 6529 Writer 0.1.0.

## Build a prompt for a text

```bash
6529-writer judge prompt --voice curatorial --source records/accessions/lot.json records/accessions/label.md
```

The command prints one Markdown prompt: the grading instructions, the rubric, the voice page, six
graded examples from the calibration set, each source given with `--source`, and each text with
line numbers. Send it to any capable model. The prompt carries text only: for a text that describes artwork,
give the model the image or frames as well, or check those lines against the media yourself.

## Check that a model grades like the judge

The calibration set, `calibration/passages.jsonl`, holds 38 texts the judge graded on Museum pull
requests on 29 November 2026, from grade 2 to grade 9, each with the judge's reason. Before a
repository relies on a model as its judge, check that the model gives the same grades:

```bash
6529-writer judge calibration --voice curatorial > calibration-prompt.md
# send calibration-prompt.md to the model; save its answer, one JSON line per passage, as grades.jsonl
6529-writer judge score grades.jsonl
```

`judge score` prints the mean distance from the agreed grades and the share of passages on the
same side of the pass mark. A model is calibrated when the mean distance is at most 1.0 and at
least 90% of passages fall on the same side of 8, with no passage missing; the command exits 1
otherwise. Run it again when you change the model or the 6529 Writer release.

## What the calibration set covers

Every passage in it is curatorial: the judge has graded only Museum text so far. The other voices
use the same scale, with the standard the rubric names for each, and get calibration passages as
their repositories' text is graded. The set leaves out grade-1 passages, because each was graded 1
for an untrue statement that a model can find only with the record beside the text.

`tools/build_calibration.py` chooses the passages from the test set, the same way each time.

## In CI

The 6529 review bot runs the judge on a pull request as [the integration spec](../docs/judge-integration.md)
describes. It loads these files from a pinned release and grades the text the pull request changes.
It posts the grade with exact replacements, and sets a check that passes at 8.
