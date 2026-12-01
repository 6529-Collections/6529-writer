# The test set

Each rule is measured against labelled passages from 6529's own history, so a rule earns its
status on the text 6529 writes, not on examples made up to fit it.
`python tools/measure.py --write` measures every rule and writes [docs/precision.md](../docs/precision.md);
CI fails when that table is stale or a rule fails its threshold.

## The files

| File | Holds |
| --- | --- |
| `passages.jsonl` | Passages built by `tools/build_testset.py` from the judge's reviews and from git history |
| `cases.jsonl` | Whole-page cases added by hand, each from a public repository's history |
| `adjudications.jsonl` | Rulings on hits on passing text that found the fault the rule names, each with who ruled, when, the line and the reason |
| `guides.jsonl` | Examples that public style guides give as writing to avoid and writing to use, each with its source, page and license |
| `faults.jsonl` | The faults the judge names in its reasons ("contrast formula", "noun pile"), each with the words that name it and the rules meant to catch it |

## Where the passages come from

- `review`: a passage the language judge quoted as failing in a review it posted on a
  `6529-Collections/6529networkmuseum` pull request on 29 November 2026, labelled with the
  judge's grade and reason. A passage graded 8 or above is labelled pass.
- `replacement`: the text the judge wrote to replace a failing passage, labelled pass. A
  replacement in which the judge marked a missing fact as `[fact: ...]` is a draft, not passing
  text, and the builder leaves it out (23 of them). In the review of the
  rendered Museum site, the judge quoted a page's title and first paragraph on one line joined by
  a dash; the builder splits them back into a heading and a paragraph.
- `page`: a whole Museum page the judge graded in a review's table, read at the commit the review
  names, labelled pass at 8 or above.
- `git`: a paragraph a commit in `6529-Collections/6529-provenance` or
  `6529-Collections/6529-provenance-app` removed (labelled fail) or added (labelled pass), from
  commits that rewrote pages for the writing rules. These labels are weaker than the judge's: a
  removed paragraph was not always wrong.
- `case`: the design page and README openings of 6529 Provenance before and after their rewrites,
  as that repository's checker tests quote them, and the README after its rewrite.

Those five sources are the strong ones: the thresholds rest on them. Three more reach the voices
they barely cover. Each comes from commits, picked by hand, whose subject says they improved the
writing, and each labels the old text fail and the new text pass:

- `rewrites`: Markdown paragraphs rewritten in `6529-Collections/6529seize-frontend`,
  `6529-Collections/6529seize-backend` and `6529-Collections/6529-stream`, in the developer voice
  for READMEs in code folders and the technical voice for the Stream README.
- `strings`: interface strings rewritten in the frontend's message files, `i18n/messages/*.json`:
  the same key with an old and a new value. Only English strings of three words or more that were
  reworded, not replaced, are kept. A string under a `museum` key is the Museum site's own copy, in
  the curatorial voice; the precision page's "Museum site strings" column reads those alone.
- `comments`: NatSpec and code comments rewritten in 6529 Stream's "complete and accurate NatSpec"
  commit, in the solidity voice, read as strings: word rules only.

Those commits followed each repository's own conventions, not the 6529 Writer guide, so a rewrite's new text
can keep a fault the guide names. They count apart, under "Other evidence" on the precision page,
and never toward a threshold. Feature commits, renames and restored wording are left out, because
there the old text was not worse writing.

The Museum dedicates its own writing to the public domain under CC0 1.0 (its RIGHTS.md). The 6529
Provenance repositories and the frontend and backend are licensed under the Apache License 2.0; 6529
Stream was under the MIT License at the commits used. Only passages from public repositories are in
the set.

## Public style guides

`guides.jsonl` holds 308 examples that public style guides print as writing to avoid (fail) and
writing to use (pass). Each is copied word for word, with its page's address and license. Line
breaks are joined, links and emphasis are plain text, and code is in backticks. Their labels are
independent of 6529, so they measure what the rules miss as well as what they hit, in the
technical, interface, editorial and developer voices. They follow each organisation's house style,
which differs from the 6529 Writer guide in places, so they count apart, under "Other evidence", and never
toward a threshold.

