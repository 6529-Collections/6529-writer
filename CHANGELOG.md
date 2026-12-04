# Changelog

## 0.10.2 (2026-12-04)

Fixes from a tester who ran three published essays through the curatorial voice: two false alarms
in `record-vocabulary`, and a rule for titles in alt text. The rubric and the calibration set are
unchanged.

### Checker

- `record-vocabulary` leaves a handle after "@", such as "Pete Burkeet on Instagram
  (@pete_burkeet)" ([#30](https://github.com/6529-Collections/6529-writer/issues/30)).
- `record-vocabulary` leaves a capitalized word inside a name, such as "The Coercive Projection
  Theorem" or "the LIDO 1.1 XML Schema". The word follows a plain word and touches another
  capitalized word, so a field label in bold, such as "**Record type:**", is still a hit. On the
  6529 Network Museum's visitor pages, the change removes 3 of 2,889 hits: two handles and "XML
  Schema".

### Guide

- The curatorial voice and the `exclaim` page say that alt text, which cannot carry italics, puts
  a work's title in double quotes, where the checker already skips an exclamation mark
  ([#29](https://github.com/6529-Collections/6529-writer/issues/29)). `exclaim` stays strict: the
  checker cannot tell a title in roman type from a sentence that ends in "!".

## 0.10.1 (2026-12-04)

Two false alarms and one missed fragment in the checker, found while 6529 repositories fixed their
first hits, and two changes to the curatorial voice. The rubric and the calibration set are
unchanged.

### Checker

- `process` no longer flags a Chainlink VRF gas lane, such as "Key hash: `0x787d…` (500 gwei
  lane)" in 6529-stream's Sepolia deployment notes. "Gas lane" and "gwei lane" join the nonce,
  mempool and other lanes that name a thing, not a team's process.
- `opening-fragment` reads a number that opens a sentence as its subject. "6529 runs its own
  Ethereum node and RPC service." was flagged, because the test looked for a verb only after a
  word, and a number is not a word to it. "12 copper pots on a shelf." is still flagged.
- `opening-fragment` reads the words before a counted noun as part of its group, so "Four painted
  pots on a shelf." is flagged. It had read "painted" as a verb.

### Guide

- The curatorial voice's alt text rule gives the three cases the rubric and the interface voice
  give. Release 0.10.0 changed the rubric's rule and left this page with one rule for every image,
  and the judge graded the conflict untrue.
- A new last section of the curatorial voice, "Sources", links the Museum's two writing standards as
  they stood before the Museum took their voice rules out on 4 December 2026, and says that this
  voice now holds those rules. Section 9.4's word counts link the standard they come from.

## 0.10.0 (2026-12-04)

Rulings on two calibration references that no model reached, so that a model can be calibrated in
the technical voice, and two findings from Codex's review of 0.9.0 that change the judge's text. A
change to the calibration set takes a minor release.

### Calibration

- On 4 December 2026 no model calibrated in the technical voice. Claude Opus 5.5, Sonnet 5.5 and
  Fable 5.2 failed two passing references: `ce8ea9ad686`, a backend README graded 8, in all five
  runs, and `cb9faaae8de`, a stream worker's limits graded 9, in four.
- The owner delegated the ruling, and the maintaining agent ruled both 7. Grade 8 allows one
  suspect pattern, and each passage has two or more, which its ruling names: steps without
  articles, "+" and a bare "DB" in the first, and a missing actor, unexplained terms and a slash in
  the second. The agent ruled after it saw the models' grades. Each ruling also gives the blind
  second grade, 7 and 8.
- With the new grades, four of the five runs that failed that day are calibrated: Opus 5.5 at
  default effort and through `claude -p`, Sonnet 5.5 and Fable 5.2. Opus 5.5 at extra-high effort
  still is not: 88% of its grades fall on the same side of 8, under the 90% bar.
- The technical voice keeps 5 scored passing references, the least a voice may have.

### The judge

- `judge score` prints a line under each voice that holds no truth control: its result does not
  show that the model grades an untrue statement 1. The developer, editorial and interface voices
  have none yet. This answers Codex's finding 5 by qualifying the result.
- The rubric's rule for alt text makes the interface voice's distinctions, answering finding 4. An
  artwork or a photograph is described. An image that is a link's or a button's only content names
  the action, and an image beside its label, or one that only decorates, takes empty alt text.
- The precision page counts the agent's rulings on disputed grades apart from its ruling on a grade
  that no second grade disputed.

### The review bot

- The 6529 review bot has had a `language` kind since 4 December 2026, from its pull request 436. It
  posts the judge's review as a comment and sets no commit status. `docs/judge-integration.md`, the
  judge's README and `SECURITY.md` now say so, where they called the kind a proposal. No repository
  has turned it on yet.

### This repository's own pages

- Before grading, Claude Opus 5.5 calibrated in the technical voice on this release's prompt.
- The four pages this release changed most were graded in two rounds, three runs each.
  - `docs/releasing.md` reaches a median of 8.
  - `README.md`, `judge/README.md` and `docs/precision.md` stay at 7. No run found an untrue
    statement.
  - The lines the last round named are fixed, and the fixes were not graded again.
- The pull request for this release gives every grade.

### Still to come

- Graded calibration cases for a decorative image and an image-only link, the rest of finding 4.
- Truth controls for the developer, editorial and interface voices, the fuller fix for finding 5.
- The test-set pair whose only change is a line wrap, finding 11.

## 0.9.1 (2026-12-04)

Fixes from Codex's final review of 0.9.0, before 6529 Writer is offered to other repositories:
its three blockers, and each smaller finding that needs no change to the judge's data. Findings 4,
5 and 11 change the rubric, the calibration set or the test set, so they wait for 0.10.0. Release
0.9.0 and its tag stay as they were.

### Adopting it

- The README's first config now works as pasted: `{ "default_voice": "technical" }`. The 0.9.0
  example named a glossary that neither the frontend nor the Museum has, so the check stopped with
  exit status 2 on every pull request in both. A second example maps the frontend's English message
  catalogs to the interface voice and the Museum's public records to the curatorial voice. The
  glossary and the false claims move to a note that says what each needs.
- The README opens with the problem 6529 Writer addresses and how, and a new section gives the
  steps to run the checker and the judge. It says how to send a judge prompt to a model, from a chat
  app or with `claude -p`, and to name one model for the calibration and for the grades after it.
  `judge score` skips code-fence lines, so an answer pasted from a chat app scores as it came.
- Codex replayed the eight most recent merged pull requests of the frontend and the Museum with
  0.9.0 and its config, less the glossary. The same replay with 0.9.1 and each repository's line of
  the new config:

  | Repository | Blocked in 0.9.0 | Blocked in 0.9.1 | Strict hits in the 8, 0.9.0 | Strict hits in the 8, 0.9.1 |
  | --- | --- | --- | --- | --- |
  | 6529seize-frontend at `555faf027b49` | 1 of 8 | 0 of 8 | 3 | 0 |
  | 6529networkmuseum at `2e02ba9270eb` | 6 of 8 | 6 of 8 | 96 | 55 |

  50 of the Museum's 55 are em dashes, which the guide rules out and the Museum's pages use. The
  other 5, in its pull request 107, are faults the guide names: "testament to", "a wide range of",
  "The obvious objection", and two work-in-progress notes, one naming the coordinator's merge rule
  and one describing itself. A repository that keeps em dashes can make the rule flagged with `relax`; with
  that, the replay blocks 1 of the Museum's 8.

### Rules that rejected accurate prose

- `ids` passes a camera model after its maker, such as "Nikon D750", and a link whose label is a
  section reference, such as "[§10](…)".
- `process`: in the developer, solidity and technical voices, a coordinator, a judge or a
  milestone is process talk only when its sentence names agents, reviews, branches, merges or a
  decision. A nonce, mempool, queue or payment lane, a numbered lane, a road's lanes and "memory
  lane" pass.
- `banned` matches "tapestry of" and "rich tapestry", not a tapestry. In the curatorial and
  editorial voices "tapestry of" is left to `cliche`, which is flagged: a tapestry of the Last
  Supper on a wall is a tapestry. "Seamless" before paper, backdrop, background, roll or sweep is a
  photographer's backdrop and passes.
- `exclaim` passes the "!" of a title in a link label: "[Exclaim!](…)".
- `opening` reads an italic title before "is", "was", "has" and the like as the sentence's subject:
  "*WHO WE ARE* is a group portrait" is not a fragment.
- `slogan-opener` and `opening-caveat` are flagged. A short opening of fact has a slogan's shape,
  and the opening of a policy states its rules with "unless" and "is not". Each rested on one hit
  in the strong sources.

### The package

- The wheel ships `judge/calibration/THIRD_PARTY_NOTICES.md`, with the MIT notices of 6529 Stream,
  the 6529 review bot and NFTDelegation, whose text the calibration set quotes, and the Apache
  notices of 6529 Stream and its SDK. It is also among the distribution's license files. The
  package job checks both in the installed wheel.

### Other findings

- A JSON number is read with ASCII digits only, as JSON allows, so a malformed number with another
  script's digits is an unreadable file.
- `word_lists` reaches the string fields of JSON files, as it reaches Markdown pages.
- `semicolons` scans a paragraph in linear time. A paragraph of 100,000 characters takes about a
  millisecond; Codex measured 0.9.0 at 92 ms on one of 8,192.
- The README and the glossary say that an opt-out comment inside a table covers its own row.
- The config's `json` and `false_claims` entries accept only their own keys, a false claim needs a
  pattern and a reason, and the glossary page must be UTF-8 text. `scope` stops on each, as
  `check` does, and the editor schema matches.
- The commit-message hook is verbose, so pre-commit shows its flagged advice instead of a bare
  "Passed".
- On Windows, the tests of the composite action's script use Git for Windows' bash, and skip when
  the only `bash` is the WSL launcher, which does not pass the environment through.
- The skill and the organization ruleset page say that a changed-lines check reports the hits that
  touch a changed line, including the lines on either side of a deletion.

### This repository's own pages

- No model calibrated in the technical voice on 4 December 2026. Claude Opus 5.5 failed three times,
  once at extra-high effort, and Claude Sonnet 5.5 and Claude Fable 5.2 failed once each. Every run
  graded the passing reference `ce8ea9ad686` 6 against its 8, and most graded `cb9faaae8de` 7 against
  its 9, so none kept the 80% of passing references the bar asks. The owner chose to grade this
  release's pages with Opus 5.5 all the same. It grades about a point stricter than those
  references.
- The ten pages this release changed most were graded in three rounds, three runs each. The last
  round's medians: `CONTRIBUTING.md`, `skills/6529-writer/SKILL.md`, `docs/glossary.md`,
  `docs/org-ruleset.md`, `guide/core.md` and `judge/README.md` reach 8. `README.md`,
  `docs/configuration.md` and `docs/precision.md` stay at 7, and the owner chose to ship them.
  `docs/releasing.md` graded 8, 7 and 7 in its last round, each capped at 1 for a sentence that
  said the organization ruleset runs the required workflow, which the organization has not created.
  The sentence is fixed and the page was not graded again. The pull request for this release gives
  every grade.
- The README opens with 6529 Writer's name, as the owner chose, and measures its claim that language
  models write a growing share of 6529's text, from the merge commits of 6529seize-frontend.

### Waiting for 0.10.0

- The judge's instructions for alt text, which the rubric and the interface voice give differently.
- Truth controls for the developer, editorial and interface voices, which can be called calibrated
  without one.
- A test-set pair whose only change is a line wrap, which gives one text both labels.
- The reference grades of `ce8ea9ad686` and `cb9faaae8de`, which no model reached on 4 December
  2026, for the owner's ruling.

## 0.9.0 (2026-12-03)

The owner's answers to Codex's two open design questions: how much evidence a strict rule needs, and
how many references a voice needs before a model can be called calibrated in it.

### This repository's own pages

- Until now the repository held its own pages only to the checker. The checker finds what a
  pattern can, and the README passed it while leading with its release count and three
  negatives. For 0.9.0 the language judge graded every page a reader meets, with a model that
  `judge score` calibrated in the technical voice. All but one page failed, four of them capped
  at 1 for an untrue statement. The untrue statements were in the CI page, the judge README, the
  test set's README and the precision page. Every page was rewritten from the judge's notes, with
  each fact checked against the code, the data or GitHub, and graded again.
- The README opens with what the checker finds and a real run of it, and its status moves to a
  section of its own.
- The release checklist grades these pages with the judge before every release. Each page is
  graded three times, in three fresh sessions, and passes when the median grade is 8 or more:
  three runs of one model graded an unchanged page 8, 9 and then 7.
- 19 of the 22 pages reach a median of 8. Three stay at a median of 7, and the owner chose to ship
  them: `testset/README.md`, `docs/precision.md` and `docs/releasing.md`, with no untrue statement
  on any of them. Each run named small faults, such as a term used before it is defined, and fixing
  them moved the next run's notes to other lines. The test set's README held at 7 over 11 rounds of
  three runs and the precision page over 4. The release page passed at 8 three times, then held at 7
  over 4 rounds after fixes to the release's review comments changed it. The pull request for this
  release lists each page's three grades and the commit they graded.
- Correction to 0.7.0: its changelog says 6529 Writer's first grade won 4 of the owner's 22
  rulings. One of the 4 kept the language judge's grade, so the passage's first grade won 4.

### Evidence for a strict rule

- A rule becomes strict only with evidence in the strong sources, as well as the precision bound:
  at least 10 hits, on passages from at least 3 different pages or pull requests, and at least 5
  passing passages in its voices that it stays quiet on. A rule with no hits clears the precision
  bound alone. `tools/measure.py --check` fails a strict rule below the bar. The 19 rules strict
  before this release keep their status, and the precision page lists the 15 below it. The owner
  adopted this answer to Codex's T77.

### Calibrating a model

- `judge score` calibrates a voice only when the model passes at least 80% of its passing
  references and fails at least 80% of its failing ones, and the voice has at least 5 scored
  passages of each. A voice with 2 passing texts among 11 could hide a miss behind 91% same-side
  agreement. The command names every passage the model put on the other side of 8. The owner
  adopted this answer to Codex's T78.
- The calibration set takes the 12 shortest pages the judge passed, up to 5,000 characters, so the
  curatorial voice has 8 scored passing passages.
- 16 new passing passages from public 6529 repositories give the other voices enough references:
  commit messages, NatSpec and custom errors, setup and reference sections, interface strings, a
  changelog entry and two repository policies. 6529 Writer graded them for the owner, and a fresh
  Claude agent graded them again blind. It agreed within one point on all 16 and on the side of 8
  on 14. 6529 Writer ruled on the 2 it disputed and took its grade. Each voice now has at least 5
  scored passing passages and 10 failing ones. The set holds 149 passages, all agreed, with 124
  scored.

## 0.8.0 (2026-12-01)

The fixes from Codex's review of 0.5.0 and of pull request 14, and a blind second grade for every
calibration passage 6529 Writer graded.

### Rules

Fixes from Codex's review of 0.5.0 on what the rules match. No rule changes status or voices.

- A code span that wraps onto the next line is code on both lines, so no word rule reads it.
- `commit-subject` finds flags and keycaps, as `emoji` does.
- `contrast` reads "rather than" outside prose only at the start of a sentence, and reads
  "X, not Y" in prose when an exclamation mark, a question mark or the end of the text closes it.
- `drafting` reads "compiled by" only where it opens a sentence or a list item, as a credit line.
- `exclaim` skips a mark after an underscore and finds one before an emoji.
- `false-claim` ends a clause at "and" or "or" before a verb or a subject, so the "no" of "It has
  no lid and is audited" does not cover the claim.
- `heading-shape` reads a third-person verb between a subject and its object ("The hand turns the
  wheel"), and passes a heading that opens with an instruction ("Measure what the kiln holds").
- `ids` skips a section of a versioned standard ("WCAG 2.2 §3"), and takes "property" or "item"
  as Wikidata context only right before the ID.
- `non-claim` reads "does not extend to" only after a decision, a record, a text or "this".
- `opening-fragment` reads the plural in an opening that counts ("Four copper pots on a shelf.")
  as a noun, not a verb.
- `passive` knows 40 more irregular participles and "infrared", and does not take "by noon" for an
  actor.
- `process` passes a coordinator in the solidity voice unless the text makes it a person ("Our
  coordinator approved the cleanup").
- `record-vocabulary` finds a block number of any length, commas included ("block 400").
- `refs` finds a reference after the separator: "(shelf 3, §4)".
- `reveal-colon` passes a plain clause that asks a real question after its colon. It finds the
  bare fragment "The result:" and openers with "Our" or "My", and it knows "conclusion" and
  "finding".
- `section-opening` reads sections under headings of every level, not only H2.
- `self-reference`, `section-opening` and `opening` skip italic titles in the curatorial and
  editorial voices, headings included.
- `vague-error` takes an instruction after the message as its next step, in either case ("Permission
  denied: sign in."). It no longer takes a "Try again" sentence as one.
- `what-why` finds the document as the sentence's subject: "The guide explains what ...".
- A `rebuttal` hit lists the lines that hold its matches in a `lines` field.
- Pattern pages now say what the checker matches where it differed. Among them: the two links
  `opening` needs, the sentences `slogan-opener` needs, the networks `gas-figure` counts, the
  emdash attribution line and the 1,000-character limit of an italic title. The `vague-action`
  page says how to keep a real page named "Explore". The `string-shape` page gives alt text for
  links, buttons and decoration.

### Running the checker

- A change that only removes lines counts as a change to the line before the gap and the line
  after it. A JSON file that loses its closing brace now fails `--diff` with its `unreadable` hit,
  where before the check passed it.
- `check --selected` reads a named file only if a full check would: git lists it, the config
  includes it, and it is not frozen. It used to read an ignored page, or a page outside the
  repository, that `scope` reported as skipped.
- `scope` stops with exit status 2 on the same config errors as `check`: an unknown rule in
  `strict`, `raise`, `relax` or `word_lists`, a missing glossary, and `glossary_patterns` that do
  not compile together. `writer` and `$schema` must be strings.
- A config that sits in the repository and links out of it is an error, found or named with
  `--config`. So is a named file that links out of it.
- A file the system refuses to read stops the check with exit status 2 and names the file, as a
  config that is not UTF-8 does. Both used to end in a traceback.
- The check reads a folder as plain files only when no `.git` is in it or above it. When git is
  missing or refuses the repository, the check stops with exit status 2.
- An opt-out comment with an empty entry in its rule list, such as `banned,, : reason`, is
  malformed.
- A hit that names the lines its matches sit on touches a change only there, so a rebuttal pile
  no longer blames an edit on a line between its phrases.
- A hardfork or tool named only in an HTML comment no longer counts as the conditions of a gas
  figure.
- The action compares a new branch with the default branch as a fetch returns it. When the fetch
  fails, it compares with the checkout's copy and names that commit in a warning.

### Measurement

- A passage ID that two inputs share stops `tools/measure.py`, which keys every hit by ID: a style
  guide row with a review row's ID could replace its hits and move a strict rule's threshold. A
  row with a missing or unknown voice, kind or label stops the run too.
- `--extra` keys each row by its file and line, so two rows with one ID keep their own hits, and a
  problem names the file, line and field, never the passage.
- An adjudication must cite a line its rule hits.
- Each column under "Other evidence" reads one source in one voice; the frontend's five code
  comments in the developer voice no longer count as developer rewrites.
- The recall table says how many failing review passages give a reason no fault expression
  matches (22 of 221), and that a hit anywhere in a passage credits its named fault. "A pile of
  seven verbs" no longer counts as a noun pile.
- The release test now also reads the README's release line and the `writer:` pin in the judge
  integration spec.

### Building the test set

- A build that writes inside the repository reads only the public repositories in
  `testset/public-sources.json`; any other clone stops it. Text from another repository goes
  through a partial build to a file outside any git working tree, read with `--extra`.
- A partial build counts a folder as inside a working tree when it or a folder above it holds
  `.git`, and stops when git cannot tell.
- The builder writes through a new file, so an output path that shares a tracked file's contents
  never changes it.
- A missing review folder, clone or commit stops the build, where it used to give a smaller set.
- The string reader reads English message catalogs only (`.en-US.json`), and gives the curatorial
  voice to keys whose first segment is `museum`. The rebuilt string rows are byte for byte the same.

### Judge

- `tools/build_calibration.py` applies rulings in the order of the file and keeps each earlier
  grade in the history, so a second ruling keeps the first. Every ruling says how many opinions it
  settles (`opinions`), and may name the grade it replaces (`prior`); a later opinion can dispute
  the passage again. A ruling or an opinion on an unknown passage stops the build.
- Two Claude agents graded again, blind, the 82 calibration passages 6529 Writer graded for the
  owner: they never saw the first grade. They agree within one point on 79 and on the side of 8 on
  74. Their grades are second opinions in `judge/calibration/opinions.jsonl`. 6529 Writer ruled on
  the 8 they disputed, for the owner: the blind grade won 5, the first grade 2, and one took a
  grade between them. All 129 passages stay agreed. No person has reviewed these grades.
- The prompt's merge status says a replacement with a `[fact: ...]` mark gets the text to 8 only
  once the mark is filled from the record.
- The fourth test-set adjudication no longer says Codex's 0.2.0 review checked it again; that
  review checked the first three.

### Documentation

- The editorial voice asks for who a change affects and when only where either changes what a
  reader does, and the developer voice describes its reader as the one its texts are written for.
  `AGENTS.md` allows an adjudication the owner delegated, when the row says so.
- The pages say what the code and the data do where Codex's review of 0.5.0 found them claiming
  more. The README separates what the checker needs from what installing it needs, puts each
  rule's question above its hits, lists every exit path, describes every source in the test set
  and the recall count by fault, and says when a report becomes a case.
- `judge/README.md` describes the output of `judge score`, defines agreed passages as scored
  unless they are prompt examples, says when a second opinion disputes a grade, and explains which
  grade-1 passages the builder leaves out. Its table gives the scored passages, the prompt examples
  and the owner's rulings in each voice, as release 0.7.0 builds them.
- The judge integration proposal grades a text again when a pull request changes a source or media
  file it names, and discards a pass whose snapshot changed before it published.
- The configuration page lists `$schema` and `comment`, says that `opt-out` and `unreadable` stay
  strict, and that `proper_nouns` match as spelled.
- The CI page names the merge commit a pull request's check compares, and what the commit-message
  hook runs and fails. The release page lists all four required checks and links the rebuild
  command, and the organization ruleset page names who can create a ruleset and the plans that
  have one.
- `SECURITY.md` says where a config's regular expressions run, that one file has no time limit
  below 1 MB, and which entry points read a path outside the checkout.
- The glossary gives each rule's status as a default, an opt-out's block, and an adjudication's
  place in precision. The test set's README carries 6529 Stream's MIT notice and links the Open
  Government Licence and CC BY 4.0.
- The core guide drops its prediction about everyone a reader tells, and says a pattern page names
  a case to keep where one comes up.
- The precision page says a dash means zero hits in the pool, says which strict hits an opt-out
  can keep, drops its claim about how often authors opt out, and gives the promotion rule the
  release page gives. It and the test set's README say that the owner ruled on the disputed
  calibration grades.

## 0.7.0 (2026-12-01)

The owner's rulings on the 22 calibration passages that Codex's second opinions left disputed.

### Judge

- `judge/calibration/rulings.jsonl` holds the owner's ruling on each disputed passage, with the
  grade and the evidence. Codex's grade won 18, and 6529 Writer's first grade won 4. Every passage
  keeps its earlier grade in its history.
- All 129 calibration passages are agreed, up from 107, and each one that is not a prompt example
  is scored. The truth controls grow from two
  to four: a governance note that misstates the Museum register's status for a proposal, checked
  against the register, and a README instruction that the deploy helper's own code contradicts.
- The rulings move most of the Museum pages that carried internal IDs or chain data in their prose
  below the pass mark, and raise the short developer strings graded as raw fields to generic.

### Measurement

- The precision page's other evidence reads 86 calibration passages, up from 78.

## 0.6.0 (2026-12-01)

6529 Writer's own pages follow its own rules now, and its rules can be measured on text that cannot
be published.

### Measurement

- `tools/measure.py --extra FILE` measures passages kept outside the repository, such as a private
  repository's text, and prints counts only; it refuses to write or check the precision page.
  `tools/build_testset.py` can build such a file without the judge's reviews, but only to a path
  outside the repository.

### Guide

- The guide's pages, the judge's prompt and the skills answer to the `long` and `semicolons` rules.
  They still skip the other word rules, because they quote the faults they describe. 39 long
  sentences and 7 semicolon lists in them became lists or shorter sentences. The core guide's
  banned and flagged words are grouped by kind.
- The precision page is checked like any other page, so the text `tools/measure.py` writes there
  follows the guide. Two hedges in the README and the judge integration page are gone.
- The `contrast` page names "X is not Y. It is Z", a form the checker already read in every voice.

### Judge

- The rubric's list of banned patterns is a list, one pattern a line, in place of one 60-word
  sentence. The patterns, the scale, the caps and the pass mark are unchanged, so the rubric stays
  1.0. It now answers to the `long` and `semicolons` rules, like the guide.

## 0.5.0 (2026-11-30)

Test passages for the voices beyond the Museum's, from 6529's other repositories and from public
style guides, and the rules they showed missing.

### Checker

- `heading-shape`, a new flagged rule for curatorial and editorial text: a heading that states a claim,
  joins two names with a slash, carries a date, or keeps an editor's aside in brackets. 9 of its 10
  hits land on failing text; with `record-vocabulary`, which reads headings too, it catches 8 of the
  14 headings the judge failed, up from none.
- `passive`, a new flagged rule for the editorial voice: a passive with no "by", which does not say
  who acted. It lands 15 of its 20 hits on the style guides' failing examples; on the strong test
  set it scores under half in the technical voice, so it runs in the editorial voice only.
- `vague-error` also matches the generic messages the GOV.UK Design System and Google's
  error-message guidance tell writers to replace: "This field is required", "Invalid postal code."
  alone, a bare "Permission denied", an error code; a message whose next sentence gives the cause
  or the next step passes. On the public style guides it hits 17 failing examples and no passing
  one, with no hit on 6529's own text.
- `ids` skips a section sign after a named document a reader can open ("ADR 0001 §8", "RFC 2119
  §3") and `rc.` inside a version number ("0.1.0-rc.2"); 6529 Stream's module READMEs cite their
  ADRs that way.
- `process` skips "coordinator" in the solidity voice and after "VRF" or "Chainlink", where it is a
  contract.

### Measurement

- The test set grows from 612 to 2300 passages: README and docs paragraphs, interface strings and
  NatSpec that the frontend, the backend and 6529 Stream rewrote, from commits picked by hand for
  improving the writing. They reach the developer, interface and solidity voices. Those repositories
  followed their own conventions, so their rows count apart, under "Other evidence", and never
  toward a threshold. `tools/build_testset.py` gains `--rewrites`, `--strings` and `--comments`, and
  testset/README.md gives the full rebuild command.
- `testset/guides.jsonl`: 308 examples that GOV.UK, Google, 18F and Digital.gov publish as writing
  to avoid and to use, under open licenses. They are the first independent labels for the
  technical, interface, editorial and developer voices, and the precision page reports how many of
  each voice's failing examples the rules catch, apart from the thresholds.
- The precision page also reads the 78 agreed calibration passages, under "Other evidence" with the
  rewrites. 6529 Writer graded them, so they are a first look at the developer, interface and
  editorial voices, not evidence for a rule's status.
- Lists of three, slogan endings, noun piles and title-case headings stay with the judge: the best
  detectors tried put too many hits on text the judge passed.

## 0.4.0 (2026-11-30)

Recall on the faults the judge names, and the rules raised against it.

### Commands

- `6529-writer scope` lists the files a full check selects, with each page's voice or each JSON
  file's field map, and says why a named file is skipped. It reads the config only.
- `6529-writer schema` prints a JSON Schema for `.6529-writer.json`, built from the installed
  checker's voices and rules, for an editor to suggest keys, voices and rule names.
- File selection compiles each config pattern once: on 20,000 paths it fell from 388 ms to 37 ms.

### Checker

- `drafting`, a new flagged rule for curatorial and editorial text: a manuscript, a review round, a
  word count or open tasks left on a public page. On the test set it hits 13 passages, all of them
  failing, and catches 6 of the 29 process notes the judge named.
- `reveal-colon`, a new flagged rule for curatorial and editorial text: a sentence that names its own
  point ("The result is", "This distinction matters") and turns on a colon. 4 of its 5 hits land on
  failing text, and it catches 3 of the 11 reveal colons the judge named.
- `contrast` matches more of the formula: "X, not Y" to the end of its clause, "neither X nor Y",
  "rather than", "without implying" and ", but they do not". It catches 21 of the 24 contrast
  formulas the judge named, up from 8, with 32 of its 35 hits on failing text. The new forms run in
  the curatorial, editorial and interface voices only; a specification scopes and compares on
  purpose, and keeps the forms the rule read before.
- `record-vocabulary` matches chain data written out in prose (a `0x` hash or address, an `eip155:`
  chain ID, a block number, a field path) and the record's names for its layers ("chain identity",
  "evidence register", "manifestation"). It catches 42 of the 58 record-vocabulary faults the judge
  named, up from 34, at the same label precision.
- `non-claim` matches what a decision or record says it does not do ("does not itself accept,
  acquire, or accession any work", "makes no assertion", "No CC0 dedication asserted"). It catches 12
  of the 15 defensive closes and 10 of the 17 defensive sentences the judge named, with 29 of its 31
  hits on failing text.

### Measurement

- Recall on the faults the judge named: `testset/faults.jsonl` maps the words of the judge's
  reasons ("contrast formula", "defensive close") to the rules meant to catch each fault, and the
  precision page reports how many named faults each rule catches, and which faults no rule covers.

## 0.3.0 (2026-11-29)

Fixes from Codex's review of release 0.2.0, which the owner asked for.

### Changes that can fail a pull request that passed before

- Headings get the word rules: `# Robust launch!` now hits `banned` and `exclaim`.
- `exclaim` matches repeated marks ("Saved!!"), and `emoji` matches flags and keycaps.
- A JSON file the config names that does not parse gets one strict `unreadable` hit across the
  file, instead of a hit on a line the change may not touch. A file over 1 MB is not read and gets
  the same hit.
- An opt-out comment left without its closing `-->`, or whose second rule is a misspelling read as
  the reason, fails the run as `opt-out`.
- Config mistakes exit 2: a `--config` file that does not exist, a `glossary` that is missing or
  outside the repository, a rule ID in `strict`, `raise` or `relax` that the checker does not run,
  a page rule in a `word_lists` list, and a value of the wrong type.
- `--diff` exits 2 when it finds no merge base, instead of comparing with the base itself; fetch
  the full history or use `--since`.

### Checker

- The composite action starts Python in isolated mode from a launcher in the release,
  `action/run.py`, so a module in the checked repository cannot stand in for one of the checker's.
- The action compares each event with the right commit: a merge group with its base, a push with
  the commit before it (force-pushes included) through the new `--since COMMIT`, and a new branch
  with the default branch. Another event checks every file and says so.
- `--selected` reads a named file only if the config selects it; the pre-commit hook uses it, and
  now runs on every staged text file.
- Changed files with non-ASCII names, line separators included, keep their changed lines, and
  links that point outside the checkout are skipped, in a full check and in a changed-line check.
- JSON hits name the line of the string itself, through escapes and values on the line after their
  key; strings in arrays take the field's voice; pointers escape `~` and `/`. The text, GitHub and
  summary outputs show the field.
- Markdown read as rendered: indented code, code spans of two or more backticks, comments across
  lines and footnote continuations are not prose; `#tag` is not a heading; two thematic breaks are
  not front matter. A `<!--` shown as code opens no comment, and an inline comment never runs past
  its paragraph.
- `false-claim` reads each clause, so "It is not a toy, and it is audited" hits, and only real
  negations count ("unit" no longer does).
- Fewer false hits: `banned` phrases end on a word boundary; `semicolons` counts within a
  sentence; `vague-verb` drops "examine" and "investigate"; `mind-reading` needs a verb of the
  mind; `defensive-heading` leaves "Comparison operators" alone; `pointer-ending` drops the bare
  "below"; `what-why`, `relative-time` and `vague-error` skip ordinary uses; capitals in mid-sentence
  stay names for `flagged`, `praise` and `hedge`, but ALL CAPS does not.
- Hits span what they match: a phrase or claim across a line break, a long sentence, or a
  rebuttal from its first contributor to its last.
- Annotation properties and summary cells are escaped; the opt-out and unreadable hits link to
  their own pattern pages, which are new.
- `6529-writer rules` shows what each rule reads (word, page, commit, file or judge).
- The rendered guide and judge prompts link to files at the release, so their links work outside
  this repository.

### Judge

- The calibration set gives each passage an ID that says nothing of its grade, and the prompt
  shuffles them with a recorded seed.
- Prompt examples are never scored. A passage has a status: agreed, or disputed when a second
  opinion differs by two or more or crosses the pass mark; disputed passages are not scored.
- 37 second opinions from Codex's review are in `judge/calibration/opinions.jsonl`; 22 passages
  are disputed until a person rules.
- `judge/calibration/rulings.jsonl` holds grades that supersede an earlier one, with the evidence;
  the earlier grade stays in the passage's history. One ruling: a curatorial heading dated 2020,
  where the accession certificate dates *Chromie Squiggle #6529* 2021, is graded 1 and becomes a
  truth control.
- `judge score` enforces the bar in every voice, requires each truth control to get 1, reports
  false passes and false fails, and exits 2 on a malformed grades file.
- The production and calibration prompts share the rubric, the core guide and each voice with its
  parent; the calibration prompt has its own instructions, `judge/calibration-prompt.md`. A
  replacement with a `[fact: ...]` mark is a draft until a person fills it.
- Rubric 1.0 is unchanged; its opening says the review bot is a proposal.

### Measurement

- The test set leaves out replacements with a `[fact: ...]` mark and keeps each passage's path:
  612 passages.
- The table is "label precision", marks five rules "not measured", and counts a ruling only when it
  names who ruled, the date, the line and a real hit on a passing passage.

### Documentation

- README, SECURITY, the judge's README, the configuration, CI, organization ruleset, release and
  integration pages say what the release does and does not do: the judge runs when a person sends
  its prompt, and the review bot integration is a proposal; the integration spec cites the bot's
  real modules, permissions and triggers.
- Guide fixes: no prediction about how fast readers stop trusting a text; tense by what a
  sentence describes; alt text by the image's purpose; literal limits ("at most 72", "at most 40").
- The release test checks every page a consumer copies a pin from.

### Repository

- The DCO app reports a `DCO` check on every pull request, and the check is required on `main`.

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
