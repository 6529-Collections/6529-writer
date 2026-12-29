# Proposal: language review in the 6529 review bot

The 6529 review bot, `6529-Collections/6529-reviewbot`, posts reviews on pull requests as 6529bot. A
new review kind, `language`, would have the bot grade the language of a pull request with 6529
Writer's language judge. The judge is a language model given 6529 Writer's rubric and grading
prompt. It grades each text from 1 to 10, passes it at 8 and caps it at 1 for an untrue statement
([the judge](../judge/README.md)). The bot has had a `language` kind since 4 December 2026, from its
pull request 436. It posts its review as a comment and sets no commit status, and no repository has
turned it on yet. The bot's own documentation describes the kind as built, which differs from this
proposal in places.

These facts about the bot hold at its commit `2df909c317`, of 6 November 2026:

- The review kinds are the `REVIEW_KINDS` list in `src/github-webhook.cjs`. It has no language
  kind.
- A repository opts in through `.github/6529bot.yml`, which the bot reads from the pull request's
  base ref. Its `reviewKinds` key holds three lists. `allowed` names the kinds the repository
  allows. `initial` names the kinds the bot runs when a pull request is opened, reopened or marked
  ready for review, and `followup` the kinds it runs when a push updates the branch.
  `src/repository-config.cjs` accepts only kinds in `REVIEW_KINDS` there, and a file without the key
  allows all of them. The same module rejects a top-level key it does not know.
- `buildComment` in `src/review-bot.cjs` writes each review comment, opening with a
  `<!-- 6529-review-bot:{...} -->` marker whose JSON holds `version`, `marker`, `kind`, `lane`,
  `provider`, `model`, `headSha`, `repo`, `pr` and the change's size. `extractReviewHistory` reads
  those markers back, from trusted authors only, to find earlier reviews.
- `REQUIRED_DEFAULT_PERMISSIONS` in `src/github-app-manifest.cjs` gives the bot's GitHub App read
  access to `contents`, `members`, `metadata` and `pull_requests`, and write access to `issues`.
  The App cannot set a commit status.
- The webhook handles the pull request actions `opened`, `synchronize`, `reopened` and
  `ready_for_review`. It does not handle `edited`.
- The admission policy decides whether an event starts a review. In a public repository, only a
  trusted actor's event starts one: a member of the organization, a member of a trusted
  organization or team, or a person with write permission or more. The bot skips automatic
  events on a draft pull request; a trusted comment command such as `/6529bot review general`
  can still start a review of a draft.
- The bot's operator runs its central App and maintains its central config: the settings every
  repository shares, including the models the bot is allowed to call and its budget caps. A
  repository's config can narrow that policy, and cannot add a model or raise a cap.

## What a language pass does

A language pass, or pass, is one run of the `language` kind on a pull request in a repository that
opts in. A pass:

1. loads the rubric, the grading prompt, the core guide, the voice pages and the calibration set
   from 6529 Writer at the release the repository pins;
2. finds the texts to grade, with each text's voice;
3. has the judge grade each text;
4. posts a review with the grade, the merge status and an exact replacement for every line that
   fails;
5. sets a commit status: success when every text has 8 or above, failure when one is below 8.

## Opting in

The proposal adds `language` to `REVIEW_KINDS`, and a top-level `language` key to the keys
`src/repository-config.cjs` accepts. A repository then turns the kind on and pins the 6529 Writer
release in its `.github/6529bot.yml`. A file that sets `reviewKinds.allowed` lists `language`
there as well.

```yaml
reviewKinds:
  initial: [general, language]
  followup: [followup, language]

language:
  writer: v0.10.2
  config: .6529-writer.json
  sources:
    - records/**/*.json
  media: records/**/media/**
```

