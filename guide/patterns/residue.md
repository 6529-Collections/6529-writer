# Chat residue and unfinished copy

> Rule `residue` · flagged · all voices

Text copied from a chat with a model can carry the chat with it: "Certainly! Here's a polished version", "Let me know if you want a shorter one", "As an AI", "As of my last update". Unfinished copy carries its scaffolding: a citation token such as `turn0search3`, a placeholder such as "[Insert a quote from the artist here]", "[fact: first year]", TODO, TK or lorem ipsum. Each one tells a reader nobody finished the text.

Ask: Who is this line addressed to: the reader, or the person who asked for the draft?

| | Example |
| --- | --- |
| Flag | "Certainly! Here's the label for the work. Let me know if you'd like it shorter." |
| Better | "The label alone." |
| Keep | "A quoted conversation, a template under a folder the config freezes, or a page about the checker itself." |

Examples are illustrative.

The checker matches:

- chat openers and closers, assistant self-reference and knowledge-cutoff phrases;
- citation tokens of the forms `turn0search3`, `citeturn` and `【...†source】`;
- square-bracket placeholders that begin "Insert", "Add", "TBD", "fact:", "citation needed" or "placeholder";
- TODO, TBD, TK, XXX, FIXME and lorem ipsum as words.

Code and quoted text are skipped.
