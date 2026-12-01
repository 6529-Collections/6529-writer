# Interface

Strings in an app are read in passing, often once, by someone in the middle of a task. They are
buttons, headings, statuses, errors, empty states, alt text, page titles and meta descriptions. Each
kind of string has its own rules, and the [language judge](../../judge/README.md) grades each string
as hard as an essay. The core guide holds where it fits a string; the sentence-length and paragraph
rules do not apply to a two-word label.

## Match the words to the layer

A screen has up to three layers, and each has its own words.

1. Outcome: titles, body text, buttons, badges and status. Plain words, the reader's outcome
   first: what happens, who is affected, what to do next. No mechanism words such as "calldata",
   "nonce", "payload", "deterministic" or "canonical".
2. Mechanism: hints, disclosures and the details behind a summary. They may name the check, in a
   sentence a careful non-engineer can follow.
3. Bytes: expert disclosures, exports and verification data. They show hashes, selectors and ISO
   timestamps at full precision, and nothing in them is simplified or translated.

## Say it once

A screen carries at most one reassurance, and only one that gives the user a fact: "Your chats stay
on this device." For interface strings this narrows the core guide's "do not reassure". A subtitle
adds information or goes. Under the heading "Safety checks", the subtitle "Automatic safety checks
confirm the transfer is safe" repeats the heading and adds nothing. An empty state is one sentence
about what to do.

## Buttons and links name the action or the destination

"Review transfer", "Send to Safe", "All works", "Read the essay", "Propose a correction". Never
"Learn more", "Explore", "Discover", "Dive in" or "Click here". A button that starts something
paid or irreversible names the commitment: "Pay 0.06529 ETH", not "Continue".

## Status words come from a fixed set

Each product defines its status words and uses nothing else, never a sentence in their place. A
status reflects what the system knows: "Submitted" until the chain confirms, then "Confirmed".
A success message never runs ahead of the state.

## Errors say what failed and how to recover

The GOV.UK Design System's
[guidance on error messages](https://design-system.service.gov.uk/components/error-message/) says
to explain what went wrong and how to fix it. Say what failed, what was kept, and what the reader
can do now. "Oops! Something went wrong." gives them nothing.

## Warnings have a severity

A notice informs and needs no alarm. A caution names the risk and the check to make. A stop is
reserved for a real failure or loss. A disabled button is a notice ("Available after you review
the transfer"), never a red alert.

## Formatting

- Sentence case for titles, buttons and badges; product names keep their own casing.
- Numbers in the reader's terms: "1 more signature needed", with the exact ratio beside it if it
  matters.
- Addresses and hashes shortened in the outcome layer, with the full value one click away.
- No exclamation marks, no emoji. Danger is stated calmly and specifically.
- One string per sentence in a translation catalog. Never split a sentence across keys to insert
  emphasis; word order does not survive translation.

## Alt text, titles and descriptions

Alt text depends on what the image is for. The W3C's
[tutorial on informative images](https://www.w3.org/WAI/tutorials/images/informative/) says the
text alternative of such an image conveys "the meaning or content that is displayed visually".

- An artwork or a photograph: what a sighted visitor sees, in one or two sentences of up to about
  250 characters, starting with the kind of image ("Photograph of", "Generative drawing of").
- An image that is the only content of a link or a button: the action it takes, the same words
  as the control would use ("Open the transfer").
- An image beside visible text in the same link or button: empty alt text (`alt=""`), so a screen
  reader does not read the label twice.
- An image that only decorates: empty alt text (`alt=""`), so a screen reader skips it.

A browser title is the item's name and the site's. A meta description is one or two sentences,
110 to 160 characters, written for that page.

## Before you add a string

1. Would a careful first-time user know what to do after reading it?
2. Does it say anything its heading did not already say?
3. Could it appear in a screenshot of the product without embarrassment?
4. Is every technical word in it doing work a plain word could not?
