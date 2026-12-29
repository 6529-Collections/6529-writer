# SPDX-License-Identifier: Apache-2.0
"""The rules. Each rule has a pattern page in guide/patterns/ that gives its status, the voices it
runs in and the question a finding asks; this module holds only how each rule finds its hits.

Word rules read every paragraph, list item, table row and footnote. They skip code, link targets,
HTML comments and text inside double quotes, so a page can quote a fault, a label or a source.
In the curatorial and editorial voices they also skip italic spans of up to 1,000 characters,
which hold titles, and block quotes, which hold other people's words.

Page rules read the page's structure: its opening, its headings, how its paragraphs begin and end.
They skip block quotes and footnotes too, and in the curatorial and editorial voices italic titles.
"""

from __future__ import annotations

import math
import re
from typing import Callable

from .markdown import (
    ANY_LINK, CODE_SPAN, COMMENT, IMAGE, LINK, LIST_ITEM, MD_LINK, Block, heading_text, items, joined,
    prose, sentences, strip_titles, unquoted,
)

I = re.IGNORECASE
Hit = dict
# Emoji, regional-indicator pairs (flags) and keycap sequences. The commit-message check uses it too.
EMOJI_CHAR = "[\U0001F300-\U0001FAFF☀-➿⭐⬆✅❌]"
EMOJI = re.compile(EMOJI_CHAR + "|[\U0001F1E6-\U0001F1FF]{2}|[0-9#*]️?⃣")
# The words with which a sentence names its own point before a colon: "The result is ...:".
REVEAL_POINT = (
    r"(?:result|ask|answer|point|lesson|differences?|distinctions?|question|reason|truth|key|catch|twist|irony|"
    r"paradox|upshot|effect|contribution|responsibility|development|implication|consequence|matters|takeaway|"
    r"verdict|conclusion|finding)")

# ---------------------------------------------------------------------------------------------
# Word rules: (rule, pattern). Several entries may share a rule.

