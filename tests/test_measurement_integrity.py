# SPDX-License-Identifier: Apache-2.0
"""The measurement and the builders refuse input that would change a number without saying so:
from Codex's review of 0.5.0 (T01, T06, T07, T08, T12, T73) and of pull request 14 (PR1 to PR5)."""

from __future__ import annotations

import importlib.util
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))


def tool(name: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / "tools" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


measure = tool("measure")
builder = tool("build_testset")
calibration = tool("build_calibration")


def row(id_: str, text: str = "The pump is robust.", label: str = "fail", voice: str = "technical",
        source: str = "case") -> dict:
    return {"id": id_, "source": source, "voice": voice, "kind": "passage", "label": label, "text": text}


class Inputs(unittest.TestCase):
    def test_an_id_two_sources_share_stops_the_run(self):
        # T01: a guide row with a strong row's ID would replace the strong row's hits.
        with self.assertRaises(SystemExit) as stop:
            measure.validate([row("h-1"), row("h-1", "This is robust.", "pass", source="guides")])
        self.assertIn("h-1", str(stop.exception))

    def test_a_row_with_an_unknown_voice_or_label_stops_the_run(self):
        self.assertEqual(measure.problems_in(row("a", voice="technicla")), ["voice"])
        self.assertEqual(measure.problems_in({**row("a"), "label": "maybe"}), ["label"])
        self.assertEqual(measure.problems_in({**row("a"), "kind": [], "label": {}}), ["kind", "label"])
        with self.assertRaises(SystemExit):
            measure.validate([row("a", voice="technicla")])

    def test_extra_rows_keep_their_own_hits_and_never_echo_their_text(self):
        # PR4: two rows that share an ID; PR5: a row with a misspelt voice.
        with tempfile.TemporaryDirectory() as d:
            path = pathlib.Path(d) / "extra.jsonl"
            path.write_text(json.dumps(row("same")) + "\n" + json.dumps(row("same", "The pump holds five liters.", "pass")) + "\n",
                            encoding="utf-8")
            rows = measure.load_extra([path])
            self.assertEqual(len({r["id"] for r in rows}), 2)
            path.write_text(json.dumps(row("a")) + "\n" + json.dumps(row("b", "A secret line.", voice="technicla")) + "\n",
                            encoding="utf-8")
            with self.assertRaises(SystemExit) as stop:
                measure.load_extra([path])
            message = str(stop.exception)
            self.assertIn("line 2", message)
            self.assertIn("voice", message)
            self.assertNotIn("secret", message)
            self.assertNotIn("'b'", message)


class Adjudications(unittest.TestCase):
    def test_a_ruling_binds_to_the_line_it_cites(self):
        # T73: an em dash on line 3; a ruling that cites line 1 is not about that hit.
        from writer6529 import config, patterns
        from writer6529.check import Checker
        checker = Checker(config.Config(root=ROOT), patterns.load(ROOT))
        passage = {**row("p1", "# Title\n\nA line — with a dash.\n", "pass", voice="curatorial"), "kind": "page"}
        fired = measure.run([passage], checker)
        self.assertIn("emdash", fired["p1"])
        ruling = {"id": "p1", "rule": "emdash", "verdict": "fault", "why": "house style", "ruled_by": "a person",
                  "date": "2026-12-01"}
        with tempfile.TemporaryDirectory() as d:
            path = pathlib.Path(d) / "adjudications.jsonl"
            saved = measure.ADJUDICATIONS
            measure.ADJUDICATIONS = path
            try:
                path.write_text(json.dumps({**ruling, "line": 3}) + "\n", encoding="utf-8")
                self.assertEqual(measure.adjudications([passage], fired, checker), {("p1", "emdash")})
                for line in (1, "three", 3.9, True):
                    path.write_text(json.dumps({**ruling, "line": line}) + "\n", encoding="utf-8")
                    with self.assertRaises(SystemExit):
                        measure.adjudications([passage], fired, checker)
            finally:
                measure.ADJUDICATIONS = saved


class Promotion(unittest.TestCase):
    """T77: a rule becomes strict only on enough independent evidence."""

    def rule(self, id_: str):
        import types
        return types.SimpleNamespace(id=id_, checked=True, status="strict", voices=frozenset({"technical"}))

    def test_a_new_strict_rule_needs_hits_sources_and_quiet_passes(self):
        table = {"newrule": {"all": (3, 0, 0)}, "banned": {"all": (0, 0, 0)}}
        found = {"newrule": self.rule("newrule"), "banned": self.rule("banned")}
        thin = {"newrule": (3, 2, 40), "banned": (0, 0, 40)}
        problems = measure.thresholds(table, found, thin)
        self.assertEqual(len(problems), 1, problems)
        self.assertIn("`newrule` is strict on 3 hits from 2 pages", problems[0])
        enough = {"newrule": (12, 3, 5), "banned": (0, 0, 40)}
        self.assertEqual(measure.thresholds(table, found, enough), [])

    def test_the_rules_strict_before_the_bar_stay_as_listed(self):
        # The list exempts its rules from the bar, so a stale or misspelt name would hide a
        # failure. It holds the 17 rules strict at 0.9.0 that are still strict, and a promotion never
        # adds to it.
        from writer6529 import rules
        self.assertEqual(len(measure.STRICT_BEFORE_THE_BAR), 17)
        self.assertLessEqual(measure.STRICT_BEFORE_THE_BAR, rules.ALL_RULE_IDS)

    def test_hits_from_one_page_count_as_one_source(self):
        # The same page at two commits is still one page.
        strong = [{**row("a"), "origin": "repo@abc1234 docs/page.md:3"}, {**row("b"), "origin": "repo@def5678 docs/page.md:9"},
                  {**row("c", label="pass"), "origin": "repo@abc1234 docs/other.md"}]
        fired = {"a": ["banned"], "b": ["banned"], "c": []}
        found = {"banned": self.rule("banned")}
        self.assertEqual(measure.evidence(strong, fired, found)["banned"], (2, 1, 1))

    def test_a_page_only_rule_is_quiet_only_on_whole_pages(self):
        strong = [{**row("p", label="pass"), "origin": "repo docs/a.md"},
                  {**row("g", label="pass"), "origin": "repo docs/b.md", "kind": "page"}]
        fired = {"p": [], "g": []}
        found = {"opening": self.rule("opening")}
        self.assertEqual(measure.evidence(strong, fired, found)["opening"], (0, 0, 1))

    def test_a_strict_rule_the_set_cannot_measure_cannot_be_promoted(self):
        table = {"false-claim": {"all": (0, 0, 0)}}
        found = {"false-claim": self.rule("false-claim")}
        problems = measure.thresholds(table, found, {})
        self.assertEqual(len(problems), 1, problems)
        self.assertIn("no evidence", problems[0])


class Faults(unittest.TestCase):
    def test_a_pile_of_verbs_is_not_a_noun_pile(self):
        # T08
        noun_pile = next(json.loads(line) for line in (ROOT / "testset" / "faults.jsonl").read_text(encoding="utf-8").splitlines()
                         if json.loads(line)["fault"] == "noun pile")
        match = re.compile(noun_pile["match"], re.I)
        self.assertFalse(match.search("grade 4 — a claim with no source; a pile of seven verbs"))
        self.assertTrue(match.search("grade 4 — a pile of five abstractions"))
        self.assertTrue(match.search("grade 6 — noun pile of bureaucratic words"))


class Rulings(unittest.TestCase):
    def build_with(self, rulings: list[dict], opinions: list[dict] = ()) -> list[dict]:
        with tempfile.TemporaryDirectory() as d:
            cal = pathlib.Path(d)
            for name in ("voices.jsonl", "opinions.jsonl"):
                (cal / name).write_bytes((calibration.CAL / name).read_bytes())
            with open(cal / "opinions.jsonl", "a", encoding="utf-8") as f:
                f.write("".join(json.dumps(o) + "\n" for o in opinions))
            (cal / "rulings.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rulings), encoding="utf-8")
            saved = calibration.CAL
            calibration.CAL = cal
            try:
                return [json.loads(line) for line in calibration.build().splitlines()]
            finally:
                calibration.CAL = saved

    def test_each_ruling_applies_in_order_and_stays_in_history(self):
        # T12: two rulings on one passage keep both earlier grades.
        target = next(r for r in self.build_with([]) if not r["opinions"])
        first = {"id": target["id"], "grade": 1, "graded_by": "a person", "why": "first", "opinions": 0}
        second = {"id": target["id"], "grade": 4, "graded_by": "a person", "why": "second", "prior": 1, "opinions": 0}
        built = next(r for r in self.build_with([first, second]) if r["id"] == target["id"])
        self.assertEqual(built["grade"], 4)
        self.assertEqual([h["grade"] for h in built["history"]], [target["grade"], 1])

    def test_a_ruling_on_an_unknown_passage_or_a_wrong_prior_grade_stops_the_build(self):
        target = self.build_with([])[0]
        with self.assertRaises(SystemExit):
            self.build_with([{"id": "c0000000000", "grade": 5, "graded_by": "a person", "why": "x", "opinions": 0}])
        with self.assertRaises(SystemExit):
            self.build_with([{"id": target["id"], "grade": 5, "graded_by": "a person", "why": "x",
                              "prior": (target["grade"] % 10) + 1, "opinions": 0}])
        with self.assertRaises(SystemExit):
            # A ruling must say how many opinions it settles.
            self.build_with([{"id": target["id"], "grade": 5, "graded_by": "a person", "why": "x"}])

    def test_a_ruling_cannot_settle_more_opinions_than_there_are(self):
        target = next(r for r in self.build_with([]) if len(r["opinions"]) == 1)
        for count in (2, -1, True, "1"):
            with self.subTest(count=count), self.assertRaises(SystemExit):
                self.build_with([{"id": target["id"], "grade": target["grade"], "graded_by": "a person", "why": "x",
                                  "opinions": count}])

    def test_a_later_opinion_can_dispute_a_ruled_passage(self):
        # T12: a ruling that counted one opinion settles that one, and no opinion added after it.
        target = next(r for r in self.build_with([]) if len(r["opinions"]) == 1 and r["status"] == "agreed")
        ruling = {"id": target["id"], "grade": target["grade"], "graded_by": "a person", "why": "x", "opinions": 1}
        later = {"id": target["id"], "grader": "another reader", "grade": 1 if target["grade"] >= 8 else 10, "reason": "y"}
        built = next(r for r in self.build_with([ruling]) if r["id"] == target["id"])
        self.assertEqual(built["status"], "agreed")
        built = next(r for r in self.build_with([ruling], [later]) if r["id"] == target["id"])
        self.assertEqual(built["status"], "disputed")


def git(repo: pathlib.Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True)


class Builder(unittest.TestCase):
    def test_only_listed_public_repositories_feed_the_published_set(self):
        # PR1
        with tempfile.TemporaryDirectory() as d:
            repo = pathlib.Path(d)
            git(repo, "init", "-q")
            git(repo, "remote", "add", "origin", "https://github.com/someone/not-public.git")
            self.assertEqual(len(builder.unpublished([f"{repo}@abc"], None)), 1)
            git(repo, "remote", "set-url", "origin", "https://github.com/6529-Collections/6529seize-frontend.git")
            self.assertEqual(builder.unpublished([f"{repo}@abc"], None), [])
            # GitHub names ignore case.
            git(repo, "remote", "set-url", "origin", "git@github.com:6529-collections/6529SEIZE-frontend.git")
            self.assertEqual(builder.unpublished([f"{repo}@abc"], None), [])

    def test_a_folder_with_a_git_entry_counts_as_a_working_tree(self):
        # PR2: a `.git` file, as in a linked worktree, settles it without asking git.
        with tempfile.TemporaryDirectory() as d:
            folder = pathlib.Path(d) / "a" / "b"
            folder.mkdir(parents=True)
            self.assertIs(builder.in_work_tree(folder), False)
            # A repository beside the output's folders is not above them, so it does not count.
            sibling = pathlib.Path(d) / "sibling"
            sibling.mkdir()
            git(sibling, "init", "-q")
            self.assertIs(builder.in_work_tree(folder), False)
            (pathlib.Path(d) / "a" / ".git").write_text("gitdir: elsewhere\n", encoding="utf-8")
            self.assertIs(builder.in_work_tree(folder), True)

    def test_writing_through_a_hard_link_leaves_the_other_name_alone(self):
        # PR3
        with tempfile.TemporaryDirectory() as d:
            tracked = pathlib.Path(d) / "tracked.jsonl"
            tracked.write_text("public\n", encoding="utf-8")
            alias = pathlib.Path(d) / "alias.jsonl"
            try:
                os.link(tracked, alias)
            except OSError:
                self.skipTest("this filesystem has no hard links")
            builder.write_new(alias, "private\n")
            self.assertEqual(tracked.read_text(encoding="utf-8"), "public\n")
            self.assertEqual(alias.read_text(encoding="utf-8"), "private\n")

    def test_missing_inputs_stop_the_build(self):
        # T07
        with tempfile.TemporaryDirectory() as d:
            repo = pathlib.Path(d)
            git(repo, "init", "-q")
            problems = builder.check_inputs([f"{repo}@0123456789ab"], repo / "no-reviews", None)
            self.assertTrue(any("no review files" in p for p in problems), problems)
            self.assertTrue(any("no commit 0123456789ab" in p for p in problems), problems)
            self.assertTrue(builder.check_inputs([f"{repo / 'nothing'}@abc"], None, None))
            # A commit whose parent the clone does not hold, as at a shallow clone's edge.
            git(repo, "-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-q", "--allow-empty", "-m", "root")
            head = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
            problems = builder.check_inputs([f"{repo}@{head}"], None, None)
            self.assertTrue(any("no parent" in p for p in problems), problems)

    def test_string_reader_reads_english_catalogs_and_the_museum_segment(self):
        # T06
        self.assertTrue(builder.ENGLISH_CATALOG.search("i18n/messages/museum.en-US.json"))
        self.assertTrue(builder.ENGLISH_CATALOG.search("locales/en.json"))
        self.assertFalse(builder.ENGLISH_CATALOG.search("i18n/messages/museum.fr-FR.json"))
        self.assertFalse(builder.ENGLISH_CATALOG.search("package.json"))
        self.assertTrue(builder.MUSEUM_KEY.match("museum.title"))
        self.assertFalse(builder.MUSEUM_KEY.match("museumship.title"))


if __name__ == "__main__":
    unittest.main()
