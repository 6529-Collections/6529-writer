# SPDX-License-Identifier: Apache-2.0
"""Regression cases from the review of 0.2.0: each test reproduces a reported failure and holds
the fix."""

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

from writer6529 import config, patterns  # noqa: E402
from writer6529.check import Checker  # noqa: E402

ENV = {**os.environ, "PYTHONIOENCODING": "utf-8", "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com",
       "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.com"}
ENV.pop("GITHUB_STEP_SUMMARY", None)
ENV.pop("PYTHONPATH", None)


def checker(**kw) -> Checker:
    cfg = config.Config(root=ROOT)
    for k, v in kw.items():
        setattr(cfg, k, v)
    return Checker(cfg, patterns.load(ROOT))


CK = checker()


def rules(text: str, voice: str = "technical", ck: Checker = CK) -> set[str]:
    return {h["rule"] for h in ck.check_markdown(text, "docs/page.md", voice)}


class Json(unittest.TestCase):
    def hits(self, text: str, fields: dict) -> list[dict]:
        return CK.check_json(text, "x.json", fields)

    def test_an_escape_keeps_the_hit_on_its_own_line(self):
        text = '{\n  "a": "fine",\n  "b": "caf\\u00e9 robust"\n}\n'
        found = [h for h in self.hits(text, {"*": "technical"}) if h["rule"] == "banned"]
        self.assertEqual([h["line"] for h in found], [3])

    def test_a_value_on_the_line_after_its_key(self):
        text = '{\n  "robust":\n    "robust"\n}\n'
        found = [h for h in self.hits(text, {"*": "technical"}) if h["rule"] == "banned"]
        self.assertEqual([h["line"] for h in found], [3])

    def test_invalid_json_is_reported_across_the_whole_file(self):
        text = '{\n  "a": "x"\n  "b": "y"\n}\n'
        found = self.hits(text, {"*": "technical"})
        self.assertEqual([h["rule"] for h in found], ["unreadable"])
        # From line 1: the edit that broke the file can sit before the line the parser stops at.
        self.assertEqual((found[0]["line"], found[0]["end"]), (1, 5))
        self.assertIn("line 3", found[0]["text"])

    def test_an_oversized_file_spans_all_its_lines(self):
        from writer6529 import check
        with tempfile.TemporaryDirectory() as d:
            path = pathlib.Path(d) / "big.md"
            path.write_bytes(b"line\n" * 50)
            limit, check.MAX_BYTES = check.MAX_BYTES, 100
            try:
                found = CK.check_file(path, "big.md")
            finally:
                check.MAX_BYTES = limit
        self.assertEqual([(h["rule"], h["line"], h["end"]) for h in found], [("unreadable", 1, 51)])

    def test_arrays_of_strings_and_pointer_escapes(self):
        found = self.hits('{"titles": ["fine", "robust"], "a/b~c": "robust"}', {"*": "technical"})
        fields = {h["field"] for h in found if h["rule"] == "banned"}
        self.assertEqual(fields, {"/titles/1", "/a~1b~0c"})


class Markdown(unittest.TestCase):
    def test_code_that_markdown_renders_as_code(self):
        self.assertNotIn("banned", rules("Intro text.\n\n    robust code here\n\nMore text.\n"))
        self.assertNotIn("banned", rules("Use ``a `robust` b`` as the name.\n"))

    def test_a_comment_across_lines_is_not_prose(self):
        self.assertNotIn("banned", rules("The registry stores a hash. <!-- a robust\nnote --> It reverts.\n"))

    def test_a_comment_opener_in_code_hides_nothing(self):
        self.assertIn("banned", rules("Start a comment with `<!--`.\n\nA robust page. -->\n"))
        self.assertIn("banned", rules("```\nx <!--\n```\n\nA robust page. -->\n"))

    def test_an_unclosed_inline_comment_stops_at_its_paragraph(self):
        self.assertIn("banned", rules("Text <!-- never closed.\n\nA robust page. <!-- a note --> More.\n"))

    def test_a_hashtag_is_not_a_heading(self):
        self.assertIn("banned", rules("#tag robust launch.\n"))

    def test_headings_get_the_word_rules(self):
        self.assertTrue({"banned", "exclaim"} <= rules("# Robust launch!\n\nThe registry stores a hash.\n"))

    def test_footnote_continuation_is_part_of_the_note(self):
        long = " ".join(["word"] * 40) + "."
        self.assertNotIn("long", rules(f"Text.[^1]\n\n[^1]: Source.\n\n    {long}\n"))

    def test_two_thematic_breaks_are_not_front_matter(self):
        self.assertIn("banned", rules("---\n\nA robust page.\n\n---\n"))


