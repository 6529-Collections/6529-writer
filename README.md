# 6529 Writer

6529 Writer checks the writing in a 6529 repository before it merges. Its rules find faults such as
words that claim nothing, process talk that belongs in a changelog and internal IDs a reader cannot
open. Given a page with the line "Our robust installer makes setup seamless. Run it as described in
D148, then restart.", the check prints each rule's question and its hits, and fails:

```console
$ 6529-writer check --ask docs/setup.md

banned: What is the plain word, or the number, that this word stands in for?
docs/setup.md:3: banned (strict): robust
docs/setup.md:3: banned (strict): seamless

ids: What does the number stand for, said in words?
docs/setup.md:3: ids (strict): D148

3 hits in 1 of 1 files
```

6529 Writer holds a writing guide, a checker and a language judge.

- The guide holds the [core rules](guide/core.md) and six voices, one for each kind of text 6529
  writes, from interface strings and NatSpec to the 6529 Network Museum's labels. Each fault has a
  page that says what it costs the reader and the question to ask.
- The checker, `6529-writer check`, finds the faults a regular expression can find. A strict rule
  fails a pull request on a line the pull request changes, and a flagged rule prints a note for the
  author.
- The [language judge](judge/README.md) is a language model that grades a whole text from 1 to 10
  with the grading prompt that `6529-writer judge prompt` builds. It grades what no regular
  expression can find, such as whether a sentence is true, whether a claim overstates or whether a
  page leads with what its reader needs. A text passes at 8, and an untrue statement caps it at 1.

A repository pins one release, so its CI, its writers and its agents work to the same rules.

## The voices

Each voice covers one kind of text. A repository maps its folders, and the fields of its JSON files,
to voices.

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

The checker needs Python 3.10 or later, and git to find the lines a change made. It installs no
other package. Installing it from GitHub, in step 4, also needs pip.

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
   repository with records or translation catalogs checks. In this example, `word_lists` lets the
   glossary name the words it retires without the word rules hitting them there. `raise` makes the
   flagged `false-claim` rule strict, so a pull request that writes "audited" fails.

