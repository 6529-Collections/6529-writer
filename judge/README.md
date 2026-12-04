# The language judge

The judge is a language model that grades text on [the rubric](rubric.md) with [the grading
prompt](prompt.md). 6529 Writer's guide sets rules for six kinds of text, called voices. The prompt
gives the model the core guide, the guide page for the text's voice and graded examples from [the
calibration set](#what-the-calibration-set-holds-and-who-graded-it). The checker, `6529-writer
check`, finds only what a regular expression can find. The judge also grades whether a sentence is
true, whether a claim overstates and whether a label reads like a museum's. It grades a text from 1
to 10. A text passes at 8, and an untrue statement caps it at 1.

6529 Writer ships the judge's files and three commands: `judge prompt` builds a prompt for a text,
`judge calibration` builds the calibration prompt, and `judge score` scores a model's grades against
the calibration set. The commands call no model. A person, an agent or a CI job sends the prompt to
a model, and someone checks the facts the answer rests on. [A
proposal](../docs/judge-integration.md) describes running the judge in the 6529 review bot on every
pull request. The rubric, the prompt and the calibration set change only in a 6529 Writer release,
so a repository that pins a release pins those files too. Rubric 1.0 ships with 6529 Writer 0.10.0.

## Build a prompt for a text

```bash
6529-writer judge prompt --voice curatorial --source records/accessions/lot.json records/accessions/label.md
```

The command builds the prompt for the text `records/accessions/label.md` in the curatorial voice,
with `records/accessions/lot.json` as a source. It prints one Markdown prompt, which holds:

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
you rely on a model as the judge, check it in each voice you grade:

1. Build the calibration prompt for the voice:

   ```bash
   6529-writer judge calibration --voice solidity > calibration-prompt.md
   ```

2. Send `calibration-prompt.md` to the model in a fresh session.
3. Save its answer as `grades.jsonl`, one line per passage, such as
   `{"id": "c0123456789", "grade": 6}`. Keep a code fence around the lines if the answer has one:
   `judge score` skips blank lines and code-fence lines. Delete any other line, because a line that
   lacks `id` or `grade` makes the file malformed.
4. Score the answer:

   ```bash
   6529-writer judge score grades.jsonl --voice solidity
   ```

The calibration prompt shows each passage under an ID that says nothing of its grade, in an order
shuffled with a recorded seed. `judge score` prints how many of the scored passages the file grades,
then a line for each voice. A file that gives every solidity passage its reference grade prints:

```text
18 of 18 passages graded
  solidity     18 passages: mean distance 0.00, same side of 8 100%, passing kept 100% of 7, failing kept 100% of 11
calibrated
```

Each voice's line gives the mean distance from the reference grades and the share of passages on the
same side of the pass mark. Then it gives the share of passing references the model passed, and of
failing references it failed. A voice with no [truth
control](#what-the-calibration-set-holds-and-who-graded-it) gets a line under it saying so. The
developer, editorial and interface voices have none yet. Their result does not show that the model
grades an untrue statement 1. Below those lines the command names each truth control that the
model did not grade 1. Then it
names every passage the model put on the other side of 8, however many there are. When there are
fewer than ten, the other passages the model graded differently follow, furthest from their
reference grade first, up to ten lines in all. It prints no total over all voices.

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
passages, in its reviews of Museum pull requests. The maintaining agent graded the passages of
every other voice. It is the Claude agent that keeps this repository for its owner, punk6529 on
GitHub, and its grades and rulings carry the project's name, "6529 Writer", in `graded_by`.

| Voice | Passages | Grades | Scored | Prompt examples | Graded by |
| --- | --- | --- | --- | --- | --- |
| curatorial | 42 | 1 to 9 | 36 | 6 | The language judge, in its reviews of Museum pull requests on 2026-11-29; 12 by the owner's ruling, 1 by the maintaining agent's |
| developer | 23 | 3 to 10 | 18 | 5 | The maintaining agent, on rubric 1.0; 3 by the owner's ruling, 2 by the agent's |
| solidity | 22 | 1 to 9 | 18 | 4 | The maintaining agent, on rubric 1.0; 1 by the agent's ruling |
| technical | 20 | 1 to 9 | 17 | 3 | The maintaining agent, on rubric 1.0; 2 by the owner's ruling, 4 by the agent's |
| interface | 22 | 2 to 9 | 18 | 4 | The maintaining agent, on rubric 1.0; 2 by the owner's ruling, 1 by the agent's |
| editorial | 20 | 3 to 9 | 17 | 3 | The maintaining agent, on rubric 1.0; 3 by the owner's ruling, 3 by the agent's |

Each curatorial passage keeps the judge's reasons and replacements. The 107 passages of the other
voices are real texts from public 6529 repositories: commit messages, comments, errors, NatSpec,
documentation, site strings, release notes and governance records. The maintaining agent graded 91
of them on rubric 1.0 on 29 November 2026. On 1 December 2026, for release 0.9.0, it added 16
more, each picked as an example of passing text so that every voice has at least 5 scored passing
passages. A Claude agent that graded the 16 blind failed 2 of them, and every voice still has at
least 5 scored passing passages.

Each passage has a status:

- `agreed`: no second opinion exists, or each one is within one point and on the same side of 8,
  or a ruling settled the passage. An agreed passage is scored, unless it is a prompt example.
- `disputed`: a second opinion, in the passage's `opinions` list, differs by two or more or falls on
  the other side of 8. A disputed passage stays in the file until a ruling settles it, and stays out
  of the score and out of the examples.

Second grades came from three reviews:

| Second grader | Passages | Disputed | Ruled by | Ruling |
| --- | --- | --- | --- | --- |
| Codex, OpenAI's coding agent, in its review of release 0.2.0 for the owner | 37 | 22: 12 curatorial, and 10 of the 91 the maintaining agent graded on 2026-11-29 | The owner, on 2026-12-01 | Codex's grade on 18, the first grade on 4 |
| Two Claude agents, blind, on 2026-12-01 | 82 | 8 | The maintaining agent, reviewing its own grades for the owner | The blind grade on 5, the first grade on 2, a grade between the two on 1 |
| A third Claude agent, blind, on 2026-12-01 | 16 | 2 | The maintaining agent | The blind grade on both |

The two agents graded the 82 passages that still carried the maintaining agent's grade. They were
the 81 of the 91 that the owner had not ruled on, and the one curatorial passage the agent had ruled
on. The third agent
graded the 16 passages added for 0.9.0. Each blind grader read the rubric, the prompt, the guide and
each passage with its context, and never the earlier grade. The two agents' grades were within one
point of the first grade on 79 of the 82 and on the same side of 8 on 74. The third agent's were
within one point on all 16 and on the same side of 8 on 14.

On 4 December 2026 no model calibrated in the technical voice. Claude Opus 5.5, Claude Sonnet 5.5
and Claude Fable 5.2 failed two passing references: `ce8ea9ad686`, graded 8, in all five runs, and
`cb9faaae8de`, graded 9, in four of them. The owner delegated the
ruling, and the maintaining agent ruled both 7 against the rubric's bands. Each has more suspect
patterns than grade 8 allows, as each ruling's reason names. It made the rulings after it saw the
models' grades, and both rulings give the blind second grades as well (7 and 8). With the new
grades, four of the five runs that failed that day are calibrated.

Every passage in release 0.10.0 is agreed. Each ruling in `calibration/rulings.jsonl` gives the
grade, who ruled and the evidence. No person has reviewed the maintaining agent's rulings, or its
grades on the passages the owner did not rule on.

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
judge graded 8 or 9. It leaves out all 17 passages the judge graded 1. For 14 of them, the grade
rests on a record, a page or a video the set does not hold. The judge's reasons for the other 3 name
a placeholder the passage itself shows. Three curatorial passages in the set are graded 1, each
by a ruling. Two are truth controls. The third has no context, so it is scored but is not a truth
control: its grade rests on three `[fact: ...]` placeholders the passage itself shows.

Prompt examples are passages marked `example`. They are never scored, so a model is not graded on
a passage its prompt already showed it.

## How a grade changes

A grade in the set is never edited in place. To change one, a person adds a ruling to
`calibration/rulings.jsonl` in a pull request, with the new grade, their name in `graded_by` and the
evidence. The owner has also delegated rulings to the maintaining agent, and each of those names
6529 Writer in `graded_by`. `tools/build_calibration.py` applies a ruling in the next release, and
the passage keeps the earlier grade, grader and reason in its `history`. A ruling's own `opinions`
field gives the number of the passage's second opinions it settles, and its `prior` field can name
the grade it replaces.

A second opinion goes to `calibration/opinions.jsonl` the same way. When it differs by two or
more, or falls on the other side of 8, it turns the passage disputed until a ruling settles it.
