# The language judge

The judge is a language model that grades text on [the rubric](rubric.md) with [the grading
prompt](prompt.md). The guide sets rules for six kinds of text, called voices. The prompt gives the
model the core guide, the guide page for the text's voice and graded examples from [the calibration
set](#what-the-calibration-set-holds-and-who-graded-it). The checker, `6529-writer check`, finds
only what a regular expression can find. The judge also grades whether a sentence is true, whether a
claim overstates and whether a label reads like a museum's. A text passes at 8, and an untrue
statement caps it at 1.

6529 Writer ships the judge's files and three commands: `judge prompt` builds a prompt for a text,
`judge calibration` builds the calibration prompt, and `judge score` scores a model's grades against
the calibration set. A person runs the judge by sending the prompt to a model and checking the facts
the answer rests on. None of the three commands runs a model, and no CI runs the judge. The 6529
review bot, which posts reviews on 6529 pull requests, does not run it either. Under [a
proposal](../docs/judge-integration.md), the bot would load these files from a pinned release, grade
the text a pull request changes and post the grade with replacements. The rubric, the prompt and the
calibration set change only in a 6529 Writer release, so a repository that pins a release pins those
files too. Rubric 1.0 ships with 6529 Writer 0.9.0.

## Build a prompt for a text

```bash
6529-writer judge prompt --voice curatorial --source records/accessions/lot.json records/accessions/label.md
```

The command prints one Markdown prompt. It holds:

- the grading instructions, the rubric and the core guide;
- the voice page, and for the solidity voice the developer page before it;
- up to six graded examples from the calibration set;
- each source given with `--source`, and each text with line numbers.

It holds no pattern page: the model reads the patterns only as the core guide and the voice pages
describe them.

Send the prompt to a model that [`judge score`](#check-a-model-against-the-calibration-set)
reports calibrated in that voice. The prompt carries text only: for a text that describes artwork,
give the model the image or frames as well, or check those lines against the media yourself.

A replacement the model writes with a `[fact: ...]` mark is a draft: it passes only once a person
fills each mark from the record.

## Check a model against the calibration set

The calibration set, `calibration/passages.jsonl`, holds 149 graded texts in the six voices. Before
you rely on a model as the judge, score its grades against the set in each voice you grade:

```bash
6529-writer judge calibration --voice solidity > calibration-prompt.md
# send calibration-prompt.md to the model; save its answer, one JSON line per passage, as grades.jsonl
6529-writer judge score grades.jsonl --voice solidity
```

The calibration prompt shows each passage under an ID that says nothing of its grade, in an order
shuffled with a recorded seed, and asks for one line per passage: `{"id": "c0123456789", "grade": 6}`.

`judge score` prints how many of the scored passages the file grades, then a line for each voice
with:

- the mean distance from the reference grades;
- the share of passages on the same side of the pass mark;
- the share of passing references the model also passes, and the share of failing references it
  also fails.

Below those lines it names each [truth control](#what-the-calibration-set-holds-and-who-graded-it)
that the model did not grade 1. Then it names every passage the model put on the other side of 8,
however many there are. When there are fewer than ten, the other passages the model graded
differently follow, furthest from their reference grade first, up to ten lines in all. It prints no
total over all voices.

A model is calibrated when it grades every truth control 1 and, in every voice scored:

- the mean distance is at most 1.0, and at least 90% of passages fall on the same side of 8;
- the model passes at least 80% of the passing references and fails at least 80% of the failing
  ones, so a voice with few passing texts cannot hide a miss among many failing ones;
- the voice has at least 5 scored passing and 5 scored failing passages. With fewer, the line
  ends `TOO FEW REFERENCES` and the model is not calibrated in that voice.

The command exits 0 when the model is calibrated, and 1 when its grades are valid but miss the
bar. It also exits 1 when the file leaves out a scored passage, because the model is not
calibrated on a passage it did not grade. It exits 2 when the grades file is malformed:

- a line lacks `id` or `grade`, or has another field;
- an ID is repeated, or names no scored passage;
- a grade is not a whole number from 1 to 10.

Run it again when you change the model or the 6529 Writer release.

## What the calibration set holds, and who graded it

Each passage names who graded it in its `graded_by` field. The language judge graded the curatorial
passages, in its reviews of Museum pull requests. A Claude agent that maintains this repository and
grades for its owner, punk6529 on GitHub, graded the passages of every other voice. The agent signs
its grades and rulings as 6529 Writer, which is also the name of this project and its releases.

| Voice | Passages | Grades | Scored | Prompt examples | Graded by |
| --- | --- | --- | --- | --- | --- |
| curatorial | 42 | 1 to 9 | 36 | 6 | The language judge, in its reviews of Museum pull requests on 2026-11-29; 12 by the owner's ruling, 1 by 6529 Writer's ruling |
| developer | 23 | 3 to 10 | 18 | 5 | 6529 Writer, on rubric 1.0; 3 by the owner's ruling, 2 by 6529 Writer's |
| solidity | 22 | 1 to 9 | 18 | 4 | 6529 Writer, on rubric 1.0; 1 by 6529 Writer's ruling |
| technical | 20 | 1 to 9 | 17 | 3 | 6529 Writer, on rubric 1.0; 2 by the owner's ruling, 3 by 6529 Writer's |
| interface | 22 | 2 to 9 | 18 | 4 | 6529 Writer, on rubric 1.0; 2 by the owner's ruling, 1 by 6529 Writer's |
| editorial | 20 | 3 to 9 | 17 | 3 | 6529 Writer, on rubric 1.0; 3 by the owner's ruling, 3 by 6529 Writer's |

Each curatorial passage keeps the judge's reasons and replacements. The 107 passages of the other
voices are real texts from public 6529 repositories: commit messages, comments, errors, NatSpec,
documentation, site strings, release notes and governance records. 6529 Writer graded 91 of them on
rubric 1.0 on 29 November 2026. It graded 16 more on 1 December 2026 for release 0.9.0, all chosen
to pass, so that every voice has at least 5 scored passing passages.

Each passage has a status:

- `agreed`: no second opinion exists, or each one is within one point and on the same side of 8,
  or a ruling settled the passage. An agreed passage is scored, unless it is a prompt example.
- `disputed`: a second opinion, in `opinions`, differs by two or more or falls on the other side
  of 8. A disputed passage stays in the file until a ruling settles it, and stays out of the score
  and out of the examples.

Second grades came from three reviews.

- Codex, OpenAI's coding agent, gave 37 second opinions for the owner in its review of release
  0.2.0. They left 22 passages disputed: 12 curatorial passages and 10 of the 91 that 6529 Writer
  had graded on 29 November. On 1 December 2026 the owner ruled on all 22, and took Codex's grade
  on 18 and the passage's first grade on 4.
- On 1 December 2026 two Claude agents gave a blind second grade to the 82 passages whose grade was
  then 6529 Writer's. Those were the 81 of the 91 that the owner had not ruled on, and the one
  curatorial passage 6529 Writer had ruled on. The agents read the rubric, the prompt, the guide and
  each passage with its context, and never the earlier grade. Their grades were within one point of
  6529 Writer's on 79 passages and on the same side of 8 on 74, and they disputed 8. The owner had
  asked 6529 Writer to review its own grades, and it ruled on those 8. It took the blind grade on 5
  and its first grade on 2, and gave one a grade between the two.
- A third agent gave a blind second grade in the same way to the 16 passages added for 0.9.0. Its
  grades were within one point of 6529 Writer's on all 16 and on the same side of 8 on 14. On the
  other 2, 6529 Writer took the agent's grade.

Every passage in release 0.9.0 is agreed. Each ruling in `calibration/rulings.jsonl` gives the
grade, who ruled and the evidence. No person has reviewed 6529 Writer's rulings, or its grades on
the passages the owner did not rule on.

A passage's `context`, where it has one, says where the text sits. For some passages it also gives
the fact from the record that the grade rests on, and for others it only names that record. The
calibration prompt shows the context to the model, and tells the model not to guess at facts the
context does not give. An agreed passage graded 1 with a context is a truth control, and a
calibrated model must give it 1. There are four:

- a solidity passage whose NatSpec names two mappings the contract does not have;
- a curatorial heading that dates *Chromie Squiggle #6529* 2020, where the Museum's accession
  certificate dates it 2021;
- a curatorial note that says the Museum's register lists a proposal as open, where the register
  records it as participatory;
- a technical README that says a deploy helper runs from anywhere in the repository, where the
  helper stops outside three named folders.

`tools/build_calibration.py` builds the curatorial passages from the judge's reviews. It takes the
passages the judge quoted and graded 2 to 7 and, as passing texts, the shortest whole pages the
judge graded 8 or 9. It leaves out all 17 passages the judge graded 1, because a grade of 1 usually
rests on something outside the passage. For 14 of them, that is a record, a page or a video the set
does not hold. The judge's reasons for the other 3 name a placeholder the passage itself shows, and
the builder leaves them out with the rest. Three curatorial passages in the set are graded 1, each
by a ruling. Two are truth controls. The third has no context, so it is scored but is not a truth
control: its grade rests on three `[fact: ...]` placeholders the passage itself shows.

Prompt examples are passages marked `example`. They are never scored, so a model is not graded on
a passage its prompt already showed it.

## How a grade changes

A grade in the set is never edited in place. To change one, a person adds a ruling to
`calibration/rulings.jsonl` in a pull request, with the new grade, their name in `graded_by` and
the evidence. The owner has also delegated rulings to 6529 Writer, and each of those names
6529 Writer in `graded_by`. `tools/build_calibration.py` applies a ruling in the next release, and
the passage keeps the earlier grade, grader and reason in its `history`. A ruling says how many of
the passage's opinions it settles, in `opinions`, and can name the grade it replaces, in `prior`.

A second opinion goes to `calibration/opinions.jsonl` the same way. When it differs by two or
more, or falls on the other side of 8, it turns the passage disputed until a ruling settles it.
