# SPDX-License-Identifier: Apache-2.0
"""The commit-message check: the developer voice's rules for a commit's first line and body."""

from __future__ import annotations

import re

from . import rules

SUBJECT = re.compile(r"^[A-Za-z0-9][\w./{}@ -]*: \S")
SLOP = re.compile(
    r"^(update|updates|updated|fix|fixes|fixed|refactor|refactored|improve|improved|improvements?|change|changes|"
    r"misc|wip|cleanup|clean up|tweak|tweaks|minor|stuff)( (the )?(files?|code|stuff|things|docs|tests|changes|"
    r"fixes|readme|it))?\.?$", re.I)
SKIP = re.compile(r"^(Merge |Revert \"|fixup! |squash! |amend! )")
# The emoji the `emoji` rule finds, flags and keycaps included, and emoji codes such as ":sparkles:".
EMOJI = re.compile(rules.EMOJI.pattern + "|:[a-z_]+:")
MAX = 72


def check_message(message: str, rel: str = "COMMIT_EDITMSG") -> tuple[list[dict], str]:
    """Hits on the first line, and the body as Markdown text for the word rules."""
    # `git commit -v` and `commit.verbose` append the diff below a scissors line
    # ("# ------------------------ >8 ------------------------"). The line starts
    # with `#`, so the comment filter alone would keep the diff as part of the body.
    # Git cuts the message there before it saves it; the check reads the same message.
    cut = re.search(r"^#? ?-+ >8 -+$", message, re.M)
    if cut:
        message = message[: cut.start()]
    lines = [line for line in message.split("\n") if not line.startswith("#")]
    while lines and not lines[0].strip():
        lines.pop(0)
    if not lines:
        return [], ""
    subject = lines[0].rstrip()
    body = "\n".join(line for line in lines[1:] if not re.match(r"^[A-Za-z-]+: .+@", line))
    hits: list[dict] = []
    if SKIP.match(subject):
        return hits, ""

    def hit(text: str) -> None:
        hits.append({"file": rel, "line": 1, "end": 1, "rule": "commit-subject", "text": text, "voice": "developer"})

    if len(subject) > MAX:
        hit(f"{len(subject)} characters; the first line takes at most {MAX}: {subject}")
    topic = subject.split(": ", 1)[1] if ": " in subject else subject
    if SLOP.match(topic.strip()):
        hit(f"says nothing a reader can check: {subject}")
    elif not SUBJECT.match(subject):
        hit(f"no area before the change (\"area: what changed\"): {subject}")
    if EMOJI.search(subject):
        hit(f"an emoji or emoji code in the first line: {subject}")
    if subject.endswith("."):
        hit(f"the first line ends with a period: {subject}")
    return hits, body