In this example, the repository adds `language` to its `initial` and `followup` lists. The proposal
adds four keys under `language`: `writer`, `config`, `sources` and `media`. `writer` is a 6529
Writer release tag. `config` is the repository's 6529 Writer config, which already maps paths and
JSON fields to voices. `sources` are the records the text must agree with. A text names a source
when it links to the file or gives its path, and with each text it grades, the pass sends the
sources that text names. `media` is where the works the texts describe live. The proposal sets no
rule for a source or media file that no text names.

## Loading the judge at a pinned release

The pass fetches these files from `6529-Collections/6529-writer` at the pinned tag, through
GitHub's contents API, and caches them by tag:

- `judge/prompt.md`, `judge/rubric.md`
- `guide/core.md`
- `guide/voices/developer.md` on every pass: the title and description are in the developer voice,
  and `6529-writer judge prompt` puts the developer page before the solidity page in a prompt for
  the solidity voice
- `guide/voices/<voice>.md` for each other voice in play
- `judge/calibration/passages.jsonl`

The bot's operator approves each release for use and records the release's commit in the central
config. The pass checks the tag against that commit, and refuses a tag whose commit differs. It
builds the prompt from those files as `6529-writer judge prompt` builds it.

For each pass, the bot keeps a review record: what a person needs to rebuild the prompt, and what
the model answered. Where the bot stores it is not settled. The record holds:

- the 6529 Writer tag and the head commit;
- each text's path and voice, and the full text of the pull request's title and description,
  which an edit can change without a new commit;
- the path and blob SHA of each source sent, and the SHA-256 of each media file sent;
- the model, its version and settings, and the model's original answer.

With those, a person rebuilds the text part of the prompt locally with `6529-writer judge prompt`.
The grade itself cannot be reproduced exactly, because a model can answer the same prompt
differently.

## Finding the text

The pass reads the pull request's diff and keeps:

- Markdown files the config includes, with each file's voice, except the pages it lists under
  `frozen` and so leaves unchecked;
- JSON files the config names under `json`, with the changed string fields and their voices;
- the pull request's title and description, each as one text with the ID `pr:title` or
  `pr:body`, in the developer voice, whose page covers commit messages and pull request
  descriptions.

When the pull request changes a file under `sources` or `media`, the pass also keeps every text that
names the file. It keeps such a text even when the text itself is unchanged, because a changed
record can make an unchanged label untrue.

Each text has a stable ID: its path, its path and JSON pointer, `pr:title` or `pr:body`. The pass
grades each text whole, unchanged lines included. It sends the model every text it keeps, and the
model's answer grades each one.

## Grading

- The pass makes one call to the model per voice, with the texts of that voice and their sources.
- It sends a text that describes a work with its media as image inputs: the images, or frames from a
  video. The proposal leaves the number of frames to the operator's central config. A description
  the media contradicts is untrue.
- The model answers in the form `judge/prompt.md` sets, ending with one JSON line:
  `{"grade": 6, "before_cap": 6, "passes": false, "texts": {...}, "untrue": [...]}`.
- The pass rejects an answer without that line, an answer whose `texts` does not grade every text
  it sent, by ID, and an answer whose grade differs from the lowest text grade. It retries once,
  then sets the status to `error`.

The model comes from the central config's allowed models, as for every other review kind. Before the
bot's operator allows a model for `language` at a 6529 Writer release, the operator checks it in all
six voices. The operator runs `6529-writer judge calibration` from that release, with no `--voice`,
and sends the prompt it prints to the model. The operator then runs `6529-writer judge score` on the
model's answers, and allows the model only when the command prints `calibrated` and exits with
status 0. The bot records the calibration result with the model ID and the release.

## The review comment

The comment is the bot's marker and heading, then the judge's Markdown answer for each voice the
pass graded. It goes through `buildComment`, so its marker carries the same metadata as every other
kind, and `extractReviewHistory` finds it. The language kind adds three fields to that metadata,
`writer`, `grade` and `texts`:

```text
<!-- 6529-review-bot:{"version":1,"marker":"...","kind":"language","lane":"...","headSha":"<sha>",...,"writer":"v0.10.2","grade":6,"texts":["docs/a.md","pr:title"]} -->
## 6529bot Language review - <short sha>
...
```

