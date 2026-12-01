# 6529 Writer

6529 Writer is the writing guide, the checker and the language judge that 6529 repositories share.
A repository pins one release. Its CI then checks text against that release's rules, and its
writers and agents can read the same rules with `6529-writer guide`. The rules are the
[core guide](guide/core.md) and six voices, one for each kind of text. A pattern page
for each fault says what it costs the reader and the question to ask, with examples where a
sentence can show it.

The checker, `6529-writer check`, finds the faults a regular expression can find, on the lines a
pull request changes. The [language judge](judge/README.md) grades what no expression can: whether
a sentence is true, whether a claim overstates, whether a label reads like a museum's. A text
passes the judge at 8, and an untrue statement caps it at 1.

Release 0.7.0 is the seventh. 6529 Writer checks its own pages with it, and no other 6529
repository runs it yet. The judge runs when a person sends its prompt to a model: no
CI runs it yet, and the review-bot integration is a [proposal](docs/judge-integration.md).

## The voices

Each voice is named for what a text is for. A repository maps its folders, and the fields of its
JSON files, to voices.

| Voice | For | Read |
| --- | --- | --- |
| `developer` | Code comments, errors, logs, commit messages, pull requests, READMEs in code folders | [developer.md](guide/voices/developer.md) |
| `solidity` | NatSpec, custom errors, contract specifications, security and permanence claims, gas figures | [solidity.md](guide/voices/solidity.md) |
| `technical` | Documentation for integrators, publishers and operators | [technical.md](guide/voices/technical.md) |
| `interface` | Strings in an app: buttons, headings, status words, errors, alt text, page titles | [interface.md](guide/voices/interface.md) |
| `editorial` | Wave posts, announcements, governance proposals, release notes for collectors | [editorial.md](guide/voices/editorial.md) |
| `curatorial` | Museum labels, entries, essays, tombstones, captions and the Museum site's strings | [curatorial.md](guide/voices/curatorial.md) |

`6529-writer guide --voice curatorial` prints the core guide, the voice and every pattern that runs
in it as one Markdown text, for a person or an agent to read.

## Adopt it in a repository

The checker needs Python 3.10 or later and no other package. Installing it from GitHub, in step 4,
also needs Git and pip.

1. Add `.6529-writer.json` at the repository root. It maps folders to voices and names the
   glossary, the pages the check skips and the claims that are untrue for the repository:

   ```json
   {
     "default_voice": "technical",
     "voices": { "contracts/**": "solidity", "src/**": "developer" },
     "frozen": { "CHANGELOG.md": "Its history names releases on purpose." },
     "word_lists": { "docs/glossary.md": "all" },
     "glossary": "docs/glossary.md",
     "false_claims": [{ "claim": "\\baudited\\b", "why": "The contract has not been audited." }],
     "raise": ["false-claim"]
   }
   ```

   [docs/configuration.md](docs/configuration.md) describes every key, including the JSON fields a
   repository with records or translation catalogs checks.

2. Call the reusable workflow from `.github/workflows/writing.yml`:

   ```yaml
   name: Writing
   on: [pull_request]
   permissions:
     contents: read
   jobs:
     writing:
       uses: 6529-Collections/6529-writer/.github/workflows/writing.yml@v0.7.0
   ```

   It checks the lines the pull request changes. Strict hits fail the job and show as errors on
   the changed lines, and flagged hits show as warnings. Run it on one pull request, then make the
   check required in the repository's ruleset under the name the pull request shows for it
   (`writing / writing` for this caller). With a merge queue, add `merge_group` to `on:`.

3. Tell agents where the rules are, in `AGENTS.md`:

   ```markdown
   Before writing or editing any text, run `6529-writer guide --voice <voice>` and follow it; run
   `6529-writer check --diff origin/main` before you hand over.
   ```

4. Install the command where people write:

   ```bash
   pip install "git+https://github.com/6529-Collections/6529-writer@v0.7.0"
   6529-writer check --diff origin/main
   ```

   Use the repository's default branch in place of `main`. A repository that uses pre-commit can
   run the check and the commit-message check as hooks, and one that uses Claude Code can copy the
   [skill](skills/6529-writer/SKILL.md). [docs/ci.md](docs/ci.md) has both.

5. Run `6529-writer check` once on every page, and fix or opt out of what it finds. The changed-line
   mode keeps old pages from failing new pull requests, so this step can wait.

