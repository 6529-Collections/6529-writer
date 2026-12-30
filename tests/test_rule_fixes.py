# SPDX-License-Identifier: Apache-2.0
"""Regression cases from Codex's review of 0.5.0 on what the rules match: each test reproduces a
reported input and holds the fix, or holds the documented behavior the review asked about."""

from __future__ import annotations

import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from writer6529 import config, patterns  # noqa: E402
from writer6529.check import Checker  # noqa: E402
from writer6529.commit import check_message  # noqa: E402

CK = Checker(config.Config(root=ROOT), patterns.load(ROOT))
ALL = ("developer", "solidity", "technical", "interface", "editorial", "curatorial")
SPEC = ("developer", "solidity", "technical")
PROSE = ("interface", "editorial", "curatorial")
MUSEUM = ("editorial", "curatorial")


def hits(text: str, voice: str = "technical") -> list[dict]:
    return CK.check_markdown(text, "docs/page.md", voice)


def rules(text: str, voice: str = "technical") -> set[str]:
    return {h["rule"] for h in hits(text, voice)}


def string_rules(value: str, voice: str) -> set[str]:
    return {h["rule"] for h in CK.check_string(value, "x.json", 1, voice, "/a")}


class Case(unittest.TestCase):
    def hit(self, rule: str, text: str, voices=("technical",)):
        for voice in voices:
            with self.subTest(voice=voice, text=text):
                self.assertIn(rule, rules(text, voice))

    def clear(self, rule: str, text: str, voices=("technical",)):
        for voice in voices:
            with self.subTest(voice=voice, text=text):
                self.assertNotIn(rule, rules(text, voice))


class CodeAcrossLines(Case):
    # T34: a code span that wraps onto the next line is code on both lines.
    def test_a_wrapped_code_span_is_skipped(self):
        self.clear("banned", "The sign reads `use a\nrobust hinge`.\n", ALL)

    def test_words_after_a_wrapped_span_are_read(self):
        found = [h for h in hits("The call `a\nb` is robust.\n") if h["rule"] == "banned"]
        self.assertEqual([h["line"] for h in found], [2])

    def test_a_lone_backtick_hides_nothing(self):
        self.hit("banned", "One ` mark, then a\nrobust hinge.\n", ALL)


class Titles(Case):
    # T67: an italic title is short; a paragraph set in italics is read.
    def test_an_italic_title_is_skipped(self):
        self.clear("banned", "The work *Robust Hinge* hangs in the hall.\n", MUSEUM)

    def test_a_long_italic_span_is_read(self):
        long = "*" + "word " * 199 + "robust*"
        self.assertGreater(len(long), 1000)
        self.hit("banned", long + "\n", MUSEUM)


class CommitEmoji(unittest.TestCase):
    # T35: flags and keycaps, as the emoji rule finds them.
    def test_flags_and_keycaps(self):
        for subject in ("kiln: transfer the pot \U0001F1EC\U0001F1F7", "kiln: add shelf 1️⃣",
                        "kiln: :sparkles: add the shelf"):
            with self.subTest(subject=subject):
                found, _ = check_message(subject + "\n")
                self.assertTrue(any("emoji" in h["text"] for h in found))

    def test_a_version_is_not_a_keycap(self):
        found, _ = check_message("kiln: release 1.2.3\n")
        self.assertEqual(found, [])

    def test_the_verbose_diff_is_not_part_of_the_message(self):
        # Issue #45: `git commit -v` appends the diff below a scissors line.
        # The message is clean; the banned words are in the changed file.
        message = (
            "kiln: notes: add a line\n"
            "\n"
            "# Please enter the commit message for your changes. Lines starting\n"
            "# with '#' will be ignored, and an empty message aborts the commit.\n"
            "#\n"
            "# On branch main\n"
            "# Changes to be committed:\n"
            "#\tnew file:   a.txt\n"
            "#\n"
            "# ------------------------ >8 ------------------------\n"
            "# Changes to be committed:\n"
            "#\tnew file:   a.txt\n"
            "#\n"
            "diff --git a/a.txt b/a.txt\n"
            "new file mode 100644\n"
            "--- /dev/null\n"
            "+++ b/a.txt\n"
            "@@ -0,0 +1 @@\n"
            "+We leverage a robust tool.\n"
        )
        found, body = check_message(message)
        self.assertEqual(found, [])
        self.assertNotIn("leverage", body)


