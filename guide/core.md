# The core guide

These rules apply to every text in a repository that adopts 6529 Writer: READMEs, documentation,
code comments, error messages, commit messages, interface strings, posts, proposals, and the 6529
Network Museum's labels and essays. They hold for people and AI agents alike. A voice page, such as
[technical](voices/technical.md), adds the rules for one kind of text. Each pattern page explains
one fault and the question to ask about it, with examples where a sentence can show it.

Readers come to 6529 texts to check them: what a contract stores, what a signer is about to
approve, what a work shows, when a vote closes. A sentence that does not survive a reader who
checks it costs the project that reader's trust, whether a person or a model wrote it.

## What weighs most

Seven faults stop a text, whatever else it does well:

1. An untrue statement: a claim the record contradicts, or that its cited source shows false. The
   language judge, a language model that grades texts on [the rubric](../judge/rubric.md), caps
   the grade at 1 ([untrue](patterns/untrue.md)).
2. A claim nobody checked: a command never run, a flag nobody looked up in `--help`, a function
   nobody looked up in the code, a number nobody measured ([unchecked](patterns/unchecked.md),
   [unmeasured](patterns/unmeasured.md)).
3. A security, privacy or permanence claim without its limit
   ([security-claim](patterns/security-claim.md)).
4. A plan written as if it were built ([plan-as-built](patterns/plan-as-built.md)).
5. An internal ID, or a reference to a document the reader cannot open ([ids](patterns/ids.md)).
6. Talk about how the work was done: review rounds, scores, which reviewer or agent decided what
   ([process](patterns/process.md)). A text about a public decision, such as a vote, still names
   who decided.
7. An opening that describes the page instead of the subject, or a page that argues against other
   designs before it says what its own does ([opening](patterns/opening.md),
   [defensive-heading](patterns/defensive-heading.md)).

When 6529 gives the wording for a page or a screen, use it exactly as given.

## Claims a reader can check

### 1. Say only what is true, and check it against the source

Every fact in a text agrees with its record: the chain, the code, the accession file, the vote, the
media itself. When a text describes what a photograph, a video or a generative work shows, check it
against the work, not only against other texts about it. When you rewrite a passage, keep every
fact and add none: a replacement may state a fact only if its source states it, in the same terms.
Where a fact is missing, write `[fact: what is missing]` for the author to fill, and never publish
the placeholder.

A claim that is still unchecked is unfinished. The judge does not cap it as untrue, and the text
ships only after someone checks it.

### 2. Describe it as it is today

Write what the code does, or what the collection holds, now. When something changes, replace the
old sentence; do not add the new state under it. Something not built is named as not built, once,
where the reader needs to know. "Will" is for a fixed future event with a date, never for a
feature.

- Bad: "The package will be published to npm and used by 6529 Desktop."
- Good: "The package is not on npm. To use it, link a local clone."

### 3. Run it before you publish it

Run every command on the current build. Copy flags from `--help` or from the package file, and
quote output from a real run or from the string in the source. Every function, type, error, event,
file and environment variable you name exists in the source. Give the real reason for a design
choice, or none.

### 4. A security or permanence claim names the threat, the mechanism and the limit

