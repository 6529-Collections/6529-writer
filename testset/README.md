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
| `adjudications.jsonl` | A person's ruling on a hit on passing text that found the fault the rule names |

## Where the passages come from

- `review`: a passage the language judge quoted as failing in a review it posted on a
  `6529-Collections/6529networkmuseum` pull request on 29 November 2026, labelled with the
  judge's grade and reason. A passage graded 8 or above is labelled pass.
- `replacement`: the text the judge wrote to replace a failing passage, labelled pass. The judge
  marked missing facts as `[fact: ...]`; the builder removes those marks. In the review of the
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

## How a hit is counted

A rule hits a passage or it does not. A hit on a failing passage is a true positive. A hit on a
passing passage is a false positive, unless `adjudications.jsonl` records that a person found the
fault the rule names there. An em dash on a page the judge graded 8 as a whole is one such case. Page rules
that read a page's opening run on whole pages only, never on a passage cut from the middle of one.

## Adding a passage

A confirmed false alarm or a missed fault becomes a case: add it to `cases.jsonl` with its source,
its voice and its label, run the measurement, and commit both. The issue templates ask for what a
case needs.
