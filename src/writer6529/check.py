# SPDX-License-Identifier: Apache-2.0
"""Checking one file: a Markdown page, or the configured string fields of a JSON file."""

from __future__ import annotations

import collections
import difflib
import json.decoder
import pathlib
import re

from . import rules
from .config import Config, ConfigError
from .gitfiles import inside
from .markdown import COMMENT, CODE_SPAN, Block, items, mask_inline_comments
from .patterns import Pattern

I = re.IGNORECASE
ALLOW = re.compile(r"<!--\s*writing:\s*allow\b(.*?)-->", re.S | I)
ALLOW_OPEN = re.compile(r"<!--\s*writing:\s*allow\b(?!.*?-->)", re.S | I)
RULE_ID = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
# A file larger than this is reported, not read: the rules are regular expressions, and a
# repository's page is far smaller.
MAX_BYTES = 1_000_000


class Checker:
    """Checks files against one config and one set of pattern pages."""

    def __init__(self, cfg: Config, patterns: dict[str, Pattern]):
        self.cfg = cfg
        self.patterns = patterns
        missing = rules.ALL_RULE_IDS - set(patterns)
        if missing:
            raise ValueError(f"rules without a pattern page: {', '.join(sorted(missing))}")
        unchecked = {p.id for p in patterns.values() if p.checked} - rules.ALL_RULE_IDS
        if unchecked:
            raise ValueError(f"pattern pages for rules the checker does not have: {', '.join(sorted(unchecked))}")
        self.checked = {p.id for p in patterns.values() if p.checked}
        self.validate()
        self.glossary = glossary_pattern(cfg)
        self.terms = glossary_terms(cfg)

    def validate(self) -> None:
        """Rule IDs in the config must name rules the checker runs."""
        name = self.cfg.path.name if self.cfg.path else "config"
        for key, ids in (("strict", self.cfg.strict or []), ("raise", self.cfg.raise_), ("relax", list(self.cfg.relax))):
            unknown = sorted(set(ids) - self.checked)
            if unknown:
                raise ConfigError(f"{name}: \"{key}\" names rules the checker does not run: {', '.join(unknown)}")
        for pattern, skip in self.cfg.word_lists.items():
            if skip == "all":
                continue
            if not isinstance(skip, list) or not all(isinstance(s, str) for s in skip):
                raise ConfigError(f"{name}: \"word_lists\" maps {pattern!r} to \"all\" or a list of word rules")
            other = sorted(set(skip) - rules.WORD_RULE_IDS)
            if other:
                raise ConfigError(f"{name}: \"word_lists\" can skip word rules only; {pattern!r} names {', '.join(other)}")

    # The rules a voice runs, and the ones that fail a strict run.
    def active(self, voice: str):
        def on(rule: str) -> bool:
            p = self.patterns.get(rule)
            if rule in ("glossary", "false-claim", "unreadable", "opt-out"):
                # Configured per repository, or about the file itself: they run in every voice.
                return p is not None
            return p is not None and p.checked and voice in p.voices
        return on

    def strict_rules(self) -> set[str]:
        if self.cfg.strict is not None:
            strict = set(self.cfg.strict)
        else:
            strict = {p.id for p in self.patterns.values() if p.status == "strict"}
        strict |= set(self.cfg.raise_)
        strict -= set(self.cfg.relax)
        return strict | {"opt-out", "unreadable"}

    def context(self, rel: str, voice: str, skip: frozenset[str] = frozenset()) -> rules.Context:
        return rules.Context(rel, voice, self.active(voice), self.glossary, tuple(self.cfg.proper_nouns),
                             tuple(self.cfg.false_claims), skip, self.terms)

    def word_list_skip(self, rel: str) -> frozenset[str]:
        skip = self.cfg.word_list_skip(rel)
        if skip == "all":
            return frozenset(rules.WORD_RULE_IDS)
        return frozenset(skip) if isinstance(skip, (list, tuple)) else frozenset()

    def check_file(self, path: pathlib.Path, rel: str, voice: str | None = None) -> list[dict]:
        size = path.stat().st_size
        if size > MAX_BYTES:
            # The hit spans the whole file, so a change to any line of it reports it.
            with open(path, "rb") as f:
                last = sum(chunk.count(b"\n") for chunk in iter(lambda: f.read(1 << 20), b"")) + 1
            return [unreadable(rel, 1, last, f"{size:,} bytes, over the limit of {MAX_BYTES:,}; the file was not checked")]
        text = path.read_text(encoding="utf-8", errors="replace")
        if rel.endswith(".json"):
            fields = self.cfg.json_fields(rel)
            if fields is None:
                return []
            if voice:
                fields = {k: voice for k in fields}
            return self.check_json(text, rel, fields)
        return self.check_markdown(text, rel, voice or self.cfg.voice_for(rel))

    def check_markdown(self, text: str, rel: str, voice: str) -> list[dict]:
        lines = text.split("\n")
        # The rules read the page with comments that start mid-line blanked out; opt-outs are
        # read from the page as written.
        read = mask_inline_comments(lines)
        ctx = self.context(rel, voice, self.word_list_skip(rel))
        ctx.gas_context = rules.GAS_CONTEXT.search(text) is not None
        for kind, block in items(read):
            if kind == "comment":
                continue
            if kind == "quote" and voice in rules.TITLE_VOICES:
                continue
            first, last = block[0][0], block[-1][0]
            if kind == "heading":
                block = [(first, block[0][1].lstrip("#").strip())]
            text_, where = rules.word_text(block, kind, voice)
            rules.check_words(text_, where, kind, ctx, first, last)
            if kind == "table":
                rules.check_cells(block[0][1], first, ctx)
        if voice in rules.PAGE_VOICES:
            rules.check_page(read, ctx)
        allowed, bad = self.opt_outs(lines, rel)
        hits = [h for h in ctx.hits if h["rule"] not in allowed.get(h["line"], ())] + bad
        hits.sort(key=lambda h: (h["line"], h["rule"]))
        return hits

    def check_string(self, value: str, rel: str, line: int, voice: str, field: str) -> list[dict]:
        ctx = self.context(rel, voice)
        for para in re.split(r"\n\s*\n", value):
            if not para.strip():
                continue
            block: Block = [(line, " ".join(para.split()))]
            text_, where = rules.word_text(block, "prose", voice)
            rules.check_words(text_, where, "prose", ctx, line, line)
            rules.check_phrases(text_, where, ctx)
        for h in ctx.hits:
            h["field"] = field
        return ctx.hits

    def check_json(self, text: str, rel: str, fields: dict[str, str]) -> list[dict]:
        last = text.count("\n") + 1
        try:
            tree = JsonScanner(text).parse()
        except JsonError as e:
            # The hit spans the whole file, so a change to any line of it reports it: an edit
            # before the line the parser stopped at can be the one that broke the file.
            return [unreadable(rel, 1, last, f"not valid JSON, so its strings were not checked: {e}")]
        except RecursionError:
            return [unreadable(rel, 1, last, "nested too deeply to read, so its strings were not checked")]
        hits: list[dict] = []

        def check(node, pointer: str, voice: str) -> None:
            kind, value, pos = node
            if kind == "str":
                hits.extend(self.check_string(value, rel, text.count("\n", 0, pos) + 1, voice, pointer or "/"))
            elif kind == "list":
                for i, child in enumerate(value):
                    check(child, f"{pointer}/{i}", voice)
            elif kind == "dict":
                walk(node, pointer)

        def walk(node, pointer: str) -> None:
            kind, value, _ = node
            if kind == "dict":
                for key, child in value:
                    here = f"{pointer}/{escape_pointer(key)}"
                    voice = fields.get(key) or fields.get("*")
                    if voice and child[0] in ("str", "list"):
                        check(child, here, voice)
                    else:
                        walk(child, here)
            elif kind == "list":
                for i, child in enumerate(value):
                    if child[0] == "str" and "*" in fields:
                        check(child, f"{pointer}/{i}", fields["*"])
                    else:
                        walk(child, f"{pointer}/{i}")

        walk(tree, "")
        return hits

    def opt_outs(self, lines: list[str], rel: str) -> tuple[dict[int, set[str]], list[dict]]:
        """The rules each line opts out of, and a hit for each malformed opt-out comment.

        A comment covers the block it sits in. A comment on lines of its own covers the next block.
        The form is `<!-- writing: allow RULE[, RULE]: reason -->`; the older form with a comma
        before the reason still works."""
        allowed: dict[int, set[str]] = collections.defaultdict(set)
        hits: list[dict] = []
        pending: set[str] = set()

        def bad(line: int, why: str) -> None:
            hits.append({"file": rel, "line": line, "end": line, "rule": "opt-out", "voice": "", "text": why})

        for kind, block in items(lines):
            named_rules: set[str] = set()
            text = "\n".join(line for _, line in block)
            # An opt-out quoted in a code span is an example, not an opt-out.
            text = CODE_SPAN.sub(lambda c: " " * len(c.group(0)), text)
            for m in ALLOW_OPEN.finditer(text):
                bad(block[text.count("\n", 0, m.start())][0], "an opt-out comment without its closing -->")
            for m in ALLOW.finditer(text):
                line = block[text.count("\n", 0, m.start())][0]
                named, reason, problem = self.parse_allow(m.group(1))
                if problem:
                    bad(line, problem)
                else:
                    named_rules.update(named)
            if kind == "comment":
                pending |= named_rules
                continue
            for n, _ in block:
                allowed[n] |= named_rules | pending
            pending = set()
        return allowed, hits

    def parse_allow(self, body: str) -> tuple[list[str], str, str]:
        """(rules, reason, problem) for the text after `allow`; problem is empty when it parses."""
        body = body.strip()
        if ":" in body and all(RULE_ID.match(p.strip()) for p in body.split(":", 1)[0].split(",") if p.strip()):
            names = [p.strip() for p in body.split(":", 1)[0].split(",") if p.strip()]
            reason = body.split(":", 1)[1].strip()
            unknown = [n for n in names if n not in self.checked]
            if unknown or not names:
                return [], "", f"names no known rule: {', '.join(unknown) or body[:60]}"
        else:
            parts = [p.strip() for p in body.lstrip(":").split(",")]
            names = []
            while parts and parts[0] in self.checked:
                names.append(parts.pop(0))
            if not names:
                return [], "", f"names no known rule: {body[:60]}"
            reason = ", ".join(p for p in parts if p)
            # A misspelled rule after a real one would otherwise read as the reason.
            if parts and RULE_ID.match(parts[0]) and difflib.get_close_matches(parts[0], self.checked, n=1, cutoff=0.8):
                close = difflib.get_close_matches(parts[0], self.checked, n=1, cutoff=0.8)[0]
                return [], "", f"names no known rule: {parts[0]} (is it {close}?)"
        if not reason:
            return [], "", f"no reason given for {', '.join(names)}"
        return names, reason, ""


