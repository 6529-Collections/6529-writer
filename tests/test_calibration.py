# SPDX-License-Identifier: Apache-2.0
"""The calibration set: every voice has scored passages on both sides of the pass mark, each
passage says who graded it, prompt examples are never scored, and the file is what
tools/build_calibration.py builds."""

from __future__ import annotations

import collections
import pathlib
import re
import subprocess
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from writer6529 import judge, patterns  # noqa: E402

FIELDS = {"id", "voice", "kind", "grade", "status", "control", "example", "why", "text", "replacement",
          "context", "origin", "graded_by", "opinions", "history"}
MIN_SCORED_PER_VOICE = 10


class Calibration(unittest.TestCase):
    def setUp(self):
        self.rows = judge.calibration(ROOT)

    def test_every_passage_is_complete(self):
        ids = [r["id"] for r in self.rows]
        self.assertEqual(len(ids), len(set(ids)))
        for r in self.rows:
            self.assertEqual(set(r), FIELDS, r["id"])
            self.assertIn(r["voice"], patterns.VOICES, r["id"])
            self.assertIn(r["status"], ("agreed", "disputed"), r["id"])
            self.assertTrue(1 <= r["grade"] <= 10, r["id"])
            self.assertTrue(r["text"].strip() and r["why"].strip() and r["graded_by"].strip(), r["id"])
            self.assertRegex(r["id"], r"^c[0-9a-f]{10}$")

    def test_scored_passages_cover_both_sides_in_every_voice(self):
        # A model is judged on each class apart, so each voice needs enough of both (T78).
        by_voice = collections.defaultdict(list)
        for r in judge.scored(ROOT):
            by_voice[r["voice"]].append(r["grade"])
        for voice in patterns.VOICES:
            grades = by_voice[voice]
            with self.subTest(voice=voice):
                self.assertGreaterEqual(len(grades), MIN_SCORED_PER_VOICE)
                self.assertGreaterEqual(sum(g >= 8 for g in grades), judge.MIN_PER_CLASS)
                self.assertGreaterEqual(sum(g < 8 for g in grades), judge.MIN_PER_CLASS)

    def test_examples_are_never_scored_and_every_voice_has_some(self):
        scored = {r["id"] for r in judge.scored(ROOT)}
        for voice in patterns.VOICES:
            found = judge.examples(voice, ROOT)
            self.assertGreaterEqual(len(found), 2, voice)
            self.assertFalse({r["id"] for r in found} & scored, voice)

    def test_truth_controls_are_scored_and_carry_their_record(self):
        controls = [r for r in self.rows if r["control"]]
        self.assertGreaterEqual(len(controls), 2)
        for r in controls:
            self.assertEqual(r["grade"], 1)
            self.assertTrue(r["context"])
            self.assertIn(r["id"], {s["id"] for s in judge.scored(ROOT)})

    def test_a_placeholder_never_sits_in_a_passing_example(self):
        for r in self.rows:
            if r["grade"] >= 8:
                self.assertNotIn("[fact:", r["text"], r["id"])

    def test_the_prompt_hides_grades_and_order(self):
        text = judge.calibration_prompt(None, ROOT)
        ids = re.findall(r"^## (c[0-9a-f]{10})$", text, re.M)
        self.assertEqual(len(ids), len(judge.scored(ROOT)))
        grades = {r["id"]: r["grade"] for r in self.rows}
        order = [grades[i] for i in ids]
        self.assertNotEqual(order, sorted(order))
        self.assertNotIn("Merge status", text)

    def test_the_readme_counts_each_voice(self):
        text = (ROOT / "judge" / "README.md").read_text(encoding="utf-8")
        counted = collections.Counter(r["voice"] for r in self.rows)
        stated = {m.group(1): int(m.group(2)) for m in re.finditer(r"^\| (\w+) \| (\d+) \|", text, re.M)}
        self.assertEqual(stated, dict(counted))
        self.assertIn(f"holds {len(self.rows)} graded texts", text)

    def test_the_file_is_what_the_builder_builds(self):
        out = subprocess.run([sys.executable, str(ROOT / "tools" / "build_calibration.py"), "--check"],
                             capture_output=True, text=True)
        self.assertEqual(out.returncode, 0, out.stderr)


if __name__ == "__main__":
    unittest.main()
