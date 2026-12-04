# An opening spent on limits

> Rule `opening-caveat` · flagged · all voices but interface

An opening paragraph that spends two or more of its sentences, a third of it or more, on what the thing cannot do has not yet said what it does. The limits matter, and they belong in their own section or beside the claim they limit. Since 0.9.1 the rule is flagged: the opening of a policy states its rules, and a rule's "unless" or "is not" has the same shape as a caveat.

Ask: What does the thing do, said before any limit?

| | Example |
| --- | --- |
| Flag | "The registry stores hashes. The content is another matter: it stays fetchable only while someone pins it. Content on Arweave cannot be taken down." |
| Better | "The registry stores each version's hash. Anyone can read it from a node. A deleted version cannot be restored." |
| Keep | "Unrestricted gifts of ETH may be accepted without a vote; restricted funding needs approval first, unless the Network approves an exception. An unsolicited transfer is not an accepted gift." The opening of a policy. |

The Flag and Better rows are from the checker's tests in 6529 Provenance.

The checker matches: Sentences in the opening paragraph with "cannot", "does not", "only while", "unless", "except", "no longer", "never" or "another matter".