Never write "secure", "safe", "private", "verified", "immutable", "permanent" or "guaranteed" on
their own, and never write "trustless", a [banned word](#banned-and-flagged-words). Say what an
attacker cannot do, what stops them, and what the mechanism does not cover, in the same paragraph.
List every known limit in SECURITY.md.

- Bad: "Verified content is authentic."
- Good: "A match shows that the fetched bytes hash to the digest the registry holds for that
  version. It does not show that what they say is true, and it trusts the RPC endpoint that
  returned the digest."

### 5. Numbers come from a run

Give the number with the conditions it came from: network, date, tool, what was measured. A gas
figure names the hardfork, the tool and what the transaction held. A number nobody measured is an
estimate; leave it out, or call it an estimate and say what it rests on. A percentage needs its
baseline; "twice as many" needs both counts.

### 6. Say what is not tested

A text that describes a feature also says how it was tested, or that it was not. A reader under no
obligation to trust the project needs to know which parts ran and which exist only as code.

## Words a reader knows

### 7. Name the thing, never its number

No decision numbers, ticket IDs, review-finding numbers or release-candidate tags used as names.
Say what the number stands for. A rule ID from a published specification, such as `PUB-3`, a
checker error code and a version tag a reader can check out are fine, in code font. A public
identifier a reader can look up, such as a Wikidata item, is fine with its name.

### 8. Use the glossary's words, one name per idea

A repository that adopts 6529 Writer keeps a glossary: one term for each idea, and the words it does
not use, with the reason. Use its terms. If the code and a page name one thing differently, say both
once, then keep to one.

Spell in American English, unless a voice page sets another spelling rule. Write dates as
"29 November 2026" in prose and "2026-11-29" in tables and logs. Write times in UTC. Write amounts
of ether with their unit: 0.06529 ETH.

### 9. No coined words, code names or bare acronyms

A term the project made up, that the reader cannot find in the glossary, is a coinage. Use plain
words, or add the term to the glossary first. Spell out an acronym the first time on a page,
unless every reader of the page knows it.

### 10. Plain words

Use the plain word. Never use the [banned words](#banned-and-flagged-words), and give each flagged
word a reason you can state. Filler that adds nothing goes too.

- Bad: "Utilize `setPublisher` in order to leverage a dedicated release key."
- Good: "Use `setPublisher` to authorize a key that publishes releases."

## Sentences

### 11. One idea per sentence

Check every sentence over 25 words, and split any over 35 that is not a list. No more than two
semicolons in a sentence, and no parentheses inside parentheses. Steps are a numbered list.

A clause hung on the end to sound thoughtful (", ensuring every record is checked") goes: say it as
its own sentence, or cut it. A sentence that announces the section goes: the heading already says
it. Let the sense set the length of each sentence. A page where every sentence has 15 words reads
like a machine, and so does a page that alternates short and long by rule.

### 12. Cut facts, keep the small words

When a text runs long, take out the facts this reader does not need. Do not squeeze every fact
into fewer words. Dropped articles, stacked nouns and chains of clauses are the sign of
squeezing.

- Bad: "Member-probe fallback JCS digest match path."
- Good: "When the whole file does not match, the package tries each top-level member of the JSON
  object."

### 13. Name the actor

Name who does what. Current behavior takes the present tense: "the registry reverts", "the Safe
signs". A dated act takes the past, as in this invented example: "the 6529 Network voted on
3 May 2026". A passive is fine when the actor is unknown or does not matter; it is a fault when it
hides who decided. Use "we" only for 6529 as an organization. The voice pages say whether to
address the reader as "you".

- Bad: "Mismatches are reported." Who reports them?
- Good: "`verifyBytes` returns `digestMatch: false` and the digest it computed."

### 14. No rhythm tricks

No "X, not Y", "not X but Y", "not just X, but Y" or "less X than Y" contrasts for rhythm; say
what the thing is. A real correction stays: "Signing in does not transfer the token." No mirrored
pairs whose job is cadence ("the specification says what; this page says why"). No lists of three
for the sound of three: list as many items as there are. No colon fragments ("The result:"), no
rhetorical questions, no reveal after a dash or an ellipsis. No em dashes, exclamation marks or
emoji: these three are house style, like American spelling, and they hold even where a person
would use them well.

Cut filler that sounds precise: "rule by rule", "end to end", "at a glance", "in one place", "in
detail". Keep such a phrase only when it says something the sentence otherwise lacks.

### 15. Numbers over adjectives

Give the number, the size or the limit: "labels of up to 128 bytes", never "short labels". For an
invented vote, write "the vote closes at 18:00 UTC on 4 December 2026", never "the vote closes
soon".

## Structure

### 16. Headings, bold and tables

Headings name a task or a thing, in sentence case. Bold marks the one thing a skimming reader must
not miss; it is not a lead-in for every bullet. A table cell holds a value or a short phrase, at
most 40 words; a longer cell becomes prose under the table. Use a table when its rows share fields a
reader compares.

### 17. No summary, conclusion or repeated FAQ

Put each answer where the reader needs it, and end when the content ends. A closing section that
repeats the page goes, and so does a TL;DR at the top that the page then repeats. A list of
questions is fine when each answer adds something the page does not say elsewhere.

### 18. One page, one job

A page is a tutorial, a how-to, a reference or an explanation; a Museum text is a label, an entry,
an essay or a record. Each fact has one owner page, and other pages link to it.

### 19. Present, then compare

Say what the design gives its users and how each choice delivers it. Comparisons with other
systems go last, briefly, without arguing, and never in a README. A rejected alternative may be
named in one clause where it explains a choice: "There is no proxy, so the code you check is the
code that runs."

### 20. Do not answer objections nobody raised

Do not guess what the reader thinks ("a reviewer is likely to ask", "you might wonder"), and do not
reassure. State each limit plainly, once, where it belongs. Give a project's status, such as whether
it is audited or deployed, in one line ([disclaimer-pile](patterns/disclaimer-pile.md)).

### 21. No navigation prose

A page does not describe itself ("this page", "this section", "below you find") and does not open
or close by pointing at other pages. Link inline, where the reader needs the fact; an index page
does navigation.

## Patterns common in machine-written text

Text written without attention, by a person or a model, puts stock words and sentence shapes where a
fact should be. Studies of large corpora measure how far some of those words have spread. Kobak and
colleagues study the excess vocabulary in more than 15 million PubMed abstracts. They estimate that
at least 13.5% of those from 2024 were processed with a language model ([arXiv
preprint](https://arxiv.org/abs/2406.07016), published in Science Advances in 2025). Juzek and Ward
find 21 words whose rise in scientific abstracts is likely the result of such use ([COLING
2025](https://aclanthology.org/2025.coling-main.426/)). Those studies describe populations. One word
in one text says nothing about who wrote it, and a precise "intricate" in a description of a drawing
can be right. The rules here are about what the reader loses, and the pattern pages say when a
sentence that matches is right.

| Pattern | Looks like | Write instead | Page |
| --- | --- | --- | --- |
| Puffery | robust, seamless, production-ready, world-class | The number, the test or the limit | [banned](patterns/banned.md) |
| Unearned praise | seminal, iconic, pioneering, striking, remarkable | The evidence for the judgment | [praise](patterns/praise.md) |
| Inflated importance | "plays a crucial role", "a testament to", "the central idea" | What it does, compared with what | [overclaim](patterns/overclaim.md) |
| Vague engagement | explores, engages with, interrogates, speaks to | The operation: cuts, repeats, samples, burns | [vague-verb](patterns/vague-verb.md) |
| Stock phrases | "at the intersection of", "in dialogue with", "the NFT space" | The literal noun and the specific claim | [cliche](patterns/cliche.md) |
| Signposting | "Let's explore", "In this guide we'll", "In what follows" | Start with the content | [signpost](patterns/signpost.md) |
| Page description | "This page gives the reasons for..." as the first sentence | A fact about the subject | [opening](patterns/opening.md) |
| Defensive structure | "Alternatives" or "Why not X" as an early heading | What the design gives, then a short comparison last | [defensive-heading](patterns/defensive-heading.md) |
| Mind-reading | "a reviewer is likely to ask", "you might wonder" | The fact the question was about | [mind-reading](patterns/mind-reading.md) |
| Speaking for the viewer | "invites us to reflect", "rewards close looking" | What the work does | [viewer](patterns/viewer.md) |
| Trailing clause | ", ensuring X", ", highlighting Y" | A second sentence, or nothing | [trailing](patterns/trailing.md) |
| Contrast for rhythm | "not just X, but Y", "It is not X. It is Y." | Say what it is | [contrast](patterns/contrast.md) |
| Triplets | three adjectives, three clauses, three links | As many items as there are | [triplet](patterns/triplet.md) |
| Hedge stacking | "may perhaps", "could potentially" | One exact state of the uncertainty | [hedge-pile](patterns/hedge-pile.md) |
| Unnamed authorities | "critics agree", "is widely regarded as" | The person, the publication, the date | [vague-attribution](patterns/vague-attribution.md) |
| Future as fact | "will support", "is designed to", "aims to" | What it does today, or "not built" | [plan-as-built](patterns/plan-as-built.md) |
| Slogans | "Nobody grants access." at the head of paragraph after paragraph | The fact the paragraph is about | [slogan-opener](patterns/slogan-opener.md) |
| Slogan ending | a last line about the future or the mission | The work, the open problem, the decision | [slogan-ending](patterns/slogan-ending.md) |
| Caveat opening | a first paragraph spent on limits | The claim first, the limits in their place | [opening-caveat](patterns/opening-caveat.md) |
| Disclaimer pile | "pre-audit", "not on mainnet" and "do not rely" in one paragraph | One status line | [disclaimer-pile](patterns/disclaimer-pile.md) |
| Saying what it does not claim | "without claiming", "does not infer" | What is known | [non-claim](patterns/non-claim.md) |
| Chat residue | "Certainly! Here's", "Let me know if", `[fact: ...]`, `turn0search3` | The finished text alone | [residue](patterns/residue.md) |
| Process talk | review rounds, scores, "built by agents" | Nothing, or a changelog entry | [process](patterns/process.md) |
| Invented detail | functions, quotes, exhibitions or dates the source does not have | Only what the source or a real run shows | [invented-detail](patterns/invented-detail.md) |
| Unmeasured numbers | round figures with no conditions, "up to 10x cheaper" | A measured number with its conditions | [unmeasured](patterns/unmeasured.md) |
| Record vocabulary | `selected_unminted`, "projection", file names on a visitor page | The visitor's word, or the Record section | [record-vocabulary](patterns/record-vocabulary.md) |
| Document furniture | a heading per paragraph, bold lead-ins, a recap | Headings that name a thing; end when done | [structure](patterns/structure.md) |

## Banned and flagged words

These words and phrases are banned in every voice:

- hype: seamless, robust, cutting-edge, state-of-the-art, game-changer, effortless,
  groundbreaking, world-class, best-in-class, next-generation, blazing fast, unparalleled,
  vibrant, boasts;
- inflated verbs: delve, leverage, supercharge, empower, streamline, revolutionize, utilize;
- claims of safety or readiness: production-ready, battle-tested, enterprise-grade,
  military-grade, bulletproof, unhackable, trustless;
- figures of speech: "tapestry of", testament to, journey;
- throat-clearing: "it's important to note", "it's worth noting", "please note", "in today's",
  "whether you're", "let's dive", "deep dive";
- stock phrases: "unlock the", "elevate your", "navigate the", "plays a crucial role", "a wide
  range of", "ever-evolving", "under the hood", "out of the box";
- sign-offs: "in summary", "in conclusion", "key takeaways", "I hope this helps", "happy coding".

These words are flagged, and each one needs a reason:

- inflation: comprehensive, crucial, pivotal, essential, vital, significant, powerful, numerous,
  various;
- formal verbs: ensure, facilitate, enhance, foster, showcase, underscore, highlight, serves as,
  acts as, allows you to, aims to, is designed to;
- connectives: additionally, furthermore, moreover, notably, in order to, via, rather than, e.g.,
  i.e., etc.;
- intensifiers and ease: simply, just, easy, easily, quick, obviously, of course, very, really,
  truly, highly, extremely, basically, actually;
- qualities nobody measured: flexible, intuitive, lightweight, scalable, secure, safe, private,
  isolated;
- hedges and promises: may, might, could, should, generally, typically, will.

A word inside a name, an identifier in code, a quoted label, a cited title or a technical term is
fine. That covers "Safe" for the multisig wallet, "private" in "private key" or "private
vulnerability reporting", "may" that means "is allowed to", and a work titled *Journey*.

## What to keep

The rules target what a reader loses, so a pattern page names a case to keep where one comes up.
These cases come up most often:

- A quotation keeps its own words and punctuation.
- A title keeps its own spelling.
- Code and commands stay literal.
- A passive stays when the actor is unknown.
- A hedge stays when the uncertainty is real and stated once.
- Three items stay when there are three.
- A repeated term stays when it names the same thing, because a synonym would suggest a second
  thing.

## Where the rules are enforced

The checker, `6529-writer check`, finds the patterns a regular expression can find. Its strict
rules fail a continuous integration run when they hit a changed line, and its flagged rules print
a hit for a person to read. To keep a line a rule hits, say why in an HTML comment on the line or
just before the block:

```markdown
<!-- writing: allow defensive-heading: the page exists to compare the two designs -->
```

An opt-out says why the rule is wrong for that line. Do not opt out of a rule to avoid the work of
fixing the line.

The checker cannot tell whether a sentence is true, whether a claim overstates, or whether a label
reads like a museum's. The [language judge](../judge/README.md) grades those on a scale of 1 to 10,
and a text passes at 8. `6529-writer judge prompt` builds the grading prompt, and a person, an agent
or a CI job sends it to a model.
