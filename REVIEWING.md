# Reviewing 6529 Writer

In a repository that adopts 6529 Writer, a strict rule fails a pull request on a line the pull
request changes. A reviewer of 6529 Writer checks three things. The guide says what the rules do,
each rule finds what its page says it finds, and no strict rule fails text the guide passes.

| Read, in this order | What it holds |
| --- | --- |
| [README.md](README.md) | What 6529 Writer does, its status, and how a repository adopts it |
| [guide/core.md](guide/core.md) and [guide/voices/](guide/voices/) | The rules for every text, and what each voice adds or overrides |
| [guide/patterns/](guide/patterns/) | One page per pattern, including each "judge only" pattern, which has no rule: its status, its voices, its question and its examples |
| [`src/writer6529/rules.py`](src/writer6529/rules.py) | How each rule finds its hits; every exception names its reason in a comment |
| [`src/writer6529/check.py`](src/writer6529/check.py), [`config.py`](src/writer6529/config.py) | How a file is read, which voice it gets, and how opt-outs and JSON fields work |
| [tests/](tests/) | Each rule's cases, the pattern pages' examples run as tests, and the command run in a throwaway repository |
| [testset/README.md](testset/README.md) and [docs/precision.md](docs/precision.md) | Where the labeled passages come from, and each rule's hits and false hits on them |
| [judge/](judge/) | The rubric, the grading prompt, the calibration set and how a model is checked against it |
| [docs/ci.md](docs/ci.md), [action.yml](action.yml), [.github/workflows/](.github/workflows/) | How the check runs in CI, and what a pull request in an adopting repository sees |
| [SECURITY.md](SECURITY.md) | What the checker trusts and its known limits |

## Run it

From the root of a clone, with Python 3.10 or later and git:

```bash
python -m unittest discover -s tests
python tools/measure.py --check
PYTHONPATH=src python -m writer6529 check
PYTHONPATH=src python -m writer6529 guide --voice curatorial
```

The tests pass when the last line reads `OK`. `measure.py --check` exits 0 when every threshold
holds and `docs/precision.md` matches what it generates, and prints what failed otherwise. The check
ends on a count line, `0 hits in 0 of 100 files` when the pages pass. The last command prints the
core guide, the curatorial voice and every pattern that runs in it as one Markdown text.

## Report what you find

Report a security issue privately, as [SECURITY.md](SECURITY.md#report-a-vulnerability)
describes. A false alarm, a missed fault or a rule change is an issue, under the rules in
[CONTRIBUTING.md](CONTRIBUTING.md).
