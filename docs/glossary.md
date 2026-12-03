# Glossary

Use the one name below for each idea in 6529 Writer's pages, code and messages.

| Term | Meaning |
| --- | --- |
| 6529 Writer | The writing guide that 6529 repositories share, with its checker and its language judge. It is also the name under which a Claude agent maintains this repository and grades for its owner, punk6529 on GitHub. |
| Voice | The kind of text a rule applies to, named for what the text is for: developer, solidity, technical, interface, editorial or curatorial. A repository maps folders and JSON fields to voices. |
| Core guide | The rules every voice follows, in `guide/core.md`. |
| Pattern | One fault a reader can see, with its page in `guide/patterns/`, an ID, a status, the voices it runs in and a question for the writer. |
| Rule | A test that the checker, `6529-writer check`, runs for one pattern. A rule's ID is its pattern's ID. |
| Strict | A rule that fails CI when it hits a changed line. A pattern page gives each rule's default status; the `strict`, `raise` and `relax` keys of a repository's config change it for that repository. |
| Flagged | A rule that prints a hit for a person to read and fails nothing, unless a repository raises it to strict. |
| Judge only | A pattern no rule can find; the language judge grades it. |
| Hit | One place a rule matched, with its file, line and rule. |
| Opt-out | An HTML comment that keeps text a rule hits, naming the rule and the reason. Inside a paragraph, list item or table it covers that block; on lines of its own it covers the next block. |
| Language judge | A language model that grades text on the rubric in `judge/rubric.md`, given the grading prompt in `judge/prompt.md`, the core guide, the voice's page and graded examples from the calibration set. |
| Grade | The judge's score for a text, from 1 to 10. A text passes at 8. |
| Cap | The highest grade a text can get with a given fault: 1 for an untrue statement or a placeholder, 3 for a raw internal status or field name, 5 for machine or process text, 7 for a banned pattern. |
| Untrue statement | A claim the record contradicts, or that its cited source shows false. |
| Test set | The labeled passages in `testset/` that `tools/measure.py` measures the rules against. Five rules need input the set does not hold. |
| Calibration set | The graded texts in `judge/calibration/passages.jsonl`. `6529-writer judge score` compares a model's grades on them with the recorded grades, and a person relies on a model as the language judge only after the command prints `calibrated`. |
| Precision, label precision | The share of a rule's hits that land on text labeled fail, or on passing text where an adjudication found the fault the rule names. [The precision page](precision.md#each-rule) calls it label precision and shows how hits are counted. |
| Adjudication | A ruling in `testset/adjudications.jsonl`, with who ruled and why, that a hit on a passing passage found the fault the rule names. |

## Words we do not use

| Instead of | Write | Why |
| --- | --- | --- |
| writer profile, profile | voice | One name for the idea; a voice is the kind of text, not a person |
| blocking, error rule | strict | One name for a rule that fails CI |
| advisory, warning rule | flagged | One name for a rule that prints and fails nothing |
| AI detector, LLM detector | the checker | It finds faults a reader can see; it says nothing about who wrote a text |
| lint, linter | check, the checker | The command is `6529-writer check` |