class Contrast(Case):
    # T36.
    def test_rather_than_in_mid_sentence_outside_prose(self):
        self.clear("contrast", "Use ash rather than oak, then close the lid.\n", SPEC)

    def test_a_fronted_rather_than_outside_prose(self):
        self.hit("contrast", "Rather than burn oak, the kiln burns ash.\n", SPEC)

    def test_a_correction_that_ends_in_an_exclamation_or_the_text(self):
        self.hit("contrast", "Use the receipt, not the box!\n", PROSE)
        self.hit("contrast", "Is it the receipt, not the box?\n", PROSE)
        self.assertIn("contrast", string_rules("Use the receipt, not the box", "interface"))

    def test_not_y_it_is_z_stays_in_every_voice(self):
        # The two-sentence form of "it's not X, it's Y", which the rule reads in every voice.
        self.hit("contrast", "The kiln is not sealed. It is open.\n", SPEC)

    def test_was_never_y_it_was_z_hits_in_every_voice(self):
        self.hit("contrast", "It was never about the price. It was about the people.\n", ALL)
        self.hit("contrast", "They were never about the price. They were about the people.\n", ALL)

    def test_was_never_followed_by_action_verb_passes(self):
        self.clear("contrast", "The card was never listed. It sits in the minter's wallet.\n", ALL)

    def test_a_factual_correction_in_the_past_tense_form_also_hits(self):
        # A real correction shares the shape, so it matches too. The rule is flagged, not
        # strict, and the guide's real-correction exception keeps the line once the writer
        # answers its question.
        self.hit("contrast",
                 "The painting was never exhibited in Paris. It was exhibited in Lyon.\n", ALL)


class Drafting(Case):
    # T37.
    def test_a_credit_in_history_passes(self):
        self.clear("drafting", "The 1842 catalogue was compiled by Ada.\n", MUSEUM)

    def test_the_draft_credit_line(self):
        self.hit("drafting", "Compiled by sonoflasg, 6 November 2026.\n", MUSEUM)
        self.hit("drafting", "The text is final. Compiled by sonoflasg.\n", MUSEUM)
        self.hit("drafting", "- Compiled by sonoflasg, with research by RegularDad.\n", MUSEUM)


class Exclaim(Case):
    # T38.
    def test_before_an_emoji(self):
        self.hit("exclaim", "Saved!\U0001F642\n", ALL)

    def test_after_an_underscore(self):
        self.clear("exclaim", "The literal prefix is _!\n", ALL)

    def test_an_italic_title_outside_the_museum_voices(self):
        self.hit("exclaim", "A title that has one: *Take the Key!*\n", SPEC)
        self.clear("exclaim", "A title that has one: *Take the Key!*\n", MUSEUM)

    def test_a_quoted_title_in_alt_text(self):
        # Issue #29: alt text cannot carry italics, so the guide puts the title in double quotes.
        self.clear("exclaim", '![Etching by Francisco Goya, "Grande hazaña! Con muertos!"](goya.jpg)\n', ALL)
        self.hit("exclaim", "![Etching by Francisco Goya, Grande hazaña! Con muertos!](goya.jpg)\n", ALL)


