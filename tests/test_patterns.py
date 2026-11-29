# SPDX-License-Identifier: Apache-2.0
"""The pattern pages: each parses, each checked rule has one, and each page's examples behave as
the page says. A Flag example must hit its rule; a Better or Keep example must not."""

from __future__ import annotations

import pathlib
import re
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from writer6529 import config, patterns, rules  # noqa: E402
from writer6529.check import Checker  # noqa: E402

ROW = re.compile(r"^\| (Flag|Better|Keep) \| (.*) \|$")
# Examples that need a config to fire, or describe a case instead of quoting one.
NEEDS_CONFIG = {"glossary", "false-claim"}
# Rules whose examples need a whole page or a commit message, which a one-line example cannot show.
PAGE_ONLY = {"opening", "opening-fragment", "opening-caveat", "defensive-heading", "rebuttal",
             "section-opening", "slogan-opener", "pointer-ending", "negative-close", "disclaimer-pile", "commit-subject"}
PREFERRED = ("curatorial", "technical", "solidity", "developer", "editorial", "interface")
BASE = "# Title\n\nThe registry stores a hash.\n\n"


def examples(path: pathlib.Path) -> list[tuple[str, str]]:
    out = []
    for line in path.read_text(encoding="utf-8").splitlines():
        m = ROW.match(line)
        if not m:
            continue
        cell = m.group(2).strip()
        # A quoted example is literal text; an unquoted cell describes a case.
        if cell.startswith('"') and cell.endswith('"') and cell.count('"') == 2:
            out.append((m.group(1), cell[1:-1]))
    return out


class PatternPages(unittest.TestCase):
    def setUp(self):
        self.found = patterns.load(ROOT)
        self.checker = Checker(config.Config(root=ROOT), self.found)

    def test_every_rule_has_a_page_and_every_checked_page_a_rule(self):
        checked = {p.id for p in self.found.values() if p.checked}
        self.assertEqual(checked, rules.ALL_RULE_IDS - {"opt-out"})

    def test_titles_are_unique_and_asks_are_questions(self):
        titles = [p.title for p in self.found.values()]
        self.assertEqual(len(titles), len(set(titles)))
        for p in self.found.values():
            self.assertTrue(p.ask.endswith("?"), p.id)

    def test_examples_behave_as_the_page_says(self):
        for p in self.found.values():
            if not p.checked or p.id in NEEDS_CONFIG or p.id in PAGE_ONLY:
                continue
            voice = next(v for v in PREFERRED if v in p.voices)
            for kind, text in examples(p.path):
                with self.subTest(rule=p.id, kind=kind, text=text):
                    if voice in rules.PAGE_VOICES:
                        got = self.checker.check_markdown(BASE + text + "\n", "docs/page.md", voice)
                    else:
                        got = self.checker.check_string(text, "x", 1, voice, "text")
                    found = {h["rule"] for h in got}
                    if kind == "Flag":
                        self.assertIn(p.id, found)
                    else:
                        self.assertNotIn(p.id, found)

    def test_parse_rejects_a_page_without_its_lines(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            bad = pathlib.Path(d) / "made-up.md"
            bad.write_text("# Made up\n\nNo metadata here.\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                patterns.parse(bad)
            wrong = pathlib.Path(d) / "other.md"
            wrong.write_text("# Other\n\nRule `made-up` · flagged · all voices\n\nAsk: Why?\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                patterns.parse(wrong)

    def test_voices(self):
        self.assertEqual(patterns.parse_voices("all voices but interface"), frozenset(patterns.VOICES) - {"interface"})
        self.assertEqual(patterns.parse_voices("curatorial and editorial"), frozenset({"curatorial", "editorial"}))
        with self.assertRaises(ValueError):
            patterns.parse_voices("poetic")


if __name__ == "__main__":
    unittest.main()
