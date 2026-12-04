# Running the check in CI and locally

Each way of checking pages runs the same command, `6529-writer check`, from one release: the
reusable workflow, the composite action, the command line and the first pre-commit hook. The
commit-message hook runs `6529-writer commit-msg`.

## The reusable workflow

A repository calls the workflow at a release tag:

```yaml
jobs:
  writing:
    uses: 6529-Collections/6529-writer/.github/workflows/writing.yml@v0.10.1
    with:
      config: .6529-writer.json   # the default
      mode: changed               # the default; "all" checks every page
```

The workflow checks out the repository with its full history and runs the composite action at the
same release. Run it on one pull request before you make it required: the check's name is the
calling job's name, then the workflow's job, as the pull request shows it (`writing / writing` for
the caller above). A repository with a merge queue adds `merge_group` to the caller's `on:` list,
so the check also runs on each queued group.

## Changed lines only

In `changed` mode the check reads the whole page, so the page rules see the page's structure, and
reports only the hits whose span holds a changed line. A new strict rule therefore fails no page
that a change leaves alone. A strict rule can still fail a pull request for a fault the pull
request did not write. The check reports a `disclaimer-pile` paragraph in which the change edits
one line, and a fault on a line next to lines the change removes.

A hit spans the lines its match covers: one line for a word, two or more for a phrase or a claim
that crosses a line break. Some rules cover a larger span: a `long` hit spans its sentence, a
`disclaimer-pile` or `negative-close` hit its paragraph, and a `gas-figure` hit runs from the
figure to the end of its paragraph. Page rules such as `opening` and `pointer-ending` mark one
line. A hit counts as changed when any line in its span changed, except a `rebuttal` hit, which
counts only when a line that holds one of its phrases changed. Where a change only removes lines,
the line before the gap and the line after it count as changed, because they now meet. A JSON file
that loses its closing brace therefore gets an `unreadable` hit. A change to the lines around a
hit, with none inside its span, does not report it.

What the change is compared with depends on the event:

| Event | Compared with | Command |
| --- | --- | --- |
| `pull_request` | the merge base of the pull request's base commit and the checked-out commit, which by default is GitHub's merge of the pull request into its base | `--diff BASE` |
| `merge_group` | the queue's base commit itself | `--since BASE` |
| `push` | the commit the branch pointed to before the push, force-pushes included | `--since BEFORE` |
| `push` of a new branch | the merge base with the default branch, as a fetch returns it | `--diff` with the fetched commit |
| any other event, such as `workflow_dispatch` | nothing: every file the config names is checked, and a notice says so | |

On a push of a new branch, a private repository whose checkout kept no credentials cannot fetch
its default branch. The check then compares with the copy of that branch the checkout fetched, and
a warning names that commit.

The composite action's `base` input, which the reusable workflow does not pass, replaces the
event's commit. The check then compares with the merge base of that commit and the checked-out
commit, as `--diff` does. `--diff` needs the history back to the merge base: check out with
`fetch-depth: 0`, or the check stops with exit status 2 and an error that asks for the full
history.

To keep every page clean, run the check with `mode: all` in a second job. 6529 Writer's own CI
checks all its pages with `mode: all`.

## The composite action

The workflow is a thin wrapper around `action.yml`, which a repository can call in its own job:

```yaml
- uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
  with:
    fetch-depth: 0
    persist-credentials: false
- uses: 6529-Collections/6529-writer@v0.10.1
  with:
    mode: changed
```

Pin `actions/checkout` to a commit, as the shipped workflow does, and keep `persist-credentials:
false`: the check needs no token.

The action sets up Python and runs the checker from the action's own folder, without installing
it. It starts Python with `-I`, so no module in the checkout can stand in for one of the
checker's. Hits print as GitHub annotations: strict hits as errors, flagged hits as warnings, each
with the rule's question and a link to its pattern page at the release. GitHub limits how many
annotations it shows on the diff. The job summary lists up to 200 hits in a table, and the job log
holds every hit.

## Locally

```bash
pip install "git+https://github.com/6529-Collections/6529-writer@v0.10.1"
6529-writer check --diff origin/main     # the lines a pull request changes, as CI compares them
6529-writer check --since HEAD~1         # the lines changed since one commit, as a push compares
6529-writer check docs/page.md --ask     # one page, with each rule's question
```

Installing from GitHub needs Git and pip. Use the repository's own default branch in place of
`origin/main`.

From a clone of 6529 Writer, `PYTHONPATH=src python -m writer6529 check` runs the same command
without installing anything.

## Pre-commit

A repository that uses [pre-commit](https://pre-commit.com) adds both hooks:

```yaml
repos:
  - repo: https://github.com/6529-Collections/6529-writer
    rev: v0.10.1
    hooks:
      - id: 6529-writer
      - id: 6529-writer-commit-msg
```

The first runs `6529-writer check --selected` on the text files a commit stages. `--selected` reads
a named file only if a full check would read it, so it skips a page outside `include`, a frozen page
and any file git does not list, such as an ignored one. The hook checks every line of each staged
file, where CI in `changed` mode checks only the changed lines. Give the hook `args: [--diff, HEAD]`
to report only the lines changed since the last commit.

The second hook runs `6529-writer commit-msg` on the commit message; install it with
`pre-commit install --hook-type commit-msg`, beside the ordinary `pre-commit install`. It fails a
commit only on a strict hit. The first-line rule, `commit-subject`, ships flagged: the hook prints
its hits and lets the commit through unless the config raises `commit-subject`.

## Claude Code

Copy [skills/6529-writer/SKILL.md](../skills/6529-writer/SKILL.md) to `.claude/skills/6529-writer/`
in the repository. The skill tells a Claude Code agent to load the voice's guide before it writes
and to run the check before it hands over. The lines for `AGENTS.md` in 6529 Writer's
[README](../README.md) give the same instructions to any agent that reads that file.