class FalseClaim(unittest.TestCase):
    # T39: "and" before a verb starts a predicate of its own.
    def setUp(self):
        cfg = config.Config(root=ROOT)
        cfg.false_claims = [{"claim": r"\baudited\b", "why": "it is not audited"}]
        self.ck = Checker(cfg, patterns.load(ROOT))

    def found(self, text: str) -> bool:
        return any(h["rule"] == "false-claim" for h in self.ck.check_markdown(text + "\n", "docs/page.md", "technical"))

    def test_a_negation_in_another_predicate(self):
        self.assertTrue(self.found("It has no lid and is audited."))
        self.assertTrue(self.found("It is not a toy and it is audited."))
        # A negation in a later clause does not cover an earlier claim.
        self.assertTrue(self.found("It is audited, and it has not been deployed."))

    def test_a_negation_that_covers_the_claim(self):
        for text in ("The contract has not been audited.", "It has never been audited or deployed.",
                     "It has no lid and is not audited.", "It has not been audited, and no audit is planned."):
            with self.subTest(text=text):
                self.assertFalse(self.found(text))


class GasFigure(Case):
    # T40: the networks that count are listed on the page; "mainnet" alone is not one.
    def test_a_test_network_is_a_condition(self):
        self.clear("gas-figure", "On Sepolia the call used 41000 gas.\n", ("solidity", "technical"))

    def test_mainnet_alone_is_not_a_condition(self):
        self.hit("gas-figure", "On Ethereum mainnet the call used 41000 gas.\n", ("solidity", "technical"))


class HeadingShape(Case):
    # T41.
    BODY = "\n\nThe gift arrived in August.\n"

    def test_a_claim_with_a_verb_outside_the_list(self):
        self.hit("heading-shape", "## The hand turns the wheel" + self.BODY, MUSEUM)

    def test_a_heading_that_names_a_task(self):
        for heading in ("## Measure what the kiln holds", "## Use the kiln that holds the most",
                        "## The kiln's shelves"):
            self.clear("heading-shape", heading + self.BODY, MUSEUM)


class Ids(Case):
    # T42.
    def test_a_section_of_a_versioned_standard(self):
        self.clear("ids", "See WCAG 2.2 §3 for the criterion.\n", ALL)

    def test_an_item_in_a_queue_is_not_a_wikidata_item(self):
        self.hit("ids", "The item moved to internal queue Q7.\n", ALL)

    def test_wikidata_ids(self):
        for text in ("Wikidata's property P245 and item Q372899 name public records.",
                     "The properties P31 and P279 order the classes.",
                     "The Getty ULAN record and Q42 agree."):
            self.clear("ids", text + "\n", ALL)


class NonClaim(Case):
    # T43.
    def test_the_scope_of_a_policy(self):
        self.clear("non-claim", "The exemption does not extend to gifts made after June.\n", MUSEUM)

    def test_what_a_decision_does_not_cover(self):
        self.hit("non-claim", "The decision does not extend to XCOPY's other works.\n", MUSEUM)
        self.hit("non-claim", "This does not extend to the artist's later prints.\n", MUSEUM)


class OpeningFragment(Case):
    # T44: a counted plural is not a verb.
    def test_a_counted_noun_group(self):
        self.hit("opening-fragment", "# Bristol kiln\n\nFour copper pots on a shelf.\n", SPEC)
        self.hit("opening-fragment", "# Bristol kiln\n\n12 copper pots on a shelf.\n", SPEC)
        # A modifier in "-ed" before the counted noun is part of the group, not a verb.
        self.hit("opening-fragment", "# Bristol kiln\n\n12 painted pots on a shelf.\n", SPEC)
        self.hit("opening-fragment", "# Bristol kiln\n\nFour painted pots on a shelf.\n", SPEC)

    def test_a_counted_subject_with_its_verb(self):
        for sentence in ("Four copper pots sit on a shelf.", "Two phrases sound exact.", "Three keys sign each release.",
                         "6529 Writer holds the writing guide and the checker."):
            self.clear("opening-fragment", "# Bristol kiln\n\n" + sentence + "\n", SPEC)


class Opening(Case):
    # T45: one link is not a list of pages; the page now says two links are needed.
    def test_one_link_is_not_a_list(self):
        self.clear("opening", "# Kiln\n\n[The firing schedule](kiln.md).\n", ("technical", "curatorial"))

    def test_two_links(self):
        self.hit("opening", "# Kiln\n\n[The firing schedule](kiln.md) and [the shelves](shelves.md).\n",
                 ("technical", "curatorial"))


