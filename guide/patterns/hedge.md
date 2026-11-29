# Hedges

> Rule `hedge` · flagged · all voices but curatorial

"May", "might", "could", "should", "generally", "typically" and "will" each soften or postpone a claim. Some claims need it; most need the condition under which they hold instead. "Will" for a feature describes a plan as if it were built. The rule does not run in the curatorial voice: a Museum text states uncertainty on purpose, and on the 0.1.0 test set 28 of its 49 curatorial hits landed on passing text. `hedge-pile` catches the stacked hedges the Museum's rubric bans. A capitalized "May" or "Will" in mid-sentence is a month or a name, and passes.

Ask: Under what condition does the claim hold, and can the sentence say so?

| | Example |
| --- | --- |
| Flag | "The registry will support signed artist statements." |
| Better | "The registry accepts writes only from its owner and publisher keys. Artist signatures are not part of it." |
| Keep | "A publisher key may publish only while the owner has not revoked it": "may" as permission. |

The Flag and Better rows are from the provenance writing guide.

The checker matches: "may", "might", "could", "should", "generally", "typically", "will", "aims to", "is designed to".
