# Configuration

A repository configures 6529 Writer in `.6529-writer.json` at its root. Every key is optional;
without the file, the check reads every Markdown page git lists in the technical voice. The format
is JSON because Python's standard library reads it, and the checker installs nothing else.

The check stops with exit status 2, and names the key, when the config holds any of these, so a
typo cannot turn a rule off:

- an unknown key, voice or rule ID;
- a value of the wrong type, in a key the check reads (it does not read `writer`, `$schema` or
  `comment`);
- a pattern that does not compile;
- a `glossary` that is missing or outside the repository;
- a config file given with `--config` that does not exist.

`6529-writer scope` reads the same config and stops on the same keys, voices, types and patterns.
It does not check rule IDs or the glossary, so a config that `scope` accepts can still stop the
check.

Without a `.6529-writer.json` at the root, the defaults below apply.

## Keys

To get key, voice and rule suggestions in a JSON editor, save the schema from the release you
installed. Run this at the repository root and repeat it when you upgrade.

```sh
6529-writer schema > writer-config.schema.json
```

Add `"$schema": "./writer-config.schema.json"` to `.6529-writer.json`. The editor reads the
local copy. Run `6529-writer check` to check the files and compile the Python regular expressions.

| Key | Value | Default |
| --- | --- | --- |
| `$schema` | The schema file an editor reads, as above. The check ignores it. | none |
| `comment` | A note for readers. The check ignores it. | none |
| `writer` | The 6529 Writer release the config was written for, such as `"0.1"`. The check ignores it. | none |
| `default_voice` | The voice of a page no `voices` pattern matches. | `"technical"` |
| `voices` | Path pattern to voice, first match wins. | none |
| `include` | Path patterns of the pages to read. | `["**/*.md"]` |
| `frozen` | Path pattern to the reason the check skips it. | none |
| `word_lists` | Path pattern to `"all"` or a list of word rules: pages that list the words they retire, which those rules skip. A list names word rules only (`6529-writer rules` marks them); the page rules still read every page. | none |
| `glossary` | The glossary page, inside the repository. Its "Words we do not use" table feeds the `glossary` rule, and the terms it defines are exempt from `process`. | none |
| `glossary_patterns` | Regular expressions the `glossary` rule matches, together with the glossary page's terms. Either one is enough to run the rule. | none |
| `proper_nouns` | Words that are names here. `flagged`, `banned` and `praise` skip a word spelled exactly as listed, capitals included. `"Safe"` is always one. | `["Safe"]` |
| `strict` | The full list of strict rules, instead of each pattern's status. Most repositories leave it out. `opt-out` and `unreadable` stay strict. | each pattern's status |
| `raise` | Rules to make strict in this repository. | none |
| `relax` | Rule to the reason it is only flagged here. `opt-out` and `unreadable` stay strict even when listed. | none |
| `json` | JSON files and the voice of each string field; see below. | none |
| `false_claims` | Claims that are untrue for this repository; see below. | none |

## Path patterns

Run `6529-writer scope` to see the files a full check selects. Each row gives the path from the
repository root and the voice for a page or the field mappings for JSON. A JSON row with no
fields means the file is included but none of its strings have a voice.

Give paths to see why a full check skips a file. A voice mapping assigns a voice to a selected
page. Add the path to `include` to select it. A frozen page shows the reason from the config.

```sh
6529-writer scope README.md contracts/Registry.sol
6529-writer scope --config proposed.json --format json
```

Paths on the command line start in the current directory. The report describes the configuration
without reading the candidate files. A skipped file exits successfully. A missing path exits 2.

`*` matches within one folder and `**` across folders: `docs/*.md` is the pages directly in
`docs/`, `records/**/public/**` is every file under any `public/` folder in `records/`. A pattern
that ends in `/` names a folder at any depth: `node_modules/`.

## JSON string fields

Museum records and translation catalogs keep reader-facing text in JSON. Name the files and give
each field its voice; `"*"` stands for every string field:

```json
{
  "json": [
    { "files": ["records/entities/*.json"], "fields": { "label": "curatorial", "alt_text": "interface" } },
    { "files": ["src/i18n/locales/en/*.json"], "fields": { "*": "interface" } }
  ]
}
```

Each string is checked with the word and phrase rules of its voice; a hit names the field as a JSON
pointer, such as `/works/3/label`, and the line the value is on. A string in an array takes the
voice of the field that holds the array, so `"titles": "interface"` covers `/titles/0` and
`/titles/1`. A `/` or `~` in a key is written `~1` or `~0` in the pointer, as JSON Pointer writes
it. `--voice` on the command line overrides the configured voices: every Markdown page and every
JSON field is read in that voice. A file that is not valid JSON gets one `unreadable` hit across
the file, which is strict.

JSON has no comments, so a string
cannot opt out of a rule; give the field another voice, or relax the rule for the repository.

## False claims

A repository lists the claims that are untrue for it, as regular expressions with the reason. The
`false-claim` rule hits each match with no negation before it in the same clause, so "has not been
audited" passes, and "is audited" and "it is not a toy, and it is audited" do not. A negation is a
word such as "not", "no", "never", "without" or "yet to". The pattern is matched against every
sentence, whatever its subject. Where another subject can take the same word, put the claim's
subject in the pattern:

```json
{
  "false_claims": [
    { "claim": "\\baudited\\b", "why": "The contract has not been audited, and no audit is planned." },
    { "claim": "\\b(on|deployed (on|to)) (ethereum )?mainnet\\b", "why": "The registry runs on Sepolia only." }
  ],
  "raise": ["false-claim"]
}
```

The rule ships flagged, like every new rule; `raise` makes it strict for the repository, which is
what a repository that lists its false claims usually wants.

## The config of 6529 Writer itself

This repository's own [`.6529-writer.json`](../.6529-writer.json) is a worked example. The guide's
pages, the judge's rubric and prompt, and the skills quote every fault they describe, so they skip
every word rule except `long` and `semicolons`. A page that names a fault still keeps its own
sentences short. Two files are frozen: the changelog, which names old releases and rules on purpose,
and `CLAUDE.md`, one line that includes `AGENTS.md`. The precision page is checked like any page, so
the text that `tools/measure.py` writes into it follows the guide too. The test set and the
calibration set are JSON Lines files, which `include` (`**/*.md`) does not select, so the check
never reads the faults they keep on purpose; `testset/README.md` is a page and is checked.