| Source | Examples | License |
| --- | --- | --- |
| [GOV.UK style guide and writing guidance](https://guidance.publishing.service.gov.uk/) | 66 | Open Government Licence v3.0 |
| [GOV.UK Design System](https://design-system.service.gov.uk/) | 39 | Open Government Licence v3.0 |
| [Google developer documentation style guide](https://developers.google.com/style), Technical Writing One and the error-messages course | 137 | Creative Commons Attribution 4.0 |
| [18F Content Guide](https://github.com/18F/guides) | 16 | Public domain, with a CC0 1.0 dedication |
| [Digital.gov plain language guidance](https://digital.gov/guides/plain-language/) and the PlainLanguage.gov archive | 50 | US federal work, free of copyright; the archive also CC0 1.0 |

Contains public sector information licensed under the Open Government Licence v3.0. The Google
examples are © Google, licensed under CC BY 4.0, and changed here only as described above.

## Rebuilding the set

`tools/build_testset.py` rebuilds `passages.jsonl` from the judge's review files, a clone of the
Museum repository and local clones of the public repositories below. A rebuild with the same inputs
gives the same file.

```bash
python tools/build_testset.py --reviews REVIEWS --museum MUSEUM \
  --git PROVENANCE@328d053,76beadf,122df05,6b57e15 \
  --git PROVENANCE_APP@0eb7202,92f50f1,82ff8aa \
  --rewrites developer=FRONTEND@48b6953e2ccf,2f193ce09fc9 \
  --rewrites developer=BACKEND@a03226e051b3,7d3d20317ff0,5500535f4280 \
  --rewrites developer=STREAM@976dcc4d4b7b \
  --rewrites technical=STREAM@e28cc57de666 \
  --strings FRONTEND@98154fd29552,e215d6254216,2de98eac9592,04c9c1d26872,b39fb80e7daa,b4fa58e32a28,\
6e06a178b598,aae2b4100e59,8a31c6770166,c0dc24907e3b,084397777311,c258480d5395,95a0c30cde1e,7132db738d42,\
3bf97fb98a33,e1b4f5a2d9e8,901525893390,bca079a3cf7b,df35e42b2c91,fe756045ee94,278056435079,c5316f46100f,\
24fdbf3d4fa3 \
  --comments STREAM@e5fe78cd7117 \
  --comments FRONTEND@c0e2cd59eb0c
```

`PROVENANCE`, `PROVENANCE_APP`, `FRONTEND`, `BACKEND` and `STREAM` are clones of
`6529-Collections/6529-provenance`, `6529-provenance-app`, `6529seize-frontend`,
`6529seize-backend` and `6529-stream`. Join the `--strings` list into one argument.

The builder prints what it leaves out and why: replacements with a `[fact: ...]` mark, and graded
pages missing at the commit their review names (42) or over 40,000 characters.

## How a hit is counted

A rule hits a passage or it does not. A hit on a failing passage counts as true, whether or not the
rule found the fault the passage failed for. A hit on a passing passage counts as false, unless
`adjudications.jsonl` holds a ruling that the fault the rule names is there. An em dash on a page
the judge graded 8 as a whole is one such case. Page rules that read a page's opening run on whole
pages only, never on a passage cut from the middle of one. Each passage keeps the path of its file,
so a rule that treats a README differently sees the name.

The four rulings in `adjudications.jsonl` are 6529 Writer's, made for the owner, who delegated
them; Codex's review of release 0.2.0 checked the text of the first three again. No person has
ruled on them yet, and each ruling says so. `tools/measure.py` counts a ruling only when it names
a passing passage, a rule that hits it, the verdict "fault", who ruled, the date, the line and the
reason.

## The faults the judge named

A failing review passage carries the judge's reason, which names its faults: "contrast formula;
noun pile; defensive close". `faults.jsonl` maps the words of those reasons to the rules meant to
catch each fault. For each fault, `tools/measure.py` reports how many failing passages name it and
how many of those a mapped rule hits. That is recall on the faults the judge named. A fault no
rule covers is listed as a gap. The map is a reading of the judge's words, made by 6529 Writer, and
a person can correct it like any other file here.

## What the numbers cannot show

- The count is agreement with a passage's label, not proof that a hit is right: a rule that fires
  on a failing passage for the wrong reason still counts as true.
- Recall counts only the faults the judge named, and only in the curatorial voice, where its
  reviews come from. The judge names the faults that cost the most grade, not every one.
- Passages from one page, one pull request or one rewrite are not independent, so a rule's count
  overstates the evidence behind it.
- The strong sources hold 417 curatorial, 127 solidity and 68 technical passages, and none in the
  developer, editorial or interface voices. The rewrites and the calibration passages reach those
  voices, but their labels are weaker, as the sections above say, so their numbers are questions
  for a person, not evidence a rule's status can rest on. Nothing yet covers the editorial voice
  beyond 14 calibration passages.
- `glossary`, `false-claim`, `commit-subject`, `opt-out` and `unreadable` need a repository's
  config, a commit message or a whole file; the table marks them "not measured".

## The calibration passages

`tools/measure.py` also reads the agreed passages of `judge/calibration/passages.jsonl` in every
voice but curatorial, whose passages come from this set already. A grade under 8 fails. A passage
that is one interface or log string is read as a string; commit messages are left out, because the
measurement does not run the commit-message check. 6529 Writer graded these passages on rubric 1.0
for the owner, and no person has reviewed the grades yet. The precision page reports them under
"Other evidence", apart from the thresholds.

## Measuring text from repositories that are not public

Text from a repository that is not public never enters this set, because the set is published. To
measure the rules on such text, build its passages to a file outside the repository and read them
with `--extra`. The builder creates the file's folder if it is missing.

```bash
python tools/build_testset.py --rewrites technical=PRIVATE_REPO@COMMIT,COMMIT --out ~/private/passages.jsonl
python tools/measure.py --extra ~/private/passages.jsonl
```

Without `--reviews` and `--museum`, the builder refuses an `--out` inside the repository or any other
git working tree, and it takes both of them or neither. With
`--extra`, the measurement prints counts to the terminal only: no passage text, and it refuses
`--write`, `--check` and `--false`, so nothing from that file reaches a page or a commit. A file
named with `--extra` that does not exist stops the run with exit status 2.

The tests in `tests/test_review_fixes.py` (`PrivateText`) check these guards on a made-up passage
in a temporary folder. The workflow was also run once on this machine, on text from 6529's
non-public repositories, on 1 December 2026; its counts were read in the terminal and are recorded
nowhere in this repository.

## Adding a passage

A confirmed false alarm or a missed fault becomes a case: add it to `cases.jsonl` with its source,
its voice and its label, run the measurement, and commit both. The issue templates ask for what a
case needs.