class Rules(unittest.TestCase):
    def test_punctuation_and_emoji(self):
        self.assertIn("exclaim", rules("Saved!!\n"))
        self.assertIn("emoji", rules("Language \U0001F1EC\U0001F1F7\n"))

    def test_an_instruction_after_a_dash_is_not_an_attribution(self):
        self.assertIn("emdash", rules("— Retry with the same key.\n"))
        self.assertNotIn("emdash", rules("The statement ends here.\n\n— 6529 Network Museum\n", "curatorial"))

    def test_banned_phrases_end_on_a_word(self):
        self.assertNotIn("banned", rules("Use the box out of the boxwood crate.\n"))

    def test_false_claims_read_each_clause(self):
        ck = checker(false_claims=[{"claim": r"\baudited\b", "why": "not audited"}])
        self.assertIn("false-claim", rules("The unit is audited.\n", ck=ck))
        self.assertIn("false-claim", rules("It is not a toy, and it is audited.\n", ck=ck))
        self.assertNotIn("false-claim", rules("The contract has not been audited.\n", ck=ck))

    def test_narrower_page_rules(self):
        base = "# T\n\nThe registry stores a hash.\n\n"
        self.assertNotIn("mind-reading", rules(base + "Readers are likely to encounter a timeout.\n"))
        self.assertNotIn("what-why", rules(base + "The sensor shows how pressure varies; the alarm shows why the pump stopped.\n"))
        self.assertNotIn("defensive-heading", rules(base + "## Comparison operators\n\nEquality returns a Boolean.\n\n## A\n\nX.\n\n## B\n\nY.\n"))

    def test_cells_semicolons_hedges_and_errors(self):
        cell = "| " + " ".join(["left"] * 21) + " \\| " + " ".join(["right"] * 21) + " |\n"
        self.assertIn("cell", rules(cell))
        self.assertNotIn("semicolons", rules("A; B? C; D! E; F.\n"))
        self.assertNotIn("hedge", rules("The hearing starts in May.\n"))
        self.assertNotIn("relative-time", rules("Add water as soon as the surface dries.\n", "curatorial"))
        found = CK.check_string("Invalid input: enter a whole number from 1 to 7.", "x", 1, "interface", "f")
        self.assertNotIn("vague-error", {h["rule"] for h in found})

    def test_capitals_are_not_names(self):
        self.assertIn("flagged", rules("The screen reads SAFE in green.\n"))


class PageExamples(unittest.TestCase):
    """The worked examples of page rules, set in the page they describe."""

    def test_negative_close(self):
        page = "# Registry\n\nThe registry stores each version's hash.\n\n## Limits\n\n"
        self.assertIn("negative-close", rules(page + "It has no payable function, makes no external call and cannot be upgraded.\n"))
        self.assertNotIn("negative-close", rules(page + "It holds no money and makes no call, so the rules a reader checks "
                                                         "today are the rules it runs.\n"))

    def test_pointer_ending(self):
        flag = ("# Releases\n\nThe owner signs releases. [SECURITY.md](SECURITY.md) lists every limit.\n\n"
                "A key publishes versions. Read [publishing.md](publishing.md) before you sign.\n")
        self.assertIn("pointer-ending", rules(flag))


class Guide(unittest.TestCase):
    def test_rendered_links_point_at_the_release(self):
        from writer6529 import __version__, guide
        text = guide.render("technical", root=ROOT)
        url = f"https://github.com/6529-Collections/6529-writer/blob/v{__version__}/"
        self.assertIn(f"]({url}guide/core.md#banned-and-flagged-words)", text)
        self.assertIn(f"]({url}judge/rubric.md)", text)
        # A worked example's link quotes another repository's page and stays as written.
        self.assertIn("[SECURITY.md](SECURITY.md)", text)


