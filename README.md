# 6529 Writer

6529 Writer is a toolkit that checks the text in 6529's repositories, and in any other repository
that wants to use it, and builds the prompts a language model grades that text with. Language models
write a growing share of that text: documentation, interface strings, commit messages, and the 6529
Network Museum's labels and essays. On 6529seize-frontend's main branch, none of the 168 merge
commits before June 2026 brings in a branch named for Codex or Claude, and 384 of the 463 in
November 2026 do. Text that language models write fails in predictable ways:

- words that sound like facts and claim nothing, such as "robust" and "seamless";
- notes about how the work was done, such as "after two review rounds" or which agent built what,
  on pages written for the reader of the result;
- internal IDs, such as "D148", that no reader can open;
- claims the record does not support, such as "audited", and details invented to make a sentence
  specific;
- sentence shapes that stand in for content: "not just X, but Y", lists of three, and a first line
  that describes the page instead of its subject.

Each repository kept its own instructions against these faults, in files such as `AGENTS.md` and
its agents' skills: 6529-provenance had a writing guide of its own, and 6529seize-frontend spread
its rules over five files. 6529 Writer replaces those instructions with one set that every
repository shares.

6529 Writer has its own release cycle, apart from any repository's. Its rules and tools change with
feedback from the writers and editors who use it. A repository pins one
release, so its CI, its writers and its agents work to the same rules.

The toolkit has two parts, and both read one [guide](guide/core.md) that sets the rules for
six kinds of text:

- The checker, `6529-writer check`, is a deterministic script. It finds what a regular expression
  can find, such as the words and the IDs above. It runs in CI on the lines a pull request changes:
  a strict rule fails the pull request, and a flagged rule prints a note for the author.
- The [language judge](judge/README.md) is a language model that grades text with the prompts 6529
  Writer ships. It covers what no regular expression can find: whether a sentence agrees with the
  records its prompt holds, whether a claim overstates, and whether a page leads with what its
  reader needs. It grades a text from 1 to 10, passes it at 8 and caps it at 1 for an untrue
  statement. 6529 Writer calls no model itself. A person, an agent or a CI job sends the judge's
  prompt to a model the repository chooses, once that model passes a calibration test on graded
  examples.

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

## Run the checker and the judge

One command installs the checker and the judge's commands. It needs Python 3.10 or later, pip and
git, and installs no other package. The checker also uses git to find the lines a change made.

```bash
pip install "git+https://github.com/6529-Collections/6529-writer@v0.10.1"
```

### Run the checker

