# SPDX-License-Identifier: Apache-2.0
"""A release names one version everywhere: the package, the changelog, the rubric, and the
action reference inside the workflows other repositories call."""

from __future__ import annotations

import pathlib
import re
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from writer6529 import __version__  # noqa: E402


class Release(unittest.TestCase):
    def test_workflows_call_the_action_at_this_release(self):
        for name in ("writing.yml", "required-writing.yml"):
            text = (ROOT / ".github" / "workflows" / name).read_text(encoding="utf-8")
            refs = re.findall(r"uses: 6529-Collections/6529-writer@(\S+)", text)
            self.assertEqual(refs, [f"v{__version__}"], name)

    def test_changelog_has_this_release(self):
        text = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        self.assertRegex(text, rf"(?m)^## {re.escape(__version__)}\b")

    def test_rubric_names_this_release(self):
        text = (ROOT / "judge" / "rubric.md").read_text(encoding="utf-8")
        self.assertIn(f"6529 Writer {__version__}", text)

    def test_readme_counts_the_test_set(self):
        n = sum(len((ROOT / "testset" / f).read_text(encoding="utf-8").splitlines())
                for f in ("passages.jsonl", "cases.jsonl"))
        self.assertIn(f"test set of {n:,} passages", (ROOT / "README.md").read_text(encoding="utf-8"))

    def test_readme_pins_this_release(self):
        text = (ROOT / "README.md").read_text(encoding="utf-8")
        pins = set(re.findall(r"6529-writer(?:/\.github/workflows/writing\.yml)?@(v[0-9.]+)", text))
        self.assertEqual(pins, {f"v{__version__}"})

    # Every page a consumer copies a pin or a release name from. The changelog is history and keeps
    # the old versions; so do the pattern pages that cite an older test set's numbers.
    COPIED = ("README.md", "SECURITY.md", "judge/README.md", "judge/rubric.md", "docs/ci.md",
              "docs/org-ruleset.md", "docs/judge-integration.md", "docs/releasing.md",
              ".github/workflows/writing.yml", ".github/workflows/required-writing.yml",
              ".github/ISSUE_TEMPLATE/false-alarm.yml")

    def test_every_copied_pin_names_this_release(self):
        for name in self.COPIED:
            text = (ROOT / name).read_text(encoding="utf-8")
            pins = set(re.findall(r"(?:@|rev: |writer: |refs/tags/|commits/|tag -a |push origin |`|\"|, )v(\d+\.\d+\.\d+)", text))
            # "unchanged since 6529 Writer 0.1.0" is history, not a pin.
            pins |= set(re.findall(r"(?<!since )6529 Writer (\d+\.\d+\.\d+)", text))
            # "Release 0.7.0 is the seventh" in the README, "is the current release" in SECURITY.md.
            pins |= set(re.findall(r"Release (\d+\.\d+\.\d+) is the\b", text))
            with self.subTest(file=name):
                self.assertLessEqual(pins, {__version__}, f"{name} names {sorted(pins)}")


if __name__ == "__main__":
    unittest.main()
