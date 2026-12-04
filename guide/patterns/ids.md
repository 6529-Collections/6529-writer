# Internal IDs and section signs

> Rule `ids` · strict · all voices

A decision number, a ticket ID, a release-candidate tag or a section sign sends the reader to a record they cannot open: "D148", "P53", "rc.15", "§3". Say what the number stands for. A rule ID from a published specification, such as `PUB-3`, is fine in code font, and so is a version tag a reader can check out. A camera model after its maker, such as "Nikon D750", is a catalogue fact, and a link labeled with a section sign takes the reader to the section.

Ask: What does the number stand for, said in words?

| | Example |
| --- | --- |
| Flag | "As agreed in finding 14 (D61), the preimage is now unambiguous." |
| Better | "Record types are upper-case ASCII, so one preimage cannot come from two subjects." |
| Keep | "Wikidata's property P245 and item Q372899, which name public records anyone can open; a quarter such as Q4 2026." |
| Keep | "As submitted: Nikon D750 at 24 mm, 30-second exposure." |
| Keep | "ADRs: [ADR 0001 §8](../adr/0001.md#8) and [§10](../adr/0001.md#10)." |

The Flag and Better rows are from the provenance writing guides. The Keep row is from the Museum's essay on museum standards.

The checker matches:

- `D` with two or three digits, `P` with one to three and `Q` with one or two;
- `DEV-` and `BUG-` numbers;
- a section sign before a digit;
- `rc.` with a number, and "hook" with a number.

It skips:

- a P or Q number within 80 characters of "Wikidata", ULAN, AAT, TGN or Getty, which is a Wikidata ID;
- a P or Q number right after "property" or "item" ("item Q372899"); "queue Q7" a few words after "item" is still a hit;
- a section sign right after a named document a reader can open, with its number or version ("ADR 0001 §8", "RFC 2119 §3", "EIP 712 §4", "WCAG 2.2 §3");
- `rc.` inside a version number a user installs ("0.1.0-rc.2").
