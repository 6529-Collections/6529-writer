# The test set

The checker, `6529-writer check`, finds writing faults with regular expressions, one rule per fault.
The test set holds passages from the history of 6529's own repositories and examples from public
style guides. Each is labeled pass or fail, and each has a voice, the kind of text it is, such as
curatorial or developer. The checker's rules are measured against them. Each rule has a precision
threshold: the largest share of its hits allowed on passing text. The thresholds rest only on the
five strong sources below, whose labels come from the grades of the [language
judge](../judge/README.md) and from rewrites made for the guide's rules. `python tools/measure.py
--write` measures the rules and writes [docs/precision.md](../docs/precision.md); CI fails when that
page is stale or a rule fails its threshold.

## The files

| File | Holds |
| --- | --- |
| `passages.jsonl` | Passages built by `tools/build_testset.py` from the judge's reviews and from git history |
| `cases.jsonl` | Cases added by hand, each from a public repository's history |
| `adjudications.jsonl` | Rulings that a rule's hit on a passing passage found the fault the rule names, each with who ruled, when, the line and the reason |
| `guides.jsonl` | Examples that public style guides give as writing to avoid and writing to use, each with its source, page and license |
| `faults.jsonl` | The faults the judge names in its reasons ("contrast formula", "noun pile"), each with the words that name it and the rules meant to catch it |

## Where the passages come from

- `review`: a passage the language judge quoted in a review it posted on a
  `6529-Collections/6529networkmuseum` pull request on 29 November 2026, labeled with the judge's
  grade and reason. A passage graded 8 or above is labeled pass.
- `replacement`: the text the judge wrote to replace a failing passage, labeled pass. The builder
  leaves out the 23 replacements in which the judge marked a missing fact as `[fact: ...]`: each is
  a draft that a person must finish before it passes. In the review of the rendered Museum site, the
  judge quoted a page's title and first paragraph on one line joined by a dash; the builder splits
  them back into a heading and a paragraph.
- `page`: a whole Museum page the judge graded in a review's table, read at the commit the review
  names, labeled pass at 8 or above.
- `git`: a paragraph a commit in `6529-Collections/6529-provenance` or
  `6529-Collections/6529-provenance-app` removed (labeled fail) or added (labeled pass), from
  commits that rewrote pages for the writing rules. These labels are weaker than the judge's,
  because a removed paragraph was not always wrong. The thresholds still rest on them, as on the
  other four strong sources.
- `case`: four passages from `6529-Collections/6529-provenance`, labeled fail before a rewrite and
  pass after it. They are the opening of its `docs/design.md` before and after a rewrite, its README
  before the rewrite of 28 November 2026, and that README's opening and first section after it. The
  checker tests of `6529-Collections/6529-provenance-app` quote the first three. The fourth is taken
  from `6529-Collections/6529-provenance` at commit `17c9649`.

Those are the five strong sources. Three more reach the developer and interface voices, where the
strong sources hold no passage, and add passages in the solidity, technical and curatorial voices.
Each comes from commits, picked by hand, whose subject says they improved the writing, and each
labels the old text fail and the new text pass:

- `rewrites`: paragraphs of the Markdown files that commits in
  `6529-Collections/6529seize-frontend`, `6529-Collections/6529seize-backend` and
  `6529-Collections/6529-stream` rewrote. One Stream commit, which rewrote the README and the docs
  index, is in the technical voice. The build command below puts the other commits in the developer
  voice. They rewrote READMEs in code folders, specifications, decision records, integrator, audit
  and operations pages, `AGENTS.md` and `CONTRIBUTING.md` files, and a pull request report.
- `strings`: interface strings rewritten in the frontend's message files, `i18n/messages/*.json`:
  the same key with an old and a new value. Only English strings of three words or more that were
  reworded, not replaced, are kept. A string under a `museum` key is the Museum site's own copy, in
  the curatorial voice; the precision page's "Museum site strings" column reads those alone.
- `comments`: code comments rewritten in 6529 Stream's "complete and accurate NatSpec" commit and in
  one frontend commit. The 1,024 Solidity comments, all from Stream, are in the solidity voice. The
  other 5, three in Python from Stream and two in TypeScript from the frontend, are in the developer
  voice. The measurement reads each one as a string, so only the rules that match words run on it.

Those commits followed each repository's own conventions, not the 6529 Writer guide, so a commit's
new text can keep a fault the guide names. They count apart, under "Other evidence" on the
precision page, and never toward a rule's precision threshold. Feature commits, renames and
restored wording are left out, because there the old text was not worse writing.

The Museum dedicates its own writing to the public domain under CC0 1.0, in the `RIGHTS.md` file of
`6529-Collections/6529networkmuseum`. The 6529 Provenance repositories and the frontend and backend
are licensed under the Apache License 2.0; 6529 Stream was under the MIT License at the commits
used. Only passages from public repositories are in the set, and each passage keeps the license of
the repository it comes from. For the passages from 6529 Stream, the set carries Stream's license
notice, the same at all three commits used:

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
writing to use (pass). Each is copied word for word, with its page's address and license. Line
breaks are joined, links and emphasis are plain text, and code is in backticks. Their labels are
independent of 6529, so they measure what the rules miss as well as what they hit, in the
technical, interface, editorial and developer voices. They follow each organization's house style,
which differs from the 6529 Writer guide in places, so they count apart, under "Other evidence",
and never toward a rule's precision threshold. A test in `tests/test_review_fixes.py` fails when
the rules hit more than a fifth of the examples the guides call right in any voice.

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

- `REVIEWS`, a folder of the judge's review files. The passages of release 0.9.0 come from 24:
  `pr-N.md` for 21 pull requests from 72 to 101, `pr-90-r.md`, `integration-007.md` and
  `fe-museum-rebuild.md`, the review of the rendered Museum site. A `pr-N.md` file holds the
  Markdown of the judge's comment on pull request N of `6529-Collections/6529networkmuseum`, which
  opens with `## Language review`. `gh api
  repos/6529-Collections/6529networkmuseum/issues/N/comments` returns it. The builder skips a file
  named `judge-brief.md`, which holds no review.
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
build behind release 0.9.0 left out 42 graded pages as missing.

## How a hit is counted

A rule counts once per passage: it hits the passage or it does not. A hit on a failing passage
counts as true, whether or not the rule found the fault the passage failed for. A hit on a passing
passage counts as false, unless `adjudications.jsonl` holds a ruling that the fault the rule names
is there. An em dash on a page the judge graded 8 as a whole is one such case. Page rules that read
a page's opening run on whole pages only, never on a passage cut from the middle of one. Each
passage keeps the path of its file, so a rule that treats a README differently sees the name.

The four rulings in `adjudications.jsonl` are the maintaining agent's. The owner, punk6529 on
GitHub, delegated them to it; it is the Claude agent that keeps this repository, and the rulings
give its name as "6529 Writer", the project's name. No person has ruled on these four, and each
ruling says so. `tools/measure.py` counts a ruling only when it names a passing passage, a rule that
hits it, the verdict "fault", who ruled, the date, the line and the reason.

## The faults the judge named

A failing review passage carries the judge's reason, which names its faults: "contrast formula; noun
pile; defensive close". `faults.jsonl` maps the words of those reasons to the rules meant to catch
each fault. For each fault, `tools/measure.py` reports how many failing passages name it and how
many of those a mapped rule hits. That is recall on the faults the judge named. A fault no rule
covers is listed as a gap. The maintaining agent made the map by reading the judge's words.

## Limits of the numbers

- Recall counts only the faults the judge named, and only in the curatorial voice, where its
  reviews come from. The judge names the faults that cost the most grade, not every one.
- Passages from one page, one pull request or one commit are not independent, so a rule's count
  overstates the evidence behind it.
- The strong sources hold 417 curatorial, 127 solidity and 68 technical passages, and none in the
  developer, editorial or interface voices. The `rewrites`, `strings` and `comments` sources reach
  the developer and interface voices, and the calibration passages reach the developer, editorial
  and interface voices. Their labels are weaker, so their numbers are for a person to weigh, and no
  rule's status rests on them. The editorial voice has no passage from the five strong sources or
  the `rewrites`, `strings` and `comments` sources. Its evidence is the editorial calibration
  passages and the public style guides' editorial examples: in release 0.9.0, 20 calibration
  passages (14 fail, 6 pass) and 107 examples (46 fail, 61 pass). The editorial row of the voice
  table in [docs/precision.md](../docs/precision.md) gives the current total of the two.
- The rules `glossary`, `false-claim`, `commit-subject`, `opt-out` and `unreadable` need a
  repository's config, a commit message or a whole file; [docs/precision.md](../docs/precision.md)
  marks them "not measured".

## The calibration passages

`tools/measure.py` also reads the calibration passages of `judge/calibration/passages.jsonl` in
every voice but curatorial, whose passages come from this set already. It reads only the agreed
ones: those no second grade disputes, or that a ruling settled. A grade under 8 fails. A passage
that is one interface or log string is read as a string; commit messages are left out, because the
measurement does not run the commit-message check. The maintaining agent graded these passages on
rubric 1.0 for the owner. [The judge's
README](../judge/README.md#what-the-calibration-set-holds-and-who-graded-it) says how often the
second grades, which Claude agents gave without seeing the first, agreed with the first, and who
ruled where they disagreed. `judge/calibration/rulings.jsonl` holds each ruling. No person has
reviewed the agent's rulings, or its grades on the passages the owner did not rule on. The precision
page reports these passages under "Other evidence", apart from the thresholds.

## Measuring text from repositories that are not public

The set holds text from public repositories and public style guides only, because the set is
published. A build that writes inside this repository reads only the public repositories that
[public-sources.json](public-sources.json) lists, and stops on any other clone. No test checks the
source of a case added by hand to `cases.jsonl`. To measure the rules on other text, build its
passages to a file outside any git working tree and read them with `--extra`. The builder creates
the file's folder if it is missing.

```bash
python tools/build_testset.py --rewrites technical=PRIVATE_REPO@COMMIT,COMMIT --out ~/private/passages.jsonl
python tools/measure.py --extra ~/private/passages.jsonl
```

A build takes `--reviews` and `--museum` both or neither. Without them it is partial, and it
refuses an `--out` inside any git working tree, checked on the path as given and on the path its
links resolve to. A folder is inside a git working tree when it or a folder above it holds a
`.git`, or when `git rev-parse --is-inside-work-tree` run in it says so; when git cannot tell, the
build stops. The builder writes the output to a new file and then moves it onto the output path,
so an output path that is a hard link to a tracked file never changes that file.

With `--extra`, the measurement prints counts to the terminal only, with no passage text or ID. It
keys each row by its file and line, and a row it cannot use stops the run with the file, the line
and the field. It refuses `--write`, `--check` and `--false`, so the measurement writes nothing from
that file to any file. A file named with `--extra` that does not exist stops the run with exit
status 2.

The tests in `tests/test_review_fixes.py` (`PrivateText`) and `tests/test_measurement_integrity.py`
check these guards on made-up passages in a temporary folder. `tools/build_testset.py --out` and
`tools/measure.py --extra` also ran once on text from 6529's non-public repositories, on
1 December 2026. The measurement's counts were read in the terminal and are recorded nowhere in
this repository.

## Adding a passage

The false-alarm and missed-fault issue templates ask for the passage and a link to where it lives,
and the false-alarm template also asks for its voice. Once a maintainer confirms a false alarm or a
missed fault, the maintainer makes it a case:

1. Check that the repository the passage comes from is public.
2. Add one line to `cases.jsonl` with the fields the lines already there use: `id`, `source`
   (`case`), `voice`, `kind`, `label` (`pass` or `fail`), `grade` (`null`), `text`, `note` and
   `origin`.
3. Run `python tools/measure.py --write`. It rewrites `docs/precision.md` and exits 0 when every
   rule meets its thresholds. When a rule now breaks a threshold, it names the rule under `threshold
   failures:` and exits 1, and CI fails. Fix the rule in the same pull request, or change its status
   as [the thresholds](../docs/precision.md#thresholds) set out.
4. Commit `cases.jsonl` with the rewritten `docs/precision.md`.
