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

Only a maintainer can create a release tag, so a maintainer runs these steps, in a clone with
Python 3.10 or later and git.

1. On a branch, set the version in `src/writer6529/__init__.py` and in every place a consumer
   copies it from. `tests/test_release.py` lists them, and fails until all of them agree:
   - the rubric's first paragraph, `judge/README.md` and `SECURITY.md`;
   - the action references in `.github/workflows/writing.yml` and `required-writing.yml`;
   - the README, and `docs/ci.md` (workflow, action, install line and pre-commit `rev`);
   - `docs/org-ruleset.md`, `docs/judge-integration.md`, the tag commands in step 6 and the
     install line in step 8;
   - the false-alarm issue template.

   The changelog keeps the old versions: it is history.
2. Move the changelog's Unreleased entries under the new version's heading, with the date.
3. Rebuild what the change affects, in this order, and commit what each command writes:
   - If the test set's sources changed (new judge reviews, new rewrite commits), or
     `tools/build_testset.py` changed, rebuild the test set with it, using the command and the
     pinned commits in [testset/README.md](../testset/README.md#rebuilding-the-set).
   - If the test set, a calibration file or `tools/build_calibration.py` changed, run
     `python tools/build_calibration.py`.
   - If a rule, the test set, the calibration set or `tools/measure.py` changed, run
     `python tools/measure.py --write`.
4. Grade this repository's own pages with the language judge. The checker finds only what a
   pattern can, and a page can pass it and still fail its reader.

   1. `6529-writer judge calibration --voice technical > calibration.md` writes the calibration
      test. Send it to the model you mean to grade the pages with, and save its answer as
      `grades.jsonl`, one `{"id": ..., "grade": N}` line per passage.
   2. `6529-writer judge score grades.jsonl --voice technical` must print `calibrated`. When it
      prints `not calibrated`, it exits 1 and names the passages the model missed; use another
      model.
   3. Build the grading prompt for the pages a reader meets, and send it to that model three
      times, in three fresh sessions that see none of the others' answers:

      ```bash
      6529-writer judge prompt --voice technical README.md REVIEWING.md CONTRIBUTING.md SECURITY.md \
        docs/*.md judge/README.md testset/README.md guide/core.md guide/voices/*.md \
        skills/6529-writer/SKILL.md
      ```

   4. A page passes when the median of its three grades is 8 or more. Runs of one model grade an
      unchanged page differently: three runs graded one page 8, 9 and then 7. One grade therefore
      decides nothing. Fix each page whose median is below 8, and grade it three times again.
5. Open a pull request, with the three grades of each page from step 4 and the model that gave them
   in its description. Its required checks are `checks`, `python 3.10`, `package` and `DCO`, which
   checks that every commit is [signed off](../CONTRIBUTING.md#sign-your-work). The `checks` job
   runs the action from the pull request's checkout; `python 3.10` runs the tests, and `package`
   installs the package and runs the command from outside the checkout. The `Writing (required)`
   workflow skips this repository: it calls the action at the new tag, which does not exist until
   the pull request merges.
6. When it merges, fetch `main` and tag the commit the merge made there, then push the tag. Put
   that commit's SHA in place of `MERGE_COMMIT`:

   ```bash
   git fetch origin main
   git tag -a v0.9.0 -m "6529 Writer 0.9.0" MERGE_COMMIT
   git push origin v0.9.0
   ```

7. Create the GitHub release from the tag, with the changelog entry as its notes.
8. Smoke-test the published tag from outside this checkout:
   1. Create a fresh environment and install the tag:

      ```bash
      python -m venv smoke && smoke/bin/pip install "git+https://github.com/6529-Collections/6529-writer@v0.9.0"
      ```

   2. Run `smoke/bin/6529-writer --version`. It prints `6529-writer` and the new version.
   3. In a clone of any repository, run `6529-writer check README.md` with that environment's
      command. It prints a count line, such as `0 hits in 0 of 1 files`. Exit status 2 means a
      usage, config or git error, or a named file that is missing, that the system refuses to read,
      or that links out of the repository. The error message names the cause: fix it and run the
      check again.
   4. Run the `CI` workflow on `main` once more, from the repository's Actions tab. It runs the
      action from the merged commit.

The repository's tag rulesets keep a release tag from being moved or deleted, with no bypass, and
let only maintainers create one. Anyone with admin access to the repository can still edit or
delete those rulesets. To correct a wrong release, publish the next one. The tags are annotated,
not signed: a release's provenance rests on those rulesets and on GitHub's record of who pushed the
tag, and nothing downstream can verify a signature on it.

## Promoting a rule

A flagged rule can become strict once it meets all three conditions:

- It clears the strict threshold in [precision.md](precision.md#thresholds): at most 10% of its hits
  counted as false, with that 10% rounded down to a whole number of hits. A hit on passing text
  counts as true when a ruling found the rule's fault there, as [the test set's
  README](../testset/README.md#how-a-hit-is-counted) sets out.
- It has run on real pull requests for at least one release.
- It has evidence in the test set's strong sources: the judge's reviews, replacements and graded
  pages, the 6529 Provenance commits that rewrote pages for these rules, and the hand-made cases.
  It needs at least 10 hits there, on passages from at least 3 different pages or pull requests,
  and at least 5 passing passages in its voices that it stays quiet on. A rule with no hits clears
  the threshold, so the threshold alone says nothing about it.

`python tools/measure.py --check` fails a strict rule that lacks the evidence the third condition
asks for, and a strict rule the test set cannot measure. The rules that were strict when 6529 Writer
0.9.0 set the bar keep their status. The check exempts them from both, including the three the test
set cannot measure, and [precision.md](precision.md#thresholds) lists those that fall short of it.

To promote a rule, change its pattern page's status line, regenerate the table with
`python tools/measure.py --write`, and name the promotion in the changelog.
