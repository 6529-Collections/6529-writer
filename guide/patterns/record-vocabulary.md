# Record vocabulary on a visitor page

> Rule `record-vocabulary` · flagged · curatorial

Field names, file names, status values and internal IDs belong to the record, not to the text a visitor reads: `selected_unminted`, `.json`, `OUT-12`, `6529NM-W-0001`, "projection", "evidence class", "entity", "CAIP-19", code in backticks. A visitor needs the repository to follow them. Put them in the Record section at the foot of the page.

Ask: What would a visitor call this, and does the text need it at all?

| | Example |
| --- | --- |
| Flag | "Selected through an acquisition program; unminted" |
| Better | "Coming" |
| Keep | "An object number in the tombstone: 6529NM.2026.003.07." |
| Keep | "Pete Burkeet on Instagram (@pete_burkeet)." A handle after "@" is a name. |
| Keep | "The Coercive Projection Theorem." A capitalized word inside a name is part of the name. |

The Flag and Better rows are from the Museum's language rubric.

The checker matches:

- a code span, a snake_case word, and a file name ending `.json`, `.md`, `.yml` or `.py`;
- IDs such as `OUT-` and `OBJ-`, `6529NM-` record IDs and CAIP numbers;
- the words "projection", "evidence class", "source class", "record type", "entity", "data model", "schema", "payload", "manifest" and "commit hash";
- chain data written out in prose: a hash or address from `0x` and eight hex digits on, an `eip155:` chain ID, and a field path such as `parts[1].content`;
- a block number of any length after "block": "block 400", "block 12,345,678";
- the record's names for its own layers: "chain identity", "evidence register", "verification boundary" and "manifestation".

It leaves "API" alone, which the Museum's sources pages name when they say how a fact was read. It
also leaves a handle after "@", and a capitalized word inside a name: after a plain word, and next
to another capitalized word, as in "XML Schema". The capital of a sentence's first word does not
count, so "The Record Type identifies the stored field" is a hit, and so is a field label in bold,
such as "**Record type:**".