class Passive(Case):
    # T47.
    def test_an_adjective_in_ed(self):
        self.clear("passive", "The sensor is infrared.\n", ("editorial",))

    def test_an_irregular_participle(self):
        self.hit("passive", "The kiln was shut.\n", ("editorial",))

    def test_a_time_after_by_names_no_actor(self):
        self.hit("passive", "The wall was painted by noon.\n", ("editorial",))
        self.hit("passive", "The wall was painted by 3 May.\n", ("editorial",))

    def test_an_actor_after_by(self):
        self.clear("passive", "The wall was painted by the Museum.\n", ("editorial",))


class Process(Case):
    # T48.
    def test_a_person_called_coordinator_in_solidity(self):
        self.hit("process", "Our coordinator approved the cleanup.\n", ("solidity",))
        self.hit("process", "The coordinator approved the cleanup.\n", ("solidity",))

    def test_the_coordinator_contract(self):
        for text in ("The coordinator returned a zero or already used request ID.",
                     "The coordinator later calls rawFulfillRandomWords.",
                     "Governance chooses the coordinator."):
            self.clear("process", text + "\n", ("solidity",))
        self.clear("process", "The VRF coordinator later calls back.\n", ("technical",))


class RecordVocabulary(Case):
    # T49.
    def test_short_and_grouped_block_heights(self):
        self.hit("record-vocabulary", "The piece changed hands in block 12,345,678.\n", ("curatorial",))
        self.hit("record-vocabulary", "The work changed hands at block 400.\n", ("curatorial",))

    def test_a_block_of_clay(self):
        self.clear("record-vocabulary", "The work is a block of clay, 40 cm high.\n", ("curatorial",))

    # Issue #30, from published essays.
    def test_a_platform_handle(self):
        self.clear("record-vocabulary", "Pete Burkeet on Instagram (@pete_burkeet) posts the stills.\n", ("curatorial",))
        self.hit("record-vocabulary", "Its status is selected_unminted.\n", ("curatorial",))

    def test_a_word_in_a_capitalized_name(self):
        self.clear("record-vocabulary", "[63] The Coercive Projection Theorem gives the bound.\n", ("curatorial",))
        self.hit("record-vocabulary", "The projection lists each work.\n", ("curatorial",))
        self.hit("record-vocabulary", "Projection records list each work.\n", ("curatorial",))
        self.clear("record-vocabulary", "The export follows the LIDO 1.1 XML Schema.\n", ("curatorial",))
        # The capital of a sentence's first word is not a name (CodeRabbit on #31).
        self.hit("record-vocabulary", "The Record Type identifies the stored field.\n", ("curatorial",))
        self.clear("record-vocabulary", "The Coercive Projection Theorem gives the bound.\n", ("curatorial",))
        # A field label in bold is still the record's vocabulary.
        self.hit("record-vocabulary", "Status: Adopted<br>\n**Record type:** derived publication amendment\n", ("curatorial",))
        self.hit("record-vocabulary", "- **Payload SHA-256:** 4f2a\n", ("curatorial",))


class Refs(Case):
    # T50.
    def test_a_reference_after_the_separator(self):
        self.hit("refs", "The kiln (shelf 3, §4) cooled.\n", ("technical", "curatorial"))

    def test_a_reference_without_a_separator(self):
        self.clear("refs", "The kiln (§4) cooled.\n", ("technical",))


class RevealColon(Case):
    # T51.
    def test_a_plain_clause_that_asks_a_question(self):
        self.clear("reveal-colon", "The exam asks one question: who signed the slip?\n", MUSEUM)

    def test_a_conclusion_set_up_before_its_colon(self):
        self.hit("reveal-colon", "Our conclusion is clear: the stamp is genuine.\n", MUSEUM)

    def test_the_bare_fragment(self):
        self.hit("reveal-colon", "The result:\n\nThe stamp is genuine.\n", MUSEUM)

    def test_a_clause_that_introduces_a_list(self):
        self.clear("reveal-colon", "The differences between the two prints are three:\n\n- the paper\n- the ink\n",
                   MUSEUM)