2. Add `.github/workflows/writing.yml` to the repository, with a job that calls the reusable
   workflow:

   ```yaml
   name: Writing
   on: [pull_request]
   permissions:
     contents: read
   jobs:
     writing:
       uses: 6529-Collections/6529-writer/.github/workflows/writing.yml@v0.9.0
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
   pip install "git+https://github.com/6529-Collections/6529-writer@v0.9.0"
   6529-writer check --diff origin/main
   ```

   Use the repository's default branch in place of `main`. A repository that uses pre-commit can run
   the check and the commit-message check as hooks, with the hook config from
   [docs/ci.md](docs/ci.md#pre-commit). One that uses Claude Code can copy the
   [skill](skills/6529-writer/SKILL.md).

5. Run `6529-writer check` once on every page. Fix what it finds, and opt out only where a rule is
   wrong for the line, with the reason. In `changed` mode, the workflow's default, a strict rule
   fails no page that a pull request leaves alone, so this step can wait. It can still fail a pull
   request for a fault the pull request did not write. Most hits count when any line they span
   changed, so a hit on a whole paragraph can fail an edit to one of its lines. Where a change only
   removes lines, the lines on either side of the gap count as changed
   ([docs/ci.md](docs/ci.md#changed-lines-only)).

To move to a later release, change the tag in the workflow, the install line and the pre-commit
`rev`, and read the [changelog](CHANGELOG.md): a release that makes a rule strict says so.

## The commands

```text
6529-writer check [FILE...]                      every page the config names, or these files
6529-writer check --diff origin/main             only the lines changed since the merge base
6529-writer check --since COMMIT                 only the lines changed since COMMIT itself
6529-writer check --selected FILE...             these files, if a full check would read them (the pre-commit hook)
6529-writer check --ask                          each rule's question above its hits
6529-writer scope [FILE...]                      files a full check selects, with the voice or JSON fields
6529-writer guide --voice VOICE                  the core guide, one voice and its patterns
6529-writer rules [--voice VOICE]                each rule, its status, what it reads and its voices
6529-writer commit-msg FILE                      a commit message's first line and body
6529-writer judge prompt --voice VOICE FILE...   the judge's grading prompt for these files
6529-writer judge calibration                    the calibration test, to check a model before you use it
6529-writer judge score GRADES                   a model's grades against the calibration set
6529-writer schema                               settings, rules and voices for a JSON editor
```

The check exits 0 when no strict rule hits and 1 when one does. A malformed opt-out comment gives a
strict `opt-out` hit. A file over 1,000,000 bytes, or a selected JSON file with invalid syntax,
gives a strict `unreadable` hit. The check exits 2 for a usage, config or git error, and for a named
file that is missing, that the system refuses to read, or that links out of the repository. It reads
bytes that are not UTF-8 as replacement characters and checks the rest.

## What the checker enforces

A strict rule fails CI on a changed line. A flagged rule prints its hit for a person to read and
fails nothing. A pattern marked "judge only" has no rule: the judge grades it. `6529-writer rules`
lists every rule and its status. Each rule, and each pattern marked "judge only", has its page under
[guide/patterns/](guide/patterns/).

To keep text a rule hits, give the rule and the reason in an HTML comment. A comment inside a
paragraph, list item or table covers that whole block; a comment on lines of its own covers the
next block:

```markdown
<!-- writing: allow defensive-heading: the page exists to compare the two designs -->
```

To name several rules, separate them with commas before the colon, as in `<!-- writing: allow
banned, flagged: trade name -->`. A comma in place of that colon also works: `<!-- writing: allow
banned, flagged, trade name -->`. An opt-out without a reason, one that names a rule that does not
exist and one left without its closing `-->` each give a strict `opt-out` hit. The hit fails a full
check, and a changed-lines check when the change touches its line.

## How the rules are measured

The checker's rules are measured on a test set of 2,300 passages from 6529's own history.

612 of them come from strong sources. They are the passages the language judge quoted from Museum
pull requests, its replacements for them, the pages it graded, the paragraphs the 6529 Provenance
repositories rewrote for these rules, and 4 hand-made cases. Of the 224 quoted passages, the judge
failed 221 and passed 3.

The other 1,688 are text rewritten for other reasons in 6529seize-frontend, 6529seize-backend and
6529-stream. They are Markdown paragraphs, interface and Museum site strings, and 1,029 code
comments, 1,024 of them from Solidity. They cover every voice except editorial, and they are
reported separately, never toward a rule's thresholds. A further 308 examples from public style
guides (GOV.UK, Google, 18F, Digital.gov), labeled by those guides, show how many faults the rules
catch in the technical, interface, editorial and developer voices.

[docs/precision.md](docs/precision.md) gives each rule's hits and how many of them landed on text
labeled as passing. For each fault the judge named, it counts the failing passages whose reason
names the fault. It also counts how many of those passages at least one rule mapped to that fault
hits. The numbers measure agreement with each passage's label. They do not show whether each hit is
right. Five rules need a repository's config, a commit message or a whole file, which the set does
not hold, and the table marks them "not measured".

At most 10% of a strict rule's hits may land on text labeled as passing, unless a recorded ruling
found the fault there. A new rule ships flagged. To become strict it also needs at least 10 hits in
the strong sources, on passages from at least 3 different pages or pull requests. It must stay quiet
on at least 5 passing passages in its voices, and run on real pull requests for a release
([docs/releasing.md](docs/releasing.md#promoting-a-rule)).

## Layout

| Path | Holds |
| --- | --- |
| `guide/` | The core guide, the six voices and the pattern pages |
| `judge/` | The rubric, the grading prompt and the calibration set |
| `src/writer6529/` | The checker and the command, standard library only |
| `tests/` | Each rule's cases, the pattern pages' examples run as tests, and the command run in a throwaway repository |
| `testset/` | The labeled passages the rules are measured against |
| `tools/` | The scripts that build the test set and the calibration set, and measure the rules |
| `skills/` | The Claude Code skill a repository can copy |
| `docs/` | Configuration, CI, the organization ruleset, the judge integration, releases and the precision table |
| `action.yml`, `.github/workflows/writing.yml` | The composite action and the reusable workflow |

## Contributing

Report a false alarm, a missed fault or a proposed rule with the issue templates. A maintainer adds
each confirmed false alarm or missed fault to the test set as a case. Agree on a rule change in its
issue before you open a pull request, and follow the review and merge rules in
[CONTRIBUTING.md](CONTRIBUTING.md).

## Status

Release 0.9.0 is the current release. This repository runs the checker on its own pages, and no
other 6529 repository has adopted it yet. The judge runs by hand: a person sends the prompt that
`6529-writer judge prompt` prints to a model that `6529-writer judge score` has checked. A review
bot that would run the judge on every pull request is a [proposal](docs/judge-integration.md).

## License

6529 Writer is licensed under the [Apache License 2.0](LICENSE).