class OptOuts(unittest.TestCase):
    PAGE = "# T\n\nThe registry stores a robust hash.\n"

    def test_a_misspelled_second_rule_is_not_a_reason(self):
        page = self.PAGE.replace("hash.", "hash. <!-- writing: allow banned, bannd, kept on purpose -->")
        self.assertIn("opt-out", rules(page))

    def test_the_colon_form(self):
        ok = self.PAGE.replace("hash.", "hash. <!-- writing: allow banned: quoting a product name -->")
        self.assertEqual(rules(ok) & {"banned", "opt-out"}, set())
        bad = self.PAGE.replace("hash.", "hash. <!-- writing: allow bannd: quoting a product name -->")
        self.assertIn("opt-out", rules(bad))

    def test_an_unclosed_opt_out(self):
        self.assertIn("opt-out", rules(self.PAGE + "\n<!-- writing: allow banned, never closed\n"))


class Config(unittest.TestCase):
    def test_misconfiguration_is_an_error(self):
        with tempfile.TemporaryDirectory() as d:
            root = pathlib.Path(d)
            with self.assertRaises(config.ConfigError):
                config.load(root, root / "missing.json")
            for bad in ({"glossary": "nope.md"}, {"raise": ["untrue"]}, {"relax": {"nonsense": "why"}},
                        {"word_lists": {"a.md": ["opening"]}}, {"json": None}):
                (root / ".6529-writer.json").write_text(json.dumps(bad), encoding="utf-8")
                with self.subTest(bad=bad), self.assertRaises((config.ConfigError, ValueError)):
                    Checker(config.load(root), patterns.load(ROOT))

    def test_a_typo_inside_an_entry_is_an_error(self):
        # Codex's review of 0.9.0: a mistyped key inside an entry, or a blank reason, passed scope.
        with tempfile.TemporaryDirectory() as d:
            root = pathlib.Path(d)
            for bad in ({"json": [{"files": "a.json", "fields": {"*": "interface"}, "commentaryy": "x"}]},
                        {"false_claims": [{"claim": "audited", "why": "Not audited.", "wyh": "x"}]},
                        {"false_claims": [{"claim": "audited", "why": " "}]},
                        {"false_claims": [{"claim": "", "why": "Not audited."}]}):
                (root / ".6529-writer.json").write_text(json.dumps(bad), encoding="utf-8")
                with self.subTest(bad=bad), self.assertRaises(config.ConfigError):
                    config.load(root)

    def test_a_glossary_that_is_not_utf8_stops_the_load(self):
        # `scope` loads the config the way `check` does, so both stop here, and name the page.
        with tempfile.TemporaryDirectory() as d:
            root = pathlib.Path(d)
            (root / "g.md").write_bytes(b"\xff")
            (root / ".6529-writer.json").write_text(json.dumps({"glossary": "g.md"}), encoding="utf-8")
            with self.assertRaises(config.ConfigError) as caught:
                config.load(root)
            self.assertIn("g.md", str(caught.exception))

    def test_a_glossary_outside_the_repository(self):
        with tempfile.TemporaryDirectory() as d:
            root = pathlib.Path(d) / "repo"
            root.mkdir()
            (pathlib.Path(d) / "outside.md").write_text("# G\n", encoding="utf-8")
            (root / ".6529-writer.json").write_text(json.dumps({"glossary": "../outside.md"}), encoding="utf-8")
            with self.assertRaises(config.ConfigError):
                Checker(config.load(root), patterns.load(ROOT))


