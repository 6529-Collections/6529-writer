# Alternatives before the subject

> Rule `defensive-heading` · strict · all voices but interface

A heading about alternatives, "why not X", "X vs Y" or "compared with" early on a page makes another product the reference point before the reader knows what this one does. Say what the design gives its users first. A comparison goes last, briefly, without arguing, and never in a README.

Ask: What does the reader need to know about this design before a comparison means anything?

| | Example |
| --- | --- |
| Flag | A design page whose second section is "Alternatives", and a README section "Why not EAS". |
| Better | "Sections that each name a choice and what it gives the reader, then one closing section that compares the design with the Ethereum Attestation Service." |
| Keep | "A page whose whole job is the comparison, with an opt-out that says so." |

The Flag and Better rows are from the provenance writing guide.

The checker matches a heading with "why not", "alternatives", "comparison", "compared with", "vs", "versus", "instead of", "unlike" or "other systems". It counts before the last third of a page's H2 sections, and in any section heading of a README. A page's title is not read. "Comparison" counts only alone or with "with", "to", "of" or "between", so "Comparison operators" passes.