To move to a later release, change the tag in the workflow, the install line and the pre-commit
`rev`, and read the [changelog](CHANGELOG.md): a release that makes a rule strict says so.

## The commands

```text
6529-writer check [FILE...]            every page the config names, or these files
6529-writer check --diff origin/main   only the lines changed since the merge base
6529-writer check --since COMMIT       only the lines changed since COMMIT itself
6529-writer check --selected FILE...   these files, if a full check would read them (the pre-commit hook)
6529-writer check --ask                each rule's question above its hits
6529-writer scope [FILE...]            files a full check selects, with the voice or JSON fields
6529-writer guide --voice VOICE        the core guide, one voice and its patterns
6529-writer rules [--voice VOICE]      each rule, its status, what it reads and its voices
6529-writer commit-msg FILE            a commit message's first line and body
6529-writer judge prompt ...           the judge's grading prompt for a text
6529-writer judge score GRADES         a model's grades against the calibration set
6529-writer schema                     settings, rules and voices for a JSON editor
```

The check exits 0 when no strict rule hits and 1 when one does. A malformed opt-out comment gives a
strict `opt-out` hit. A file over 1 MB, or a selected JSON file with invalid syntax, gives a strict
`unreadable` hit. The check exits 2 for a usage, config or git error, and for a named file that is
missing, that the system refuses to read, or that links out of the repository. It reads bytes that are not UTF-8 as replacement characters and checks the rest.

## What the checker enforces

A strict rule fails CI on a changed line. A flagged rule prints its hit for a person to read and
fails nothing. A pattern marked "judge only" has no rule: the judge grades it. `6529-writer rules`
lists all of them, and each has its page under [guide/patterns/](guide/patterns/).

To keep text a rule hits, give the rule and the reason in an HTML comment. A comment inside a
paragraph, list item or table covers that whole block; a comment on lines of its own covers the
next block:

```markdown
<!-- writing: allow defensive-heading: the page exists to compare the two designs -->
```

Name several rules with commas before the colon. The older form, with a comma before the reason,
still works. An opt-out without a reason, naming a rule that does not exist, or left without its
closing `-->` fails every run.

## How the rules are measured

The checker's rules are measured on a test set of 2300 passages from 6529's own history. 612 come
from strong sources: passages the language judge quoted from Museum pull requests, its
replacements for them, pages it graded, paragraphs the 6529 Provenance repositories rewrote for
these rules, and 4 hand-made cases. Of the 224 quoted passages, the judge failed 221 and passed 3.
The other 1,688 are Markdown paragraphs, interface and Museum site strings, and code comments,
1,024 of the 1,029 from Solidity, that the frontend, the backend and 6529 Stream rewrote for their
own reasons. They reach every voice but editorial, and count apart, never toward a rule's
precision threshold. 308 examples from public style guides (GOV.UK, Google, 18F, Digital.gov)
measure, on labels independent of 6529, how much the rules catch in the technical, interface,
editorial and developer voices.

[docs/precision.md](docs/precision.md) gives each rule's hits and how many landed on text labelled
as passing. For each fault the judge named, it counts the failing passages that name the fault and
the ones a rule mapped to that fault hits. A passage counts once, whichever mapped rule hits it,
so the page gives no such count for a single rule. Five rules need a repository's config, a
commit message or a whole file, which the set does not hold, and the table marks them
"not measured". The numbers measure agreement with each passage's label, not whether each hit is
right. A strict rule is allowed at most 10% of its hits on text that passes, and a new rule ships
flagged until it clears that bar. The page explains both thresholds.

## Layout

| Path | Holds |
| --- | --- |
| `guide/` | The core guide, the six voices and the pattern pages |
| `judge/` | The rubric, the grading prompt and the calibration set |
| `src/writer6529/` | The checker and the command, standard library only |
| `testset/` | The labelled passages the rules are measured against |
| `tools/` | The scripts that build the test set and the calibration set, and measure the rules |
| `docs/` | Configuration, CI, the organization ruleset, the judge integration, releases |
| `action.yml`, `.github/workflows/writing.yml` | The composite action and the reusable workflow |

## Contributing

Report a false alarm, a missed fault or a proposed rule with the issue templates. A maintainer adds
each confirmed false alarm or missed fault to the test set as a case, and a rule change is agreed
in its issue before a pull request. [CONTRIBUTING.md](CONTRIBUTING.md) explains how a change is
reviewed and merged.
6529 Writer is licensed under the [Apache License 2.0](LICENSE).
