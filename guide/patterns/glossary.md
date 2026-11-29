# Words the glossary retires

> Rule `glossary` · strict · all voices

Each repository's glossary names one word for each idea and lists the words it does not use, with the reason. A retired word on a page gives one thing two names, or brings back a claim the project decided was untrue, such as "immutable record" for a record the owner can delete.

Ask: Which glossary term names this, and does the sentence still hold with it?

| | Example |
| --- | --- |
| Flag | "The owner can retract a version." |
| Better | "The owner can delete a version. Its hash and lineage stay in state." |
| Keep | "The glossary itself, which lists the words it retires; the config names it under `word_lists`." |

The Flag and Better rows follow the glossary of 6529 Provenance.

The checker matches: Each phrase in the first column of the table under the glossary's "Words we do not use" heading, plus the patterns the config lists under `glossary_patterns`. It runs when the config names a glossary, lists `glossary_patterns`, or both; the rule uses the union.
