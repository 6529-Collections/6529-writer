# Slogans at the head of paragraphs

> Rule `slogan-opener` · flagged · all voices but interface and curatorial

Two paragraphs in a row that open with a short slogan ("Nobody grants access." "The institution keeps the authority to curate.") before the sentences that explain it read like a pitch. Open on the fact the paragraph is about. The curatorial voice is exempt by an editorial choice: the Museum's standard builds a paragraph on a short claim, and the judge grades that shape there. On the 0.1.0 test set the rule had 4 curatorial hits, 1 of them on passing text. Since 0.9.1 the rule is flagged: a short opening of fact, such as "The project began with a leaflet.", has the same shape as a slogan.

Ask: What fact is the slogan gesturing at?

| | Example |
| --- | --- |
| Flag | "Nobody grants access. Any museum can deploy a registry. / The owner keeps control. Only its Safe can write." |
| Better | "Any museum, collection or archive can deploy its own registry, and anyone can read every record from an Ethereum node." |
| Keep | "One short sentence used once, as a verdict." |

The Flag row is from the README of 6529 Provenance before its rewrite of 28 November 2026.

The checker matches two or more paragraphs in a row, each of two sentences or more, whose first sentence is a slogan. A slogan here ends with a full stop, has seven words or fewer, holds no code, number or colon, and does not start with an instruction. A paragraph that is one short sentence is a verdict, not a slogan before its explanation, so it ends the run.