def unreadable(rel: str, line: int, end: int, why: str) -> dict:
    return {"file": rel, "line": line, "end": end, "rule": "unreadable", "voice": "", "text": why}


def escape_pointer(key: str) -> str:
    """A JSON Pointer segment (RFC 6901): ~ is ~0 and / is ~1."""
    return key.replace("~", "~0").replace("/", "~1")


class JsonError(ValueError):
    def __init__(self, message: str, text: str, pos: int):
        super().__init__(f"{message} at line {text.count(chr(10), 0, pos) + 1}")
        self.line = text.count("\n", 0, pos) + 1


class JsonScanner:
    """A JSON parser that keeps where each string starts, so a hit points at the string's own
    line whatever its escapes or the lines around it. Nodes are (kind, value, offset): a "dict"
    holds (key, node) pairs in order, a "list" holds nodes, a "str" holds the decoded string."""

    NUMBER = re.compile(r"-?(?:0|[1-9]\d*)(?:\.\d+)?(?:[eE][+-]?\d+)?")
    WS = re.compile(r"[ \t\n\r]*")

    def __init__(self, text: str):
        self.text = text

    def parse(self):
        i = self.ws(1 if self.text.startswith("﻿") else 0)
        node, i = self.value(i)
        if self.ws(i) != len(self.text):
            raise JsonError("text after the end of the JSON value", self.text, self.ws(i))
        return node

    def ws(self, i: int) -> int:
        return self.WS.match(self.text, i).end()

    def value(self, i: int):
        t = self.text
        if i >= len(t):
            raise JsonError("the file ends where a value should be", t, i)
        c = t[i]
        if c == "{":
            return self.obj(i)
        if c == "[":
            return self.arr(i)
        if c == '"':
            s, end = self.string(i)
            return ("str", s, i), end
        for word in ("true", "false", "null"):
            if t.startswith(word, i):
                return ("scalar", word, i), i + len(word)
        m = self.NUMBER.match(t, i)
        if m and m.end() > i:
            return ("scalar", m.group(0), i), m.end()
        raise JsonError(f"unexpected {c!r}", t, i)

    def string(self, i: int) -> tuple[str, int]:
        try:
            return json.decoder.scanstring(self.text, i + 1, True)
        except json.JSONDecodeError as e:
            raise JsonError(e.msg, self.text, e.pos) from e

    def obj(self, i: int):
        t, start, pairs = self.text, i, []
        i = self.ws(i + 1)
        if i < len(t) and t[i] == "}":
            return ("dict", pairs, start), i + 1
        while True:
            if i >= len(t) or t[i] != '"':
                raise JsonError("a key in double quotes is missing", t, i)
            key, i = self.string(i)
            i = self.ws(i)
            if i >= len(t) or t[i] != ":":
                raise JsonError("':' is missing after a key", t, i)
            node, i = self.value(self.ws(i + 1))
            pairs.append((key, node))
            i = self.ws(i)
            if i < len(t) and t[i] == ",":
                i = self.ws(i + 1)
                continue
            if i < len(t) and t[i] == "}":
                return ("dict", pairs, start), i + 1
            raise JsonError("',' or '}' is missing", t, i)

    def arr(self, i: int):
        t, start, values = self.text, i, []
        i = self.ws(i + 1)
        if i < len(t) and t[i] == "]":
            return ("list", values, start), i + 1
        while True:
            node, i = self.value(i)
            values.append(node)
            i = self.ws(i)
            if i < len(t) and t[i] == ",":
                i = self.ws(i + 1)
                continue
            if i < len(t) and t[i] == "]":
                return ("list", values, start), i + 1
            raise JsonError("',' or ']' is missing", t, i)


