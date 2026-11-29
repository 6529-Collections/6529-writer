# Language review in the 6529 review bot

The 6529 review bot, `6529-Collections/6529reviewbot`, posts reviews on pull requests as 6529bot.
A new review kind can grade the language of a pull request with the judge, as specified here;
nothing in the bot is changed yet. The specification reads the bot as of `2df909c317` on
6 November 2026. Its review kinds are defined in `src/review-bot.cjs`. A repository opts in through
`.github/6529bot.yml`, read from the base ref, and every comment carries a
`<!-- 6529-review-bot:{...} -->` marker.

## What the pass does

On a pull request in a repository that opts in, the pass:

1. loads the rubric, the grading prompt, the voice pages and the calibration set from 6529 Writer
   at the release the repository pins;
2. finds the public text the pull request adds or changes, with each text's voice;
3. grades it with the judge;
4. posts the review: the grade, the merge status and an exact replacement for every failing line;
5. sets a commit status that passes at 8 and fails below it.

## Opting in

A new review kind, `language`, joins `reviewKinds.allowed`. A repository turns it on and pins the
release in its bot config:

```yaml
reviewKinds:
  initial: [general, language]
  followup: [followup, language]

language:
  writer: v0.1.0
  config: .6529-writer.json
  sources:
    - records/**/*.json
  media: records/**/media/**
```

`writer` is a 6529 Writer tag. `config` is the repository's 6529 Writer config, which already maps
paths and JSON fields to voices. `sources` are the records the text must agree with; the pass sends
the ones a changed text names, or that sit beside it. `media` is where the works the text describes
live, for the multimodal step below.

## Loading the judge at a pinned release

The pass fetches these files from `6529-Collections/6529-writer` at the pinned tag, through the
contents API, and caches them by tag:

- `judge/prompt.md`, `judge/rubric.md`
- `guide/core.md`, `guide/voices/<voice>.md` for each voice in play
- `judge/calibration/passages.jsonl`

It checks the tag against the release's commit, recorded in the bot's central config when the
release is approved for use, and refuses a tag whose commit differs. The prompt is assembled
exactly as `6529-writer judge prompt` assembles it, so a person can reproduce any review locally.

## Finding the text

The pass reads the pull request's diff and keeps:

- Markdown files the config includes and does not freeze, with each file's voice;
- JSON files the config names under `json`, with the changed string fields and their voices;
- the pull request's title and description, graded in one line, as the Museum's judge does today.

It grades whole texts, not changed lines: a label is read as a label. The review lists only the
texts the pull request changed.

## Grading

- One call to the model per voice, with the texts of that voice and their sources.
- A text that describes artwork goes with its media: the images, or frames from a video, as image
  inputs. A description the media contradicts is untrue.
- The model answers in the form `judge/prompt.md` sets, ending with one JSON line:
  `{"grade": 6, "before_cap": 6, "passes": false, "texts": {...}, "untrue": [...]}`.
- The pass rejects an answer without that line, or whose grade disagrees with the lowest text
  grade, and retries once.

The model comes from the bot's central allow-list, like every other review kind. Before a
model is allowed for `language`, it is calibrated: `6529-writer judge score` on its answers to
`6529-writer judge calibration` passes at the pinned release. The bot records the calibration
result with the model ID and the release.

## The review comment

The comment is the judge's Markdown, with the bot's marker:

```text
<!-- 6529-review-bot:{"kind":"language","head":"<sha>","writer":"v0.1.0","grade":6} -->
## Language review: 6/10, fails (pass mark 8)
...
```

It follows the review rules the Museum's judge uses today. It quotes each failing passage exactly,
and gives finished replacement text that keeps every fact and adds none, with a missing fact marked
`[fact: ...]`. A comment over 60,000 characters is split into parts. On a follow-up push the pass
re-grades every changed text; a text keeps no credit from an earlier pass. An earlier language
comment stays, marked outdated.

## The check

The pass sets a commit status on the head commit with the context `6529 Writer / language`:

| Outcome | State | Description |
| --- | --- | --- |
| Every text 8 or above | success | "8/10: passes" |
| A text below 8 | failure | "6/10: fails (pass mark 8)" |
| An untrue statement | failure | "1/10: untrue statement (8 before the cap)" |
| The pass could not run | error | the reason, in one line |

A repository makes the status required in its ruleset. A status of `error` blocks the merge like a
failure, so an outage of the model cannot let text through ungraded.

## Cost and admission

The pass uses the bot's existing budget caps and admission policy. A pull request that changes no
text the config includes posts nothing and sets the status to success with the description "no
text to grade". A draft pull request is graded only on a comment command, `/6529bot language`.

## What the bot does not do

The pass never edits the pull request, never applies a replacement and never approves. It grades;
the author applies the replacements, and the next push is graded again.
