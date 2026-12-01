# Running the check in CI and locally

Each way of checking pages runs the same command, `6529-writer check`, from one release: the
reusable workflow, the composite action, the command line and the first pre-commit hook. The
commit-message hook runs `6529-writer commit-msg`.

## The reusable workflow

A repository calls the workflow at a release tag:

```yaml
jobs:
  writing:
    uses: 6529-Collections/6529-writer/.github/workflows/writing.yml@v0.7.0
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
reports only the hits that touch a line the change added or edited. A new strict rule therefore
fails only the pull requests that write the fault, never every old page at once.

What the change is compared with depends on the event:

| Event | Compared with | Command |
| --- | --- | --- |
| `pull_request` | the merge base of the pull request's base commit and the checked-out commit, which by default is GitHub's merge of the pull request into its base | `--diff BASE` |
| `merge_group` | the queue's base commit itself | `--since BASE` |
| `push` | the commit the branch pointed to before the push, force-pushes included | `--since BEFORE` |
| `push` of a new branch | the merge base with the default branch, as a fetch returns it | `--diff` with the fetched commit |
| any other event, such as `workflow_dispatch` | nothing: every file the config names is checked, and a notice says so | |

A private repository whose checkout kept no credentials cannot fetch its default branch. The check
then compares with the copy the checkout fetched, and a warning names that commit.

The `base` input replaces the event's commit, with a merge-base comparison. `--diff` needs the
history back to the merge base: check out with `fetch-depth: 0`, or the check stops with exit
status 2 and says so instead of checking the wrong lines.

A hit spans the lines its match spans: a word, or a phrase or claim across a line break. A
`long` hit spans its sentence, `disclaimer-pile` and `negative-close` their paragraph,
and `rebuttal` the lines from its first contributing phrase to its last. The other page rules,
such as `opening` or `pointer-ending`, mark one line. The hit counts as changed when any line in
its span changed. Where a change only removes lines, the line before the gap and the line after it
count as changed, because they now meet. A JSON file that loses its closing brace is therefore
reported. Any other change to the lines around a hit, without one inside its span, does not report
it.

A repository that wants every page clean runs `mode: all` in a second job, as 6529 Writer does on
itself.

## The composite action

The workflow is a thin wrapper around `action.yml`, which a repository can call in its own job:

```yaml
- uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
  with:
    fetch-depth: 0
    persist-credentials: false
- uses: 6529-Collections/6529-writer@v0.7.0
  with:
    mode: changed
```

Pin `actions/checkout` to a commit, as the shipped workflow does, and keep `persist-credentials:
false`: the check needs no token.

The action sets up Python and runs the checker from the action's own folder, so nothing is
installed. It starts Python with `-I`, so no module in the checkout can stand in for one of the
checker's. Hits print as GitHub annotations: strict hits as errors, flagged hits as warnings, each
with the rule's question and a link to its pattern page at the release. GitHub shows only the first
few annotations of each kind on the diff; the job summary lists up to 200 hits in a table.

## Locally

```bash
pip install "git+https://github.com/6529-Collections/6529-writer@v0.7.0"
6529-writer check --diff origin/main     # what CI will report on a pull request
6529-writer check --since HEAD~1         # the lines changed since one commit, as a push compares
6529-writer check docs/page.md --ask     # one page, with each rule's question
```

Installing from GitHub needs Git and pip. Use the repository's own default branch in place of
`origin/main`.

From a clone of this repository, `PYTHONPATH=src python -m writer6529 check` runs the same command
without installing anything.

## Pre-commit

A repository that uses [pre-commit](https://pre-commit.com) adds both hooks:

```yaml
repos:
  - repo: https://github.com/6529-Collections/6529-writer
    rev: v0.7.0
    hooks:
      - id: 6529-writer
      - id: 6529-writer-commit-msg
```

The first runs `6529-writer check --selected` on the text files a commit stages. `--selected` reads
a named file only if a full check would read it. It skips a file git does not list, such as an
ignored one, a page outside `include`, and a frozen page. It checks every line of each staged file,
where CI checks only the changed lines. To report only the lines changed since the last commit, as
CI does, give the hook `args: [--diff, HEAD]`.

The second hook runs `6529-writer commit-msg` on the commit message; install it with
`pre-commit install --hook-type commit-msg`, beside the ordinary `pre-commit install`. It fails a
commit only on a strict hit. The first-line rule, `commit-subject`, ships flagged: the hook prints
its hits and lets the commit through unless the config raises `commit-subject`.

## Claude Code

Copy [skills/6529-writer/SKILL.md](../skills/6529-writer/SKILL.md) to `.claude/skills/6529-writer/`
in the repository. An agent then loads the voice's guide before it writes, and runs the check
before it hands over. The `AGENTS.md` line in the README does the same for any agent.
