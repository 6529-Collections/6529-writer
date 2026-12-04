# Releasing

A release is a tag `vMAJOR.MINOR.PATCH` on a commit of `main`. Consumers pin the tag, so they take
the guide, the rules, the rubric and the calibration set of one release together.

## What changes the version

| Change | Version |
| --- | --- |
| A rule becomes strict; a strict rule matches more; a rule runs in a new voice | minor before 1.0, major after |
| The rubric's scale, caps or pass mark change | minor before 1.0, major after |
| A new flagged rule; a flagged rule changes; a new pattern page | minor |
| A fix that removes false hits; guide wording; documentation | patch |

A change that can fail a pull request that passed before is breaking, and the changelog names each
one under its own heading.

## Steps

Only a maintainer can create a release tag, so you need the maintainer role to run these steps. You
also need Python 3.10 or later, git, and a clone of this repository with the `6529-writer` command
installed from it by `pip install .`. Step 4 needs access to the model that grades
the pages. The commands are written for Bash, such as Git Bash on Windows.

1. On a branch, set the version in `src/writer6529/__init__.py` and in every place a consumer
   copies it from. `tests/test_release.py` lists them, and fails until all of them agree:
   - the rubric's first paragraph, `judge/README.md` and `SECURITY.md`;
   - the action references in `.github/workflows/writing.yml` and `required-writing.yml`;
   - the README, and `docs/ci.md` (workflow, action, install line and pre-commit `rev`);
   - `docs/org-ruleset.md`, `docs/judge-integration.md`, the tag commands in step 6 and the
     install line in step 8;
   - the false-alarm issue template.

   Leave the old version numbers in the changelog: each names the release its entry records.
2. Move the changelog's Unreleased entries under the new version's heading, with the date.
3. Rebuild what the change affects, in this order, and commit what each command writes:
   1. If the test set's sources or `tools/build_testset.py` changed, rebuild the test set with it,
      using the command and the pinned commits in
      [testset/README.md](../testset/README.md#rebuilding-the-set). New judge reviews, or new
      commits for the `rewrites`, `strings` or `comments` sources, change the sources.
   2. If the test set, a calibration file or `tools/build_calibration.py` changed, run
      `python tools/build_calibration.py`.
   3. If a rule, the test set, the calibration set or `tools/measure.py` changed, run
      `python tools/measure.py --write`.
4. Grade this repository's own pages with the language judge. The checker finds only what a regular
   expression can find, so a page with no hits can still grade below 8.

   1. `6529-writer judge calibration --voice technical > calibration.md` writes the calibration
      prompt. Send it to the model you mean to grade the pages with, in a fresh session, the way
      [the README's judge steps](../README.md#run-the-judge) show. Save its answer as
      `grades.jsonl`, one `{"id": ..., "grade": N}` line per passage.
   2. Run `6529-writer judge score grades.jsonl --voice technical`. Its last line must read
      `calibrated`, and it exits 0. When the last line starts `not calibrated`, it exits 1 and
      names the passages the model missed; use another model.
   3. Build the grading prompt for the pages a reader meets:

      ```bash
      6529-writer judge prompt --voice technical README.md REVIEWING.md CONTRIBUTING.md SECURITY.md \
        docs/*.md judge/README.md testset/README.md guide/core.md guide/voices/*.md \
        skills/6529-writer/SKILL.md > pages-prompt.md
      ```

      Send `pages-prompt.md` to that model three times, each in a fresh session that sees none of
      the others' answers.

   4. A page passes when the median of its three grades is 8 or more. Runs of one model grade an
      unchanged page differently: on 1 December 2026, three runs of Claude Opus 5.5 graded the same
      text of `README.md` 8, 7 and 8. A single grade therefore does not settle whether a page
      passes. Fix each page whose median is below 8, and grade it three times again.
5. Open a pull request. In its description, give the three grades of each page from step 4 and
   the model that gave them. The pull request has four required checks:
   - `checks` runs the action from the pull request's checkout;
   - `python 3.10` runs the tests;
   - `package` installs the package and runs `6529-writer` from outside the checkout;
   - `DCO` checks that every commit is [signed off](../CONTRIBUTING.md#sign-your-work).

   The `Writing (required)` workflow, which an [organization ruleset](org-ruleset.md) can require
   in other 6529 repositories, skips this repository: it calls the action at the new tag, which does
   not exist until step 6 pushes it.
6. When the pull request merges, fetch `main` and tag the commit the merge made there, then push
   the tag. Put
   that commit's SHA in place of `MERGE_COMMIT`:

   ```bash
   git fetch origin main
   git tag -a v0.10.2 -m "6529 Writer 0.10.2" MERGE_COMMIT
   git push origin v0.10.2
   ```

7. Create the GitHub release from the tag, with the changelog entry as its notes.
8. Smoke-test the published tag from a new, empty folder outside this checkout. On Windows, use
   `smoke/Scripts` wherever these steps say `smoke/bin`.
   1. Create a fresh environment in that folder and install the tag:

      ```bash
      python -m venv smoke && smoke/bin/pip install "git+https://github.com/6529-Collections/6529-writer@v0.10.2"
      ```

   2. Run `smoke/bin/6529-writer --version`. It prints `6529-writer` and the new version.
   3. Clone any repository into the same folder, change into the clone, and run
      `../smoke/bin/6529-writer check README.md`. It prints a count line, such as `0 hits in 0 of 1
      files`. Exit status 0 or 1 means the check ran: 1 only reports strict hits in that
      repository's README. Exit status 2 means an error, and the message names its cause. The causes
      are a usage, config or git error, or a named file that is missing, that the system refuses to
      read, or that links out of the repository. Fix the cause and run the check again.
9. Run the `CI` workflow on `main` once more, from the repository's Actions tab. It runs the
   action from the merged commit, and passes when every job shows a green check. When a job fails,
   fix the cause on a branch and publish the fix as the next patch release.

## Release tags

The repository's tag rulesets keep a release tag from being moved or deleted, with no bypass, and
let only maintainers create one. Anyone with admin access to the repository can still edit or
delete those rulesets. To correct a wrong release, publish the next one. The tags are annotated,
not signed: a release's provenance rests on those rulesets and on GitHub's record of who pushed the
tag, and nothing downstream can verify a signature on it.

## Promoting a rule

A flagged rule can become strict once it meets all three conditions:

- It clears the strict threshold in [precision.md](precision.md#thresholds): at most 10% of its hits
  counted as false, with that 10% rounded down to a whole number of hits. A hit on passing text
  counts as true when an adjudication found the rule's fault there, as [the test set's
  README](../testset/README.md#how-a-hit-is-counted) sets out.
- It has run on real pull requests for at least one release.
- It has evidence in the test set's strong sources: the judge's reviews, replacements and graded
  pages, the 6529 Provenance commits that rewrote pages for these rules, and the hand-made cases.
  It needs at least 10 hits there, on passages from at least 3 different pages or pull requests,
  and at least 5 passing passages in its voices that it stays quiet on. A rule with no hits clears
  the threshold, so the threshold alone says nothing about it.

`python tools/measure.py --check` fails a strict rule that lacks the evidence the third condition
asks for, and a strict rule the test set cannot measure. Seventeen rules are exempt: the rules that
were strict before release 0.9.0 added the third condition and are strict still. The check fails
none of them. Three of the 17 are ones the test set cannot measure, and
[precision.md](precision.md#thresholds) lists each of the others that lacks the evidence.

To promote a rule, change its pattern page's status line, regenerate the table with
`python tools/measure.py --write`, and name the promotion in the changelog.