The comment follows the review rules in `judge/prompt.md`. For every line that fails, it quotes
the line exactly and gives finished replacement text that keeps every fact and adds none, with
each missing fact marked `[fact: ...]`. The pass splits a comment over 60,000 characters into
parts.

On a follow-up push the pass grades every text it finds again, the title and description
included, because [the rubric](../judge/rubric.md#grading-a-change) gives a text no credit from an
earlier pass. The pass leaves an earlier language comment in place and marks it outdated.

## The commit status

The pass sets a commit status on the head commit with the context `6529 Writer / language`. The
bot's GitHub App needs the `statuses: write` permission for it. The proposal adds that permission
to the App's manifest template, `templates/github-app-manifest.example.json`, and to
`REQUIRED_DEFAULT_PERMISSIONS` in `src/github-app-manifest.cjs`. An owner of each account that
installed the App then approves the new permission. Until that owner approves it, the App keeps
its current permissions on that account, and the pass cannot set the status there.

| Outcome | State | Description |
| --- | --- | --- |
| Every text 8 or above | success | "8/10: passes" |
| A text below 8 | failure | "6/10: fails (pass mark 8)" |
| An untrue statement | failure | "1/10: untrue statement (8 before the cap)" |
| A source or media file a text names is missing | error | "missing source: <path>" |
| Over the budget cap | error | "over the budget: not graded" |
| The pass did not run | error | the reason, in one line |

The status is for one snapshot: the head commit, with the title and description as they were when
the pass started. The pass makes one call per voice, so a snapshot has one validated answer for each
voice in it. Runs of one model grade an unchanged text differently, so a text near 8 can pass one
run and fail the next. [The release steps](releasing.md#steps) take the median of three runs for
that reason. The proposal keeps the bot at one run per voice. The status is `success` only when
every voice has its answer and every text the pass found in the snapshot has a grade of 8 or above.
After a push, the bot sets `pending` on the new head commit until the new grades are in. An edit of
the title or description keeps the same head commit, and the bot sets that commit's status back to
`pending`. For that, the proposal has the webhook handle the `edited` action as well.

Two passes can run on the same head commit when the title or description changes during a pass.
Before it posts the comment or sets the status, a pass reads the head commit, title and description
again. When any of them differs from its snapshot, it discards its answers and posts nothing: the
pass that started for the newer snapshot sets the status. GitHub's status API has no
compare-and-set, so an edit can still land between that read and the write. After it writes
`success`, a pass therefore reads the title and description once more. When they changed, it sets
`pending` and starts a new pass for the current snapshot.

From an edit of the title or description until the bot sets `pending`, the earlier `success` stands,
and a merge in that time uses grades for the earlier text. The same holds for an edit that lands
after a pass reads the title and description and before it writes `success`. The proposal does not
close these two windows. GitHub's rule that dismisses stale approvals reacts to new commits, and an
edit of the title or description is not one. A repository can narrow the windows by having the
approving reviewer check that the title and description have not changed since the last pass. That
check does not close them: an edit after the approval keeps the approval, and the earlier `success`
stands until the bot sets `pending`.

A repository makes the status required in its ruleset. A status of `error` blocks the merge like a
failure, so an outage of the model cannot let text through ungraded. An actor on the ruleset's
bypass list can still merge without the status. With that list empty, the rule applies to
administrators too. A person who can edit the ruleset can still change the list.

## Cost and admission

The pass uses the bot's existing budget caps and admission policy. A pull request that changes no
text the config includes and no file under `sources` or `media` still has its title and description
to grade. Every pass therefore makes at least one call to the model, in the developer voice. The
pass grades a draft pull request only when a trusted actor posts `/6529bot review language`.

## Edits and approvals

The pass never edits the pull request, applies a replacement or approves the pull request. The
author applies each replacement, and the pass grades the next push.