def glossary_path(cfg: Config) -> pathlib.Path | None:
    if not cfg.glossary:
        return None
    path = cfg.root / cfg.glossary
    name = cfg.path.name if cfg.path else "config"
    if not inside(cfg.root, path):
        raise ConfigError(f"{name}: the glossary {cfg.glossary!r} is outside the repository")
    if not path.is_file():
        raise ConfigError(f"{name}: the glossary {cfg.glossary!r} does not exist")
    return path


def glossary_pattern(cfg: Config) -> re.Pattern[str] | None:
    """The words the repository's glossary retires, from the table under its "Words we do not use"
    heading, and any patterns the config adds under `glossary_patterns`."""
    parts: list[str] = list(cfg.glossary_patterns)
    path = glossary_path(cfg)
    if path is not None:
        parts += [phrase_pattern(p) for p in retired_words(path.read_text(encoding="utf-8"))]
    if not parts:
        return None
    try:
        return re.compile("|".join(f"(?:{p})" for p in parts), I)
    except re.error as e:
        raise ConfigError(f"the glossary's patterns do not compile together: {e}") from e


def glossary_terms(cfg: Config) -> frozenset[str]:
    """The words of the terms the glossary defines, from the first table before "Words we do not
    use". A rule that flags a word as process talk leaves the repository's own terms alone."""
    path = glossary_path(cfg)
    if path is None:
        return frozenset()
    words: set[str] = set()
    for line in path.read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if s.startswith("#") and re.search(r"words we do not use", s, I):
            break
        if s.startswith("|") and not re.match(r"^\|\s*:?-{3,}", s):
            cell = s.strip("|").split("|")[0].strip().strip("`*")
            if cell.lower() not in ("term", "word"):
                words.update(w.lower().rstrip("s") for w in re.findall(r"[A-Za-z][A-Za-z-]+", cell))
    return frozenset(words)


def retired_words(text: str) -> list[str]:
    out: list[str] = []
    within = False
    for line in text.splitlines():
        s = line.strip()
        if s.startswith("#"):
            within = re.search(r"words we do not use", s, I) is not None
            continue
        if within and s.startswith("|") and not re.match(r"^\|\s*:?-{3,}", s):
            cell = s.strip("|").split("|")[0]
            cell = CODE_SPAN.sub(lambda m: m.group(0).strip("`"), COMMENT.sub("", cell)).strip()
            if cell.lower() in ("instead of", "word", "words", "do not write"):
                continue
            for phrase in re.split(r",|\bor\b", cell):
                phrase = phrase.strip(" \"'“”*_")
                if phrase:
                    out.append(phrase)
    return out


def phrase_pattern(phrase: str) -> str:
    words = [re.escape(w) for w in phrase.split()]
    return r"\b" + r"\s+".join(words) + r"(s|es|d|ed)?\b"