WORD_RULES: list[tuple[str, re.Pattern[str]]] = [
    ("banned", re.compile(
        r"\b(delv\w*|leverag\w*|seamless\w*(?!\s+(?:backdrops?|paper|backgrounds?|rolls?|sweeps?)\b)|robust\w*|cutting-edge|state-of-the-art|game-?chang\w*|"
        r"effortless\w*|supercharg\w*|empower\w*|streamlin\w*|revolutioni[sz]\w*|tapestry of|rich tapestry|testament to|"
        r"boasts?|vibrant|groundbreaking|world-class|best-in-class|next-generation|blazing\w* fast|"
        r"unparalleled|utili[sz]\w*|unlock(s|ing)? the|elevat(e|es|ing) (your|the)|journey|"
        r"production-ready|battle-tested|enterprise-grade|military-grade|bulletproof|unhackable|trustless)\b", I)),
    ("banned", re.compile(
        r"\b(it.?s (important|worth) (to note|noting)|please note|in today.?s|whether you.?re|navigat\w+ the|"
        r"let.s dive|deep dive|in (summary|conclusion)|key takeaways?|plays? an? (crucial|key|pivotal|vital) role|"
        r"a (wide|diverse) (range|array) of|ever-evolving|under the hood|out of the box|i hope this helps|"
        r"happy coding)\b", I)),
    ("flagged", re.compile(
        r"\b(comprehensive|crucial|pivotal|essential|vital|ensur(e|es|ed|ing)|facilitat\w+|enhanc\w+|"
        r"foster\w*|showcas\w+|underscor\w+|highlight(s|ing)?|additionally|furthermore|moreover|notably|"
        r"significant(ly)?|various|numerous|simply|just|easy|easily|quick(ly)?|obviously|of course|very|"
        r"really|truly|highly|extremely|basically|actually|powerful|flexible|intuitive|lightweight|"
        r"scalable|secure(ly)?|safe(ly)?|(?<!-)private(?! keys?\b)|isolated|in order to|via|serves as|acts as|"
        r"allows you to|rather than)\b|\b(e\.g\.|i\.e\.|etc\.)", I)),
    ("hedge", re.compile(
        r"\b(may|might|could|should|generally|typically|will|aims? to|is designed to)\b", I)),
    ("ids", re.compile(
        # The specification's own rule IDs, such as PUB-3, are fine: every reader can open them.
        r"\b(D[0-9]{2,3}|P[0-9]{1,3}|Q[0-9]{1,2}|(DEV|BUG)-[0-9]{1,3})\b|§ ?[0-9]+(\.[0-9]+)*|\brc\.[0-9]+\b|"
        r"\bhooks? [0-9]+\b")),
    ("process", re.compile(
        r"\b(lanes?|judges?|review rounds?|adversarial review|fresh review(er)?s?|coordinator|worktrees?|"
        # "The owner" is often a role (a contract's owner); only the decision phrases are process talk.
        r"milestones?|integration agent|subagents?)\b|\bthe owner (decided|chose|asked|wants)\b|"
        r"\bowner.?s (notes?|steer|decisions?|direction|go)\b|\bbuilt by (AI )?agents\b|"
        r"\b(we|I) (verified|tested|decided)\b|\b[0-9][0-9,]* (tests|vectors|checks) (pass|passed)\b|"
        r"\bscored? [0-9]+(\.[0-9])? (out )?of 10\b", I)),
    ("signpost", re.compile(
        r"\bthis (section|page|document|guide|chapter) (explains|describes|covers|shows|outlines|walks)\b|"
        r"\blet.s (look|explore|see|walk|take a look|break)\b|"
        r"\bin this (section|guide|page|document),? (we|you)\b|\bin what follows\b|\bwe (now )?turn to\b", I)),
    ("trailing", re.compile(
        r", (ensuring|making (it|them|this)|allowing|enabling|highlighting|underscoring|showcasing|"
        r"reflecting|fostering|paving the way)\b", I)),
    ("contrast", re.compile(
        r"\bnot (just|only|merely) |\bit.?s not [^.]{1,40}, it.?s|"
        # "X, not Y": the correction that follows a claim, to the end of its clause or of the text,
        # whatever mark closes it: "Use the receipt, not the box!". "Not least" and "not yet" are
        # not corrections.
        r", not (?!least\b|yet\b|only\b|just\b|merely\b|to be confused\b)[^.;:!?,]{1,60}(?:[.;:,!?]|\s*$)|"
        r"\bnot [^.,;:]{1,40},? but\b|\bneither\b[^.;:]{1,80}\bnor\b|\bwithout implying\b|"
        r", but (it|they|this|that|these|those) (do|does|did|is|are|was|were|can|could)(n.t| not)\b|"
        r"\b(is|was|are|were) not [^.;:]{1,60}\. (it|this|they|that|the work) (is|was|are|were)\b|"
        r"\b(was|were) never [^.;:]{1,60}\. (it|this|they|that|the work) (was|were)\b|"
        r"\bless [^.,;:]{1,30} than\b|\brather than\b|\bas much as (it|they|she|he) \w+", I)),
    ("nested", re.compile(r"\([^()]*\([^()]*\)[^()]*\)")),
    ("semicolons", re.compile(r"(?<![^;.!?])([^;.!?]*;){3,}")),
    # A reference and a separator anywhere inside one pair of brackets: "(D61, §3.2)", "(shelf 3, §4)".
    ("refs", re.compile(r"\((?=[^()]*(§|\bD[0-9]{2,3}\b|\bP[0-9]{1,3}\b))(?=[^()]*[,;])[^()]*\)")),
    ("emdash", re.compile("—")),
    # After a letter or a digit, not an underscore ("the prefix _!"), and before a space, a closing
    # mark, an emoji ("Saved!" and a smile) or the end.
    ("exclaim", re.compile(r"[^\W_]!+(?=[\s*_)\"”’\]]|$|" + EMOJI_CHAR + "|[\U0001F1E6-\U0001F1FF])")),
    ("emoji", EMOJI),
    ("hedge-pile", re.compile(
        r"\b(may|might|could|can) (perhaps|possibly|potentially|arguably|conceivably)\b|"
        r"\b(perhaps|possibly|potentially|arguably) (may|might|could|suggest\w*|indicat\w*)\b|"
        r"\b(seems?|appears?) to (suggest|indicate|imply)\b|\bcan (arguably )?be (read|seen|understood) as (perhaps|possibly)\b|"
        r"\bit (is|may be) (possible|plausible) that [^.]{0,60}\b(may|might|could)\b", I)),
    ("overclaim", re.compile(
        r"\bthe (central|key|core|real|true|whole) (idea|point|insight|lesson|achievement|innovation)\b|"
        r"\bthe key to\b|\bthe (only|single|one) way\b|\bworth as much as\b|\bthe (single )?most important\b|"
        r"\bthe first (ever )?to\b|\bthe definitive\b|\bunprecedented\b|\bnever before\b|\bbeyond (any|all) doubt\b|"
        r"\bproves? (that|beyond)\b", I)),
    ("viewer", re.compile(
        r"\b(you|your|yours|yourself)\b|\b(invites?|asks?|encourages?|allows?|lets|leaves|challenges?|"
        r"forces?|compels?) (the |its )?(viewers?|visitors?|readers?|audiences?|us)\b|"
        r"\brewards? (close |careful |patient )?(looking|attention|viewing)\b", I)),
    ("vague-verb", re.compile(
        r"\b(explor(e|es|ed|ing)|engag(e|es|ed|ing) with|interrogat(e|es|ed|ing)|reflect(s|ed|ing)? on|"
        r"speaks to|grappl(e|es|ed|ing) with|delv(e|es|ed|ing) into|navigat(e|es|ed|ing)|"
        r"question(s|ed|ing)? the|probe(s|d)?|probing)\b", I)),
    ("drafting", re.compile(
        # The drafting and review of a public text, left in it: the Museum's own words for them.
        # Not "manuscript" alone (a book or an archive holds manuscripts), "research cutoff" (the
        # Museum's sources pages state theirs) or a pull request cited as a source.
        r"\b(contributor|draft) manuscripts?\b|\bmanuscript for review\b|\bredraft(s|ed)?\b|\bhand-?off\b|"
        r"\b(for|under|pending|awaiting|after|in) (contributor |museum |editorial |peer |final |second |first )?review\b|"
        r"\breview (feedback|pending|rounds?|comments?|status)\b|\bversion [0-9]+ of this\b|"
        r"\b(compiled by|submitted (here|for))\b|\bapproved by [A-Z]\w+ for submission\b|"
        r"\b(promotion|editorial|open) tasks?\b|\(~?[0-9]+ words\)|"
        r"\b(capitali[sz]ed|corrected|replaced|renamed) .{0,40}\bthroughout\b|\bnot (yet )?(a )?Museum-issued\b", I)),
    ("reveal-colon", re.compile(
        # A sentence that announces its point, then gives it after a colon: "The result is a clean
        # provenance: ...", "The ask was: ...", "This distinction matters: ...". A colon that
        # introduces a list or a quotation after a plain clause is not one. A colon that ends the
        # text is the bare fragment "The result:".
        r"(?:^|(?<=[.!?] ))(?:The|These|This|Its|Their|One|What|Our|My)\b[^.:;!?\n]{0,50}?\b" + REVEAL_POINT +
        r"\b[^.:;!?\n]{0,40}:(?= +\S|\s*$)")),
    ("passive", re.compile(
        # A form of "be" and a participle with no "by" before the next comma, colon, semicolon or
        # full stop: the clause does
        # not say who acted. "The request form must be submitted", "New regulations were proposed".
        # Words that end in "ed" but are not participles ("is indeed", "is red", "is infrared") are
        # left out. A "by" before a time names no actor: "The wall was painted by noon."
        r"\b(is|are|was|were|been|being|be)\s+(\w+ly\s+)?(?!(indeed|need|seed|feed|speed|deed|creed|greed|breed|bleed|"
        r"proceed|exceed|succeed|red|infrared|bed|shed|wed|embed|hundred|kindred|naked|wicked|sacred|rugged|ragged|"
        r"crooked|beloved|aged|learned|mixed|detailed|advanced|renowned|talented|skilled|sophisticated|experienced|"
        r"varied|interested|excited|pleased)\b)(\w+ed|given|taken|made|done|seen|known|shown|sent|built|"
        r"held|kept|paid|sold|told|written|chosen|found|left|lost|meant|put|read|run|set|spent|won|brought|bought|"
        r"caught|taught|thought|shut|cut|cast|hit|hurt|spread|struck|broken|drawn|driven|thrown|torn|worn|"
        r"hidden|stolen|frozen|forgotten|withdrawn|sworn|shaken|spoken|laid|led|lent|lit|met|said|sought|"
        r"shot|stuck|swept|fed|felt|dug|hung|understood|upheld)\b"
        r"(?![^.;:,]*\bby\b(?!\s+(noon|midnight|now|then|dawn|dusk|today|tonight|tomorrow|the (end|time|start|close)\b|"
        r"(mon|tues|wednes|thurs|fri|satur|sun)day|january|february|march|april|may|june|july|august|"
        r"september|october|november|december|[0-9])))", I)),
    ("praise", re.compile(
        r"\b(important|seminal|iconic|pioneering|striking|compelling|remarkable|masterful|stunning|profound|"
        r"influential|celebrated|acclaimed|renowned|visionary|innovative|landmark|breathtaking|"
        r"extraordinary|exceptional|brilliant|captivating|evocative|poignant|haunting)\b", I)),
    ("cliche", re.compile(
        r"\becosystems?\b|\b(in|a|into) (dialogue|conversation) (with|between)\b|"
        r"\bthe (nft|crypto|digital art|web3|blockchain) (space|world|community at large)\b|"
        r"\bat the intersection of\b|\b(push|pushes|pushing|challenge|challenges|challenging|blur|blurs|blurring|"
        r"transcend|transcends|transcending) the (boundaries|boundary|line|lines|limits) (of|between)\b|"
        r"\bthrough the lens of\b|\bspeaks volumes\b|\bstands? as a\b|\bcannot be overstated\b|"
        r"\bembark(s|ed|ing)? on\b|\b(creative|artistic|personal|spiritual|emotional|digital|collecting|web3|nft) journey\b|"
        r"\bsince the dawn of\b|\bonly time will tell\b|\bthe future of (art|collecting|ownership|culture|creativity)\b|"
        r"\btogether,? we (can|will)\b|\bin an? (age|era|world) (of|where)\b|\bin an increasingly\b|"
        r"\bmultifaceted\b|\bintricate interplay\b|\bdelicate balance\b|\ba (beacon|reminder) (of|that)\b|"
        r"\btapestry of\b", I)),
    ("record-vocabulary", re.compile(
        r"``|\b[a-z]+_[a-z0-9_]+\b|\b[A-Za-z0-9_-]+\.(json|md|yml|yaml|ts|py)\b|\b(OUT|OBJ|AGENT|DEC|POL)-[0-9A-Z]|"
        r"\b6529NM-[A-Z]+-[0-9]+\b|\bunminted\b|\bCAIP-(2|10|19)\b|\b(projections?|evidence class(es)?|source class(es)?|"
        r"record types?|entity|entities|data model|schema|payload|manifest|commit (hash|SHA)|frontmatter)\b|"
        # Chain data written out in prose, and the record's own terms for the layers it keeps. A
        # block height may be short or grouped: "block 400", "block 12,345,678"; "a block of clay"
        # has no number.
        r"\b0x[0-9a-f]{8,}|\beip155:[0-9]+|\bblock (number |height )?#?[0-9]+(,[0-9]{3})*\b|"
        r"\b[a-z]+\[[0-9]+\]\.[a-z]+\b|"
        r"\b(chain identity|evidence register|verification boundary|manifestations?)\b", I)),
    ("vague-action", re.compile(
        r"^\W*(learn more|explore|discover|dive in|read more|see more|find out more|get started|click here|"
        r"view more|check it out)\b|\b(click here|learn more|dive in|find out more)\b", I)),
    # The claim forms, not the adjective: "the owner's permanent end to publishing" is exact.
    ("permanence", re.compile(
        r"\b(stored|kept|recorded|preserved|saved|lives?|living|exists?) (permanently|forever|eternally)\b|"
        r"\b(permanently|forever|eternally) (stored|kept|recorded|preserved|on[- ]chain|available|accessible)\b|"
        r"\bpermanent(ly)? (on|in) (the )?(chain|blockchain|ethereum|ipfs|arweave)\b|\bon[- ]chain forever\b|"
        r"\bforever\b|\bimmutable (record|records|storage|history|archive|ledger|proof)\b|"
        r"\bcensorship[- ]resistan(t|ce)\b|\bunstoppable\b|\btamper[- ]?proof\b|\bindestructible\b|"
        r"\bcan never be (changed|altered|deleted|removed|lost)\b|\bguaranteed (forever|delivery|availability)\b", I)),
    ("residue", re.compile(
        r"\b(certainly|sure|absolutely|of course)[!,.] (here.?s|here is|below is)\b|\bhere.?s (a|an|the) (polished|revised|"
        r"rewritten|shorter|longer|updated|draft|version)\b|\blet me know if (you.?d like|you want|you need)\b|"
        r"\b(i hope this helps|hope this helps)\b|\bas an ai\b|\bas a (large )?language model\b|"
        r"\bas of my (last|latest) (update|training)\b|\bmy (knowledge|training) cut-?off\b|"
        r"\bturn\d+(search|news|view|fetch)\d+\b|\bciteturn\w*|【[^】]{0,40}†[^】]{0,40}】|"
        r"\[(insert|add|tbd|placeholder|citation needed|fact:|source:|todo)[^\]]{0,80}\]|"
        r"\b(TODO|TBD|FIXME|XXX)\b|(?<![A-Za-z])TK(?![A-Za-z])|\blorem ipsum\b", I)),
    ("vague-attribution", re.compile(
        r"\b(critics|experts|observers|scholars|commentators|historians|many|some|most people|people) "
        r"(say|said|agree|agreed|argue|argued|believe|believed|consider|considered|note|noted|feel|felt)\b|"
        r"\bit (is|has been|was) (widely|often|generally|commonly) (said|believed|argued|accepted|agreed|held|regarded)\b|"
        r"\b(is|are|was|were) widely (regarded|considered|seen|recognized|recognised|known) as\b", I)),
    ("relative-time", re.compile(
        r"\b(recently|soon|upcoming|nowadays|these days|in the coming (days|weeks|months|years)|"
        r"at the moment|as of now|at present|in recent (weeks|months|years))\b", I)),
    ("vague-error", re.compile(
        r"\b(oops|whoops|something went wrong|an (unknown |unexpected )?error (has )?occurred|unknown error|"
        r"unexpected error|please try again later|invalid input|an error happened)\b|"
        # Messages that name no value and no next step: the GOV.UK Design System and Google's
        # error-message guidance give each of these as one to replace.
        r"\b(this|the) field is required\b|\bfill in the field\b|\banswer the question\b|\bselect an option\b|"
        r"\bmust have an entry\b|^\s*invalid [a-z][\w' -]{0,30}\.?\s*$|\bpermission denied\b|\bunspecified error\b|"
        r"\berror (code )?0x[0-9a-f]+\b|\btechnical difficulties\b|^\s*bad (directory|request|input|value)\b|"
        r"\btime-?out period exceeded\b|\bform post error\b", I)),
    ("non-claim", re.compile(
        r"\b(does not|do not|doesn.t|don.t|did not|makes? no|without) (claim(ing)?|infer(ring)?|assert(ing)?|"
        r"impl(y|ying)|suggest(ing)?|treat(ing)?) (that |an? |the |any |it |them |this )?|"
        # What a decision, record or text says it does not do: "This decision does not itself accept,
        # acquire, or accession any work", "makes no assertion", "No CC0 dedication asserted". A rule
        # that states what the Museum does not do ("does not acquire works from Meme Cards") is a fact.
        r"\b(does not|do not|doesn.t|don.t) (itself|themselves) (accept|acquire|accession|select)\b|"
        r"\b(does not|do not|doesn.t|don.t) (itself |themselves )?(constitute|alter|reopen|extend to|attribute|"
        r"govern|limit|certify|endorse|represent|establish)\b|"
        r"\b(makes?|creates?|confers?|grants?) no (assertion|claim|representation|obligation|warranty|guarantee)\b|"
        r"\bno [^.;:]{1,40}\b(is |are )?(asserted|claimed|implied)\b|"
        r"\bwithout (asserting|claiming|implying|attributing)\b|\bis not represented as\b|"
        r"\bnot (a |an )?(completed|complete|full|final|newly \w+|fully reconciled)\b", I)),
]

