# Changelog

## Unreleased

## 0.2.0 (2026-11-29)

### Judge

- The calibration set covers all six voices: 91 new passages from public 6529 repositories
  (commit messages, comments, errors, NatSpec, documentation, site strings, release notes and
  governance records), 17 to 19 in each voice other than curatorial, graded from 1 to 10. 6529
  Writer graded them on rubric 1.0 for the owner, who delegated the grading; no person has
  reviewed those grades yet, and each passage says so in its new `graded_by` field.
- A calibration passage can carry `context`, a fact from the record its grade rests on, and the
  calibration prompt shows it to the model; one solidity passage is graded 1 for naming mappings
  the contract does not have.
- `6529-writer judge score --voice VOICE` scores one voice, and every score prints its result for
  each voice.
- Rubric 1.0 is unchanged.

## 0.1.0 (2026-11-29)

The first release: one writing guide, checker and language judge for every 6529 repository, in
place of the copies of WRITING.md and check_writing.py in 6529-ai, 6529-provenance,
6529-provenance-app, 6529-provenance-roadmap and 6529-subscriptions.

### Guide

- The core guide merges the five copies, keeping the best wording of each rule, with the Museum's
  voice rules and the language judge's rubric.
- Six voices: developer, solidity, technical, interface, editorial and curatorial. Interface and
  editorial split the "consumer writer" in two, because a button and a governance proposal fail in
  different ways.
- One pattern page per rule, each with a status, its voices, a question for the writer, and a
  flag, a better version and a case to keep.

### Checker

- A package, `writer6529`, with one command, `6529-writer`: `check`, `check --diff`, `guide`,
  `rules`, `commit-msg` and `judge`. Python 3.10 or later, standard library only.
- A per-repository config, `.6529-writer.json`: voices by path and by JSON field, the glossary,
  frozen pages, word lists, proper nouns, strictness and the claims untrue for the repository.
- Strict rules fail on changed lines only in `--diff` mode.
- The rules of the five copies keep their IDs and opt-out comments.
- Fixed false hits:
  - `flagged` no longer flags "Safe", the multisig, or another capitalized name mid-sentence
    (137 of 142 flagged hits on 6529 Provenance's pages were "Safe").
  - `ids` no longer flags Wikidata P and Q IDs, or a quarter such as Q4 2026.
  - Footnote definitions are citations: `long` and `triplet` skip them.
  - A table cell holding only a dash, and an attribution line under a statement, are not em
    dashes to fix.
  - Word rules skip text in double quotes, as the page rules already did, and in the curatorial and
    editorial voices skip italic titles and block quotes.
  - `process` leaves a repository's own glossary terms alone, and in the curatorial, editorial and
    interface voices treats "coordinator", "judge" and "milestone" as ordinary words.
  - `defensive-heading` skips a page's title.
- New flagged rules:
  - `residue`, `false-claim`, `overclaim`, `hedge-pile`, `vague-attribution`, `relative-time`;
  - for curatorial text, `viewer`, `vague-verb`, `praise`, `cliche`, `record-vocabulary` and
    `non-claim`;
  - `vague-action` and `vague-error` for interface strings;
  - `permanence` and `gas-figure` for Solidity and technical text;
  - `commit-subject`.
- Voices where the test set showed a flagged rule wrong more often than right no longer run it:
  `hedge`, `semicolons`, `long` and `triplet` in the curatorial voice, and `slogan-opener` there
  too.

### Measurement

- A test set of 635 passages from the language judge's reviews of Museum pull requests and from
  rewrites in the 6529 Provenance repositories, a precision table per rule, and thresholds CI
  enforces: a strict rule may put at most 10% of its hits on passing text.

### Judge

- Rubric 1.0, generalized from the Museum's rubric of 29 November 2026 to the six voices; a
  model-agnostic grading prompt; a calibration set of 38 graded Museum texts; `6529-writer judge
  score` to check a model against it.

### Distribution

- A composite action, a reusable workflow, a workflow for an organization ruleset to require,
  pre-commit hooks, a Claude Code skill and a page for agents.
