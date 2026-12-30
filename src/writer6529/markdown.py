# SPDX-License-Identifier: Apache-2.0
"""Reading Markdown the way a reader reads it: blocks, sentences and the text a rule should see.

Ported from the writing check of 6529-Collections/6529-provenance-app (tools/check_writing.py),
which adapted 6529 AI's. Additions: YAML front matter, indented code and HTML comments that span
lines are skipped; footnote definitions, with their indented continuations, are their own kind of
block ("note"); a voice can treat italic spans as titles.

The reader follows CommonMark for the constructs 6529 pages use. It does not handle HTML blocks,
link reference definitions or setext headings; text in them is read as prose.
"""

from __future__ import annotations

import re
from typing import Callable, Iterator

Block = list[tuple[int, str]]

LINK = re.compile(r"\[([^\]]*)\]\(([^)]*)\)")
MD_LINK = re.compile(r"\[([^\]]*)\]\(([^)#]*\.md)(#[^)]*)?\)|\[([^\]]*)\]\((#[^)]*)\)")
ANY_LINK = re.compile(r"(?<!!)\[[^\]]*\]\([^)]*\)")
IMAGE = re.compile(r"!\[[^\]]*\]\([^)]*\)|\[!\[[^\]]*\]\([^)]*\)\]\([^)]*\)")
COMMENT = re.compile(r"<!--.*?-->", re.S)
# A comment inside a paragraph: it may cross line breaks, never a blank line.
INLINE_COMMENT = re.compile(r"<!--(?:(?!\n[ \t]*\n).)*?-->", re.S)
# A code span opens and closes with backtick runs of the same length: `a`, ``a`b``.
CODE_SPAN = re.compile(r"(?<!`)(`+)(?!`).+?(?<!`)\1(?!`)")
# The same, across the line breaks of one paragraph: a span that opens on one line and closes on
# a later one.
CODE_SPAN_LINES = re.compile(CODE_SPAN.pattern, re.S)
FOOTNOTE_REF = re.compile(r"\[\^[^\]\s]+\](?!:)")
FOOTNOTE_DEF = re.compile(r"^\[\^[^\]\s]+\]:\s*")
QUOTED = re.compile(r"\"[^\"]*\"|“[^”]*”")
# An italic span: *Title* or _Title_, not a bold ** or a list marker. A title is short: a span of
# more than 1,000 characters is emphasis, such as a paragraph set in italics, and the rules read it.
ITALIC = re.compile(r"(?<![*\w])\*(?!\s|\*)([^*\n]{1,1000}?)(?<!\s)\*(?![*\w])|(?<![_\w])_(?!\s|_)([^_\n]{1,1000}?)(?<!\s)_(?![_\w])")
SENTENCE = re.compile(r"(?<=[.!?])\s+")
LIST_ITEM = re.compile(r"^([-*+]|[0-9]+[.)]) ")
ATX = re.compile(r"^#{1,6}(\s|$)")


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
    """The number of lines a YAML front matter block takes at the top of the page, or 0. The
    block needs at least one `key: value` line, so two thematic breaks are not front matter."""
    if not lines or lines[0].strip() != "---":
        return 0
    for n, line in enumerate(lines[1:], 2):
        if line.strip() in ("---", "..."):
            body = lines[1:n - 1]
            return n if any(re.match(r"^[A-Za-z0-9_-]+\s*:", b) for b in body) else 0
    return 0


def mask_inline_comments(lines: list[str]) -> list[str]:
    """The lines with every HTML comment that starts after other text blanked out, across lines
    too, so the rules do not read it. A comment on lines of its own is left for `items`."""
    # Comments are found in a copy with fenced code and code spans blanked, so a `<!--` shown as
    # code opens nothing. An inline comment lives inside one paragraph: it cannot cross a blank
    # line, so an unclosed `<!--` hides no later paragraph.
    fences = Fences()
    search = []
    for line in lines:
        if fences.step(line):
            search.append(" " * len(line))
        else:
            search.append(CODE_SPAN.sub(lambda c: " " * len(c.group(0)), line))
    text = "\n".join(search)
    out = list("\n".join(lines))
    for m in INLINE_COMMENT.finditer(text):
        line_start = text.rfind("\n", 0, m.start()) + 1
        if not text[line_start:m.start()].strip():
            continue
        for i in range(m.start(), m.end()):
            if out[i] != "\n":
                out[i] = " "
    return "".join(out).split("\n")


