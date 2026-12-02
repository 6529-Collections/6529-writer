# The test set

The test set holds passages from the history of 6529's own repositories and from the reviews of the
[language judge](../judge/README.md), a language model that grades text. It also holds examples from
public style guides. Each passage and example is labeled pass or fail. Each is in one of the six
voices of the [6529 Writer guide](../guide/core.md), such as curatorial or developer, and that
voice's rules apply to it. `tools/measure.py` measures the rules of the checker, `6529-writer
check`, against the set. Each rule has a precision threshold: the largest share of its hits allowed
to count as false. A hit on passing text counts as false unless a ruling found the rule's fault
there. The thresholds rest only on the five [strong sources](#the-strong-sources), whose labels come
from the judge's grades, from rewrites made for the guide's rules, and from the maintainers who
confirm a case. `python tools/measure.py --write` writes the results to
[docs/precision.md](../docs/precision.md); CI fails when that page is stale or a rule fails its
threshold.

Two parties make the rulings the measurement uses: on a calibration passage whose two grades
disagree, and on whether passing text that a rule hit holds the rule's fault. One is the
repository's owner, punk6529 on GitHub. The other is the maintaining agent, the Claude agent that
keeps the repository for the owner. In `adjudications.jsonl` and the files of `judge/calibration/`,
the agent goes by "6529 Writer", which is also the project's name.

## The files

| File | Holds |
| --- | --- |
| `passages.jsonl` | Passages built by `tools/build_testset.py` from the judge's reviews and from git history |
| `cases.jsonl` | Cases added by hand, each from a public repository's history |
| `adjudications.jsonl` | Rulings that a passing passage has the fault a rule hit it for, each with who ruled, when, the line and the reason |
| `guides.jsonl` | Examples that public style guides give as writing to avoid and writing to use, each with its source, page and license |
| `faults.jsonl` | The faults the judge names in its reasons ("contrast formula", "noun pile"), each with the words that name it and the rules meant to catch it |

## The strong sources

- `review`: a passage the language judge quoted in one of its reviews of text for the 6529 Network
  Museum on 29 November 2026, labeled with the judge's grade and reason. A passage graded 8 or above
  is labeled pass.
- `replacement`: the text the judge wrote to replace a failing passage, labeled pass. The builder
  leaves out the 23 replacements in which the judge marked a missing fact as `[fact: ...]`, because
  each is a draft that a person must finish. Where the judge quoted a rendered page's title and
  first paragraph on one line, joined by a dash, the builder splits them back into a heading and a
  paragraph.
- `page`: a whole Museum page the judge graded in a review's table, read at the commit the review
  names, labeled pass at 8 or above.
- `git`: a paragraph that a commit in `6529-Collections/6529-provenance` or
  `6529-Collections/6529-provenance-app` removed (labeled fail) or added (labeled pass), in commits
  that rewrote pages for the guide's rules. A removed paragraph was not always wrong, so a `git`
  fail label can mark text the judge would pass. The thresholds still rest on them, as on the other
  four strong sources.
- `case`: a passage added by hand, labeled by the maintainer who confirms it. Release 0.9.0 holds
  four, from `6529-Collections/6529-provenance`, labeled fail before a rewrite and pass after it.
  They are the opening of its `docs/design.md` before and after a rewrite, its README before the
  rewrite of 28 November 2026, and that README's opening and first section after it. The first three
  are taken from `tools/test_check_writing.py` in `6529-Collections/6529-provenance-app`, whose
  tests quote them. The fourth is taken from `6529-Collections/6529-provenance` at commit `17c9649`.

## The rewrite sources

Three more sources add passages in the developer and interface voices, where the strong sources hold
none, and in the solidity, technical and curatorial voices. Each comes from commits whose subject
says they improved the writing, and each labels the old text fail and the new text pass.

- `rewrites`: paragraphs of the Markdown files that commits in
  `6529-Collections/6529seize-frontend`, `6529-Collections/6529seize-backend` and
  `6529-Collections/6529-stream` rewrote. One Stream commit, which rewrote the README and the docs
  index, is in the technical voice. The build command sets the developer voice for the other
  commits. They rewrote READMEs in code folders, specifications, decision records, integrator, audit
  and operations pages, `AGENTS.md` and `CONTRIBUTING.md` files, and a pull request report. The
  guide gives some of these, such as integrator and operations pages, to the technical voice. This
  source applies the developer voice's rules to them, so a rule's counts here can differ from those
  the technical voice's rules would give.
- `strings`: interface strings rewritten in the frontend's message files, `i18n/messages/*.json`:
  the same key with an old and a new value. The set keeps only English strings of three words or
  more whose new value is a rewording of the old: a difflib similarity of at least 0.3 and under
  0.95. A string under a `museum` key is the Museum site's own copy, in the curatorial voice; the
  precision page's "Museum site strings" column reads those alone.
- `comments`: code comments rewritten in 6529 Stream's "complete and accurate NatSpec" commit and in
  one frontend commit. The 1,024 Solidity comments, all from Stream, are in the solidity voice. The
  other 5, three in Python from Stream and two in TypeScript from the frontend, are in the developer
  voice. The measurement reads each one as a string, so the rules that read a whole page, such as
  `opening`, skip it.

Those commits followed each repository's own conventions, not the 6529 Writer guide, so a commit's
new text can keep a fault the guide names. The precision page reports their passages under "Other
evidence". The set leaves out feature commits, renames and restored wording, because there the old
text was not worse writing.

## Licenses

The Museum dedicates its own writing to the public domain under CC0 1.0, in the `RIGHTS.md` file of
`6529-Collections/6529networkmuseum`. The 6529 Provenance repositories and the frontend and backend
are licensed under the Apache License 2.0; 6529 Stream was under the MIT License at the commits
used. Each passage from a repository keeps that repository's license. The judge's replacements are
the judge's own text, and this repository publishes them under its Apache License 2.0. For the
passages from 6529 Stream, the set carries Stream's license notice, the same at all three commits
used:

```text
MIT License

Copyright (c) 2024-2026 6529 Collections

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

## Public style guides

`guides.jsonl` holds 308 examples that public style guides print as writing to avoid (fail) and
writing to use (pass). Each is copied word for word, with its page's address and license. Their
labels are independent of 6529, so they measure what the rules miss as well as what they hit, in the
technical, interface, editorial and developer voices. They follow each organization's house style,
which differs from the 6529 Writer guide in places, so the precision page reports them under "Other
evidence" too. A test in `tests/test_review_fixes.py` fails when the rules hit more than a fifth of
the examples the guides call right in any voice.

| Source | Examples | License |
| --- | --- | --- |
| [GOV.UK style guide and writing guidance](https://guidance.publishing.service.gov.uk/) | 66 | Open Government Licence v3.0 |
| [GOV.UK Design System](https://design-system.service.gov.uk/) | 39 | Open Government Licence v3.0 |
| [Google developer documentation style guide](https://developers.google.com/style), Technical Writing One and the error-messages course | 137 | Creative Commons Attribution 4.0 |
| [18F Content Guide](https://github.com/18F/guides) | 16 | Public domain, with a CC0 1.0 dedication |
| [Digital.gov plain language guidance](https://digital.gov/guides/plain-language/) and the PlainLanguage.gov archive | 50 | US federal work, free of copyright; the archive also CC0 1.0 |

Contains public sector information licensed under the [Open Government Licence
v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/). The Google
examples are © Google, licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The
only changes to them are the ones made to every example: line breaks joined, links and emphasis made
plain text, and code put in backticks. Each example keeps the license of its source.

## Rebuilding the set

`tools/build_testset.py` rebuilds `passages.jsonl`, and a rebuild with the same inputs gives the
same file. It reads these inputs, which the command below names in capitals:

- `REVIEWS`, the folder of the judge's review files, one Markdown review per file. It is not
  published: the maintaining agent keeps it outside this repository. A build without it is partial
  and writes only outside a git working tree, so it cannot replace `passages.jsonl`. The builder
  skips a file named `judge-brief.md`, which holds no review.
- `MUSEUM`, a clone of `6529-Collections/6529networkmuseum` that holds each reviewed pull request's
  head: `git fetch origin '+refs/pull/*/head:refs/remotes/origin/pr/*'` fetches them.
- `PROVENANCE`, `PROVENANCE_APP`, `FRONTEND`, `BACKEND` and `STREAM`, clones of
  `6529-Collections/6529-provenance`, `6529-provenance-app`, `6529seize-frontend`,
  `6529seize-backend` and `6529-stream`.

The command is written for Bash: a line that ends in `\` continues on the next, so the `--strings`
list, which runs over four lines, is one argument.

```bash
python tools/build_testset.py --reviews REVIEWS --museum MUSEUM \
  --git PROVENANCE@328d053,76beadf,122df05,6b57e15 \
  --git PROVENANCE_APP@0eb7202,92f50f1,82ff8aa \
  --rewrites developer=FRONTEND@48b6953e2ccf,2f193ce09fc9 \
  --rewrites developer=BACKEND@a03226e051b3,7d3d20317ff0,5500535f4280 \
  --rewrites developer=STREAM@976dcc4d4b7b \
  --rewrites technical=STREAM@e28cc57de666 \
  --strings FRONTEND@98154fd29552,e215d6254216,2de98eac9592,04c9c1d26872,b39fb80e7daa,b4fa58e32a28,\
6e06a178b598,aae2b4100e59,8a31c6770166,c0dc24907e3b,084397777311,c258480d5395,95a0c30cde1e,7132db738d42,\
3bf97fb98a33,e1b4f5a2d9e8,901525893390,bca079a3cf7b,df35e42b2c91,fe756045ee94,278056435079,c5316f46100f,\
24fdbf3d4fa3 \
  --comments STREAM@e5fe78cd7117 \
  --comments FRONTEND@c0e2cd59eb0c
```

The builder prints each text it leaves out and why: a replacement with a `[fact: ...]` mark, a
graded page that is missing at the commit its review names, or a page over 40,000 characters. The
build behind release 0.9.0 kept 43 graded pages and left out 42 as missing.

## How a hit is counted

A rule counts once per passage: it hits the passage or it does not. A hit on a failing passage
counts as true, whether or not the rule found the fault the passage failed for. A hit on a passing
passage counts as false, unless `adjudications.jsonl` holds a ruling that the fault the rule names
is there. An em dash on a page the judge graded 8 as a whole is one such case. Rules that read a
page's opening, such as `opening`, run on whole pages only, never on a passage cut from the middle
of one. Each passage keeps the path of its file, so a rule that treats a README differently sees the
name.

`tools/measure.py` counts a ruling only when it names a passing passage, a rule that hits it, the
verdict "fault", who ruled, the date, the line and the reason. The owner delegated the four rulings
in `adjudications.jsonl` to the maintaining agent, which made them. No person has ruled on these
four, and each ruling says so.

## The faults the judge named

A failing review passage carries the judge's reason, which names its faults: "contrast formula; noun
pile; defensive close". `faults.jsonl` maps the words of those reasons to the rules meant to catch
each fault. For each fault, `tools/measure.py` reports how many failing passages name it and how
many of those a mapped rule hits. That is recall on the faults the judge named. A fault no rule
covers is listed as a gap. The maintaining agent made the map by reading the judge's words.

## Limits of the numbers

- Recall counts only the faults the judge named, and only in the curatorial voice, where its reviews
  come from. The judge names the faults that lowered a grade most, and leaves out the smaller ones.
- Passages from one page, one pull request or one commit are not independent, so a rule's count
  overstates the evidence behind it.
- No threshold rests on a developer, editorial or interface passage: the strong sources hold 417
  curatorial, 127 solidity and 68 technical passages, and none in those three voices. The
  `rewrites`, `strings` and `comments` sources hold developer and interface passages, and the
  [calibration passages](#the-calibration-passages) hold developer, editorial and interface
  passages. The editorial voice's only evidence is its calibration passages and the public style
  guides' editorial examples: in release 0.9.0, 20 calibration passages (14 fail, 6 pass) and 107
  examples (46 fail, 61 pass).
- The rules `glossary`, `false-claim`, `commit-subject`, `opt-out` and `unreadable` are not
  measured: they need a repository's config, a commit message or a whole file, which the set does
  not hold.

## The calibration passages

`tools/measure.py` also reads the language judge's calibration passages,
`judge/calibration/passages.jsonl`, in every voice but curatorial, whose calibration passages
`tools/build_calibration.py` takes from this set's `passages.jsonl`. The maintaining agent graded
them on rubric 1.0, for the owner. Codex, OpenAI's coding agent, and Claude agents then graded them
a second time. The measurement reads only the agreed passages: those whose second grade did not
dispute the first, or that a ruling settled. A grade under 8 counts as fail. The measurement reads a
passage that is one interface or log string as a string, and leaves out commit messages, because it
does not run the commit-message check. The precision page reports these passages under "Other
evidence".

Across the whole calibration set, curatorial passages included, the owner made 22 rulings and the
maintaining agent 11, and `judge/calibration/rulings.jsonl` holds each with its evidence. No person
has reviewed the maintaining agent's rulings, or its grades on the passages the owner did not rule
on. [The judge's README](../judge/README.md#what-the-calibration-set-holds-and-who-graded-it) gives
how often the two grades agreed.

## Measuring text from repositories that are not public

The set is published, so it holds text from three kinds of source only: public repositories, public
style guides, and the judge's reviews of text in public 6529 repositories. A build that writes
inside this repository reads only the public repositories that
[public-sources.json](public-sources.json) lists, and stops on any other clone. No test checks the
source of a case added by hand to `cases.jsonl`. To measure the rules on other text, build its
passages to a file outside any git working tree and read them with `--extra`. The builder creates
the file's folder if it is missing.

```bash
python tools/build_testset.py --rewrites technical=PRIVATE_REPO@COMMIT,COMMIT --out ~/private/passages.jsonl
python tools/measure.py --extra ~/private/passages.jsonl
```

A build takes `--reviews` and `--museum` both or neither. Without them it is partial, and it refuses
an `--out` inside any git working tree, checked on the path as given and on the path its links
resolve to. A folder is inside a git working tree when it or a folder above it holds a `.git`, or
when `git rev-parse --is-inside-work-tree` run in it says so. When git cannot tell, the build stops.
The builder writes the output to a new file and then moves it onto the output path, so an output
path that is a hard link to a tracked file never changes that file.

With `--extra`, the measurement prints counts to the terminal only, with no passage text or ID. It
keys each row by its file and line, and a row it cannot use stops the run with the file, the line
and the field. It refuses `--write`, `--check` and `--false`, so the measurement writes nothing from
that file to any file. A file named with `--extra` that does not exist stops the run with exit
status 2.

The tests in `tests/test_review_fixes.py` (`PrivateText`) and `tests/test_measurement_integrity.py`
check these guards on made-up passages in a temporary folder. `tools/build_testset.py --out` and
`tools/measure.py --extra` also ran once on text from 6529's non-public repositories, on 1 December
2026. The maintaining agent read the counts in the terminal, and this repository records none of
them.

## Adding a passage

The false-alarm and missed-fault issue templates ask for the passage and a link to where it lives,
and the false-alarm template also asks for its voice. When you, as a maintainer, confirm a false
alarm or a missed fault, make it a case:

1. Check that the repository the passage comes from is public.
2. Add one line to `cases.jsonl` with the fields the lines already there use: `id`, `source`
   (`case`), `voice`, `kind`, `label`, `grade` (`null`), `text`, `note` and `origin`. A false alarm
   is passing text a rule hit, so its label is `pass`; a missed fault is failing text no rule hit,
   so its label is `fail`.
3. Run `python tools/measure.py --write`. It rewrites `docs/precision.md` and exits 0 when every
   rule meets its threshold. When a rule now breaks a threshold, it names the rule under `threshold
   failures:` and exits 1, and CI fails. Fix the rule in the same pull request, or change its status
   as [the thresholds](../docs/precision.md#thresholds) set out.
4. Commit `cases.jsonl` with the rewritten `docs/precision.md`.
