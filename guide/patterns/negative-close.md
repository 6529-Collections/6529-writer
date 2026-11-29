# A section that ends on negations

> Rule `negative-close` · strict · all voices but interface

A section that ends "It has no X, makes no Y and cannot be Z" leaves the reader with what the thing is not. Say what that gives the reader.

Ask: What does the reader get because of these absences?

| | Example |
| --- | --- |
| Flag | "It has no payable function, makes no external call and cannot be upgraded." |
| Better | "It holds no money and makes no call, so the rules a reader checks today are the rules it runs." |
| Keep | Instructions such as "Do not open a public issue." |

The Flag and Better rows are from the checker's tests in 6529 Provenance.

The checker matches: The last paragraph of a section or of the opening, when more than two thirds of its claims are negations and it has three or more in all. Pointers and instructions are not claims.
