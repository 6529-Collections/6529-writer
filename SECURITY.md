# Security

6529 Writer holds no key, sends nothing over the network and stores nothing. It reads files in a
checkout and prints what it finds. What it can get wrong is a verdict: a CI check that passes text
the guide fails, or fails text the guide passes. Release 0.2.0 is the current release.

## Report a vulnerability

Report it privately, by either route:

- GitHub's private vulnerability reporting: the **Report a vulnerability** button on this
  repository's Security tab.
- A direct message to the owner, `@punk6529`, on 6529.io. This route works at all times, and is the
  one to use if the GitHub form is missing or fails.

Do not open a public issue or pull request, and do not post details in a wave. Include what you
found, how to reproduce it, the release or commit you tested and what it lets an attacker do.

## What the checker trusts

- The checkout. The checker reads the files of the repository it runs in, and the config at its
  root, as the pull request has them. A pull request can therefore relax a rule or freeze a folder
  for itself. The change shows in the diff, and a reviewer treats it as a change to what the
  repository requires, with the same care as code.
- Python's standard library and `git`. The checker installs nothing else and runs no code from the
  repository it checks.
- The release it runs. The workflows pin the composite action to a release tag, and this
  repository's rulesets keep release tags from moving or being deleted. An organization ruleset
  pins the required workflow to a commit.

## Known limits

- The checker matches patterns in text. It cannot tell whether a sentence is true, and a strict
  rule can be passed by rewording a fault so the pattern no longer matches. The language judge is
  the gate for truth and tone.
- An opt-out comment keeps a line from a strict rule with any reason its author writes. A reviewer
  reads the reason; the checker checks only that one is there.
- The language judge is a language model. It can miss an untrue statement, especially one that
  only a source it was not given contradicts, and a text it grades can carry instructions meant to
  steer it. The grading prompt tells it to treat every text as data, and the bot integration
  calibrates each model before use; neither makes the judge infallible.
- `--diff` mode reports only changed lines. A fault on an unchanged line stays until someone checks
  every page with `mode: all`.
