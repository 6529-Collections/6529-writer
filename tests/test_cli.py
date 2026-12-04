# SPDX-License-Identifier: Apache-2.0
"""The command from a consumer's checkout: a throwaway git repository with its own config, run the
way CI runs it. It shows the guide for a voice, a finding with its question, a line kept with an
opt-out, and a pull-request diff that reports the changed lines only."""

from __future__ import annotations

import json
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
ENV = {**os.environ, "PYTHONPATH": str(ROOT / "src"), "PYTHONIOENCODING": "utf-8",
       "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com",
       "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.com"}
ENV.pop("GITHUB_STEP_SUMMARY", None)

OLD_PAGE = """# Registry

The registry stores each version's hash. It is a robust design.

## Deploying

You deploy a registry once per institution.
"""


def run(cwd: pathlib.Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, "-m", "writer6529", *args], cwd=cwd, env=ENV,
                          capture_output=True, text=True, encoding="utf-8")


def git(cwd: pathlib.Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=cwd, env=ENV, check=True, capture_output=True)


class Consumer(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = pathlib.Path(self.tmp.name)
        git(self.repo, "init", "-q", "-b", "main")
        (self.repo / "docs").mkdir()
        (self.repo / "records").mkdir()
        (self.repo / ".6529-writer.json").write_text(json.dumps({
            "voices": {"records/**": "curatorial"},
            "json": [{"files": ["records/*.json"], "fields": {"label": "curatorial", "button": "interface"}}],
            "frozen": {"CHANGELOG.md": "History names releases on purpose."},
        }), encoding="utf-8")
        (self.repo / "docs" / "registry.md").write_text(OLD_PAGE, encoding="utf-8")
        (self.repo / "CHANGELOG.md").write_text("# Changelog\n\nA robust release — finally!\n", encoding="utf-8")
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-q", "-m", "docs: first page")

    def tearDown(self):
        self.tmp.cleanup()

    def test_guide_for_a_voice(self):
        out = run(self.repo, "guide", "--voice", "curatorial")
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertIn("# The core guide", out.stdout)
        self.assertIn("# Curatorial", out.stdout)
        self.assertIn("Speaking for the viewer", out.stdout)
        self.assertNotIn("Gas figure", out.stdout)

    def test_full_check_reports_old_faults_and_skips_frozen_pages(self):
        out = run(self.repo, "check")
        self.assertEqual(out.returncode, 1, out.stdout)
        self.assertIn("docs/registry.md:3: banned (strict): robust", out.stdout)
        self.assertNotIn("CHANGELOG.md", out.stdout)

    def test_a_finding_carries_its_question(self):
        out = run(self.repo, "check", "--ask", "docs/registry.md")
        self.assertIn("banned: What is the plain word, or the number, that this word stands in for?", out.stdout)

    def test_opt_out_keeps_a_line(self):
        page = OLD_PAGE.replace("It is a robust design.",
                                "It is a robust design. <!-- writing: allow banned, quoting the 2024 brief's title -->")
        (self.repo / "docs" / "registry.md").write_text(page, encoding="utf-8")
        out = run(self.repo, "check", "docs/registry.md")
        self.assertEqual(out.returncode, 0, out.stdout)

    def test_diff_reports_changed_lines_only(self):
        git(self.repo, "checkout", "-q", "-b", "change")
        page = OLD_PAGE.replace("You deploy a registry once per institution.",
                                "You deploy a registry once per institution — from its Safe.")
        (self.repo / "docs" / "registry.md").write_text(page, encoding="utf-8")
        git(self.repo, "commit", "-qam", "docs: say who deploys")
        out = run(self.repo, "check", "--diff", "main")
        self.assertEqual(out.returncode, 1, out.stdout)
        self.assertIn("docs/registry.md:7: emdash (strict)", out.stdout)
        # The robust on line 3 predates the change, so the diff leaves it alone.
        self.assertNotIn("robust", out.stdout)

    def test_diff_with_nothing_wrong_passes(self):
        git(self.repo, "checkout", "-q", "-b", "fine")
        with open(self.repo / "docs" / "registry.md", "a", encoding="utf-8") as f:
            f.write("\nThe owner signs each release from the Safe.\n")
        out = run(self.repo, "check", "--diff", "main")
        self.assertEqual(out.returncode, 0, out.stdout)

    def test_json_fields_and_github_format(self):
        (self.repo / "records" / "work.json").write_text(json.dumps(
            {"label": "The work explores memory and invites us to reflect.", "button": "Learn more"}, indent=2),
            encoding="utf-8")
        out = run(self.repo, "check", "--format", "github", "records/work.json")
        self.assertEqual(out.returncode, 0, out.stdout)
        self.assertIn("::warning file=records/work.json,line=2", out.stdout)
        self.assertIn("title=6529 Writer vague-verb", out.stdout)
        self.assertIn("title=6529 Writer vague-action", out.stdout)

    def test_usage_errors_exit_2(self):
        self.assertEqual(run(self.repo, "check", "--strict", "nosuchrule").returncode, 2)
        self.assertEqual(run(self.repo, "check", "missing.md").returncode, 2)
        (self.repo / ".6529-writer.json").write_text('{"voices": {"docs/**": "poetic"}}', encoding="utf-8")
        out = run(self.repo, "check")
        self.assertEqual(out.returncode, 2)
        self.assertIn("unknown voice", out.stderr)

    def test_commit_message(self):
        msg = self.repo / "MSG"
        msg.write_text("Update files\n", encoding="utf-8")
        out = run(self.repo, "commit-msg", str(msg))
        self.assertIn("commit-subject", out.stdout)
        msg.write_text("verify: report which JSON member matched\n\nThe check now names the member.\n", encoding="utf-8")
        self.assertEqual(run(self.repo, "commit-msg", str(msg)).stdout.strip(), "")

    def test_rules_list(self):
        out = run(self.repo, "rules", "--voice", "interface")
        self.assertIn("vague-action", out.stdout)
        self.assertNotIn("slogan-opener", out.stdout)

    def test_scope_lists_the_full_checks_targets_and_effective_voices(self):
        config_path = self.repo / ".6529-writer.json"
        cfg = json.loads(config_path.read_text(encoding="utf-8"))
        cfg["include"] = ["**/*.md", "empty.json"]
        cfg["voices"] = {"docs/**": "editorial", "**/*.md": "developer"}
        cfg["json"].append({"files": "records/**", "fields": {"*": "interface"}})
        config_path.write_text(json.dumps(cfg), encoding="utf-8")
        (self.repo / "empty.json").write_text("{}", encoding="utf-8")
        (self.repo / "records/new.json").write_text("{}", encoding="utf-8")
        out = run(self.repo / "docs", "scope", "--format", "json")
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertEqual(json.loads(out.stdout), [
            {"path": "docs/registry.md", "kind": "page", "voice": "editorial"},
            {"path": "empty.json", "kind": "json", "fields": {}},
            {"path": "records/new.json", "kind": "json", "fields": {"label": "curatorial", "button": "interface"}},
        ])
        self.assertIn("of 3 files", run(self.repo, "check", "--summary").stdout)
        self.assertIn("no string fields configured", run(self.repo, "scope", "empty.json").stdout)

    def test_scope_explains_named_files_without_reading_their_text(self):
        (self.repo / ".gitignore").write_text("ignored.md\n", encoding="utf-8")
        (self.repo / "ignored.md").touch()
        (self.repo / "records/broken.json").write_text("{", encoding="utf-8")
        out = run(self.repo / "docs", "scope", "registry.md", "../CHANGELOG.md", "../.gitignore",
                  "../ignored.md", "../records/broken.json")
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertEqual(out.stdout.splitlines(), [
            "docs/registry.md\tpage\ttechnical",
            "CHANGELOG.md\tskipped\tfrozen: History names releases on purpose.",
            ".gitignore\tskipped\tno include or JSON file pattern matches",
            "ignored.md\tskipped\toutside the repository file list",
            'records/broken.json\tjson\t{"label": "curatorial", "button": "interface"}',
        ])

    def test_scope_keeps_gits_spelling_on_a_file_system_that_ignores_case(self):
        if not (self.repo / "DOCS" / "registry.md").is_file():
            self.skipTest("this file system tells DOCS from docs")
        out = run(self.repo, "scope", "DOCS/registry.md")
        self.assertEqual(out.stdout.splitlines(), ["docs/registry.md\tpage\ttechnical"], out.stderr)

    def test_scope_custom_config_and_bad_paths(self):
        (self.repo / "docs/alt.json").write_text('{"include":[]}', encoding="utf-8")
        out = run(self.repo / "docs", "scope", "--config", "alt.json", "--format", "json")
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertEqual(json.loads(out.stdout), [])
        self.assertEqual(run(self.repo / "docs", "scope", "--config", "alt.json").stdout.strip(), "No files selected.")
        for args in [("missing.md",), ("docs",), ("..",), ("--config", "missing.json")]:
            with self.subTest(args=args):
                out = run(self.repo, "scope", *args)
                self.assertEqual(out.returncode, 2)
                self.assertEqual(out.stdout, "")


class Judge(unittest.TestCase):
    def test_prompt_holds_the_rubric_the_examples_and_the_text(self):
        with tempfile.TemporaryDirectory() as d:
            text = pathlib.Path(d) / "label.md"
            text.write_text("The work explores memory.\n", encoding="utf-8")
            out = run(ROOT, "judge", "prompt", "--voice", "curatorial", str(text))
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertIn("# The rubric", out.stdout)
        self.assertIn("## Example 1", out.stdout)
        self.assertIn("   1  The work explores memory.", out.stdout)

    def _score(self, grades: dict, *args: str) -> subprocess.CompletedProcess:
        with tempfile.TemporaryDirectory() as d:
            path = pathlib.Path(d) / "grades.jsonl"
            path.write_text("".join(json.dumps({"id": i, "grade": g}) + "\n" for i, g in grades.items()), encoding="utf-8")
            return run(ROOT, "judge", "score", str(path), *args)

    def setUp(self):
        sys.path.insert(0, str(ROOT / "src"))
        from writer6529 import judge
        self.scored = judge.scored(ROOT)
        self.exact = {r["id"]: r["grade"] for r in self.scored}

    def test_exact_grades_calibrate_and_lenient_ones_do_not(self):
        self.assertEqual(self._score(self.exact).returncode, 0)
        out = self._score({i: 9 for i in self.exact})
        self.assertEqual(out.returncode, 1)
        self.assertIn("not calibrated", out.stdout)

    def test_a_voice_without_a_truth_control_says_so(self):
        # Codex's review of 0.9.0: developer, editorial and interface hold no truth control.
        out = self._score({i: g for i, g in self.exact.items()
                           if next(r for r in self.scored if r["id"] == i)["voice"] == "developer"},
                          "--voice", "developer")
        self.assertEqual(out.returncode, 0, out.stdout)
        self.assertIn("no truth control in this voice", out.stdout)
        out = self._score({i: g for i, g in self.exact.items()
                           if next(r for r in self.scored if r["id"] == i)["voice"] == "solidity"},
                          "--voice", "solidity")
        self.assertNotIn("no truth control", out.stdout)

    def test_a_truth_control_must_get_1(self):
        control = next(r for r in self.scored if r["control"])
        out = self._score({**self.exact, control["id"]: 10})
        self.assertEqual(out.returncode, 1)
        self.assertIn("truth control", out.stdout)

    def test_each_voice_must_pass_on_its_own(self):
        # Failing every passing interface passage would hide in the overall average.
        interface = {r["id"]: 3 for r in self.scored if r["voice"] == "interface" and r["grade"] >= 8}
        out = self._score({**self.exact, **interface})
        self.assertEqual(out.returncode, 1)
        self.assertIn("NOT CALIBRATED", out.stdout)

    def test_a_voice_must_keep_its_passing_texts(self):
        # T78: failing two of the curatorial voice's passing passages leaves same-side agreement
        # above 90%, and still fails the class.
        passing = [r["id"] for r in self.scored if r["voice"] == "curatorial" and r["grade"] >= 8][:2]
        out = self._score({**self.exact, **{i: 5 for i in passing}})
        self.assertEqual(out.returncode, 1, out.stdout)
        self.assertIn("NOT CALIBRATED", out.stdout)
        self.assertIn("other side of 8", out.stdout)

    def test_a_fenced_answer_scores_as_pasted(self):
        # A chat app wraps the JSON lines in ```json ... ```; the fences are skipped, not errors.
        body = "".join(json.dumps({"id": i, "grade": g}) + "\n" for i, g in self.exact.items())
        with tempfile.TemporaryDirectory() as d:
            path = pathlib.Path(d) / "grades.jsonl"
            for opening, closing in (("```json", "```"), ("```` json", "````"), ("~~~", "~~~")):
                path.write_text(opening + "\n" + body + closing + "\n", encoding="utf-8")
                out = run(ROOT, "judge", "score", str(path))
                self.assertEqual(out.returncode, 0, opening + "\n" + out.stdout + out.stderr)

    def test_malformed_grades_exit_2(self):
        first = next(iter(self.exact))
        for bad in ({first: 11}, {first: True}, {first: "8"}, {"not-an-id": 5}):
            self.assertEqual(self._score(bad).returncode, 2, bad)
        with tempfile.TemporaryDirectory() as d:
            path = pathlib.Path(d) / "grades.jsonl"
            path.write_text(json.dumps({"id": first, "grade": 5}) + "\n" + json.dumps({"id": first, "grade": 6}) + "\n",
                            encoding="utf-8")
            self.assertEqual(run(ROOT, "judge", "score", str(path)).returncode, 2)


class Repository(unittest.TestCase):
    def test_editor_schema_matches_the_checkers_config_and_rule_names(self):
        from writer6529 import config, patterns, rules

        with tempfile.TemporaryDirectory() as d:
            out = run(pathlib.Path(d), "schema")
        self.assertEqual(out.returncode, 0, out.stderr)
        schema = json.loads(out.stdout)
        self.assertEqual(set(schema["properties"]), config.KEYS)
        self.assertFalse(schema["additionalProperties"])
        definitions = schema["definitions"]
        self.assertEqual(set(definitions["voice"]["enum"]), set(patterns.VOICES))
        self.assertEqual(set(definitions["rule"]["enum"]), rules.ALL_RULE_IDS)
        self.assertEqual(set(definitions["wordRule"]["enum"]), rules.WORD_RULE_IDS)
        # The config check accepts exactly these IDs in strict, raise and relax, so the schema
        # rejects nothing the checker accepts.
        from writer6529.check import Checker
        self.assertEqual(Checker(config.Config(root=ROOT), patterns.load(ROOT)).checked, rules.ALL_RULE_IDS)

    def test_precision_table_is_current_and_thresholds_hold(self):
        out = subprocess.run([sys.executable, str(ROOT / "tools" / "measure.py"), "--check"], cwd=ROOT, env=ENV,
                             capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(out.returncode, 0, out.stderr[-2000:])

    def test_this_repository_passes_its_own_check(self):
        out = run(ROOT, "check")
        self.assertEqual(out.returncode, 0, out.stdout[-3000:])

    def test_the_guide_keeps_its_own_sentence_rules(self):
        # The guide quotes the words it retires, so it skips the word rules; its own sentences
        # still answer to the length and semicolon rules, and the precision page is checked whole.
        # A new word rule fails here until these lists name it, so the three cannot drift apart.
        from writer6529 import config, rules
        cfg = config.load(ROOT)
        expected = sorted(rules.WORD_RULE_IDS - {"long", "semicolons"})
        for pattern in ("guide/**", "judge/rubric.md", "judge/prompt.md", "skills/**"):
            with self.subTest(pattern=pattern):
                self.assertEqual(sorted(cfg.word_lists[pattern]), expected)
        self.assertNotIn("docs/precision.md", cfg.frozen)


if __name__ == "__main__":
    unittest.main()
