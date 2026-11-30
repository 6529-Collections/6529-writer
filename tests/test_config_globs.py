# SPDX-License-Identifier: Apache-2.0
"""One config pattern is reused across many candidate paths."""

import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

from writer6529.config import match


class PathGlobs(unittest.TestCase):
    def test_one_pattern_matches_each_path_independently(self):
        paths = ["docs/a.md", "docs/ab.md", "docs/sub/b.md", "other/docs/c.md", "docs/cXmd"]
        cases = {
            "docs/**/?.md": [True, False, True, False, False],
            "docs/*.md": [True, True, False, False, False],
            "docs/": [True, True, True, True, True],
        }
        for pattern, expected in cases.items():
            with self.subTest(pattern=pattern):
                self.assertEqual([match(path, pattern) for path in paths], expected)
