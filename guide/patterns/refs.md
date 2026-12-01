# Design references in parentheses

> Rule `refs` · flagged · all voices but interface

A parenthesis that lists design references ("(D61, §3.2; P40)") is a pointer into records the reader cannot open.

Ask: What do the references say, in a clause the reader can follow?

| | Example |
| --- | --- |
| Flag | "The manifest follows the new rule (D61, P40)." |
| Better | "Every failure code has a test vector." |

Examples are illustrative.

The checker matches: Parentheses holding a section sign, a `D` number or a `P` number, and a comma or semicolon before or after it: "(D61, P40)", "(shelf 3, §4)".
