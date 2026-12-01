# Semicolon runs

> Rule `semicolons` · flagged · technical, solidity, developer and editorial

Three or more semicolons in one sentence make a list the reader has to parse as prose. Use a list, or several sentences. The rule does not run in the curatorial voice, where a semicolon joining a fact to its qualification is an allowed shape. On the 0.1.0 test set, 17 of its 25 curatorial hits landed on passing text.

Ask: Which clauses belong together, and which are a list?

| | Example |
| --- | --- |
| Flag | "The grid grows; the colors change; the work evolves; the viewer participates." |
| Better | "The grid adds a cell each second, and the palette moves from blue to red over an hour." |

Examples are illustrative.

The checker matches: A sentence with three or more semicolons.
