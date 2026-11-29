# SPDX-License-Identifier: Apache-2.0
"""Reading Markdown the way a reader reads it: blocks, sentences and the text a rule should see.

Ported from the writing check of 6529-Collections/6529-provenance-app (tools/check_writing.py),
which adapted 6529 AI's. Three additions: YAML front matter is skipped, footnote definitions are
their own kind of block ("note"), and a voice can treat italic spans as titles.
"""

from __future__ import annotations

import re
from typing import Callable, Iterator

Block = list[tuple[int, str]]

LINK = re.compile(r"\[([^\]]*)\]\([^)]*\)")
MD_LINK = re.compile(r"\[([^\]]*)\]\(([^)#]*\.md)(#[^)]*)?\)|\[([^\]]*)\]\((#[^)]*)\)")
ANY_LINK = re.compile(r"(?<!!)\[[^\]]*\]\([^)]*\)")
IMAGE = re.compile(r"!\[[^\]]*\]\([^)]*\)|\[!\[[^\]]*\]\([^)]*\)\]\([^)]*\)")
COMMENT = re.compile(r"<!--.*?-->", re.S)
CODE_SPAN = re.compile(r"`[^`]*`")
FOOTNOTE_REF = re.compile(r"\[\^[^\]\s]+\](?!:)")
FOOTNOTE_DEF = re.compile(r"^\[\^[^\]\s]+\]:\s*")
QUOTED = re.compile(r"\"[^\"]{0,600}\"|“[^”]{0,600}”")
# An italic span: *Title* or _Title_, not a bold ** or a list marker.
ITALIC = re.compile(r"(?<![*\w])\*(?!\s|\*)([^*\n]{1,200}?)(?<!\s)\*(?![*\w])|(?<![_\w])_(?!\s|_)([^_\n]{1,200}?)(?<!\s)_(?![_\w])")
SENTENCE = re.compile(r"(?<=[.!?])\s+")
LIST_ITEM = re.compile(r"^([-*+]|[0-9]+[.)]) ")


class Fences:
    """Tracks fenced code blocks the way CommonMark opens and closes them, inside list items too.

    An opening fence is 3 or more backticks or tildes, indented at most 3 spaces past its
    container; a backtick fence's info string has no backtick. Only a line of the same character,
    at least as long as the opening fence, indented at most 3 spaces past the same container and
    followed by nothing but spaces, closes the block.

    The container is the content of the innermost open list item, found from list-item lines
    (`-`, `*`, `+` or a number followed by `.` or `)`): its indentation is the marker's
    indentation plus the marker and the spaces after it. A non-blank line indented less than the
    container ends that item. Block quotes are not tracked. A fence that sits more than 3 spaces
    past every known container is measured from its own indentation.
    """

    OPEN = re.compile(r"^( *)(`{3,}|~{3,})(.*)$")
    CLOSE = re.compile(r"^( *)(`{3,}|~{3,}) *$")
    ITEM = re.compile(r"^( *)([-*+]|[0-9]{1,9}[.)])( +)\S")

    def __init__(self) -> None:
        self.fence: tuple[str, int, int] | None = None
        self.items: list[int] = []

    def _container(self, indent: int) -> int:
        for start in reversed(self.items):
            if start <= indent:
                return start
        return 0

    def step(self, line: str) -> bool:
        """Feeds one line. True when the line is a fence or inside a code block."""
        line = line.expandtabs(4)
        indent = len(line) - len(line.lstrip(" "))
        if self.fence is not None:
            char, length, container = self.fence
            if container and line.strip() and indent < container:
                # A line less indented than the list item ends the item, and an unclosed fence
                # inside it with it; the line itself is read outside the fence.
                self.fence = None
            else:
                m = self.CLOSE.match(line)
                if m and m.group(2)[0] == char and len(m.group(2)) >= length and container <= len(m.group(1)) <= container + 3:
                    self.fence = None
                return True
        if not line.strip():
            return False
        while self.items and indent < self.items[-1] and not self.ITEM.match(line):
            self.items.pop()
        item = self.ITEM.match(line)
        if item:
            while self.items and self.items[-1] > len(item.group(1)):
                self.items.pop()
            content = len(item.group(1)) + len(item.group(2)) + len(item.group(3))
            self.items.append(content)
            return self._open(line[content:], content)
        container = self._container(indent)
        if indent - container > 3:
            container = indent
        return self._open(line[container:], container)

    def _open(self, text: str, container: int) -> bool:
        m = self.OPEN.match(text)
        if m and len(m.group(1)) <= 3 and not (m.group(2)[0] == "`" and "`" in m.group(3)):
            self.fence = (m.group(2)[0], len(m.group(2)), container)
            return True
        return False