# Words that mark a P or Q number as a Wikidata ID, and a quarter of a year: "Q4 2026". "Property"
# and "item" count only right before the ID ("property P245 and item Q372899"): an item in a queue
# is not a Wikidata item.
WIKIDATA = re.compile(r"wikidata|\bULAN\b|\bAAT\b|\bTGN\b|\bGetty\b", I)
WIKIDATA_NOUN = re.compile(r"\b(propert(y|ies)|items?)\s+([PQ][0-9]+(,\s*|\s+and\s+|\s+or\s+))*$", I)
QUARTER = re.compile(r"Q[1-4]\s+(FY)?\d{2,4}\b")
# A document a reader can open by its name and version, before a section sign: "ADR 0001 §8",
# "RFC 2119 §3", "WCAG 2.2 §3".
NAMED_DOCUMENT = re.compile(r"\b(ADR|RFC|EIP|ERC|BIP|CAIP|ISO|IETF|W3C|WCAG)[ -]?[0-9]{1,5}(\.[0-9]+)*\s*$")
GAS_NUM = re.compile(r"\b\d[\d,]*(\.\d+)?\s*(k|m|million|thousand)?\s*gas\b|\bgas\b[^.]{0,40}?\b\d[\d,]{2,}\b", I)
GAS_CONTEXT = re.compile(
    r"\b(osaka|prague|pectra|cancun|dencun|shanghai|fusaka|glamsterdam|london|berlin|istanbul|paris|"
    r"anvil|forge|foundry|hardhat|tenderly|eth_estimateGas|eth_simulateV1|gas report|snapshot|"
    r"mainnet fork|sepolia|holesky|hoodi)\b", I)
# Words that negate the claim after them in the same clause.
NEGATION = re.compile(
    r"\b(not|no|never|nor|without|neither|none|nobody|nothing|isn.t|aren.t|wasn.t|weren.t|hasn.t|haven.t|"
    r"won.t|cannot|can.t|doesn.t|don.t|didn.t|yet to|before)\b", I)
# Where a clause ends. "And" or "or" before a verb or a subject starts a predicate of its own: in
# "It has no lid and is audited" the "no" belongs to the lid.
CLAUSE = re.compile(
    r"[;:,]|\b(but|while|whereas|although|though)\b|"
    r"\b(and|or)\s+(?=(is|are|was|were|has|have|had|does|do|did|can|will|it|they|this|that)\b)", I)

PAGE_VOICES = {"developer", "solidity", "technical", "editorial", "curatorial"}
PROSE_VOICES = {"curatorial", "editorial", "interface"}
PROCESS_WORDS = {"lane", "lanes", "judge", "judges", "coordinator", "milestone", "milestones"}
# Words that put one of those nouns in the story of how the work was done: "the review lane", "the
# coordinator merged the branch", "the coordinator chose". Without one, the noun names a thing: a
# nonce lane, a VRF coordinator, a judge of a prize.
PROCESS_CONTEXT = re.compile(
    r"\b(agents?|subagents?|reviews?|reviewers?|reviewed|worktrees?|branch(es)?|pull requests?|PRs?|"
    r"merg(e|ed|es|ing)|rounds?|hand-?offs?|sessions?|assign(ed|s)?|chose|decided|picked|approved)\b", I)
# A lane that is part of a system: "nonce lane", "lanes 1, 4 and 5". A paragraph that names one
# uses "lane" for that thing throughout ("a settle on another lane"); elsewhere a lane is a team's
# share of the work ("the economics lane").
LANE_THING = re.compile(
    r"\b(nonce|mempool|queue|payment|gas|gwei|memory|fast|slow|bus|bike|cycle|traffic|swimming|running)\s+lanes?\b|"
    r"\blanes?\s+[0-9]|\b(roads?|streets?|traffic|highways?|motorways?|cars?|drivers?)\b", I)
# A camera maker before its model numbers, which a catalogue gives as they are: "Nikon D750 at
# 24 mm", "Nikon D70, D60 and D850".
CAMERA_MAKER = re.compile(
    r"\b(Nikon|Canon|Sony|Fujifilm|Fuji|Leica|Pentax|Olympus|Panasonic|Lumix|Hasselblad|Ricoh|Sigma|"
    r"Mamiya|DJI|Coolpix|PowerShot)\s+(?:[DPQ][0-9]{2,4}[a-z]?(?:,\s*|\s+(?:and|or)\s+))*$")
