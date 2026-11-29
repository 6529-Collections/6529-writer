# SPDX-License-Identifier: Apache-2.0
"""The calibration set: every voice has graded passages on both sides of the pass mark, each says
who graded it, and the file is what tools/build_calibration.py builds."""

from __future__ import annotations

import collections
import json
import pathlib
import subprocess
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from writer6529 import judge, patterns  # noqa: E402

FIELDS = {"id", "voice", "kind", "grade", "why", "text", "replacement", "example", "origin", "graded_by", "context"}
MIN_PER_VOICE = 10


class Calibration(unittest.TestCase):
    def setUp(self):
        self.rows = judge.calibration(ROOT)

    def test_every_passage_is_complete(self):
        ids = [r["id"] for r in self.rows]
        self.assertEqual(len(ids), len(set(ids)))
        for r in self.rows:
            self.assertEqual(set(r), FIELDS, r["id"])
            self.assertIn(r["voice"], patterns.VOICES, r["id"])
            self.assertTrue(1 <= r["grade"] <= 10, r["id"])
            self.assertTrue(r["text"].strip() and r["why"].strip() and r["graded_by"].strip(), r["id"])

    def test_every_voice_has_both_sides_of_the_pass_mark(self):
        by_voice = collections.defaultdict(list)
        for r in self.rows:
            by_voice[r["voice"]].append(r["grade"])
        for voice in patterns.VOICES:
            grades = by_voice[voice]
            self.assertGreaterEqual(len(grades), MIN_PER_VOICE, voice)
            self.assertTrue(any(g >= 8 for g in grades) and any(g < 8 for g in grades), voice)

    def test_every_voice_has_examples_for_the_prompt(self):
        for voice in patterns.VOICES:
            self.assertGreaterEqual(len(judge.examples(voice, ROOT)), 2, voice)

    def test_the_readme_counts_each_voice(self):
        import re
        text = (ROOT / "judge" / "README.md").read_text(encoding="utf-8")
        counted = collections.Counter(r["voice"] for r in self.rows)
        stated = {m.group(1): int(m.group(2)) for m in re.finditer(r"^\| (\w+) \| (\d+) \|", text, re.M)}
        self.assertEqual(stated, dict(counted))
        self.assertIn(f"holds {len(self.rows)} graded texts", text)

    def test_the_file_is_what_the_builder_builds(self):
        path = ROOT / "judge" / "calibration" / "passages.jsonl"
        before = path.read_text(encoding="utf-8")
        subprocess.run([sys.executable, str(ROOT / "tools" / "build_calibration.py")], check=True, capture_output=True)
        after = path.read_text(encoding="utf-8")
        if after != before:
            path.write_text(before, encoding="utf-8")
        self.assertEqual(before, after, "run python tools/build_calibration.py and commit the result")


if __name__ == "__main__":
    unittest.main()
