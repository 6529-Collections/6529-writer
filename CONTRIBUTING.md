# Contributing

6529 Writer holds the writing guide, the checker and the language judge for 6529 repositories. A
change here changes what each repository that pins a release is held to when it upgrades, so a
change to a rule comes with the evidence for it.

## Contributing inference

Before you start, check the [help wanted
issues](https://github.com/6529-Collections/6529-writer/labels/help%20wanted). If you
contribute from outside the team, claim an available issue with that label before
preparing a pull request. Start with
[`src/writer6529/rules.py`](src/writer6529/rules.py).

### Measure what a writing rule catches and misses

Choose a rule and a voice. Write two original passages that differ in one meaningful
detail. One contains the fault. The other makes a similar, accurate statement. Ask an
agent to predict the result before you run the checker.

Report the rule, voice, passages, expected result and actual result. Try another pair in
a different context before proposing a broader rule. Include both examples in a
regression test if you change the checker. Leave the calibration grades and release
history untouched.

You can give an AI agent this starting prompt.

> Check whether a writing rule catches the intended fault without flagging a valid
> sentence. Identify the relevant source and one counterexample to try. Give me a plan,
> the expected result and what remains unverified. Use only public material. Do not
> post, push or take any live action.

Check each suggestion yourself. Share one reproducible example with the revision you
checked and what you ruled out. Combine duplicate findings before submitting a report.
Use [SECURITY.md](SECURITY.md) for sensitive reports.

## Reporting a bug

Report bugs, ideas and documentation problems as
[issues](https://github.com/6529-Collections/6529-writer/issues/new/choose).

- Search the open and closed issues first. If the bug is already there,
  add a thumbs-up, or a comment with details the issue lacks.
- Report one bug per issue.
- Report only bugs you have seen happen yourself. A report written with
  an AI tool is welcome when you have reproduced the bug and checked
  every step and detail in it. Do not file unverified findings from an
  AI or automated audit of the code, alone or in bulk.
- Do not post keys, tokens, seed phrases, private messages or other
  people's personal data.
- Report security problems privately, as [SECURITY.md](SECURITY.md)
  describes, never in a public issue.
- Not on GitHub? Post in the
  [6529 Tech Feedback wave](https://6529.io/waves/e933d8d6-0c78-4e8f-aa12-f67d8c11b4dc)
  on 6529.io.

## Pull requests from outside the team

For now, maintainers accept pull requests from outside the team only for
issues labelled
[`help wanted`](https://github.com/6529-Collections/6529-writer/labels/help%20wanted).

1. Comment on the issue to claim it before you start, and check that
   nobody else has claimed it.
2. Sign off every commit (see [Sign your work](#sign-your-work)).
3. Add or update tests that cover the change, and run the commands
   in [Checks](#checks).

## What to send

- A false alarm: a passage a rule hits that a careful editor would keep. Use the "False alarm"
  issue template; once a maintainer confirms it, the passage becomes a case in the test set.
- A missed fault: a passage that fails a reader and that no rule or pattern names. Use "Missed
  fault".
- A new rule, a change to a rule's status or voices, or a change to the rubric: use "Rule change",
  and agree on it in the issue before opening a pull request.
- A new voice, or a change to what a voice asks of its text: describe it in a "Rule change" issue,
  and agree on it there before opening a pull request.
- A second grade of a calibration passage: add a line to `judge/calibration/opinions.jsonl` with
  your name in `grader`, your grade and the reason. A grade that differs by two or more, or falls on
  the other side of 8, marks the passage disputed. A ruling by the owner, or by the maintaining
  agent where the owner has delegated it, settles it.
- A new calibration passage: a text from a public repository, added to
  `judge/calibration/voices.jsonl` with its origin, its grade, the reason and who graded it. Changes
  to the calibration set ship in the next release.
- A fix to the guide's wording, the checker's code or the documentation: open a pull request.

## A pull request

- One focused change, branched from `main`.
- The description says what changed and why, and which checks you ran, with their output. For a
  repository that pins a release, it names each rule that now hits more or less text, and each rule
  that can now fail a pull request that passed before.
- A change to a rule updates its pattern page, its tests and the precision table in the same pull
  request: run `python tools/measure.py --write`.
- A new rule ships flagged. It becomes strict only in a later release, once it meets the
  conditions in [docs/releasing.md](docs/releasing.md#promoting-a-rule), and that release's
  changelog names the promotion.
- Every commit is signed off.

## Checks

```bash
python -m unittest discover -s tests
python tools/measure.py --check
PYTHONPATH=src python -m writer6529 check
```

The tests of the composite action's script run it in bash. On Windows they use Git for Windows'
bash, and they skip when the only `bash` found is the WSL launcher, which does not pass the
environment through.

CI runs the same three on Python 3.12, the tests on Python 3.10, and installs the package into a
fresh environment to run it from outside the checkout. Its `checks` job runs the third through the
composite action with `mode: all`, so a strict hit on any page of this repository fails it.

## Sign your work

This repository uses the [Developer Certificate of Origin](https://developercertificate.org/)
(DCO). A sign-off states that you wrote the commit, or otherwise have the right to submit it under
the repository's license. Add it with `-s`:

```bash
git commit -s -m "rules: skip Wikidata IDs in the ids rule"
```

Git adds a `Signed-off-by:` line with the `user.name` and `user.email` you configured. Check them
first with `git config --get user.name` and `git config --get user.email`. Never sign off for
another person. To add a missing sign-off to the commits on your branch, run
`git rebase --signoff main` and force-push your branch.

The [DCO app](https://github.com/apps/dco), a GitHub App installed for every 6529-Collections
repository, checks every pull request here and reports the `DCO` check. The check fails a pull
request with a commit that lacks a sign-off from its author. The app does not check merge commits
or commits by bots, so reviewers read the sign-off on those.

## How a change is merged

- `main` takes changes only through pull requests. Its two rulesets block direct pushes and
  force-pushes to it, and its deletion.
- Every merge needs the required checks to pass on a branch that is up to date with `main`:
  `checks`, `python 3.10`, `package` and `DCO`. They sit in the ruleset "main: required checks, no
  bypass", which has no bypass for anyone, administrators included. A person who can edit this
  repository's rulesets, a repository admin or an organization owner, can still change or remove
  that ruleset.
- GitHub asks `6529provenance-maintainers` for reviews through
  `.github/CODEOWNERS`. The requested review is optional.
- Only members of `6529-maintainers` can merge into `main`. One member
  can squash and merge their own pull request. For other contributions,
  a member of this team must review and approve the change before merging.
  GitHub records who merged it and requires no separate approval event.
- Resolve all review conversations before merging. GitHub records the
  maintainer's permission to update the branch as a bypass. The checks
  and conversation rules still apply to every merge.

## Writing

Pages, comments and commit messages here follow the guide this repository defines. A commit's first
line names the area and what changed, in at most 72 characters.

## Security

Report vulnerabilities privately, as [SECURITY.md](SECURITY.md) describes, never in an issue or a
pull request.

## License

By contributing, you agree that your contribution is licensed under the Apache License 2.0, the
license of this repository.