TITLE_VOICES = {"curatorial", "editorial"}
# What makes a heading something other than the name of its section: a sentence with a finite
# verb, a slash between two names, a date, or an aside in brackets meant for an editor.
HEADING_VERB = re.compile(
    # Third-person forms only: "live", "show" and "hold" are also adjectives and nouns.
    r"\b(is|are|was|were|has|have|had|does|did|cannot|will|must|requires?|outlives|keeps|makes|shows|holds|"
    r"becomes|stays|remains|needs|means|belongs|lives|matters)\b", I)
# Any other third-person verb between a subject and its object: "The hand turns the wheel". The
# letter before the final "s" may not be s, u or i, which leaves out most plural nouns and words such
# as "glass", "status" and "axis"; it also misses "goes" and "does", and passes "lens". The heading
# test is rough, which is why the rule is flagged.
HEADING_CLAIM = re.compile(
    r"^\W*(the|a|an|each|every|this|that|its|their|our|one)\s+[\w'-]+\s+[a-z]+[^sui\W]s\s+"
    r"(the|a|an|its|their|his|her|our|every|each|no|all|one|two|three)\b", I)
HEADING_TASK = re.compile(r"^\W*([0-9]+\.\s*)?(what|how|why|when|where|who|which|whether)\b", I)
HEADING_DATE = re.compile(r"\b(19|20)[0-9]{2}-[0-9]{2}-[0-9]{2}\b|\([^)]*\b[0-9]{1,2} [A-Z][a-z]{2,8} [0-9]{4}\b[^)]*\)")
HEADING_ASIDE = re.compile(r"\((?=[^)]*([0-9]|\w+ \w+ \w+))[^)]{3,}\)")

# Phrase rules read with quotes and block quotes taken out.
VERBS = r"(says|gives|covers|lists|explains|describes|shows|tells|records|answers|documents|holds)"
SELF_NOUNS = r"page|document|section|guide|chapter|readme"
SELF_NOUNS_PROSE = SELF_NOUNS + r"|essay|entry|label|study|article|post|proposal|text|record"


def phrase_rules(voice: str) -> list[tuple[str, re.Pattern[str]]]:
    nouns = SELF_NOUNS_PROSE if voice in TITLE_VOICES else SELF_NOUNS
    return [
        ("mind-reading", re.compile(
            r"\b((an?|the|every|each|most) )?(reviewers?|readers?|auditors?|integrators?|users?|developers?|"
            r"visitors?|viewers?|collectors?) (is|are) (most |more |the most )?likely to "
            r"(ask|question|wonder|object|doubt|think|expect|assume|worry|notice|care)\b|"
            r"\b(most|more) likely to (question|ask|wonder|object|doubt)\b|"
            r"\byou (might|may|could) (be )?(wonder(ing)?|ask(ing)?|think(ing)?|expect(ing)?|object)\b|"
            r"\bthe (obvious|natural|first|usual) (question|objection)\b|"
            r"\b(reviewers?|readers?|auditors?|people|integrators?|visitors?|you) (will|often|may|might|usually|tend to) "
            r"(ask|wonder|object|question)\b|"
            r"\bit.?s natural to (ask|wonder)\b|\byou may be thinking\b|\byou.?re probably (wondering|thinking)\b|"
            r"\b(a|the) (reviewer|reader|auditor|visitor).?s first question\b", I)),
        ("self-reference", re.compile(
            rf"\b(this|the present) ({nouns})\b|\bon this page\b|\b(below|above), we\b", I)),
        ("what-why", re.compile(
            rf"\b{VERBS}\b[^;.]{{0,60}}\b(what|how)\b[^;.]*;[^;.]*\b{VERBS}\b[^;.]*\b(why|reasons?|rationale)\b|"
            rf"\b{VERBS}\b[^;.]{{0,60}}\b(why|reasons?|rationale)\b[^;.]*;[^;.]*\b{VERBS}\b[^;.]*\b(what|how)\b", I)),
        ("filler", re.compile(
            r"\b(rule by rule|end to end|at a glance|in one place|in (full |great |more )?detail|for the curious|"
            r"the longer (design )?record)\b", I)),
    ]


DEFENSIVE = re.compile(
    r"\bwhy not\b|\balternatives\b|\balternative (to|designs?|approach(es)?)\b|\bcomparisons? (with|to|of|between)\b|"
    r"^comparisons?$|\bcompared (with|to)\b|"
    r"\bvs\.?(?=\s|$)|\bversus\b|\binstead of\b|\bunlike\b|\bother (systems|designs|options|approaches)\b", I)
REBUTTAL = re.compile(r"\bwhy not\b|\binstead of\b|\brather than\b|\bunlike\b", I)
REBUTTAL_PER_1000 = 4
POINTERS = (r"\b(listed|shown|described|explained|given|set out|summari[sz]ed|see|sections?|tables?|steps?|"
            r"examples?|links?|pages?) below\b|"
            r"\bbelow,? (you|we)\b|\bthe following\b|\bhere,? you\b|"
            r"\bas follows\b")
PAGE = re.compile(r"\b(this|the present) (page|document|section|file|guide|chapter|readme)\b|\bon this page\b", I)
SECTION_SELF = re.compile(POINTERS, I)
WH_FRAGMENT = re.compile(r"^(why|how|what|which|who)\b", I)
# An emphasized title followed by a verb is the subject: "*WHO WE ARE* is a group portrait".
TITLE_SUBJECT = re.compile(r"^\s*([*_]{1,2})[^*_\n]+\1\s+(is|are|was|were|has|have|had)\b", I)
VAGUE = (
    "clear|simple|small|fast|cheap|safe|secure|reliable|robust|transparent|verifiable|auditable|"
    "portable|durable|open|predictable|consistent|readable|minimal|independent|permanent|public|"
    "flexible|easy|plain|honest|explicit|boring|modular|composable|neutral|accountable|inspectable"
)
TRIPLE = re.compile(rf"\b({VAGUE}),? ({VAGUE}),? (and|or) ({VAGUE})\b", I)

WORD_RULE_IDS = {r for r, _ in WORD_RULES} | {"long", "cell", "glossary", "false-claim", "gas-figure", "heading-shape"}
PAGE_RULE_IDS = {
    "opening", "opening-fragment", "defensive-heading", "mind-reading", "self-reference", "what-why",
    "section-opening", "rebuttal", "parallel", "triplet", "filler", "opening-caveat", "slogan-opener",
    "pointer-ending", "disclaimer-pile", "negative-close",
}
ALL_RULE_IDS = WORD_RULE_IDS | PAGE_RULE_IDS | {"opt-out", "commit-subject", "unreadable"}


class Context:
    """What a check needs besides the text: the file, its voice, which rules run, and the
    repository's word lists."""

    def __init__(self, rel: str, voice: str, active: Callable[[str], bool], glossary: re.Pattern[str] | None = None,
                 proper_nouns: tuple[str, ...] = ("Safe",), false_claims: tuple[dict, ...] = (),
                 skip: frozenset[str] = frozenset(), terms: frozenset[str] = frozenset()):
        self.rel = rel
        self.voice = voice
        self._active = active
        self.glossary = glossary
        self.proper_nouns = proper_nouns
        self.false_claims = false_claims
        self.skip = skip
        self.terms = terms
        self.gas_context = False
        self.hits: list[Hit] = []

    def on(self, rule: str) -> bool:
        return rule not in self.skip and self._active(rule)

    def hit(self, line: int, rule: str, text: str, end: int | None = None, lines: list[int] | None = None) -> None:
        """Records a hit from `line` to `end`. A hit that counts matches spread over a page also
        names the lines that hold them, in `lines`."""
        h = {"file": self.rel, "line": line, "end": end or line, "rule": rule,
             "text": " ".join(text.split())[:100], "voice": self.voice}
        if lines:
            h["lines"] = sorted(set(lines))
        self.hits.append(h)


# ---------------------------------------------------------------------------------------------
# Word rules


def _sentence_around(text: str, pos: int) -> str:
    start = max(text.rfind(". ", 0, pos), text.rfind("\n", 0, pos), 0)
    end = text.find(". ", pos)
    return text[start:end if end != -1 else len(text)]


DOCUMENT = re.compile(r"\b(specification|spec|page|document|readme|guide|section|chapter|design|docs?|record|standard)\b", I)
PRIVATE_TERM = re.compile(r"\s+(vulnerability report|repositor|key|sale|collection|collector|holder|message|beta|preview)", I)