class CuratorialRecall(unittest.TestCase):
    """Rules widened to catch the faults the judge named in curatorial text, and the cases each
    widening must leave alone."""

    def test_drafting_left_on_a_public_page(self):
        self.assertIn("drafting", rules("Submitted here for contributor review. Version 1 of this redraft.\n", "curatorial"))
        self.assertIn("drafting", rules("## Short Museum blurb (~130 words)\n\nThe work is a print.\n", "curatorial"))
        # A book or an archive holds manuscripts, and the sources pages state their research cutoff.
        self.assertNotIn("drafting", rules("The archive holds his manuscripts and letters.\n", "curatorial"))
        self.assertNotIn("drafting", rules("Research cutoff: 5 November 2026.\n", "curatorial"))

    def test_the_correction_formula_in_prose_only(self):
        self.assertIn("contrast", rules("The amounts are separate observations, not a fully reconciled account.\n", "curatorial"))
        self.assertIn("contrast", rules("It is neither the low arc of height 1 nor the high arc of height 5.\n", "curatorial"))
        # A specification scopes a claim this way on purpose.
        for voice in ("technical", "solidity", "developer"):
            self.assertNotIn("contrast", rules("The digest is read from the decoded calldata, not from the calls listed.\n", voice))

    def test_a_decision_that_says_what_it_does_not_do(self):
        self.assertIn("non-claim", rules("This decision does not itself accept, acquire, or accession any work.\n", "curatorial"))
        self.assertIn("non-claim", rules("Author retains copyright. No CC0 dedication asserted.\n", "curatorial"))
        # A rule that states what the Museum does not do is the rule itself.
        for rule_text in ("Until 2027 the Museum does not acquire works from Meme Cards.",
                          "The Museum does not acquire or accession works from Meme Cards, 6529 Gradients or Meme Lab.",
                          "The Museum does not accept gifts on behalf of another institution.",
                          "Curators do not select works by rarity."):
            with self.subTest(text=rule_text):
                self.assertNotIn("non-claim", rules(rule_text + "\n", "curatorial"))

    def test_the_correction_forms_stay_out_of_a_specification(self):
        self.assertNotIn("contrast", rules("The registry stores a hash rather than a signature.\n"))
        self.assertNotIn("contrast", rules("Neither the owner nor the publisher can change it.\n"))
        self.assertIn("contrast", rules("Rather than a signature, the registry stores a hash.\n"))
        self.assertIn("contrast", rules("The registry stores a hash rather than a signature.\n", "curatorial"))


class RecordVocabulary(unittest.TestCase):
    def test_chain_data_and_record_layers_in_prose(self):
        for text in ("The transaction 0xbdde33b32d4b70335b10cbd37c0b00a027844f14c900d82aa4f75b7a7b390498 delivered it.",
                     "Chain identity eip155:1/erc721:0xa7d8 holds the token.",
                     "It was included in block 25660311 that afternoon.",
                     "Exact proposal text: parts[1].content as returned.",
                     "## Evidence register\n\nThe gift arrived in August."):
            with self.subTest(text=text):
                self.assertIn("record-vocabulary", rules(text + "\n", "curatorial"))

    def test_a_source_read_through_an_api(self):
        self.assertNotIn("record-vocabulary", rules("Read through the Wave API on 18 October 2026.\n", "curatorial"))


class RevealColon(unittest.TestCase):
    def test_a_setup_before_a_colon(self):
        self.assertIn("reveal-colon", rules("The result is a clean provenance: mint to owner, owner to museum.\n",
                                            "curatorial"))
        self.assertIn("reveal-colon", rules("The sale closed. This distinction matters: the token is the work.\n",
                                            "curatorial"))

    def test_a_colon_that_introduces_a_list(self):
        for text in ("The token has had two owners: the minter and the Museum.",
                     "The Museum holds three works by her: a print, a film and a token.",
                     "The register records the vote and its date.",
                     "One question stays open in the record."):
            with self.subTest(text=text):
                self.assertNotIn("reveal-colon", rules(text + "\n", "curatorial"))

    def test_a_question_set_up_before_its_colon(self):
        # The core guide bans colon fragments; a setup that names the question is one.
        self.assertIn("reveal-colon", rules("The question is simple: who owns it?\n", "curatorial"))

    def test_a_reveal_colon_outside_prose(self):
        self.assertNotIn("reveal-colon", rules("The result is a hash: 32 bytes, hex-encoded.\n", "technical"))


class HeadingShape(unittest.TestCase):
    BODY = "\n\nThe gift arrived in August.\n"

    def test_a_heading_that_is_not_a_name(self):
        for heading in ("## Open Edition / No Rights Reserved", "# Blurb and credits (18 Sep 2026)",
                        "## Credit line (use once; Shelby as organizer)", "## The record outlives the interface",
                        "### 3. Every proposed gift of art requires an exact-gift vote"):
            with self.subTest(heading=heading):
                self.assertIn("heading-shape", rules(heading + self.BODY, "curatorial"))

    def test_a_heading_that_names_its_section(self):
        for heading in ("## How a Squiggle is made", "## Viewing the live work", "## Provenance",
                        "## What the script does", "## *Now Is Our Time*"):
            with self.subTest(heading=heading):
                self.assertNotIn("heading-shape", rules(heading + self.BODY, "curatorial"))
        for voice in ("technical", "solidity", "developer", "interface"):
            with self.subTest(voice=voice):
                self.assertNotIn("heading-shape", rules("## The record outlives the interface" + self.BODY, voice))

    def test_an_italic_title_is_a_name(self):
        # The curatorial and editorial voices blank italic titles before the word rules read them.
        self.assertIn("heading-shape", rules("## The record outlives the interface" + self.BODY, "curatorial"))
        self.assertNotIn("heading-shape", rules("## *The Record Outlives the Interface*" + self.BODY, "curatorial"))


