# SPDX-License-Identifier: Apache-2.0
"""Checking one file: a Markdown page, or the configured string fields of a JSON file."""

from __future__ import annotations

import collections
import json
import pathlib
import re

from . import rules
from .config import Config
from .markdown import COMMENT, CODE_SPAN, Block, items, joined
from .patterns import Pattern

I = re.IGNORECASE
ALLOW = re.compile(r"<!--\s*writing:\s*allow\b(.*?)-->", re.S | I)


class Checker:
    """Checks files against one config and one set of pattern pages."""

    def __init__(self, cfg: Config, patterns: dict[str, Pattern]):
        self.cfg = cfg
        self.patterns = patterns
        missing = (rules.ALL_RULE_IDS - {"opt-out"}) - set(patterns)
        if missing:
            raise ValueError(f"rules without a pattern page: {', '.join(sorted(missing))}")
        unchecked = {p.id for p in patterns.values() if p.checked} - rules.ALL_RULE_IDS
        if unchecked:
            raise ValueError(f"pattern pages for rules the checker does not have: {', '.join(sorted(unchecked))}")
        self.known = rules.ALL_RULE_IDS | set(patterns)
        self.glossary = glossary_pattern(cfg)
        self.terms = glossary_terms(cfg)

    # The rules a voice runs, and the ones that fail a strict run.
    def active(self, voice: str):
        def on(rule: str) -> bool:
            p = self.patterns.get(rule)
            if rule in ("glossary", "false-claim"):
                # Configured per repository: they run in every voice once the config names them.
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
        return strict | {"opt-out"}

    def context(self, rel: str, voice: str, skip: frozenset[str] = frozenset()) -> rules.Context:
        return rules.Context(rel, voice, self.active(voice), self.glossary, tuple(self.cfg.proper_nouns),
                             tuple(self.cfg.false_claims), skip, self.terms)

    def word_list_skip(self, rel: str) -> frozenset[str]:
        skip = self.cfg.word_list_skip(rel)
        if skip == "all":
            return frozenset(rules.WORD_RULE_IDS)
        return frozenset(skip) if isinstance(skip, (list, tuple)) else frozenset()

    def check_file(self, path: pathlib.Path, rel: str) -> list[dict]:
        text = path.read_text(encoding="utf-8", errors="replace")
        if rel.endswith(".json"):
            fields = self.cfg.json_fields(rel)
            if fields is None:
                return []
            return self.check_json(text, rel, fields)
        return self.check_markdown(text, rel, self.cfg.voice_for(rel))

    def check_markdown(self, text: str, rel: str, voice: str) -> list[dict]:
        lines = text.split("\n")
        ctx = self.context(rel, voice, self.word_list_skip(rel))
        ctx.gas_context = rules.GAS_CONTEXT.search(text) is not None
        for kind, block in items(lines):
            if kind in ("heading", "comment"):
                continue
            if kind == "quote" and voice in rules.TITLE_VOICES:
                continue
            first, last = block[0][0], block[-1][0]
            text_, where = rules.word_text(block, kind, voice)
            rules.check_words(text_, where, kind, ctx, first, last)
            if kind == "table":
                rules.check_cells(block[0][1], first, ctx)
        if voice in rules.PAGE_VOICES:
            rules.check_page(lines, ctx)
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
        try:
            data = json.loads(text)
        except json.JSONDecodeError as e:
            return [{"file": rel, "line": e.lineno, "end": e.lineno, "rule": "opt-out", "voice": "",
                     "text": f"not valid JSON, so its strings were not checked: {e.msg}"}]
        hits: list[dict] = []
        cursor = [0]

        def line_of(key: str, value: str) -> int:
            needle = json.dumps(value, ensure_ascii=False)[:40]
            k = text.find(json.dumps(key, ensure_ascii=False), cursor[0])
            at = text.find(needle, k if k != -1 else cursor[0])
            if at == -1:
                at = text.find(json.dumps(value)[:40], cursor[0])
            if at == -1:
                return 1
            cursor[0] = at + 1
            return text.count("\n", 0, at) + 1

        def walk(node, pointer: str) -> None:
            if isinstance(node, dict):
                for key, value in node.items():
                    here = f"{pointer}/{key}"
                    voice = fields.get(key) or fields.get("*")
                    if isinstance(value, str) and voice:
                        hits.extend(self.check_string(value, rel, line_of(key, value), voice, here))
                    else:
                        walk(value, here)
            elif isinstance(node, list):
                for i, value in enumerate(node):
                    walk(value, f"{pointer}/{i}")

        walk(data, "")
        return hits

    def opt_outs(self, lines: list[str], rel: str) -> tuple[dict[int, set[str]], list[dict]]:
        """The rules each line opts out of, and a hit for each malformed opt-out comment.

        A comment covers the block it sits in. A comment on lines of its own covers the next block."""
        allowed: dict[int, set[str]] = collections.defaultdict(set)
        hits: list[dict] = []
        pending: set[str] = set()
        for kind, block in items(lines):
            named_rules: set[str] = set()
            text = "\n".join(line for _, line in block)
            # An opt-out quoted in a code span is an example, not an opt-out.
            text = CODE_SPAN.sub(lambda c: " " * len(c.group(0)), text)
            for m in ALLOW.finditer(text):
                line = block[text.count("\n", 0, m.start())][0]
                parts = [p.strip() for p in m.group(1).strip().lstrip(":").split(",")]
                named = []
                while parts and parts[0] in self.known:
                    named.append(parts.pop(0))
                reason = ", ".join(p for p in parts if p)
                if not named:
                    hits.append({"file": rel, "line": line, "end": line, "rule": "opt-out", "voice": "",
                                 "text": f"names no known rule: {m.group(1).strip()[:60]}"})
                elif not reason:
                    hits.append({"file": rel, "line": line, "end": line, "rule": "opt-out", "voice": "",
                                 "text": f"no reason given for {', '.join(named)}"})
                else:
                    named_rules.update(named)
            if kind == "comment":
                pending |= named_rules
                continue
            for n, _ in block:
                allowed[n] |= named_rules | pending
            pending = set()
        return allowed, hits


def glossary_pattern(cfg: Config) -> re.Pattern[str] | None:
    """The words the repository's glossary retires, from the table under its "Words we do not use"
    heading, and any patterns the config adds."""
    parts: list[str] = list(cfg.glossary_patterns)
    if cfg.glossary:
        path = cfg.root / cfg.glossary
        if path.is_file():
            parts += [phrase_pattern(p) for p in retired_words(path.read_text(encoding="utf-8"))]
    if not parts:
        return None
    return re.compile("|".join(f"(?:{p})" for p in parts), I)


def glossary_terms(cfg: Config) -> frozenset[str]:
    """The words of the terms the glossary defines, from the first table before "Words we do not
    use". A rule that flags a word as process talk leaves the repository's own terms alone."""
    if not cfg.glossary or not (cfg.root / cfg.glossary).is_file():
        return frozenset()
    words: set[str] = set()
    for line in (cfg.root / cfg.glossary).read_text(encoding="utf-8").splitlines():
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
    inside = False
    for line in text.splitlines():
        s = line.strip()
        if s.startswith("#"):
            inside = re.search(r"words we do not use", s, I) is not None
            continue
        if inside and s.startswith("|") and not re.match(r"^\|\s*:?-{3,}", s):
            cell = s.strip("|").split("|")[0]
            cell = CODE_SPAN.sub(lambda m: m.group(0)[1:-1], COMMENT.sub("", cell)).strip()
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