def _sentence_start(text: str, pos: int) -> bool:
    before = text[:pos].rstrip(" *_\"“(")
    return not before or before[-1] in ".!?:|"


def _sentence_begins(text: str, pos: int) -> int:
    """Where the sentence that holds `pos` begins."""
    return max(text.rfind(mark, 0, pos) for mark in (". ", "! ", "? ", "\n")) + 1


def _next_step(after: str) -> bool:
    """True when the text after a vague error message gives a detail, the cause or the next step:
    a colon and three words or more ("Invalid input: enter a whole number from 1 to 7"), an
    instruction in either case ("Use another account.", ": sign in", ". ask your administrator"),
    or a next sentence of four words or more. The checker counts the words; it cannot tell
    whether a sentence names a cause, so a person reads it. "Please try again" is no next step."""
    m = re.match(r"\s*[:—-]\s*(\S[^\n]*)", after) or re.match(r"\.\s+(\S[^.!?]*)", after)
    if not m:
        return False
    words = [w.lower().strip("*_\"“”'’") for w in m.group(1).split()]
    if words and words[0] == "please":
        words = words[1:]
    if not words or words[:2] == ["try", "again"]:
        return False
    return words[0] in NEXT_STEP or len(words) >= (3 if m.group(0).lstrip().startswith((":", "—", "-")) else 4)


def _keep(rule: str, m: re.Match[str], text: str, ctx: Context) -> bool:
    """False for a match that the rule's pattern page names as fine."""
    word = m.group(0).strip()
    if rule in ("flagged", "banned", "praise") and word in ctx.proper_nouns:
        return False
    if (rule in ("flagged", "praise", "hedge") and word[:1].isupper() and not word.isupper()
            and not _sentence_start(text, m.start())):
        # A capital in mid-sentence marks a name, a title or a month: "Lightweight Information
        # Describing Objects", "Safe{Wallet}", "in May". A word in capitals is not a name.
        return False
    if rule == "what-why" and not DOCUMENT.search(text[_sentence_begins(text, m.start()):m.end()]):
        # Mirrored instruments ("the sensor shows how; the alarm shows why") are not documents.
        # The document can be the subject, before the verb: "The guide explains what ...".
        return False
    if rule == "relative-time" and word.lower() == "soon" and re.search(r"\bas\s+$", text[max(0, m.start() - 4):m.start()], I):
        # "as soon as" is a condition, not a date.
        return False
    if rule == "vague-error" and _next_step(text[m.end():]):
        return False
    if rule == "flagged" and word.lower() == "private" and PRIVATE_TERM.match(text, m.end()):
        return False
    if rule == "self-reference" and re.match(r"\s+as\s+``", text[m.end():]):
        # The section names its own ID so other records can cite it.
        return False
    if rule == "ids" and word[:1] in "PQ" and word[1:].isdigit():
        around = text[max(0, m.start() - 80):m.end() + 80]
        if (WIKIDATA.search(around) or WIKIDATA_NOUN.search(text[max(0, m.start() - 60):m.start()])
                or QUARTER.match(text, m.start())):
            return False
    if rule == "ids" and word.startswith("§") and NAMED_DOCUMENT.search(text[max(0, m.start() - 30):m.start()]):
        # A section of a named document a reader can open: "ADR 0001 §8", "RFC 2119 §3", "WCAG 2.2 §3".
        return False
    if rule == "ids" and word[:1] in "DPQ" and CAMERA_MAKER.search(text[max(0, m.start() - 60):m.start()]):
        # A camera model after its maker: "Nikon D750 at 24 mm".
        return False
    if rule == "ids" and word.lower().startswith("rc.") and re.search(r"[0-9]+\.[0-9]+\.[0-9]+-$", text[max(0, m.start() - 24):m.start()]):
        # A release candidate inside a version a user installs: "0.1.0-rc.2".
        return False
    if rule == "viewer" and word.lower().startswith("you"):
        # "you" inside a quoted statement is skipped already; "thank you" is a formula.
        if re.search(r"thank\s+$", text[max(0, m.start() - 7):m.start()], I):
            return False
    if rule == "record-vocabulary" and word == "``" and ctx.voice == "interface":
        return False
    if rule == "record-vocabulary" and text[:m.start()].endswith("@"):
        # A platform handle, not a field name: "Pete Burkeet on Instagram (@pete_burkeet)" (#30).
        return False
    if rule == "record-vocabulary" and re.fullmatch(r"[A-Z][a-z]+( [A-Za-z]+)*", word):
        # A capitalized word inside a name: "The Coercive Projection Theorem" (#30), "the LIDO 1.1
        # XML Schema". It follows a plain word and touches another capitalized word. A field label
        # stays a hit: "**Record type:**", "- **Payload SHA-256:**".
        # The word before counts only when it is not the sentence's first word: in "The Record
        # Type identifies the stored field", "The" is capitalized because it opens the sentence.
        before = re.search(r"([A-Za-z0-9.]+)[ \t]+$", text[:m.start()])
        after = re.match(r"[ \t]+([A-Z][a-z]+)\b", text[m.end():])
        named = before and before.group(1)[:1].isupper() and not _sentence_start(text, before.start(1))
        if before and not _sentence_start(text, m.start()) and (named or after):
            return False
    if rule == "emdash":
        before, after = text[:m.start()].rstrip(), text[m.end():].strip()
        if before.endswith("|") and after.startswith("|"):
            # A table cell that holds only a dash means "none".
            return False
        if not before and 0 < len(after.split()) <= 8 and not re.search(r"[.!?]", after):
            # An attribution line under a statement, with no full stop: "— 6529 Network Museum".
            # "— Retry with the same key." is a sentence, and is not one.
            return False
    if rule == "contrast" and ctx.voice not in PROSE_VOICES:
        lower = word.lower()
        if lower.startswith((", not", "neither", "without implying", ", but", "as much as")):
            # A specification scopes and compares on purpose: "from the decoded calldata, not
            # from the calls listed", "neither the owner nor the publisher can". The judge named
            # these forms in prose; the checker reads them there only.
            return False
        if lower == "rather than" and not (_sentence_start(text, m.start())
                                           and re.match(r"[^.,;:]{1,40}, ", text[m.end():])):
            # Outside prose, only the fronted form counts: "Rather than X, the registry does Y".
            # "Use ash rather than oak, then close the lid" compares in mid-sentence.
            return False
    if rule == "process" and word.lower().rstrip("s") in ctx.terms:
        # A word the repository's glossary defines is its own term, not talk about process.
        return False
    if rule == "process" and word.lower().startswith("coordinator"):
        if re.search(r"\b(VRF|Chainlink)\s+$", text[max(0, m.start() - 12):m.start()], I):
            # A VRF coordinator is a contract: "the coordinator later calls rawFulfillRandomWords".
            return False
        if ctx.voice == "solidity" and not (
                re.search(r"\b(our|my|your)\s+$", text[max(0, m.start() - 6):m.start()], I)
                or re.match(r"s?\s+(approved|decided|agreed|reviewed|signed off|asked for|wants|chose)\b", text[m.end():], I)):
            # In a contract's comments "the coordinator" is the contract that delivers randomness:
            # "The coordinator returned a zero request ID." A person keeps the hit: "Our
            # coordinator approved the cleanup."
            return False
    if rule == "drafting" and word.lower() == "compiled by" and not (
            _sentence_start(text, m.start()) or re.match(r"\s*([-*+]|[0-9]+[.)])\s+[*_]*$", text[:m.start()])):
        # The draft's credit line opens with it: "Compiled by sonoflasg, 6 November 2026". In
        # mid-sentence it is history: "The 1842 catalogue was compiled by Ada."
        return False
    if rule == "non-claim" and word.lower().endswith("extend to") and not re.search(
            r"\b(this|decision|record|entry|label|text|essay|page|proposal|statement|grouping|document|"
            r"resolution|vote|attribution)\s+(itself\s+)?$", text[max(0, m.start() - 40):m.start()], I):
        # What a decision or a record says it does not cover is the non-claim: "The decision does
        # not extend to XCOPY's other works". A policy's scope is a fact: "The exemption does not
        # extend to gifts made after June."
        return False
    if rule == "reveal-colon":
        after = text[m.end():]
        if re.match(r"[^.!?]*\?", after) and not re.match(r"\W*\w+\s+(\w+\s+)?" + REVEAL_POINT + r"\b", word, I):
            # A plain clause that asks a real question: "The exam asks one question: who signed
            # the slip?" A setup whose subject is the question keeps its hit: "The question is
            # simple: who owns it?"
            return False
        if not after.strip() and len(word.split()) > 3:
            # A clause that ends its paragraph on a colon introduces what follows, such as a list.
            # The bare fragment keeps its hit: "The result:".
            return False
    if rule == "process" and word.lower() in PROCESS_WORDS:
        if ctx.voice in PROSE_VOICES:
            # On a public page a coordinator, a judge or a milestone is usually a person or an event.
            return False
        start = _sentence_begins(text, m.start())
        end = min((i for i in (text.find(mark, m.end()) for mark in (". ", "! ", "? ", "\n")) if i >= 0),
                  default=len(text))
        about_process = PROCESS_CONTEXT.search(text[start:end])
        if word.lower() in ("lane", "lanes"):
            if LANE_THING.search(text) and not about_process:
                # "The page signs a settle only on that decision's own nonce lane." "A city road runs
                # between bus platforms. In the middle of the lanes a person sits in a blue tub." A
                # lane in a sentence about a review keeps its hit: "The review lane approved the
                # patch. Cars pass outside."
                return False
        elif not about_process and not (
                re.search(r"\b(our|my|your)\s+$", text[max(0, m.start() - 6):m.start()], I)
                or re.match(r"s?\s+(approved|decided|agreed|reviewed|signed off|asked for|wants|chose)\b",
                            text[m.end():], I)):
            # "When Chainlink retires a coordinator, the module must follow": the noun names a part
            # of the system. A person keeps the hit: "Our coordinator agreed to the cleanup."
            return False
    if rule == "banned" and ctx.voice in TITLE_VOICES and word.lower() in ("journey", "tapestry of"):
        # A photographer's journey through China is a journey, and "A tapestry of the Last Supper
        # hangs on the wall" is a tapestry; `cliche` flags the metaphor.
        return False
    return True