def front_matter(lines: list[str]) -> int:
    """The number of lines a YAML front matter block takes at the top of the page, or 0."""
    if not lines or lines[0].strip() != "---":
        return 0
    for n, line in enumerate(lines[1:], 2):
        if line.strip() in ("---", "..."):
            return n
    return 0


def items(lines: list[str]) -> Iterator[tuple[str, Block]]:
    """Yield (kind, [(line number, raw text)]) in page order.

    Kinds: "heading", "prose" (a paragraph or a list item, its lines together), "quote"
    (block-quote lines), "table" (one row), "note" (a footnote definition) and "comment" (an
    HTML comment on lines of its own). Code blocks and front matter are skipped."""
    fences = Fences()
    block: Block = []
    kind = "prose"
    in_comment: Block | None = None
    skip = front_matter(lines)
    for n, raw in enumerate(lines, 1):
        if n <= skip:
            continue
        stripped = raw.strip()
        if in_comment is not None:
            in_comment.append((n, stripped))
            if "-->" in stripped:
                yield "comment", in_comment
                in_comment = None
            continue
        if fences.step(raw):
            if block:
                yield kind, block
                block = []
            continue
        is_quote = stripped.startswith(">")
        is_note = FOOTNOTE_DEF.match(stripped) is not None
        starts_item = LIST_ITEM.match(stripped) is not None
        own_comment = stripped.startswith("<!--") and (stripped.endswith("-->") or "-->" not in stripped)
        if (not stripped or stripped.startswith("#") or stripped.startswith("|") or starts_item or own_comment
                or is_note or (block and is_quote != (kind == "quote"))):
            if block:
                yield kind, block
                block = []
        if own_comment:
            if "-->" in stripped:
                yield "comment", [(n, stripped)]
            else:
                in_comment = [(n, stripped)]
        elif stripped.startswith("|"):
            yield "table", [(n, stripped)]
        elif stripped.startswith("#"):
            yield "heading", [(n, stripped)]
        elif stripped:
            if not block:
                kind = "quote" if is_quote else ("note" if is_note else "prose")
            block.append((n, stripped))
    if block:
        yield kind, block
    if in_comment:
        yield "comment", in_comment


def strip_titles(text: str) -> str:
    """Blank italic spans, keeping lengths, for voices where italics mark a title."""
    return ITALIC.sub(lambda m: m.group(0)[0] + " " * (len(m.group(0)) - 2) + m.group(0)[-1], text)


def prose(line: str) -> str:
    """The line as a reader reads it: comments, link targets, footnote markers and code spans out."""
    line = FOOTNOTE_DEF.sub("", line)
    return CODE_SPAN.sub("``", LINK.sub(r"\1", FOOTNOTE_REF.sub("", COMMENT.sub("", line))))


def unquoted(text: str) -> str:
    """The text with what sits inside double quotes blanked, so a quoted fault is not a fault.
    Lengths stay the same, so each character keeps its line."""
    return QUOTED.sub(lambda m: m.group(0)[0] + " " * (len(m.group(0)) - 2) + m.group(0)[-1], text)


def joined(block: Block, fn: Callable[[str], str] = prose) -> tuple[str, list[int]]:
    """One text per block, with the line each character came from, so a phrase that wraps onto
    the next line is still found."""
    text, where = "", []
    for n, line in block:
        part = fn(line) + " "
        text += part
        where += [n] * len(part)
    return text, where


def sentences(text: str) -> Iterator[tuple[int, str]]:
    """Yield (offset, sentence) for each sentence of `text`."""
    pos = 0
    for s in SENTENCE.split(text):
        start = max(text.find(s, pos), 0)
        pos = start
        if s.strip():
            yield start, s


def heading_text(raw: str) -> tuple[int, str]:
    level = len(raw) - len(raw.lstrip("#"))
    return level, prose(raw.lstrip("#").strip())
