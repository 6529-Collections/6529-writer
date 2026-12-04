# The language rubric

Rubric 1.0 is the one scale, from 1 to 10, on which the language judge grades a public text in a
6529 repository. A text passes at 8. It ships with 6529 Writer 0.10.2, and its scale, caps and pass
mark are unchanged since 6529 Writer 0.1.0. A person, an agent or a CI job runs the judge with the
prompt that `6529-writer judge prompt` builds.

The rubric began as the 6529 Network Museum's, written on 29 November 2026 against the collection
pages of MoMA, Tate and the Met, and used that day to grade more than forty pull requests. Rubric
1.0 keeps its scale, caps and string rules, and gives each voice its standard.

## The standard for each voice

| Voice | A 10 reads like |
| --- | --- |
| curatorial | A collection page at MoMA, Tate or the Met: the work first, facts in a fixed order, one claim from evidence |
| technical | Reference documentation readers bet production systems on: every command runs, every limit is stated |
| solidity | A specification and security note an auditor can check line by line against the contract |
| developer | A commit, comment or error the next maintainer can act on without asking anyone |
| interface | An interface where each string does one job in the fewest true words |
| editorial | A signed post or proposal a community can act on: the news first, the evidence for every claim, exact dates |

## The scale

Grade the text as a whole, the way an editor at that standard would, then apply the caps.

| Grade | Band | What it reads like |
| --- | --- | --- |
| 10 | Publishable as is | Could run unedited at the voice's standard. Every sentence carries a fact or a judgment the reader could not get from the metadata. |
| 9 | One light edit | A word or a comma to change. No pattern from the guide. |
| 8 | Pass | Plain, exact and specific. The subject comes first. At most one suspect pattern, used for a reason. No banned pattern and no machine text. |
| 7 | Competent, fails | Sound facts and a clear order, but one banned tell, or the process steps in front of the subject. |
| 6 | Report voice | Two or three tells. Abstract nouns where the facts should be. Sentences that summarize rather than show. |
| 5 | Generic | Could describe another work, project or product with the names changed. Lists of themes, unearned praise, a mission line. |
| 4 | Self-describing | The text talks about itself, the page or what it does not claim. Defensive qualifications ahead of the subject. Instructions to the reader that stand in for content. |
| 3 | Process on the page | Internal workflow, release state or record vocabulary in public prose. A reader needs the repository to follow it. |
| 2 | Raw fields | Internal status values, IDs as headings, field names, file names or JSON shown as text. |
| 1 | Broken | An untrue statement, a placeholder, an error or loading string shown as content, or an empty heading. |

## Caps

- An untrue statement caps the text at 1. Untrue means the record itself contradicts the claim
  (two pages disagree; a page disagrees with its evidence; a description disagrees with the media)
  or its cited source shows it false. A claim not yet checked is not untrue: mark it
  `[fact: verify ...]`, and the text does not pass until someone checks it.
- A placeholder, such as `[fact: ...]` or "TBD", left in a public text caps it at 1.
- A raw internal status or field name shown to a reader caps the text at 3.
- Machine or process text on a public page caps it at 5: internal statuses as sentences, release
  and system state, research metadata above the first paragraph, future-process notes, file names.
- A banned pattern caps the text at 7. The banned patterns are the strict and banned rules of the
  core guide, and these:
  - verbs of vague engagement;
  - speaking for the viewer;
  - contrast formulas;
  - throat-clearing;
  - triplets and noun piles;
  - hedge piles;
  - defensive or self-describing sentences;
  - pointer endings;
  - abstraction in place of looking;
  - slogans and mission lines;
  - unearned praise;
  - paired abstractions;
  - reveal punctuation;
  - metaphor filler;
  - announced structure;
  - slogan endings.

## Grading a change

- Grade every public text the change adds or edits; a heading, a title, a caption, alt text, a
  status word and a button are graded as hard as an essay.
- A change passes only if every text it touches grades 8 or above. The change's grade is the
  lowest text grade after caps, and the review gives the grade before the cap too: "1/10; 8 before
  the cap".
- Every text below 8 gets exact replacement text for every failing line, so the author only has
  to apply it. A list of patterns without replacements is not a review.
- A replacement keeps every fact and adds none. It may state a fact only if the record states it,
  in the same terms. Where a fact is needed that the record does not give, the replacement marks it
  `[fact: ...]` for the author to fill.
- Check each date, count, name and attribution in the text against its source, and each
  description of a work against the media. A text that passes on language and fails on a fact is
  a 1.
- Re-grade on every push. A text keeps no credit from an earlier pass.

## Rules for each kind of string

These come from the Museum's rubric and hold in every voice that has the string.

- Browser title: the item's name, then the site's: *Title, Artist · 6529 Network Museum*. No
  tagline and no ID.
- Meta description: one or two sentences, 110 to 160 characters, written for that page. What the
  thing is, who made it and when. No "Explore", no list of three, no site name tacked on.
- Page heading: the thing's name. No tagline.
- Section heading: a noun phrase that names what follows, in sentence case. No triplets, slogans
  or "Why it matters".
- Navigation and buttons: the destination or the action. Never "Explore", "Discover", "Learn
  more" or "Click here".
- Status words: the product's fixed set, never a sentence.
- Alt text depends on what the image is for. An artwork or a photograph: what a sighted visitor
  sees, in up to about 250 characters, starting with the kind of image, with no interpretation and
  no "image of". An image that is the only content of a link or a button: the action it takes. An
  image beside visible text in the same link or button, or one that only decorates: empty alt text
  (`alt=""`), which is correct, not missing.

## How to grade

1. Read the text aloud. Mark every sentence an editor at the voice's standard would cut or
   rewrite.
2. Check every fact against its source and every description against the media.
3. Check the text against the guide's patterns and caps.
4. Check its kind against the string rules: order, length, what it opens on, what it ends on.
5. Give the holistic grade, apply the caps, and write the replacement for every line below 8.