def items(lines: list[str]) -> Iterator[tuple[str, Block]]:
    """Yield (kind, [(line number, raw text)]) in page order.

    Kinds: "heading", "prose" (a paragraph or a list item, its lines together), "quote"
    (block-quote lines), "table" (one row), "note" (a footnote definition and its indented
    continuation) and "comment" (an HTML comment on lines of its own). Fenced and indented code
    and front matter are skipped."""
    fences = Fences()
    block: Block = []
    kind = "prose"
    in_comment: Block | None = None
    in_indented = False
    after_note = False  # The last block was a note, with only blank lines since.
    skip = front_matter(lines)
    for n, raw in enumerate(lines, 1):
        if n <= skip:
            continue
        stripped = raw.strip()
        if in_comment is not None:
            in_comment.append((n, stripped))
            if "-->" in stripped:
                # The text after the closer belongs to the page, not to the comment.
                after = stripped.split("-->", 1)[1]
                if after.strip():
                    tail = (n, after.strip())
                    block_start = len(block)
                    block.append(tail)
                    if block_start == 0:
                        kind = "prose"
                    yield "comment", in_comment
                    in_comment = None
                    continue
                yield "comment", in_comment
                in_comment = None
                continue
            continue
        expanded = raw.expandtabs(4)
        indent = len(expanded) - len(expanded.lstrip(" "))
        if in_indented:
            if not stripped or indent >= 4:
                continue
            in_indented = False
        if fences.fence is None and not block and stripped and indent >= 4 and not fences.items:
            if after_note:
                # An indented paragraph after a footnote continues the footnote.
                kind = "note"
                block.append((n, stripped))
                continue
            in_indented = True
            continue
        if fences.step(raw):
            if block:
                yield kind, block
                block = []
            after_note = False
            continue
        is_quote = stripped.startswith(">")
        is_note = FOOTNOTE_DEF.match(stripped) is not None
        is_heading = ATX.match(stripped) is not None
        starts_item = LIST_ITEM.match(stripped) is not None
        own_comment = stripped.startswith("<!--") and (stripped.endswith("-->") or "-->" not in stripped)
        if (not stripped or is_heading or stripped.startswith("|") or starts_item or own_comment
                or is_note or (block and is_quote != (kind == "quote"))):
            if block:
                after_note = kind == "note"
                yield kind, block
                block = []
            elif stripped:
                after_note = False
        if own_comment:
            after_note = False
            if "-->" in stripped:
                yield "comment", [(n, stripped)]
            else:
                in_comment = [(n, stripped)]
        elif stripped.startswith("|"):
            after_note = False
            yield "table", [(n, stripped)]
        elif is_heading:
            after_note = False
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


# A link label that is only a section reference, such as "§10": the reader follows the link to it.
SECTION_LABEL = re.compile(r"§ ?([0-9]+(\.[0-9]+)*)")
# The host of a link target: "exclaim.ca" in "https://www.exclaim.ca/music".
HOST = re.compile(r"^[a-z][a-z0-9+.-]*://(?:www\.)?([^/:?#]+)", re.I)


def link_label(m: re.Match[str]) -> str:
    """A link as the rules read it: its label. A label that is only a section reference reads as
    "section 10", since the reader can open it. A one-word label that names the site it links to
    keeps its "!" as part of the name: "[Exclaim!](https://exclaim.ca/)". "[Download Now!](...)"
    keeps its "!" for the rules to read."""
    label = m.group(1)
    section = SECTION_LABEL.fullmatch(label.strip())
    if section:
        return "section " + section.group(1)
    name = label.rstrip("!")
    host = HOST.match((m.group(2) or "").strip())
    if label.endswith("!") and re.fullmatch(r"[A-Za-z][A-Za-z0-9-]*", name) and host \
            and name.lower() in host.group(1).lower().split("."):
        return name
    return label


def prose(line: str) -> str:
    """The line as a reader reads it: comments, link targets, footnote markers and code spans out."""
    line = FOOTNOTE_DEF.sub("", line)
    return CODE_SPAN.sub("``", LINK.sub(link_label, FOOTNOTE_REF.sub("", COMMENT.sub("", line))))


def unquoted(text: str) -> str:
    """The text with what sits inside double quotes blanked, so a quoted fault is not a fault.
    Lengths stay the same, so each character keeps its line."""
    return QUOTED.sub(lambda m: m.group(0)[0] + " " * (len(m.group(0)) - 2) + m.group(0)[-1], text)


def code_by_line(lines: list[str]) -> list[str]:
    """The lines of one block, with each code span that crosses a line break cut into an empty
    span on every line it touches. `prose` reads a line at a time and blanks a span only when it
    closes on the same line, so without this a rule reads the words of a span that wraps."""
    text = "\n".join(lines)
    if len(lines) < 2 or text.count("`") < 2:
        return lines
    out, pos = [], 0
    for m in CODE_SPAN_LINES.finditer(text):
        if "\n" in m.group(0):
            out += [text[pos:m.start()], "\n".join("``" for _ in m.group(0).split("\n"))]
            pos = m.end()
    if not out:
        return lines
    return ("".join(out) + text[pos:]).split("\n")


def joined(block: Block, fn: Callable[[str], str] = prose) -> tuple[str, list[int]]:
    """One text per block, with the line each character came from, so a phrase that wraps onto
    the next line is still found."""
    text, where = "", []
    for (n, _), line in zip(block, code_by_line([line for _, line in block])):
        part = fn(line) + " "
        text += part
        where += [n] * len(part)
    return text, where


def sentences(text: str) -> Iterator[tuple[int, str]]:
    """Yield (offset, sentence) for each sentence of `text`."""
    pos = 0
    for s in SENTENCE.split(text):
        start = text.find(s, pos)
        if start < 0:
            start = pos
        pos = start + len(s)
        if s.strip():
            yield start, s


def heading_text(raw: str) -> tuple[int, str]:
    level = len(raw) - len(raw.lstrip("#"))
    return level, prose(raw.lstrip("#").strip())
