# Releasing

A release is a tag `vMAJOR.MINOR.PATCH` on a commit of `main`. Consumers pin the tag, so a release
fixes the guide, the rules, the rubric and the calibration set together.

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

1. On a branch, set the version in `src/writer6529/__init__.py` and in every place a consumer
   copies it from. `tests/test_release.py` lists them, and fails until all of them agree:
   - the rubric's first paragraph, `judge/README.md` and `SECURITY.md`;
   - the action references in `.github/workflows/writing.yml` and `required-writing.yml`;
   - the README, and `docs/ci.md` (workflow, action, install line and pre-commit `rev`);
   - `docs/org-ruleset.md`, `docs/judge-integration.md` and the tag commands in step 5;
   - the false-alarm issue template.

   The changelog keeps the old versions: it is history.
2. Move the changelog's Unreleased entries under the new version's heading, with the date.
3. If a rule changed, run `python tools/measure.py --write` and commit the table. If the
   test set's sources changed (new judge reviews, new rewrite commits), rebuild it first with
   `tools/build_testset.py`, using the command and the pinned commits in
   [testset/README.md](../testset/README.md#rebuilding-the-set). If the test set or a
   calibration file changed, run `python tools/build_calibration.py`. Commit what each writes.
4. Open a pull request. Its required checks are `checks`, `python 3.10`, `package` and `DCO`.
   The `checks` job runs the action from the candidate checkout; `python 3.10` runs the tests, and
   `package` installs the package and runs the command from outside the checkout. The
   `Writing (required)` workflow skips this repository: it calls the action at the new tag, which
   does not exist until the pull request merges.
5. When it merges, tag the merge commit and push the tag:

   ```bash
   git tag -a v0.9.0 -m "6529 Writer 0.9.0"
   git push origin v0.9.0
   ```

6. Create the GitHub release from the tag, with the changelog entry as its notes.
7. Smoke-test the published tag from outside this checkout. Install it into a fresh environment
   with `pip install "git+https://github.com/6529-Collections/6529-writer@v0.9.0"`, then run
   `6529-writer --version` and `6529-writer check` on a page. Run the CI workflow on `main` once
   more: it runs the action from the merged commit.

Release tags cannot be moved or deleted, and only maintainers can create them; the repository's tag
rulesets enforce both. A wrong release is fixed by the next one. The tags are annotated, not signed:
a release's provenance rests on those rulesets and on GitHub's record of who pushed the tag, and
nothing downstream can verify a signature on it.

## Promoting a rule

A flagged rule becomes strict when it clears the strict threshold in
[precision.md](precision.md) and has run on real pull requests for at least one release. A rule
with no hits clears that threshold, so it also needs evidence in the strong sources. It needs at
least 10 hits, on passages from at least 3 different pages or pull requests, and at least 5 passing
passages in its voices that it stays quiet on. `tools/measure.py --check` fails a strict rule below that bar.
The rules that were strict before 0.9.0 keep their status, and the precision page lists those that
fall short. Change the pattern page's status line, regenerate the table, and name the promotion in
the changelog.