def word_text(block: Block, kind: str, voice: str) -> tuple[str, list[int]]:
    """The text of a block as the word rules read it."""
    text, where = joined(block)
    text = unquoted(text)
    if voice in TITLE_VOICES or kind == "note":
        text = strip_titles(text)
    return text, where


def _heading_shape(text: str, where: list[int], ctx: Context) -> None:
    """A heading names its section. The judge failed headings that state a claim, join two names
    with a slash, carry a date, or keep an editor's aside in brackets."""
    heading = text.strip()
    line = where[0] if where else 0
    words = heading.split()
    if " / " in heading:
        ctx.hit(line, "heading-shape", f"a slash between two names: {heading}")
    elif HEADING_DATE.search(heading):
        ctx.hit(line, "heading-shape", f"a date in the heading: {heading}")
    elif HEADING_ASIDE.search(heading):
        ctx.hit(line, "heading-shape", f"an aside in brackets: {heading}")
    elif (len(words) >= 4 and (HEADING_VERB.search(heading) or HEADING_CLAIM.match(heading))
          and not HEADING_TASK.match(heading) and words[0].strip("*_").lower() not in HEADING_IMPERATIVE):
        # A heading that opens with an instruction names a task: "Measure what the kiln holds".
        ctx.hit(line, "heading-shape", f"a sentence, not a name: {heading}")


def check_words(text: str, where: list[int], kind: str, ctx: Context, first: int, last: int) -> None:
    for rule, pattern in WORD_RULES:
        if not ctx.on(rule):
            continue
        for m in pattern.finditer(text):
            if _keep(rule, m, text, ctx):
                ctx.hit(where[m.start()], rule, m.group(0), where[min(m.end(), len(where)) - 1])
    if ctx.glossary is not None and ctx.on("glossary"):
        for m in ctx.glossary.finditer(text):
            ctx.hit(where[m.start()], "glossary", m.group(0), where[max(m.end() - 1, m.start())])
    if ctx.false_claims and ctx.on("false-claim"):
        for off, s in sentences(text):
            for claim in ctx.false_claims:
                for m in re.finditer(claim["claim"], s, I):
                    # Negation counts only in the same clause, before the claim: "has not been
                    # audited" passes; "It is not a toy, and it is audited" does not.
                    clause = s[:m.start()]
                    cut = list(CLAUSE.finditer(clause))
                    if cut:
                        clause = clause[cut[-1].end():]
                    if not NEGATION.search(clause):
                        ctx.hit(where[off + m.start()], "false-claim", f"{m.group(0)}: {claim['why']}",
                                where[off + max(m.end() - 1, m.start())])
    # A page that names its hardfork or tool once, say under "How the figures were measured",
    # has given the conditions for every figure on it.
    if ctx.on("gas-figure") and kind == "prose" and not ctx.gas_context:
        m = GAS_NUM.search(text)
        if m and not GAS_CONTEXT.search(text):
            ctx.hit(where[m.start()], "gas-figure", f"no hardfork or tool named: {m.group(0)}", last)
    if kind == "heading" and ctx.on("heading-shape"):
        _heading_shape(text, where, ctx)
    if kind in ("table", "heading"):
        return
    if kind != "note" and ctx.on("long"):
        for start, s in sentences(text):
            words = s.split()
            if len(words) > 35:
                end = where[min(start + len(s.rstrip()), len(where)) - 1]
                ctx.hit(where[start], "long", f"{len(words)} words: {s.strip()}", end)


def check_cells(raw: str, line: int, ctx: Context) -> None:
    if not ctx.on("cell"):
        return
    # Cells split on unescaped pipes only: `a \| b` is one cell.
    for cell in re.split(r"(?<!\\)\|", raw.strip().strip("|")):
        words = len(prose(cell).split())
        if words > 40:
            ctx.hit(line, "cell", f"{words} words: {cell.strip()}")


# ---------------------------------------------------------------------------------------------
# Page rules


def check_page(lines: list[str], ctx: Context) -> None:
    seq = [(k, b) for k, b in items(lines) if k != "comment"]
    headings = [(i, *heading_text(b[0][1]), b[0][0]) for i, (k, b) in enumerate(seq) if k == "heading"]
    h2 = [i for i, level, _, _ in headings if level == 2]
    readme = ctx.rel.rsplit("/", 1)[-1].lower() == "readme.md"
    phrases = [(r, p) for r, p in phrase_rules(ctx.voice) if ctx.on(r)]

    if ctx.on("defensive-heading"):
        allowed_from = math.ceil(2 * len(h2) / 3)
        for i, level, text, n in headings:
            if level == 1 or not DEFENSIVE.search(text):
                continue
            section = sum(1 for j in h2 if j <= i) - 1
            if readme or section < allowed_from:
                where = "in a README" if readme else f"section {section + 1} of {len(h2)}"
                ctx.hit(n, "defensive-heading", f"{text} ({where})")

    # The opening: the first paragraph after the title, before any other heading.
    title, start = "", 0
    if headings and headings[0][1] == 1:
        title, start = headings[0][2], headings[0][0] + 1
    rest = seq[start:]
    for i, (k, block) in enumerate(rest):
        if k in ("heading", "table"):
            break
        if k != "prose":
            continue
        if LIST_ITEM.match(block[0][1]):
            for k2, more in rest[i + 1:]:
                if k2 != "prose" or not LIST_ITEM.match(more[0][1]):
                    break
                block = block + more
        raw = " ".join(IMAGE.sub("", line) for _, line in block)
        quoted, where = joined(block, lambda line: prose(IMAGE.sub("", line)))
        text = unquoted(quoted)
        if not text.strip(" `"):
            continue
        _opening(text, where, raw, title, ctx, quoted)
        if ctx.on("opening-caveat"):
            _caveat(text, where, ctx)
        break

    if ctx.on("section-opening"):
        # Every section below the title: an H3 that opens "The following ..." points ahead too.
        for i in [i for i, level, _, _ in headings if level >= 2]:
            for k, block in seq[i + 1:]:
                if k in ("heading", "table"):
                    break
                if k != "prose":
                    continue
                text, where = joined(block)
                text = _titles_out(unquoted(text), ctx)
                first = next(sentences(text), None)
                if first:
                    m = SECTION_SELF.search(first[1])
                    if m:
                        ctx.hit(where[first[0] + m.start()], "section-opening", first[1])
                break

    words, rebuttals = 0, []
    for k, block in seq:
        if k in ("quote", "note"):
            continue
        if k == "heading":
            _, text = heading_text(block[0][1])
            plain = _titles_out(unquoted(text), ctx)
            for rule, pattern in phrases:
                for m in pattern.finditer(plain):
                    if _keep(rule, m, plain, ctx):
                        ctx.hit(block[0][0], rule, m.group(0))
            continue
        text, where = joined(block)
        text = unquoted(text)
        seen = _titles_out(text, ctx)
        for rule, pattern in phrases:
            for m in pattern.finditer(seen):
                if _keep(rule, m, seen, ctx):
                    ctx.hit(where[m.start()], rule, m.group(0), where[max(m.end() - 1, m.start())])
        if k == "table":
            continue
        words += len(text.split())
        rebuttals += [where[m.start()] for m in REBUTTAL.finditer(text)]
        if ctx.on("triplet"):
            for m in TRIPLE.finditer(text):
                ctx.hit(where[m.start()], "triplet", m.group(0))
            raw, raw_where = joined(block, lambda line: CODE_SPAN.sub("``", COMMENT.sub("", line)))
            for off, s in sentences(raw):
                links = ANY_LINK.findall(s)
                if len(links) >= 3:
                    ctx.hit(raw_where[off], "triplet", f"{len(links)} links in one sentence: " + LINK.sub(r"\1", s))
        if ctx.on("parallel"):
            for off, s in sentences(text):
                if _parallel(s):
                    ctx.hit(where[off], "parallel", s)
    _rhythm(seq, ctx)
    if ctx.on("rebuttal") and len(rebuttals) >= 3 and len(rebuttals) * 1000 > REBUTTAL_PER_1000 * max(words, 1):
        # The hit also lists the lines that hold a rebuttal, apart from the lines between them, for
        # a run that reports only the lines a change touches.
        ctx.hit(rebuttals[0], "rebuttal", f"{len(rebuttals)} of 'why not', 'instead of', 'rather than', 'unlike' "
                f"in {words} words (lines {', '.join(map(str, rebuttals))})", rebuttals[-1], lines=rebuttals)


