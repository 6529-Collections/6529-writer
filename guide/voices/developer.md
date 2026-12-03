# Developer

Code comments, error and log messages, commit messages, pull request descriptions and the READMEs
in code folders are written for the next person to change the code. That reader has the code open,
checks a claim against it, and acts on it if it holds. An agent's hand-over report is written for
the person who asked for the work. The core guide holds; these rules add to it.

## Comments say why

A comment says why, or what the code cannot show: a limit, an invariant, a unit, an error the
caller must handle. It does not restate the code, narrate a change ("now uses X instead of Y") or
tell how the code was reviewed. A doc comment says what a function does for its caller. A TODO
names what is missing and why it waits.

- Bad: `// Loop over the top-level members and hash each one.`
- Good: `// Only the matched member is verified: a forged envelope around a real payload still matches.`

A comment that promises a guarantee states its boundary: "de-duplicates within one page of
results", not "guarantees de-duplication".

## Errors and logs say what failed and carry the value

An error names what failed, with the value it read, and what to do next when that is not obvious.
A checker error carries its code and the path. "Invalid input" and "Something went wrong" give the
reader nothing to act on.

- Bad: "Invalid configuration."
- Good: "download_connections must be from 1 to 64; got 128"

A log line is read during an incident, by someone who did not write the code. It names the
operation, the identifiers that let them find the record, and the outcome.

## Commits

A commit's first line names the area, then what changed, in at most 72 characters:
"verify: say whether the digest covers the whole file or one member". The body says why, and what
the change costs or risks. It does not list every file touched.

`6529-writer commit-msg` checks a commit message: the first line against the
[commit-subject](../patterns/commit-subject.md) rule, and the body against the developer voice's
word and phrase rules. A repository runs it as a commit-msg hook through pre-commit, as
[the page on running the check](../../docs/ci.md) shows.

## Pull requests

A pull request description says what changed and why, which checks ran with their output, and
what the change could make a user verify, sign or send wrongly. "Updated parser.ts and fixed
tests" tells a reviewer nothing they cannot see in the diff. Say what behaves differently.

## Code READMEs

A README in a code folder says what the code does and for whom, how to run it, what it needs
first, and how it was tested. Run every command in it from a clean checkout before you write it
down. Show the output that matters, and say what failure looks like.

## Hand-over reports

An agent's report to the person who asked for the work says what changed, what was run and what
it printed, and what was not done or not verified. A check that failed is reported with its
output. A report that says "all checks pass" when one was skipped is untrue.

## Address the reader

READMEs and procedures address the reader as "you", in the present tense: "You run the checks
before you push." Comments and errors state facts about the code and need no address.
