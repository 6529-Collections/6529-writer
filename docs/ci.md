# Running the check in CI and locally

Every way of running 6529 Writer runs the same command, `6529-writer check`, from one release.

## The reusable workflow

A repository calls the workflow at a release tag:

```yaml
jobs:
  writing:
    uses: 6529-Collections/6529-writer/.github/workflows/writing.yml@v0.2.0
    with:
      config: .6529-writer.json   # the default
      mode: changed               # the default; "all" checks every page
```

The workflow checks out the repository with its full history and runs the composite action at the
same release. Its check appears on a pull request as `writing / writing`.

## Changed lines only

In `changed` mode the check reads the whole page, so the page rules see the page's structure, and
reports only the hits that touch a line the change added or edited. It compares with the merge base
of the pull request's base commit, or with the commit before a push. A new strict rule therefore
fails only the pull requests that write the fault, never every old page at once. A hit on a
paragraph counts as changed when any of its lines changed.

A repository that wants every page clean runs `mode: all` in a second job, as 6529 Writer does on
itself.

## The composite action

The workflow is a thin wrapper around `action.yml`, which a repository can call in its own job:

```yaml
- uses: actions/checkout@v4
  with:
    fetch-depth: 0
- uses: 6529-Collections/6529-writer@v0.2.0
  with:
    mode: changed
```

The action sets up Python and runs the checker from the action's own folder, so nothing is
installed. Hits print as GitHub annotations: strict hits as errors, flagged hits as warnings, each
with the rule's question and a link to its pattern page at the release. GitHub shows only the first
few annotations of each kind on the diff; the job summary lists up to 200 hits in a table.

## Locally

```bash
pip install "git+https://github.com/6529-Collections/6529-writer@v0.2.0"
6529-writer check --diff origin/main     # what CI will report
6529-writer check docs/page.md --ask     # one page, with each rule's question
```

From a clone of this repository, `PYTHONPATH=src python -m writer6529 check` runs the same command
without installing anything.

## Pre-commit

A repository that uses [pre-commit](https://pre-commit.com) adds both hooks:

```yaml
repos:
  - repo: https://github.com/6529-Collections/6529-writer
    rev: v0.2.0
    hooks:
      - id: 6529-writer
      - id: 6529-writer-commit-msg
```

The first checks every line of the Markdown and configured JSON files a commit stages, and the
second checks the commit message. Install the second with
`pre-commit install --hook-type commit-msg`.

## Claude Code

Copy [skills/6529-writer/SKILL.md](../skills/6529-writer/SKILL.md) to `.claude/skills/6529-writer/`
in the repository. An agent then loads the voice's guide before it writes, and runs the check
before it hands over. The `AGENTS.md` line in the README does the same for any agent.
