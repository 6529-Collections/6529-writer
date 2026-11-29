# Configuration

A repository configures 6529 Writer in `.6529-writer.json` at its root. Every key is optional;
without the file, the check reads every Markdown page git lists in the technical voice. The format
is JSON because Python's standard library reads it, and the checker installs nothing else. An
unknown key, an unknown voice or a pattern that does not compile stops the check with exit status
2, so a typo cannot turn a rule off.

## Keys

| Key | Value | Default |
| --- | --- | --- |
| `writer` | The 6529 Writer release the config was written for, such as `"0.1"`. Informational. | none |
| `default_voice` | The voice of a page no `voices` pattern matches. | `"technical"` |
| `voices` | Path pattern to voice, first match wins. | none |
| `include` | Path patterns of the pages to read. | `["**/*.md"]` |
| `frozen` | Path pattern to the reason the check skips it. | none |
| `word_lists` | Path pattern to `"all"` or a list of rules: pages that list the words they retire, which those rules skip. The page rules still read them. | none |
| `glossary` | The glossary page. Its "Words we do not use" table feeds the `glossary` rule, and the terms it defines are exempt from `process`. | none |
| `glossary_patterns` | Regular expressions the `glossary` rule also matches. | none |
| `proper_nouns` | Words that are names here, skipped by `flagged`, `banned` and `praise` when capitalized. `"Safe"` is always one. | `["Safe"]` |
| `strict` | The full list of strict rules, instead of each pattern's status. Most repositories leave it out. | each pattern's status |
| `raise` | Rules to make strict in this repository. | none |
| `relax` | Rule to the reason it is only flagged here. | none |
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
pointer, such as `/works/3/label`, and the line the value is on. JSON has no comments, so a string
cannot opt out of a rule; give the field another voice, or relax the rule for the repository.

## False claims

A repository lists the claims that are untrue for it, as regular expressions with the reason. The
`false-claim` rule hits a sentence that makes the claim with no negation before it, so "has not been
audited" passes and "is audited" does not:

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

This repository's own [`.6529-writer.json`](../.6529-writer.json) is a worked example: the guide's
pages are word lists, because they quote every fault they describe, and the test set is frozen,
because it keeps faults on purpose.
