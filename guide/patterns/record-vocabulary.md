# Record vocabulary on a visitor page

> Rule `record-vocabulary` · flagged · curatorial

Field names, file names, status values and internal IDs belong to the record, not to the text a visitor reads: `selected_unminted`, `.json`, `OUT-12`, `6529NM-W-0001`, "projection", "evidence class", "entity", "CAIP-19", code in backticks. A visitor needs the repository to follow them. Put them in the Record section at the foot of the page.

Ask: What would a visitor call this, and does the text need it at all?

| | Example |
| --- | --- |
| Flag | "Selected through an acquisition program; unminted" |
| Better | "Coming" |
| Keep | "An object number in the tombstone: 6529NM.2026.003.07." |

The Flag and Better rows are from the Museum's language rubric.

The checker matches: A code span, a snake_case word, a file name ending `.json`, `.md`, `.yml` or `.py`, IDs such as `OUT-` and `OBJ-`, `6529NM-` record IDs, CAIP numbers, and the words "projection", "evidence class", "source class", "record type", "entity", "data model", "schema", "payload", "manifest" and "commit hash".
