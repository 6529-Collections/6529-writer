# Agent guide

An automated coding agent in this repository follows [CONTRIBUTING.md](CONTRIBUTING.md) like any
contributor, and the rules below as well.

## Scope

- This repository holds the guide (`guide/`), the checker (`src/writer6529/`), the judge
  (`judge/`), the test set (`testset/`) and the tools that build and measure them (`tools/`).
- Other 6529 repositories adopt a release of it. Change nothing in another repository from here.
- The checker is Python 3.10 or later with the standard library only. Add no dependency.
- Text about 6529 Provenance never says it is audited or on mainnet; this repository's config lists
  both as false claims.

## Rules for code

- A rule's behavior lives in `src/writer6529/rules.py`; its status, its voices and its question
  live in its pattern page, `guide/patterns/<id>.md`. A rule without a page, or a checked page
  without a rule, fails the tests.
- An exception to a rule names its reason in a comment, with the text that needed it.
- A change to a rule updates its pattern page, its tests and the precision table
  (`python tools/measure.py --write`) in the same change.
- A new rule ships flagged. Never make a rule strict in the same change that adds it.
- `testset/passages.jsonl` is built by `tools/build_testset.py` from the judge's reviews and git
  history; never edit it by hand. Add a hand-made case to `testset/cases.jsonl`, and an adjudication
  to `testset/adjudications.jsonl` only after a person has ruled on it, or the owner has delegated
  the ruling and the row says so.

## Rules for text

- Follow [the core guide](guide/core.md) and the voice the config gives each file, and use the
  words of [the glossary](docs/glossary.md).
- Run `PYTHONPATH=src python -m writer6529 check` and fix every hit before you hand over. This
  repository's own check has no hits; keep it so.
- The judge's rubric and calibration set change only in a release. Never edit a grade in
  `judge/calibration/passages.jsonl`: a grade changes only through a ruling in
  `judge/calibration/rulings.jsonl` that names who ruled and the evidence, and the passage keeps
  its earlier grade in its history. A second opinion goes in `judge/calibration/opinions.jsonl`.

## Before you hand over

Run every check in [CONTRIBUTING.md](CONTRIBUTING.md#checks) and report each result, failures
included, with the output.

## Merging into main

One eligible maintainer can merge a pull request, including their own.
A request to merge covers the maintainer's PR permission. A review request
alone does not authorize a merge. Keep all release and deployment limits.

If GitHub says `BLOCKED`, check the reason. Stop for conflicts, unresolved
feedback, a stale branch, pending or failed required checks, or a change
in policy. When the live rules require zero approvals and the maintainer
has permission to update `main` through a PR, do not ask for a second reviewer.

Review the diff and feedback. Run `seize-merge NUMBER` to check the actor,
rules and head. For an authorized merge, run
`seize-merge NUMBER --merge REVIEWED_HEAD_SHA` with the full commit ID you
reviewed. Report an actual rejection with its reason. Never push directly
to `main`, invent an approval or change protections to land a PR.

If the command is missing, review the [shared helper][merge-helper] and
verify the file's SHA-256 before running it. Use Python 3.10 or later,
Git and an authenticated GitHub CLI. From this repository, run
`python /path/to/merge_6529.py NUMBER` with the same options.

Expected SHA-256 of the linked file is
`f039dfd9f2ffc31f172c61463f3c8a06275301f2010cdf3c16176b52529a86e8`.

[merge-helper]: https://github.com/6529-Collections/6529seize-frontend/blob/9c5898787e625fa22c343b9a619dbab7499a515f/ops/scripts/maintainer-merge/merge_6529.py
