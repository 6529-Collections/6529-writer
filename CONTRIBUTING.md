# Contributing

6529 Writer holds the writing guide, the checker and the language judge that 6529 repositories
share. A change here changes what every adopting repository is held to at its next upgrade, so a
change to a rule comes with the evidence for it.

## What to send

- A false alarm: a passage a rule hits that a careful editor would keep. Use the "False alarm"
  issue template; the passage becomes a case in the test set.
- A missed fault: a passage that fails a reader and that no rule or pattern names. Use "Missed
  fault".
- A new rule, a change to a rule's status or voices, or a change to the rubric: use "Rule change",
  and agree on it in the issue before opening a pull request.
- A fix to the guide's wording, the checker's code or the documentation: open a pull request.

## A pull request

- One focused change, branched from `main`.
- The description says what changed and why, which checks you ran with their output, and which
  repositories' results the change moves: a rule that hits more, or fails more, says so.
- A change to a rule updates its pattern page, its tests and the precision table in the same pull
  request: run `python tools/measure.py --write`.
- A new rule ships flagged. It becomes strict only when it clears the strict threshold in
  [docs/precision.md](docs/precision.md), in a release whose changelog names the promotion.
- Every commit is signed off.

## Checks

```bash
python -m unittest discover -s tests
python tools/measure.py --check
PYTHONPATH=src python -m writer6529 check
```

CI runs the same three on Python 3.12, the tests on Python 3.10, and installs the package into a
fresh environment to run it from outside the checkout. The check of this repository's own pages
must pass: 6529 Writer follows its own guide.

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

GitHub's [DCO app](https://github.com/apps/dco) checks every pull request in the 6529 Provenance
repositories and reports the `DCO` check, which fails a pull request with a commit that lacks a
sign-off from its author. The app does not check merge commits or commits by bots, so reviewers
read the sign-off on those. It is not installed on this repository yet. Until it is installed and
its check is required, reviewers read the sign-off on every commit.

## How a change is merged

- `main` takes changes only through pull requests. Nobody pushes to it directly, and its history
  is never rewritten.
- Every merge needs the required checks to pass on a branch that is up to date with `main`:
  `checks`, `python 3.10` and `package`. They sit in the rule set "main: required checks, no
  bypass", which has no bypass for anyone, administrators included. Installing the DCO app does
  not make its `DCO` check required: an owner adds it to this rule set after the app is installed.
- A pull request also needs every review conversation resolved and one approval from a member of
  the `6529provenance-maintainers` team, the team that maintains the 6529 Provenance repositories.
  A push after the approval needs a new one. These rules, and the rule that only maintainers update
  `main`, are in a second rule set, "main: maintainer review and merge".
- Only maintainers merge, with a squash merge.
- GitHub does not let the author of a pull request approve it. The second rule set lets the
  maintainers team bypass it through a pull request: a maintainer can then merge without the
  approval, with conversations unresolved and after a later push. The first rule set has no bypass,
  so the required checks still decide. Each bypass shows in the rule history. Maintainers use it
  only while the team has one active reviewer, and resolve each review conversation before they
  merge.

## Writing

Pages, comments and commit messages here follow the guide they define. A commit's first line names
the area and what changed, in at most 72 characters.

## Security

Report vulnerabilities privately, as [SECURITY.md](SECURITY.md) describes, never in an issue or a
pull request.

## License

By contributing, you agree that your contribution is licensed under the Apache License 2.0, the
license of this repository.