def _titles_out(text: str, ctx: Context) -> str:
    """The text with italic titles blanked, in the voices where italics mark a title, so a phrase
    rule does not read a work called *This Page Is a Mirror* as the page talking about itself."""
    return strip_titles(text) if ctx.voice in TITLE_VOICES else text


def check_phrases(text: str, where: list[int], ctx: Context) -> None:
    """The phrase rules alone, for a string that is not a page."""
    for rule, pattern in phrase_rules(ctx.voice):
        if ctx.on(rule):
            for m in pattern.finditer(text):
                if _keep(rule, m, text, ctx):
                    ctx.hit(where[m.start()], rule, m.group(0), where[max(m.end() - 1, m.start())])


STOP = {"the", "a", "an", "of", "and", "or", "for", "to", "in", "on", "with", "its", "it", "is", "this"}


def _opening(text: str, where: list[int], raw: str, title: str, ctx: Context, quoted: str = "") -> None:
    first = next(sentences(text), (0, text))
    sentence = first[1].strip().lstrip("*_ ").strip()
    # The verb test reads the words inside quotes too: "\"Explores\" says nothing" has a verb.
    spoken = next(sentences(quoted or text), (0, text))[1].strip().lstrip("*_ ").strip()
    seen = _titles_out(text, ctx)
    m = PAGE.search(seen) or SECTION_SELF.search(seen, first[0], first[0] + len(first[1]))
    if m:
        if ctx.on("opening"):
            ctx.hit(where[m.start()], "opening", f"describes the page: {m.group(0)} ... {sentence}")
    elif WH_FRAGMENT.match(sentence) and not TITLE_SUBJECT.match(first[1]):
        if ctx.on("opening"):
            ctx.hit(where[first[0]], "opening", f"a fragment, not a fact: {sentence}")
    elif sentence.rstrip().endswith("?"):
        if ctx.on("opening"):
            ctx.hit(where[first[0]], "opening", f"a question, not a fact: {sentence}")
    else:
        said = [w for w in re.findall(r"[a-z0-9-]+", sentence.lower()) if w not in STOP]
        named = set(re.findall(r"[a-z0-9-]+", title.lower())) - STOP
        if said and len(said) <= 6 and sum(w in named for w in said) >= 0.6 * len(said):
            if ctx.on("opening"):
                ctx.hit(where[first[0]], "opening", f"says the title again: {sentence}")
        elif not has_verb(spoken, unquoted(spoken)) and ctx.on("opening-fragment"):
            ctx.hit(where[first[0]], "opening-fragment", f"no verb found: {sentence}")
    links = list(MD_LINK.finditer(raw))
    words = len(prose(raw).split())
    link_words = sum(len((m.group(1) or m.group(4) or "").split()) for m in links)
    if len(links) >= 2 and words and link_words / words >= 0.4 and ctx.on("opening"):
        ctx.hit(where[0], "opening", f"mostly links to other pages ({len(links)} links): {sentence}")


AUX = set("is are was were be been has have had does do did can cannot must will would may might shall should "
          "could isn't aren't doesn't don't won't hasn't haven't wasn't".split())
DET = set("the a an this that these those its their our your his her each every one two three no some any all "
          "both either neither another other first second same such much many more most own".split())
FUNCTION = DET | set("of for and or in on with to from by at that which who whom whose under per as into onto "
                     "over about after before between than then when where while if but nor so".split())
IMPERATIVE = set("thank use run read see deploy publish install follow check call set add build start open "
                 "describe say name state list mark quote attribute begin cut split link spell replace grade "
                 "write pin sign send create make verify keep give take find choose copy clone report contact "
                 "email look put note skip try ask tell let".split())
# A heading that opens with one of these names a task: "Measure what the kiln holds".
HEADING_IMPERATIVE = IMPERATIVE - {"thank", "let"} | {"measure", "compare", "configure"}
# An instruction after an error message is its next step: "Permission denied. Use another account."
NEXT_STEP = IMPERATIVE - {"thank", "try", "let", "describe", "grade", "quote", "attribute", "spell", "say"} | {"enter"}
PRONOUN = set("you we they it i he she".split())
IRREGULAR = set("made kept held put set gave took ran wrote built found got left lost became began brought bought "
                "chose came did drew fell felt grew had heard knew led meant met paid said sent sold spent stood "
                "told thought understood went won broke caught cut rose shut sat saw spoke taught threw wore".split())
# Common verbs in their base form, which the suffix tests miss after a plural or a name:
# "The pages and the code use one name", "Five phrases sound exact".
BASE_VERBS = set("use make tell sound rank add give keep hold need take mean send spend carry leave put stack "
                 "follow show say name state stand sit live work come go cost pay vote own hold seem look read".split())
WORD = r"[A-Za-z][A-Za-z'-]*|``"
CLAUSE_END = re.compile(r"\b(what|that|which|who|whom|whose|how|why|where|when|with|for|from|to)\b|[:;(]", I)


def _subject_before(head: list[str], i: int) -> bool:
    prev = head[i - 1]
    if prev in PRONOUN or (len(prev) > 3 and prev.endswith("s") and not prev.endswith("ss")):
        return True
    return prev not in FUNCTION and (i == 1 or head[i - 2] in DET)


def _object_after(head: list[str], i: int) -> bool:
    return i + 1 < len(head) and head[i + 1] not in FUNCTION - DET