1. Check a page, or every line changed since the merge base with the base branch:

   ```bash
   6529-writer check docs/setup.md
   6529-writer check --diff origin/main
   ```

   Put the pull request's base branch in place of `main`. Without a config, the checker reads
   Markdown pages in the technical voice. [Step 1 of adoption](#adopt-it-in-a-repository) maps
   other kinds of text to their voices.

2. Read the hits. For a page whose third line reads "Our robust installer makes setup seamless. Run
   it as described in D148, then restart.", `--ask` prints each rule's question above its hits:

   ```console
   $ 6529-writer check --ask docs/setup.md

   banned: What is the plain word, or the number, that this word stands in for?
   docs/setup.md:3: banned (strict): robust
   docs/setup.md:3: banned (strict): seamless

   ids: What does the number stand for, said in words?
   docs/setup.md:3: ids (strict): D148

   3 hits in 1 of 1 files
     banned             2
     ids                1

   3 hits in strict rules (banned, ids)
   ```

   Each hit gives the file, the line, the rule, its status and the text the rule matched.

3. Fix every strict hit: the check exits 1 while one stands, and 0 when none does. Read each
   flagged hit, and fix it or keep it for a reason you can state. To keep a line that a strict rule
   hits, opt out with the reason, as [the opt-out](#what-the-checker-enforces) describes.

### Run the judge

The judge's commands build prompts, and a model answers them. Send each prompt to the model in a
fresh session, so that nothing from earlier work sways the grade, in one of two ways:

- In a chat app, start a new chat, attach the prompt file and save the answer to a file, as steps
  2 and 5 name it.
- From the command line, give the prompt file to an agent run with no tools, such as Claude Code,
  as steps 2 and 5 show. `--bare` keeps the repository's `CLAUDE.md`, memory and hooks out of the
  session. With `--bare`, Claude Code signs in only with an `ANTHROPIC_API_KEY`. Without that key,
  use a chat app: Claude Code without `--bare` reads those files and runs those hooks, so its
  session is not fresh.

Name the same model, in place of `MODEL`, for the calibration and for every grade after it. A
calibration holds only for the model and the release it scored.

1. Build the calibration prompt for the voice you will grade:

   ```bash
   6529-writer judge calibration --voice technical > calibration-prompt.md
   ```

2. Send `calibration-prompt.md` to the model, and save its answer as `grades.jsonl`:

   ```bash
   claude -p --bare --tools "" --model MODEL < calibration-prompt.md > grades.jsonl
   ```

   The answer gives one line per passage, such as `{"id": "c0123456789", "grade": 6}`. From a chat
   app, paste the grades with their code fence, if they have one: `judge score` skips code-fence
   lines. Delete any other line of the answer.

3. Score the answer:

   ```bash
   6529-writer judge score grades.jsonl --voice technical
   ```

   The model is calibrated in that voice when the last line reads `calibrated` and the command exits
   0. Otherwise the last line starts `not calibrated`, and the lines above it name the passages the
   model graded on the wrong side of 8. Then use another model. Repeat steps 1 to 3 for each voice
   you grade, and again when you change the model or the 6529 Writer release.

4. Build the grading prompt for the text. For each record the text must agree with, add
   `--source` and the record's path, such as `--source records/lot.json`:

   ```bash
   6529-writer judge prompt --voice technical docs/setup.md > prompt.md
   ```

5. Send `prompt.md` to the calibrated model:

   ```bash
   claude -p --bare --tools "" --model MODEL < prompt.md > review.md
   ```

   The answer opens with the grade, such as `## Language review: 6/10, fails (pass mark 8)`. It
   grades each text, quotes each passage below 8 with a replacement, and ends with the grades as
   one JSON object.

6. Runs of one model grade the same text differently, so send the prompt three times, each in a
   fresh session, and take the median grade. Check each fact the answer relies on against the
   code or the record. A replacement with a `[fact: ...]` mark passes only once a person fills the
   mark from the record.

## Adopt it in a repository

1. Add `.6529-writer.json` at the repository root. The smallest config reads every Markdown page
   in the technical voice:

   ```json
   { "default_voice": "technical" }
   ```

   Map the other kinds of text to their voices. A config for 6529seize-frontend would map its
   English message catalogs, which hold interface strings:

   ```json
   {
     "default_voice": "technical",
     "json": [{ "files": ["i18n/messages/*.en-US.json"], "fields": { "*": "interface" } }]
   }
   ```

   A config for the 6529 Network Museum would map its public pages, which are curatorial:

   ```json
   {
     "default_voice": "technical",
     "voices": { "records/**/public/**": "curatorial" }
   }
   ```

   A repository with a glossary page names it under `glossary`, and the check stops with exit status
   2 until that page exists. A repository can also list the claims that are untrue for it, such as
   `"\\b(contract|registry) (is|has been) audited\\b"`, under `false_claims`.
   [docs/configuration.md](docs/configuration.md) describes every key.

2. Add `.github/workflows/writing.yml` to the repository, with a job that calls the reusable
   workflow:

   ```yaml
   name: Writing
   on: [pull_request]
   permissions:
     contents: read
   jobs:
     writing:
       uses: 6529-Collections/6529-writer/.github/workflows/writing.yml@v0.10.1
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

4. Install the command where people write, as in
   [Run the checker and the judge](#run-the-checker-and-the-judge). A repository that uses
   pre-commit can run the check and the commit-message check as hooks, with the hook config from
   [docs/ci.md](docs/ci.md#pre-commit). One that uses Claude Code can copy the
   [skill](skills/6529-writer/SKILL.md).

5. Run `6529-writer check` once on every page. Fix what it finds, and opt out only where a rule is
   wrong for the line, with the reason. The workflow checks only the lines a pull request changes by
   default, its `changed` mode, so a strict rule fails no page that a pull request leaves alone, so
   this step can wait. A strict rule can still fail a pull request for a fault the pull request did
   not write. Most hits count when any line they span changed, so a hit on a whole paragraph can
   fail an edit to one of its lines. Where a change only removes lines, the lines on either side of
   the gap count as changed ([docs/ci.md](docs/ci.md#changed-lines-only)).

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
6529-writer judge calibration [--voice VOICE]    the calibration test, to check a model before you use it
6529-writer judge score GRADES [--voice VOICE]   a model's grades against the calibration set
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
paragraph or a list item covers that block, and one inside a table row covers that row. A comment on
lines of its own covers the next paragraph, list item or table row:

```markdown
<!-- writing: allow defensive-heading: the page exists to compare the two designs -->
```

To name several rules, separate them with commas before the colon, as in `<!-- writing: allow
banned, flagged: trade name -->`. A comma in place of that colon also works: `<!-- writing: allow
banned, flagged, trade name -->`. An opt-out without a reason, one that names a rule that does not
exist and one left without its closing `-->` each give a strict `opt-out` hit. The hit fails a full
check, and a changed-lines check when the change touches its line.

## How the rules are measured

The checker's rules are measured on a test set of 2,300 passages, all but 4 of them from 6529's own
history.

612 of them come from strong sources. They are the passages the language judge quoted from Museum
pull requests, its replacements for them, the pages it graded, the paragraphs the 6529 Provenance
repositories rewrote for these rules, and 4 hand-made cases. The judge quoted 224 passages in its
reviews: it failed 221 of them and passed the other 3.

The other 1,688 are text rewritten for other reasons in 6529seize-frontend, 6529seize-backend and
6529-stream. They are Markdown paragraphs, interface and Museum site strings, and 1,029 code
comments, 1,024 of them from Solidity. They cover every voice except editorial, and they are
reported separately, never toward a rule's thresholds. A further 308 examples from public style
guides (GOV.UK, Google, 18F, Digital.gov), labeled by those guides, show how many faults the rules
catch in the technical, interface, editorial and developer voices.

[docs/precision.md](docs/precision.md) gives each rule's hits and how many of them landed on text
labeled as passing. For each fault the judge named, it counts the failing passages whose reason
names that fault, and how many of them a rule meant for that fault hits. The numbers measure
agreement with each passage's label. They do not show whether each hit is right. Five rules need a
repository's config, a commit message or a whole file, which the set does not hold, and the table
marks them "not measured".

At most 10% of a strict rule's hits may land on text labeled as passing, unless a ruling recorded in
the test set, an adjudication, found the fault there. A new rule ships flagged. To become strict it
also needs at least 10 hits in the strong sources, on passages from at least 3 different pages or
pull requests. It must stay quiet on at least 5 passing passages in its voices, and run on real pull
requests for a release ([docs/releasing.md](docs/releasing.md#promoting-a-rule)).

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

To improve 6529 Writer, you can:

- report a false alarm, a missed fault or an idea for a rule with the issue templates. A maintainer
  adds each confirmed false alarm or missed fault to the test set as a case;
- edit the guide: the core rules, a voice page, or a pattern page's explanation and examples;
- shape a voice: change what a voice asks of its text, or propose a voice for a kind of text that no
  voice covers;
- grade text: give a second grade to a calibration passage, or add a passage from a public
  repository with its grade and the reason. A grade that a second grader disputes waits for a
  ruling. The owner, punk6529, rules, or the maintaining agent, the Claude agent that keeps this
  repository, where the owner has delegated the ruling. The calibration set changes in the next
  release;
- improve a rule, the checker or the judge's prompt, with the rule's tests and the precision table.

Agree on a rule change or a new voice in its issue before you open a pull request, and follow the
review and merge rules in [CONTRIBUTING.md](CONTRIBUTING.md).

## Status

Release 0.10.1 is the current release, and the [changelog](CHANGELOG.md) lists what each release
changed.

## License

6529 Writer is licensed under the [Apache License 2.0](LICENSE).