class OtherVoices(unittest.TestCase):
    """The builder's readers for other repositories' rewrites, and the exemptions they exposed."""

    def setUp(self):
        sys.path.insert(0, str(ROOT / "tools"))
        import build_testset
        self.build = build_testset

    def test_comment_blocks_read_as_prose(self):
        source = ("/// @notice Records each version's hash and the wallet that signed it.\n"
                  "/// @dev Reverts when the hash was recorded before.\n"
                  "function record() external {}\n"
                  "/**\n * The owner can pause publishing for at most thirty days at a time.\n */\n"
                  "// short\n")
        blocks = self.build.comment_blocks(source)
        self.assertEqual(blocks[0], "Records each version's hash and the wallet that signed it. "
                                    "Reverts when the hash was recorded before.")
        self.assertEqual(blocks[1], "The owner can pause publishing for at most thirty days at a time.")
        self.assertEqual(len(blocks), 2)

    def test_only_english_strings(self):
        self.assertTrue(self.build.english("Combine up to four of your wallets so they count as one collector."))
        self.assertFalse(self.build.english("Un blog personal para temas cripto y articulos largos."))

    def test_a_spec_names_its_voice(self):
        voice, _, _, commits = self.build.parse_spec("developer=D:/repos/x@abc,def")
        self.assertEqual((voice, commits), ("developer", ["abc", "def"]))
        voice, _, _, commits = self.build.parse_spec("D:/repos/x@abc")
        self.assertEqual((voice, commits), (None, ["abc"]))

    def test_a_section_of_a_named_document(self):
        self.assertNotIn("ids", rules("The lift stays in its class (ADR 0001 §13), as decided.\n", "developer"))
        self.assertIn("ids", rules("The lift stays in its class (§13), as decided.\n", "developer"))
        self.assertNotIn("ids", rules("Install 6529 AI 0.1.0-rc.2 from the download page.\n", "interface"))
        self.assertIn("ids", rules("Fixed in rc.2 before the release.\n", "developer"))

    def test_a_vrf_coordinator_is_a_contract(self):
        self.assertNotIn("process", rules("The VRF coordinator later calls the fulfil function.\n", "developer"))
        self.assertNotIn("process", rules("Governance chooses the coordinator, with a 30-day delay.\n", "solidity"))
        self.assertIn("process", rules("The coordinator decided to merge the branch.\n", "developer"))


