# Language review in the 6529 review bot

The 6529 review bot, `6529-Collections/6529reviewbot`, posts reviews on pull requests as 6529bot.
A new review kind, `language`, would grade the language of a pull request with the judge. It is
a proposal: nothing in the bot is changed yet, and no repository runs the judge in CI.

The proposal reads the bot as of `2df909c317`, 6 November 2026:

- The review kinds are the `REVIEW_KINDS` list in `src/github-webhook.cjs`. It has no language
  kind.
- A repository opts in through `.github/6529bot.yml`, read from the base ref.
- `buildComment` in `src/review-bot.cjs` writes each review comment, opening with a
  `<!-- 6529-review-bot:{...} -->` marker whose JSON holds `version`, `marker`, `kind`, `lane`,
  `provider`, `model`, `headSha`, `repo`, `pr` and the change's size. `extractReviewHistory` reads
  those markers back, from trusted authors only, to find earlier reviews.
- The GitHub App manifest's required permissions (`src/github-app-manifest.cjs`) are `contents`,
  `members`, `metadata` and `pull_requests` read, and `issues` write. It cannot set a commit
  status.
- The webhook handles the pull request actions `opened`, `synchronize`, `reopened` and
  `ready_for_review`, not `edited`.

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
  writer: v0.9.0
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
exactly as `6529-writer judge prompt` assembles it.

The review record holds what a person needs to rebuild the prompt:

- the Writer tag and the head commit;
- each text's path and voice, and the text itself for `pr:title` and `pr:body`, which an edit can
  change without a new commit;
- the path and blob SHA of each source sent, and the SHA-256 of each media file sent.

With those, `6529-writer judge prompt` rebuilds the text part of the prompt
locally. The grade itself cannot be reproduced exactly: the record also names the model, its
version and settings, and keeps the model's original answer, but a model can answer the same
prompt differently.

## Finding the text

The pass reads the pull request's diff and keeps:

- Markdown files the config includes and does not freeze, with each file's voice;
- JSON files the config names under `json`, with the changed string fields and their voices;
- the pull request's title and description, each as one text with the ID `pr:title` or
  `pr:body`.

When the pull request changes a file under `sources` or `media`, the pass also keeps each text it
would send that file with: a text that names the file or sits beside it. It keeps the text even
when the text itself is unchanged, because a changed record can make an unchanged label untrue.

Each text has a stable ID: its path, or its path and JSON pointer, or one of the two IDs above. It
grades whole texts, not changed lines: a label is read as a label. The review lists only the texts
the pull request changed, and the texts whose sources or media it changed.

## Grading

- One call to the model per voice, with the texts of that voice and their sources.
- A text that describes artwork goes with its media: the images, or frames from a video, as image
  inputs. A description the media contradicts is untrue.
- The model answers in the form `judge/prompt.md` sets, ending with one JSON line:
  `{"grade": 6, "before_cap": 6, "passes": false, "texts": {...}, "untrue": [...]}`.
- The pass rejects an answer without that line, an answer whose `texts` does not grade every text
  it sent, by ID, and an answer whose grade differs from the lowest text grade. It retries once,
  then sets the status to `error`.

The model comes from the bot's central allow-list, like every other review kind. Before a
model is allowed for `language`, it is calibrated: `6529-writer judge score` on its answers to
`6529-writer judge calibration` passes at the pinned release. The bot records the calibration
result with the model ID and the release.

## The review comment

The comment is the judge's Markdown, with the bot's marker. It goes through `buildComment`, so its
marker carries the same metadata as every other kind, and the history reader finds it. The language kind adds three fields to that metadata:

```text
<!-- 6529-review-bot:{"version":1,"marker":"...","kind":"language","lane":"...","headSha":"<sha>",...,"writer":"v0.9.0","grade":6,"texts":["docs/a.md","pr:title"]} -->
## 6529bot Language review - <short sha>
...
```

It follows the review rules the Museum's judge uses today. It quotes each failing passage exactly,
and gives finished replacement text that keeps every fact and adds none, with a missing fact marked
`[fact: ...]`. A comment over 60,000 characters is split into parts. On a follow-up push the pass
re-grades every changed text; a text keeps no credit from an earlier pass. An earlier language
comment stays, marked outdated.

## The check

The pass sets a commit status on the head commit with the context `6529 Writer / language`. The
bot's GitHub App needs the `statuses: write` permission for it, added to the manifest and to
`REQUIRED_DEFAULT_PERMISSIONS`; each installation then accepts the new permission.

| Outcome | State | Description |
| --- | --- | --- |
| Every text 8 or above | success | "8/10: passes" |
| A text below 8 | failure | "6/10: fails (pass mark 8)" |
| An untrue statement | failure | "1/10: untrue statement (8 before the cap)" |
| A source or media file a text names is missing | error | "missing source: <path>" |
| Over the budget cap | error | "over the budget: not graded" |
| The pass did not run | error | the reason, in one line |

The status is for one snapshot: the head commit, with the title and description as they were
when the pass started. The pass makes one call per voice, so a snapshot has one validated answer
for each voice in it. The status is `success` only when every voice has its answer and every text
the pass found in the snapshot has a grade of 8 or above. A push sets
the status back to `pending` until the new grades are in. So does an edit of the title or
description, which keeps the same head commit; the webhook must start handling the `edited`
action for it.

Two passes can run on the same head commit when the title or description changes during a pass.
Before it posts the comment or sets the status, a pass reads the head commit, title and
description again. When any of them differs from its snapshot, it discards its answers and posts
nothing: the pass that started for the newer snapshot sets the status.

A repository makes the status required in its ruleset. A status of `error` blocks the merge like a
failure, so an outage of the model cannot let text through ungraded.

## Cost and admission

The pass uses the bot's existing budget caps and admission policy. When a pull request changes no
text the config includes and no file under `sources` or `media`, and its title and description
are graded already, the pass posts nothing. It sets the status to success with the description
"no text to grade". A draft pull request is graded only on a comment command, `/6529bot language`.

## What the bot does not do

The pass never edits the pull request, never applies a replacement and never approves. It grades;
the author applies the replacements, and the next push is graded again.