class SectionOpening(Case):
    # T52: a subsection points ahead too.
    def test_an_h3_section(self):
        self.hit("section-opening", "## Clay\n\nOak burns.\n\n### Kiln\n\nThe following colours survived.\n",
                 ("technical", "curatorial"))


class SelfReference(Case):
    # T53: an italic title is a name in the Museum voices, in headings too.
    def test_an_italic_title(self):
        self.clear("self-reference", "# Works\n\n## *This Page Is a Mirror*\n\nThe gift arrived in August.\n", MUSEUM)
        self.clear("self-reference", "The film *This Page Is a Mirror* runs for an hour.\n", MUSEUM)

    def test_the_page_talking_about_itself(self):
        self.hit("self-reference", "This record does not claim a canonical group.\n", MUSEUM)
        self.hit("self-reference", "## This page\n\nThe gift arrived in August.\n", MUSEUM)


class VagueError(unittest.TestCase):
    # T56.
    def found(self, value: str, voice: str) -> bool:
        return "vague-error" in string_rules(value, voice)

    def test_an_instruction_is_a_next_step(self):
        for value in ("Permission denied. Use another account.", "Permission denied: sign in.",
                      "Permission denied. ask your team administrator.", "Permission denied. Please use another account."):
            for voice in ("developer", "interface"):
                with self.subTest(value=value, voice=voice):
                    self.assertFalse(self.found(value, voice))

    def test_no_next_step(self):
        for value in ("Permission denied.", "Permission denied. Try again.", "Permission denied. Please try again.",
                      "Something went wrong with your wallet connection.",
                      "Looks like something went wrong. Try again or write to us."):
            with self.subTest(value=value):
                self.assertTrue(self.found(value, "interface"))

    def test_the_checker_counts_words_only(self):
        # Documented on the pattern page: a person reads whether the sentence names a cause.
        self.assertFalse(self.found("Permission denied. Everything is still very mysterious.", "interface"))


class WhatWhy(Case):
    # T57: the document can be the subject.
    def test_a_document_before_the_verb(self):
        self.hit("what-why", "The guide explains what clay needs; the handbook explains why oak burns.\n", SPEC + MUSEUM)

    def test_mirrored_instruments(self):
        self.clear("what-why", "The sensor shows how hot it is; the alarm shows why it rang.\n", SPEC)


class Rebuttal(unittest.TestCase):
    # T64: the hit names the lines that hold a rebuttal, not the lines between them.
    def test_the_lines_of_a_rebuttal(self):
        text = ("# Kiln\n\nThe kiln burns oak instead of ash.\n\nThe shelf holds four pots.\n\n"
                "The lid is clay rather than iron.\n\nThe door faces north.\n\nUnlike a gas kiln, it smokes.\n")
        found = [h for h in hits(text) if h["rule"] == "rebuttal"]
        self.assertEqual(len(found), 1)
        self.assertEqual((found[0]["line"], found[0]["end"], found[0]["lines"]), (3, 11, [3, 7, 11]))


if __name__ == "__main__":
    unittest.main()


class WrappedSpans(unittest.TestCase):
    """T34: a same-line code span before a wrapped one in the same block leaves the wrapped one
    found."""

    def test_a_same_line_span_then_a_wrapped_span(self):
        from writer6529 import markdown
        lines = ["The `id` field and `use a", "robust hinge` here, and robust prose."]
        out = markdown.code_by_line(lines)
        self.assertEqual(len(out), 2)
        self.assertNotIn("hinge", out[1])
        self.assertIn("robust prose", out[1])
        self.assertIn("`id`", out[0])
        ck = Checker(config.Config(root=ROOT), patterns.load(ROOT))
        hits = [h for h in ck.check_markdown("# T\n\n" + "\n".join(lines) + "\n", "page.md", "technical")
                if h["rule"] == "banned"]
        self.assertEqual(len(hits), 1, hits)