class StyleGuides(unittest.TestCase):
    """Rules widened on the public style guides' examples, and the file those examples live in."""

    def test_errors_that_name_no_value_and_no_next_step(self):
        for text in ("This field is required", "Invalid postal code.", "Permission denied.", "error 0x0000000643",
                     "We are experiencing technical difficulties",
                     "Something went wrong. Please try again in a few minutes."):
            with self.subTest(text=text):
                found = CK.check_string(text, "x", 1, "interface", "f")
                self.assertIn("vague-error", {h["rule"] for h in found})
        for text in ("Enter a postal code in the format SW1A 1AA",
                     # The next line says what to do, so the bare form does not apply.
                     "Invalid postal code.\nEnter a five-digit code.",
                     "A bad request from the client is logged with its headers.",
                     "The service rejects an invalid token.",
                     # The guide's own pair: the passing half names who has access.
                     "Permission denied. Only users in <group name> have access. [Details about adding users to the group.]"):
            with self.subTest(text=text):
                found = CK.check_string(text, "x", 1, "developer", "f")
                self.assertNotIn("vague-error", {h["rule"] for h in found})

    def test_a_passive_that_hides_who_acted(self):
        self.assertIn("passive", rules("New regulations were proposed.\n", "editorial"))
        self.assertNotIn("passive", rules("The lake was polluted by the company.\n", "editorial"))
        # A "by" in a later clause does not cover an earlier passive.
        self.assertIn("passive", rules("The form was submitted, and the lake was polluted by the company.\n", "editorial"))
        self.assertNotIn("passive", rules("New regulations were proposed.\n", "technical"))
        for text in ("This is indeed the case.", "The field is red.", "The proposal was a hundred words long.",
                     "The result is mixed.", "The page is detailed."):
            with self.subTest(text=text):
                self.assertNotIn("passive", rules(text + "\n", "editorial"))

    def test_rules_rarely_hit_what_the_guides_call_right(self):
        # A ceiling on false alarms: in no voice may rules hit more than a fifth of the examples
        # the guides call right. Editorial stands at 10 of 61 today.
        rows = [json.loads(line) for line in (ROOT / "testset" / "guides.jsonl").read_text(encoding="utf-8").splitlines()]
        hit, total = {}, {}
        for r in rows:
            if r["label"] != "pass":
                continue
            found = CK.check_string(r["text"], "x", 1, r["voice"], "f")
            total[r["voice"]] = total.get(r["voice"], 0) + 1
            hit[r["voice"]] = hit.get(r["voice"], 0) + bool(found)
        for voice, n in total.items():
            with self.subTest(voice=voice):
                self.assertLessEqual(hit[voice] / n, 0.2, f"{hit[voice]} of {n}")

    def test_every_example_names_its_page_and_license(self):
        rows = [json.loads(line) for line in (ROOT / "testset" / "guides.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertEqual(len(rows), len({r["id"] for r in rows}))
        for r in rows:
            with self.subTest(id=r["id"]):
                self.assertEqual(r["source"], "guides")
                self.assertIn(r["voice"], ("developer", "technical", "interface", "editorial"))
                self.assertIn(r["label"], ("fail", "pass"))
                self.assertRegex(r["origin"], r"https://")
                self.assertRegex(r["license"], r"(?i)Open Government Licence|Creative Commons Attribution 4\.0|"
                                               r"Public domain|CC0|free of copyright")


class PrivateText(unittest.TestCase):
    """Private repositories' text is measured locally and never reaches the repository."""

    def run_tool(self, *args):
        return subprocess.run([sys.executable, *args], cwd=ROOT, env=ENV, capture_output=True, text=True, encoding="utf-8")

    def test_a_partial_build_never_writes_inside_the_repository(self):
        out = self.run_tool(str(ROOT / "tools" / "build_testset.py"), "--out", str(ROOT / "testset" / "private.jsonl"))
        self.assertEqual(out.returncode, 2, out.stderr)
        self.assertIn("outside the repository", out.stderr)
        self.assertFalse((ROOT / "testset" / "private.jsonl").exists())

    def test_extra_passages_print_counts_and_write_nothing(self):
        with tempfile.TemporaryDirectory() as d:
            extra = pathlib.Path(d) / "private.jsonl"
            extra.write_text(json.dumps({"id": "p1", "source": "rewrites", "voice": "technical", "kind": "passage",
                                         "label": "fail", "text": "A robust and seamless private sentence here."}) + "\n",
                             encoding="utf-8")
            measure = str(ROOT / "tools" / "measure.py")
            out = self.run_tool(measure, "--extra", str(extra))
            self.assertEqual(out.returncode, 0, out.stderr)
            self.assertIn("Extra passages: 1", out.stdout)
            self.assertNotIn("seamless private sentence", out.stdout)
            for flags in (["--write"], ["--check"], ["--false", "banned"]):
                with self.subTest(flags=flags):
                    self.assertEqual(self.run_tool(measure, "--extra", str(extra), *flags).returncode, 2)
            missing = self.run_tool(measure, "--extra", str(extra), "--extra", str(pathlib.Path(d) / "missing.jsonl"))
            self.assertEqual(missing.returncode, 2, missing.stdout)
            self.assertIn("no such file", missing.stderr)
            empty = pathlib.Path(d) / "empty.jsonl"
            empty.write_text("", encoding="utf-8")
            self.assertEqual(self.run_tool(measure, "--extra", str(empty)).returncode, 0)

    def test_a_partial_build_creates_its_folder(self):
        with tempfile.TemporaryDirectory() as d:
            out = pathlib.Path(d) / "new" / "folder" / "passages.jsonl"
            done = self.run_tool(str(ROOT / "tools" / "build_testset.py"), "--out", str(out))
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertTrue(out.is_file())

    def test_a_build_takes_both_inputs_or_neither(self):
        with tempfile.TemporaryDirectory() as d:
            out = self.run_tool(str(ROOT / "tools" / "build_testset.py"), "--reviews", d, "--out",
                                str(pathlib.Path(d) / "x.jsonl"))
        self.assertEqual(out.returncode, 2, out.stderr)
        self.assertIn("both --reviews and --museum", out.stderr)

    def test_a_partial_build_never_writes_inside_any_git_working_tree(self):
        with tempfile.TemporaryDirectory() as d:
            git(pathlib.Path(d), "init", "-q")
            out = self.run_tool(str(ROOT / "tools" / "build_testset.py"), "--out", str(pathlib.Path(d) / "sub" / "x.jsonl"))
        self.assertEqual(out.returncode, 2, out.stderr)
        self.assertIn("git working tree", out.stderr)


class NamedFaults(unittest.TestCase):
    """The recall measure in tools/measure.py: the judge's reasons mapped to rules."""

    def setUp(self):
        sys.path.insert(0, str(ROOT / "tools"))
        import measure
        self.measure = measure
        self.found = patterns.load(ROOT)

    def test_a_review_without_a_reason_names_nothing(self):
        _, named = self.measure.named_faults([{"id": "x", "source": "review", "label": "fail", "voice": "curatorial"}],
                                             self.found)
        self.assertEqual(sum(len(v) for v in named.values()), 0)

    def test_calibration_fills_the_voices_the_test_set_lacks(self):
        rows = self.measure.calibration_rows()
        voices = {r["voice"] for r in rows}
        self.assertEqual(voices, {"developer", "solidity", "technical", "interface", "editorial"})
        from writer6529 import judge
        agreed = {p["id"] for p in judge.calibration(ROOT) if p["status"] == "agreed"}
        for r in rows:
            with self.subTest(id=r["id"]):
                self.assertIn(r["id"][2:], agreed)
                self.assertEqual(r["label"], "fail" if r["grade"] < 8 else "pass")
        kinds = {p["id"]: p["kind"] for p in judge.calibration(ROOT)}
        self.assertFalse([r for r in rows if "commit" in kinds[r["id"][2:]]])

    def test_the_map_names_only_real_rules_and_pages(self):
        with tempfile.TemporaryDirectory() as d:
            bad = pathlib.Path(d) / "faults.jsonl"
            bad.write_text(json.dumps({"fault": "x", "match": "x", "rules": ["no-such-rule"], "pattern": "untrue"}) + "\n",
                           encoding="utf-8")
            real, self.measure.FAULTS = self.measure.FAULTS, bad
            try:
                with self.assertRaises(SystemExit):
                    self.measure.named_faults([], self.found)
            finally:
                self.measure.FAULTS = real


def git(cwd: pathlib.Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=cwd, env=ENV, check=True, capture_output=True)


class Command(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = pathlib.Path(self.tmp.name)
        git(self.repo, "init", "-q", "-b", "main")
        (self.repo / "README.md").write_text("# R\n\nThe registry stores a hash.\n", encoding="utf-8")
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-q", "-m", "r: first")

    def tearDown(self):
        self.tmp.cleanup()

    def launch(self, *args: str) -> subprocess.CompletedProcess:
        # The action's own way: isolated mode, from the consumer's checkout.
        return subprocess.run([sys.executable, "-I", str(ROOT / "action" / "run.py"), *args], cwd=self.repo, env=ENV,
                              capture_output=True, text=True, encoding="utf-8")

    def test_the_action_ignores_modules_in_the_checkout(self):
        (self.repo / "json.py").write_text("raise SystemExit('shadowed json')\n", encoding="utf-8")
        (self.repo / "writer6529").mkdir()
        (self.repo / "writer6529" / "__init__.py").write_text("raise SystemExit('shadowed writer')\n", encoding="utf-8")
        out = self.launch("check")
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        self.assertNotIn("shadowed", out.stdout + out.stderr)

    def test_a_non_ascii_file_name_keeps_its_changed_lines(self):
        git(self.repo, "checkout", "-q", "-b", "change")
        (self.repo / "café.md").write_text("# C\n\nA robust page.\n", encoding="utf-8")
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-q", "-m", "c: add")
        out = self.launch("check", "--diff", "main")
        self.assertEqual(out.returncode, 1, out.stdout + out.stderr)
        self.assertIn("café.md:3: banned", out.stdout)

    def test_a_line_separator_in_a_file_name(self):
        git(self.repo, "checkout", "-q", "-b", "sep")
        name = "a b.md"
        try:
            (self.repo / name).write_text("# A\n\nA robust page.\n", encoding="utf-8")
        except OSError:
            self.skipTest("the file system refuses U+2028 in a name")
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-q", "-m", "a: add")
        out = self.launch("check", "--diff", "main")
        self.assertIn(f"{name}:3: banned", out.stdout)

    def test_a_changed_link_out_of_the_checkout_is_skipped(self):
        with tempfile.TemporaryDirectory() as outside:
            (pathlib.Path(outside) / "secret.md").write_text("# S\n\nA robust secret.\n", encoding="utf-8")
            try:
                (self.repo / "link.md").symlink_to(pathlib.Path(outside) / "secret.md")
            except OSError:
                self.skipTest("this system cannot make a symbolic link")
            out = self.launch("check", "--diff", "HEAD")
        self.assertNotIn("secret", out.stdout)
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)

    def test_a_line_that_starts_with_plus_plus_is_not_a_file_header(self):
        # An added line "++ x" reaches the diff as "+++ x", which reads as a file
        # header unless the hunk's line count says the hunk still holds content.
        git(self.repo, "checkout", "-q", "-b", "plusplus")
        (self.repo / "README.md").write_text(
            "# Notes\n\nThe tool reads files.\n\nIt prints hits.\n\nWe leverage a robust tool.\n", encoding="utf-8")
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-q", "-m", "p: add")
        # Put an added "++ x" line in the same change, before the faulty line.
        (self.repo / "notes.md").write_text("# N\n\n```\n++ x\n```\n\nWe leverage a robust tool.\n",
                                            encoding="utf-8")
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-q", "-m", "p: more")
        out = self.launch("check", "--diff", "main")
        self.assertEqual(out.returncode, 1, out.stdout + out.stderr)
        self.assertIn("notes.md:7: banned", out.stdout)
        self.assertIn("README.md:7: banned", out.stdout)

    def test_since_compares_with_the_commit_itself(self):
        before = subprocess.run(["git", "rev-parse", "HEAD"], cwd=self.repo, capture_output=True, text=True).stdout.strip()
        with open(self.repo / "README.md", "a", encoding="utf-8") as f:
            f.write("\nA robust line.\n")
        git(self.repo, "commit", "-qam", "r: add")
        out = self.launch("check", "--since", before)
        self.assertIn("README.md:5: banned", out.stdout)

    def test_a_base_that_does_not_resolve_exits_2(self):
        out = self.launch("check", "--diff", "origin/no-such-branch")
        self.assertEqual(out.returncode, 2, out.stdout + out.stderr)
        self.assertIn("no merge base between origin/no-such-branch and HEAD", out.stderr)
        self.assertEqual(self.launch("check", "--since", "0" * 40).returncode, 2)

    def test_selected_honors_include(self):
        (self.repo / ".6529-writer.json").write_text(json.dumps({"include": ["docs/**/*.md"]}), encoding="utf-8")
        (self.repo / "README.md").write_text("# R\n\nA robust page.\n", encoding="utf-8")
        self.assertEqual(self.launch("check", "--selected", "README.md").returncode, 0)
        self.assertEqual(self.launch("check", "README.md").returncode, 1)

    def test_annotation_properties_are_escaped(self):
        (self.repo / "a,b.md").write_text("# A\n\nA robust page.\n", encoding="utf-8")
        out = self.launch("check", "--format", "github", "a,b.md")
        self.assertIn("file=a%2Cb.md,", out.stdout)


class CommentCloseLine(unittest.TestCase):
    def test_text_after_a_multi_line_comment_is_checked(self):
        self.assertIn("banned", rules("Text.\n\n<!-- a note\nends here --> We leverage a robust tool.\n"))

    def test_the_same_sentence_on_one_line_is_checked(self):
        self.assertIn("banned", rules("Text.\n\n<!-- a note ends here --> We leverage a robust tool.\n"))


if __name__ == "__main__":
    unittest.main()
