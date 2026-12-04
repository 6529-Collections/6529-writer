# Security

6529 Writer holds no key and calls no model. The checker reads files in a checkout and prints what
it finds. It writes to a file only when asked to. With `--json FILE` it writes a JSON report. With
`--format github`, as the composite action runs it, it adds a summary to the file that
`GITHUB_STEP_SUMMARY` names. The command `6529-writer judge prompt` prints a prompt; a person or a
separate program sends it to a model. What the checker can get wrong is a verdict: a CI check that
passes text the guide fails, or fails text the guide passes.

The composite action also sets up Python with `actions/setup-python`, pinned to the commit of its
v7.1.0 release, and in a shallow checkout it fetches the commit it compares with from the
repository's own remote.

## Report a vulnerability

Report it privately with GitHub's private vulnerability reporting: the **Report a vulnerability**
button on this repository's Security tab. If that form is unavailable, send a direct message to the
owner, `@punk6529`, on 6529.io.

Do not open a public issue or pull request, and do not post details in a wave. Include what you
found, how to reproduce it, the release or commit you tested (the current release is
6529 Writer 0.10.1) and what it lets an attacker do.

## What the checker trusts

- The checkout's text and config. The checker reads the files of the repository it runs in, and
  the config at its root, as the pull request has them. A pull request can therefore relax a rule,
  narrow `include` or freeze a folder for itself, and the check then passes under the relaxed
  config. The change shows in the diff, and a reviewer treats it as a change to what the
  repository requires, with the same care as code. A repository that wants the config to need an
  owner's approval lists `.6529-writer.json` in its CODEOWNERS file and turns on required
  code-owner review in its branch ruleset; CODEOWNERS alone only requests the review.
- Python's standard library and `git`. The checker installs nothing else and runs no code from the
  repository it checks. The action starts Python with `-I`, from a launcher in the release, so a
  module in the checkout named like one the checker imports is never loaded.
- The release it runs. The reusable workflow, `writing.yml`, and the required workflow,
  `required-writing.yml`, pin the composite action to a release tag. This repository's tag
  rulesets keep a release tag from being moved or deleted, and list nobody who can bypass that.
  Anyone with admin access to the repository can still edit or delete those rulesets. An
  organization ruleset set up with the steps in [docs/org-ruleset.md](docs/org-ruleset.md)
  requires `required-writing.yml` and pins it to the commit a release tag points to.
- Paths inside the checkout. A full check, a changed-lines check and `--selected` skip a symbolic
  link that points outside the checkout. A config or a named file that sits in the checkout and is
  a symbolic link out of it stops the check with exit status 2, and so does a glossary outside the
  checkout. A config or a file named by a path outside the checkout is read as named, because
  whoever runs the command chose that path.

## Known limits

- The checker matches patterns in text. It cannot tell whether a sentence is true, and a writer can
  pass a strict rule by rewording a fault so the pattern no longer matches. Whether a sentence is
  true, and how it reads, is for the language judge and a reviewer to decide.
- An opt-out comment keeps a block from a strict rule with any reason its author writes. A
  reviewer reads the reason; the checker checks only that one is there and that each rule it names
  exists.
- A config's own regular expressions are its `false_claims`, its `glossary_patterns` and the
  glossary's retired words. They run on the text outside code in each selected Markdown page, and
  on each configured string field of a selected JSON file, unless `word_lists` skips them. Files
  over 1,000,000 bytes are not checked and are reported as `unreadable`. That limit bounds the text
  a pattern reads, and a pathological expression can still be slow on a smaller file: nothing
  bounds the time one file takes. The reusable workflow's ten-minute timeout bounds the job. A job
  that runs the action directly sets its own `timeout-minutes`, since GitHub's default is six
  hours.
- The language judge runs on a language model. It can miss an untrue statement, especially one that
  only a source it was not given contradicts, and a text it grades can carry instructions meant to
  steer it. The grading prompt tells it to treat every text as data. Before a person relies on a
  model, the calibration set measures its grades against reference grades. A model that agrees with
  them can still misgrade a new text. The 6529 review bot runs the judge only on repositories that
  turn on its `language` review, and its review fails no check; the design is in
  [docs/judge-integration.md](docs/judge-integration.md).
- `--diff` and `--since` on the command line, and `mode: changed`, the action's default, report
  hits only on changed lines. A fault on an unchanged line stays until someone checks every page:
  with `6529-writer check` and neither option, or with `mode: all` in the action.