def has_verb(sentence: str, mask: str | None = None) -> bool:
    """A rough test for a finite verb in the main clause, for the opening sentence only. `mask`
    is the same sentence with quoted text blanked, so a clause ends outside quotes only. The test
    misses some fragments and some verbs, so its hits are flags."""
    words = [w.lower() for w in re.findall(WORD, sentence)]
    if not words or words[0] in IMPERATIVE:
        return True
    noun = _counted_noun(sentence, words)
    end = CLAUSE_END.search(mask if mask is not None and len(mask) == len(sentence) else sentence, 1)
    head = [w.lower() for w in re.findall(WORD, sentence if end is None else sentence[:end.start()])]
    head_noun = noun
    if re.match(r"\s*[0-9]", sentence):
        # "6529 runs its own Ethereum node": the number is the subject the verb follows. The
        # counted noun ("12 copper pots on a shelf.") moves with it.
        head = ["#"] + head
        head_noun = noun + 1 if noun >= 0 else noun
    for i, w in enumerate(head):
        prev = head[i - 1] if i else ""
        plural = len(prev) > 3 and prev.endswith("s") and not prev.endswith("ss")
        if 0 <= i <= head_noun:
            # The counted noun and the words before it are one noun group: "painted" in "12
            # painted pots on a shelf." is not a verb.
            continue
        if w in AUX or (prev in PRONOUN and w not in FUNCTION):
            return True
        if i and w in IRREGULAR and _subject_before(head, i) and _object_after(head, i):
            return True
        if (i and len(w) > 3 and ((w.endswith("s") and not w.endswith("ss")) or w.endswith("ed"))
                and prev not in FUNCTION and not plural):
            return True
        if i >= 2 and plural and w not in FUNCTION and not w.endswith("ly"):
            return True
        if i and w in BASE_VERBS and prev not in DET:
            return True
    # The main verb can follow a relative clause: "A page where paragraph after paragraph says
    # these words makes another product the reference point."
    for i, w in enumerate(words[1:], 1):
        prev = words[i - 1]
        if (i != noun and len(w) > 3 and w.endswith("s") and not w.endswith(("ss", "us", "is")) and prev not in FUNCTION
                and not (len(prev) > 3 and prev.endswith("s") and not prev.endswith("ss"))):
            return True
    return any(w in AUX for w in words)


QUANTITY = re.compile(
    r"\W*([0-9][0-9,.]*|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|twenty|thirty|forty|"
    r"fifty|hundreds?|thousands?|dozens?|many|several|few|some|all|both|most)\b", I)


def _counted_noun(sentence: str, words: list[str]) -> int:
    """The index in `words` of the noun a sentence opens by counting, or -1. In "Four copper pots
    on a shelf." the "s" of "pots" marks a plural, not a verb. The noun group ends there: a word
    in "s" with an object after it is a verb ("6529 Writer holds the guide")."""
    m = QUANTITY.match(sentence)
    if not m:
        return -1
    rest = [w.lower() for w in re.findall(WORD, sentence[m.end():])]
    offset = len(words) - len(rest)
    for j, w in enumerate(rest[:3]):
        if len(w) > 2 and w.endswith("s") and not w.endswith("ss"):
            after = rest[j + 1] if j + 1 < len(rest) else ""
            return offset + j if not after or after in FUNCTION - DET else -1
    return -1


VERB_LIKE = re.compile(r"^[a-z]+s$")
NOT_VERB = {"its", "this", "is", "was", "has", "his", "us", "as", "yes", "less", "unless", "always", "does"}


def _parallel(sentence: str) -> bool:
    """True for "X does A; Y does B": one semicolon, and the same verb-like word among the
    first five words on each side. Deliberately loose, so its hits are flags."""
    sentence = re.sub(r"\([^()]*\)", "", sentence)
    if sentence.count(";") != 1:
        return False
    left, right = (re.findall(r"[a-z]+", side.lower())[:6] for side in sentence.split(";"))
    shared = {w for w in left[1:] if VERB_LIKE.match(w) and w not in NOT_VERB and not w.endswith("ss")}
    return bool(shared & set(right[1:]))


LIMIT = re.compile(
    r"\b(another matter|only (while|if|when|until|as long as|for as long as)|cannot|can['’]?t|does not|"
    r"do not|doesn['’]?t|don['’]?t|is not|are not|isn['’]?t|aren['’]?t|unless|except|no longer|"
    r"never)\b", I)
NEGATIONS = re.compile(
    r"\b(has no|have no|holds? no|makes? no|calls? no|takes? no|needs? no|cannot|can['’]?t|does not|"
    r"do not|doesn['’]?t|don['’]?t|is not|are not|isn['’]?t|aren['’]?t|never|no longer|nothing|"
    r"nobody)\b", I)
POINT_TO = re.compile(
    r"^\W*(read|see|start with|go to|follow)\b.*?\]\(|"
    r"\]\([^)]*\)\s*(lists?|gives?|explains?|has|have|describes?|covers?|shows?|records?|defines?|sets? out|"
    r"holds?|names?|documents?|tells?|says|ends)\b|"
    r"\b(is|are) (in|on|at) \[[^\]]*\]\([^)]*\)\W*$", I)
# Four kinds of disclaimer. Three kinds in one paragraph is the pile: an honest status line names
# two (audit and deployment).
DISCLAIMERS = {
    "audit": re.compile(
        r"\bpre-audit\b|\bunaudited\b|\bnot (been |yet )?audited\b|\bno (external )?audit\b|"
        r"\bhas not had an? (external )?audit\b", I),
    "deployment": re.compile(
        r"\bnot (deployed|published|live|released) (on|to)\b|\bnot on (ethereum )?(mainnet|npm)\b|"
        r"\b(sepolia|test) only\b|\bonly on sepolia\b|\btest (registr(y|ies)|network|deployments?)\b|\btestnet\b", I),
    "reliance": re.compile(
        r"\b(do not|don['’]?t|never) rely\b|\bbefore you rely\b|\bnot ready\b|\bat your own risk\b|"
        r"\bnot for (production|real)\b", I),
    "denial": re.compile(r"\bit is not the\b|\bis not (the|a|an) [^.]{0,30}\b(record|product|release|version)\b", I),
}
SLOGAN_WORDS = 7
INSTRUCTION = re.compile(rf"(do not|don['’]?t|never|{'|'.join(sorted(IMPERATIVE))})\b", I)


def _caveat(text: str, where: list[int], ctx: Context) -> None:
    said = list(sentences(text))
    limits = [(off, s) for off, s in said if LIMIT.search(s)]
    if len(limits) >= 2 and 3 * len(limits) >= len(said):
        ctx.hit(where[limits[0][0]], "opening-caveat", f"{len(limits)} of {len(said)} sentences limit the claim: {limits[0][1]}")


def _slogan(sentence: str) -> bool:
    s = sentence.strip().strip("*_ ")
    if not s.endswith(".") or "``" in s or ":" in s or re.search(r"[0-9]", s):
        return False
    said = re.findall(WORD, s)
    return 0 < len(said) <= SLOGAN_WORDS and said[0].lower() not in IMPERATIVE


def _rhythm(seq, ctx: Context) -> None:
    """slogan-opener, pointer-ending, disclaimer-pile and negative-close. A paragraph here is
    prose that is not a list item; disclaimer-pile reads list items too."""
    runs: list[list[tuple[int, str]]] = [[]]
    pointers: list[list[tuple[int, str]]] = [[]]
    for i, (k, block) in enumerate(seq):
        if k == "heading":
            pointers.append([])
        if k != "prose":
            runs.append([])
            continue
        text, where = joined(block)
        text = unquoted(text)
        kinds = [name for name, pattern in DISCLAIMERS.items() if pattern.search(text)]
        if len(kinds) >= 3 and ctx.on("disclaimer-pile"):
            ctx.hit(where[0], "disclaimer-pile", f"{', '.join(kinds)}: {text.strip()[:60]}", block[-1][0])
        if LIST_ITEM.match(block[0][1]):
            runs.append([])
            continue
        said = list(sentences(text))
        if len(said) >= 2 and _slogan(said[0][1]):
            runs[-1].append((where[said[0][0]], said[0][1]))
        else:
            runs.append([])
        raw, raw_where = joined(block, lambda line: CODE_SPAN.sub("``", COMMENT.sub("", line)))
        raw = unquoted(raw)
        told = list(sentences(raw))
        if len(told) >= 2 and POINT_TO.search(told[-1][1].strip()):
            pointers[-1].append((raw_where[told[-1][0]], LINK.sub(r"\1", told[-1][1])))
        last = i + 1 == len(seq) or seq[i + 1][0] == "heading"
        if last and ctx.on("negative-close"):
            rest = [LINK.sub(r"\1", s) for _, s in told
                    if not POINT_TO.search(s.strip()) and not INSTRUCTION.match(s.strip(" *_"))]
            negative = [s for s in rest if NEGATIONS.search(s)]
            count = sum(len(NEGATIONS.findall(s)) for s in rest)
            if rest and 3 * len(negative) > 2 * len(rest) and count >= 3:
                ctx.hit(where[0], "negative-close", f"{count} negations: {negative[0].strip()}", block[-1][0])
    if ctx.on("slogan-opener"):
        for run in runs:
            if len(run) >= 2:
                for line, s in run:
                    ctx.hit(line, "slogan-opener", s)
    if ctx.on("pointer-ending"):
        for section in pointers:
            if len(section) >= 2:
                for line, s in section:
                    ctx.hit(line, "pointer-ending", s)
