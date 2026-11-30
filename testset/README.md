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

The Museum dedicates its own writing to the public domain under CC0 1.0 (its RIGHTS.md). The 6529
Provenance repositories are licensed under the Apache License 2.0. Only passages from public
repositories are in the set.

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
- The set has 417 curatorial, 127 solidity and 68 technical passages, and none in the developer,
  editorial or interface voices. For those voices the measurement also reads the agreed
  calibration passages, 78 in all, as the next section says. They are few, and 6529 Writer graded
  them, so their numbers are a first look, not evidence a rule's status can rest on.
- `glossary`, `false-claim`, `commit-subject`, `opt-out` and `unreadable` need a repository's
  config, a commit message or a whole file; the table marks them "not measured".

## The calibration passages

`tools/measure.py` also reads the agreed passages of `judge/calibration/passages.jsonl` in every
voice but curatorial, whose passages come from this set already. A grade under 8 fails. A passage
that is one interface or log string is read as a string; commit messages are left out, because the
measurement does not run the commit-message check. 6529 Writer graded these passages on rubric 1.0
for the owner, and no person has reviewed the grades yet. The precision page gives them their own
column, "Developer, interface and editorial".

## Adding a passage

A confirmed false alarm or a missed fault becomes a case: add it to `cases.jsonl` with its source,
its voice and its label, run the measurement, and commit both. The issue templates ask for what a
case needs.
