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

1. On a branch, set the version in `src/writer6529/__init__.py`, the rubric's first paragraph,
   the action references in `.github/workflows/writing.yml` and `required-writing.yml`, and the
   install and workflow lines in the README. `tests/test_release.py` fails until all of them agree.
2. Move the changelog's Unreleased entries under the new version's heading, with the date.
3. If the test set or the rules changed, run `python tools/measure.py --write` and commit the
   table.
4. Open a pull request. When it merges, tag the merge commit and push the tag:

   ```bash
   git tag -a v0.2.0 -m "6529 Writer 0.2.0"
   git push origin v0.2.0
   ```

5. Create the GitHub release from the tag, with the changelog entry as its notes.

Release tags cannot be moved or deleted, and only maintainers can create them; the repository's tag
rulesets enforce both. A wrong release is fixed by the next one. The tags are annotated, not signed:
a release's provenance rests on those rulesets and on GitHub's record of who pushed the tag, and
nothing downstream can verify a signature on it.

## Promoting a rule

A flagged rule becomes strict when it clears the strict threshold in
[precision.md](precision.md) and has run on real pull requests for at least one release. Change its
pattern page's status line, regenerate the table, and name the promotion in the changelog.
