# SPDX-License-Identifier: Apache-2.0
"""The rules, case by case. The structural cases are the ones 6529-provenance and
6529-provenance-app test their copies of the checker with, so the shared rules behave the same."""

from __future__ import annotations

import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from writer6529 import config, patterns  # noqa: E402
from writer6529.check import Checker  # noqa: E402


def checker(**kw) -> Checker:
    cfg = config.Config(root=ROOT)
    for k, v in kw.items():
        setattr(cfg, k, v)
    return Checker(cfg, patterns.load(ROOT))


CK = checker()


def hits(text: str, voice: str = "technical", rel: str = "docs/page.md", ck: Checker = CK) -> list[dict]:
    return ck.check_markdown(text, rel, voice)


def rules(text: str, voice: str = "technical", rel: str = "docs/page.md", ck: Checker = CK) -> set[str]:
    return {h["rule"] for h in hits(text, voice, rel, ck)}


def page(opening: str, sections: list[str]) -> str:
    return "# Title\n\n" + opening + "\n\n" + "".join(f"## {s}\n\nThe registry stores a hash.\n\n" for s in sections)


BASE = page("The registry stores a hash.", ["A"])


class WordRules(unittest.TestCase):
    def test_faults_are_found(self):
        self.assertIn("emdash", rules("The registry — a contract.\n"))
        self.assertIn("banned", rules("A robust registry.\n"))
        self.assertIn("hedge", rules("The registry will support signatures.\n"))
        self.assertIn("exclaim", rules("The release is live!\n"))

    def test_code_quotes_and_rule_ids_are_not_faults(self):
        text = 'Rule REL-1 holds.\n\n```\nrobust — code\n```\n\nCall `leverage()`. The label reads "robust".\n'
        self.assertEqual(rules(text) & {"banned", "emdash", "ids"}, set())

    def test_owner_as_a_role_is_not_process_talk(self):
        self.assertNotIn("process", rules("The owner deletes a version.\n"))
        self.assertIn("process", rules("The owner decided to add deletion.\n"))

    def test_process_words_on_a_museum_page_are_people(self):
        text = "RegularDad, as coordinator, chose the work.\n"
        self.assertNotIn("process", rules(text, "curatorial"))
        self.assertIn("process", rules(text, "technical"))

    def test_safe_the_multisig_is_not_flagged(self):
        self.assertNotIn("flagged", rules("Sign it with the Safe.\n"))
        self.assertNotIn("flagged", rules("Safe owners confirm each proposal.\n"))
        self.assertIn("flagged", rules("The funds are safe.\n"))

    def test_a_capital_mid_sentence_is_a_name(self):
        self.assertNotIn("flagged", rules("LIDO, Lightweight Information Describing Objects, is a schema.\n"))
        self.assertIn("flagged", rules("Simply connect your wallet.\n"))

    def test_private_as_part_of_a_term(self):
        self.assertNotIn("flagged", rules("Use private vulnerability reporting.\n"))
        self.assertNotIn("flagged", rules("Never share a private key.\n"))
        self.assertIn("flagged", rules("Your data stays private.\n"))

    def test_wikidata_ids_are_not_internal_ids(self):
        self.assertNotIn("ids", rules("Wikidata's property P245 holds the ULAN ID.\n", "curatorial"))
        self.assertNotIn("ids", rules("Magnum Photos is item Q372899 in Wikidata.\n", "curatorial"))
        self.assertNotIn("ids", rules("The release lands in Q4 2026.\n", "editorial"))
        self.assertIn("ids", rules("As agreed in D148, the rule holds.\n"))
        self.assertIn("ids", rules("The manifest follows P40.\n"))

    def test_a_camera_model_after_its_maker_is_not_an_internal_id(self):
        # Museum pull request 105: "Nikon D750 at 24 mm" is a cataloguing fact.
        self.assertNotIn("ids", rules("- As submitted: Nikon D750 at 24 mm, 30-second exposure.\n"))
        self.assertNotIn("ids", rules("Shot on Nikon D70, D60 and D850 bodies.\n"))
        self.assertIn("ids", rules("See Decision D148 for the reasons.\n"))

    def test_a_section_link_is_not_an_internal_id(self):
        self.assertNotIn("ids", rules("ADRs: [ADR 0001 §8](../adr/0001.md#8) and [§10](../adr/0001.md#10).\n"))
        found = [h for h in hits("The rule in §10 of the notes covers it.\n") if h["rule"] == "ids"]
        self.assertEqual([h["text"] for h in found], ["§10"])

    def test_process_nouns_need_a_process_around_them(self):
        # Frontend pull request 5183 and a 6529 Stream design page: both nouns name parts of a system.
        lane = "The page signs a settle only on that decision's own nonce lane (one of lanes 1, 4 and 5).\n"
        self.assertNotIn("process", rules(lane))
        self.assertNotIn("process", rules("When Chainlink retires a coordinator, the module must follow.\n",
                                          "developer"))
        self.assertIn("process", rules("The review lane merged the branch.\n"))
        # A lane that is a team's share of the work is process talk wherever it appears.
        self.assertIn("process", rules("Local interface owned by the economics lane until the identity lane "
                                        "publishes it.\n", "solidity"))
        self.assertNotIn("process", rules("A settle signs on its nonce lane. A settle on another lane is refused.\n"))

    def test_a_tapestry_in_a_picture_is_not_banned(self):
        # Museum pull request 107: an image description. `cliche` flags the phrase for a person.
        hits = rules("A tapestry of the Last Supper hangs on the wall behind them.\n", "curatorial")
        self.assertNotIn("banned", hits)
        self.assertIn("cliche", hits)
        self.assertIn("banned", rules("A tapestry of sound fills the room.\n", "technical"))

    def test_seamless_paper_is_a_backdrop(self):
        # Museum pull request 107: "He cut seamless paper into human forms."
        self.assertNotIn("banned", rules("He cut seamless paper into human forms.\n", "curatorial"))
        self.assertNotIn("banned", rules("Shoot against a seamless backdrop.\n"))
        self.assertIn("banned", rules("Setup is seamless.\n"))
        self.assertIn("banned", rules("A seamless handover for auditors.\n"))

    def test_a_chainlink_gas_lane_is_not_process(self):
        # 6529-stream's deployment notes give the VRF key hash's gas lane.
        self.assertNotIn("process", rules("Key hash: `0x787d` (500 gwei lane); 3 confirmations.\n", "technical"))
        self.assertNotIn("process", rules("The VRF gas lane sets the maximum gas price.\n", "technical"))

    def test_a_sentence_can_open_on_a_number(self):
        # A rewrite for 6529-infra's Ethereum node pages opened this way; the number is the subject.
        page = "# Runbook\n\n6529 runs its own Ethereum node and RPC service.\n"
        self.assertNotIn("opening-fragment", rules(page, "technical"))
        self.assertIn("opening-fragment", rules("# Runbook\n\n6529 nodes in three regions.\n", "technical"))

    def test_a_road_lane_is_not_process(self):
        # Museum pull request 105, in the technical voice of an unmapped page.
        text = "A city road runs between bus platforms. In the middle of the lanes a person sits in a tub.\n"
        self.assertNotIn("process", rules(text, "technical"))
        self.assertNotIn("process", rules("A trip down memory lane.\n", "technical"))
        self.assertIn("process", rules("The review lane merged the branch.\n", "technical"))

    def test_an_italic_title_opens_a_sentence(self):
        # Museum pull request 107: the series title starts with "Who".
        page = "# Who We Are\n\n*WHO WE ARE* is a group portrait of the NFT world of 2021.\n"
        self.assertNotIn("opening", rules(page, "curatorial"))
        self.assertNotIn("opening", rules(page, "technical"))
        self.assertIn("opening", rules("# Setup\n\nWhy the registry exists.\n", "technical"))

    def test_a_process_noun_alone_and_with_a_decision(self):
        # Review of pull request 24: a coordinator alone names a part of the system and passes; a
        # coordinator who approved or decided something is a person in the process, and hits.
        self.assertNotIn("process", rules("The coordinator owns the release.\n", "technical"))
        self.assertIn("process", rules("The coordinator approved the transaction.\n", "technical"))

    def test_a_process_noun_keeps_its_person_and_its_sentence(self):
        # CodeRabbit's review of pull request 24: a person named as such keeps the hit, and a road
        # word elsewhere in the paragraph does not excuse a lane in a sentence about a review.
        for voice in ("solidity", "technical"):
            with self.subTest(voice=voice):
                self.assertIn("process", rules("Our coordinator agreed to the cleanup.\n", voice))
                self.assertIn("process", rules("The coordinator wants a second look.\n", voice))
        self.assertIn("process", rules("The review lane approved the patch. Cars pass outside.\n", "developer"))

    def test_an_id_after_a_camera_model_still_hits(self):
        # Review of pull request 24: the camera exemption covers the models after a maker only.
        self.assertIn("ids", rules("Shot with a Nikon D750, per D148.\n", "technical"))

    def test_a_literal_tapestry_is_not_banned(self):
        # Museum pull request 107: the artist prints on textile hung as a tapestry.
        self.assertNotIn("banned", rules("She prints on textile that can be hung as a tapestry.\n", "curatorial"))
        self.assertIn("banned", rules("The city is a rich tapestry of cultures.\n"))
        self.assertIn("banned", rules("A tapestry of sound fills the room.\n"))

    def test_a_title_keeps_its_exclamation_mark(self):
        # Museum pull request 107 cites the magazine Exclaim! by name.
        self.assertNotIn("exclaim", rules("Sources: [Exclaim!](https://exclaim.ca/) (2018).\n", "curatorial"))
        self.assertIn("exclaim", rules("Your release is live!\n"))
        self.assertIn("exclaim", rules("Then [click here!](https://example.com) to start.\n"))
        # A capitalized call to action is not a site's name (review of pull request 24).
        for label in ("Download Now!", "Click Here To Win!", "Subscribe!", "Go!"):
            with self.subTest(label=label):
                self.assertIn("exclaim", rules(f"Then [{label}](https://example.com) to start.\n", "curatorial"))
                self.assertIn("exclaim", rules(f"Then [{label}](https://example.com) to start.\n"))
        # "go" is part of google.com, not one of its labels.
        self.assertIn("exclaim", rules("Then [Go!](https://google.com) to start.\n"))

    def test_semicolons_read_a_long_paragraph_once(self):
        import time
        text = "# Title\n\n" + ("The museum records each edition and the artist signs each print " * 1600) + "\n"
        start = time.perf_counter()
        rules(text)
        # Read from every character, 100,000 characters took more than ten seconds.
        self.assertLess(time.perf_counter() - start, 5)

    def test_footnote_definitions_are_citations(self):
        text = ("The Getty holds more than three million places.[^getty]\n\n"
                "[^getty]: Getty Research Institute, [About the AAT](https://a), [About ULAN](https://b) and "
                "[About TGN](https://c), read on 29 November 2026, together with the pages of each vocabulary and "
                "the editorial guidelines that the Getty publishes for contributors to all three.\n")
        self.assertEqual(rules(text, "curatorial") & {"long", "triplet"}, set())

    def test_emdash_exceptions(self):
        self.assertNotIn("emdash", rules("| Work | Date |\n| --- | --- |\n| Untitled | — |\n"))
        self.assertNotIn("emdash", rules("The Museum shows the still first.\n\n— 6529 Network Museum\n", "curatorial"))
        self.assertIn("emdash", rules("The vote closed — and the gift arrived.\n", "curatorial"))

    def test_italic_titles_in_the_curatorial_voice(self):
        self.assertNotIn("banned", rules("Her series *Journey* is in the Collection.\n", "curatorial"))
        self.assertNotIn("exclaim", rules("GulYildiz, *Take the Key!*, 2026.\n", "curatorial"))
        self.assertIn("exclaim", rules("GulYildiz, *Take the Key!*, 2026.\n", "technical"))

    def test_journey_is_literal_on_a_museum_page(self):
        self.assertNotIn("banned", rules("*Party* was made on a journey through China in 2012.\n", "curatorial"))
        self.assertIn("banned", rules("Start your journey with the registry.\n", "technical"))

    def test_glossary_words_come_from_the_glossary(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            g = pathlib.Path(d) / "glossary.md"
            g.write_text("# Glossary\n\n## Words we do not use\n\n| Instead of | Write | Why |\n| --- | --- | --- |\n"
                         "| retract, retraction | delete | One removal |\n| immutable record | what stays | Limits |\n",
                         encoding="utf-8")
            ck = Checker(config.Config(root=pathlib.Path(d), glossary="glossary.md"), patterns.load(ROOT))
            self.assertIn("glossary", rules("The owner can retract a version.\n", ck=ck))
            self.assertIn("glossary", rules("It keeps an immutable record.\n", ck=ck))
            self.assertIn("glossary", rules("It keeps immutable records.\n", ck=ck))
            self.assertNotIn("glossary", rules("The owner can delete a version.\n", ck=ck))

    def test_false_claims_need_no_negation(self):
        ck = checker(false_claims=[{"claim": r"\baudited\b", "why": "No audit has been done."}])
        self.assertIn("false-claim", rules("The registry is audited.\n", ck=ck))
        self.assertNotIn("false-claim", rules("The registry has not been audited.\n", ck=ck))
        self.assertNotIn("false-claim", rules("Nothing here is audited.\n", ck=ck))

    def test_residue(self):
        self.assertIn("residue", rules("Certainly! Here's the label. Let me know if you want it shorter.\n", "curatorial"))
        self.assertIn("residue", rules("Made in [fact: year] in Los Angeles.\n", "curatorial"))
        self.assertIn("residue", rules("The search found it.turn0search3\n", "editorial"))
        self.assertNotIn("residue", rules('The judge marks a gap as `[fact: ...]`.\n', "technical"))
        self.assertNotIn("residue", rules('He wrote "TODO" on the drawing.\n', "curatorial"))

    def test_curatorial_rules(self):
        self.assertIn("viewer", rules("The piece invites us to reflect.\n", "curatorial"))
        self.assertIn("vague-verb", rules("The work explores memory.\n", "curatorial"))
        self.assertIn("record-vocabulary", rules("Its status is `selected_unminted`.\n", "curatorial"))
        self.assertNotIn("viewer", rules('Reas said, "you see the system run."\n', "curatorial"))
        self.assertNotIn("viewer", rules("You deploy a registry once.\n", "technical"))

    def test_gas_figure_needs_its_conditions(self):
        self.assertIn("gas-figure", rules("Publishing a record costs about 200,000 gas.\n", "solidity"))
        self.assertNotIn("gas-figure", rules("On Anvil under Osaka, publishing used 197,000 gas per record.\n", "solidity"))


class PageRules(unittest.TestCase):
    STRICT = {"opening", "defensive-heading", "mind-reading", "self-reference", "what-why", "opt-out",
              "opening-caveat", "slogan-opener", "pointer-ending", "disclaimer-pile", "negative-close"}

    DESIGN_OPENING = (
        "# Design\n\n"
        "Why `ProvenanceRegistry` is built the way it is. The [specification](specification.md) says\n"
        "what the contract does, rule by rule; this page gives the reasons for the choices a reviewer is\n"
        "most likely to question. [SCOPE.md](SCOPE.md) is the longer design record written before the\n"
        "code.\n\n## What the registry has to do\n\nAn institution publishes its public record.\n"
    )
    DESIGN_REWRITTEN = (
        "# Design\n\n"
        "Each institution deploys its own `ProvenanceRegistry`, owned by its Safe, with no proxy and no\n"
        "upgrade path. The code you verify on a block explorer is the code that runs, and only the owner\n"
        "and the publisher keys it authorizes can write to it.\n\n"
        "## What the registry has to do\n\nAn institution publishes its public record.\n"
    )

    def test_design_opening_fails(self):
        found = rules(self.DESIGN_OPENING)
        for rule in ("opening", "self-reference", "mind-reading", "what-why", "filler"):
            self.assertIn(rule, found)

    def test_design_opening_rewritten_passes(self):
        self.assertEqual(rules(self.DESIGN_REWRITTEN) & self.STRICT, set())

    def test_alternatives_as_second_section(self):
        found = [h for h in hits(page("The registry stores a hash.", ["What it does", "Alternatives", "Deletion", "Gas"]))
                 if h["rule"] == "defensive-heading"]
        self.assertEqual(len(found), 1)
        self.assertIn("section 2 of 4", found[0]["text"])
        self.assertNotIn("defensive-heading", rules(page("The registry stores a hash.", ["What it does", "Deletion", "Gas", "Compared with EAS"])))
        self.assertIn("defensive-heading", rules(page("The registry stores a hash.", ["Build", "Test", "License", "Why not EAS"]), rel="README.md"))

    def test_openings_that_describe_the_page(self):
        for opening in ("This page explains how the registry stores versions.", "The following table lists the errors.",
                        "Why the registry has no proxy.", "Why does the registry have no proxy?",
                        "Start with [integrators](integrators.md), then [publishing](publishing.md) and [gas](gas.md)."):
            self.assertIn("opening", rules(page(opening, ["A"])), opening)
        self.assertIn("opening", rules("# Gas costs\n\nGas costs.\n\n## A\n\nText.\n"))

    def test_openings_that_state_a_fact(self):
        for opening in ("The registry stores each version's content hash, schema and publisher.",
                        "You deploy a registry once per institution.", "Run the checks before you push.",
                        "You publish a release from the Safe. The steps below assume the registry is deployed."):
            found = rules(page(opening, ["A"]))
            self.assertNotIn("opening", found, opening)
            self.assertNotIn("opening-fragment", found, opening)

    def test_mind_reading_and_self_reference(self):
        self.assertIn("mind-reading", rules(BASE + "You might wonder why there is no proxy.\n"))
        self.assertIn("self-reference", rules(BASE + "This section lists the errors.\n"))
        self.assertIn("self-reference", rules(BASE + "This essay explores the work.\n", "curatorial"))
        self.assertNotIn("self-reference", rules(BASE + "This essay explores the work.\n", "technical"))
        self.assertNotIn("self-reference", rules(BASE + "Manifests cite this section as `DISPLAY-01`.\n"))

    def test_quotes_and_block_quotes_are_skipped(self):
        body = '- Bad: "This page gives the reasons a reviewer is likely to question."\n\n> This page explains the registry.\n'
        self.assertEqual(rules(BASE + body) & {"self-reference", "mind-reading"}, set())

    def test_paragraph_rules(self):
        slogans = "Nobody grants access. Any museum can deploy a registry.\n\nThe owner keeps control. Only its Safe can write.\n"
        self.assertIn("slogan-opener", rules(BASE + slogans))
        self.assertNotIn("slogan-opener", rules(BASE + slogans, "curatorial"))
        pointers = ("# T\n\nThe registry stores a hash.\n\n## A\n\n"
                    "The owner signs releases. [SECURITY.md](SECURITY.md) lists every limit.\n\n"
                    "A key publishes versions. Read [publishing.md](publishing.md) before you sign.\n")
        self.assertIn("pointer-ending", rules(pointers))
        self.assertIn("disclaimer-pile", rules(BASE + "Status: pre-audit, and not deployed on mainnet. Do not rely on it.\n"))
        negative = ("# T\n\nThe registry stores a hash.\n\n## A\n\nThe owner signs releases.\n\n"
                    "It has no payable function, makes no external call and cannot be upgraded.\n\n## B\n\nText.\n")
        self.assertIn("negative-close", rules(negative))
        caveat = ("The registry stores hashes. The content is another matter: it stays fetchable only while "
                  "someone pins it. Content on Arweave cannot be taken down.")
        self.assertIn("opening-caveat", rules(page(caveat, ["A"])))

    def test_front_matter_is_skipped(self):
        text = "---\ntitle: robust\nstatus: active\n---\n\n# Work\n\nThe grid breaks at the lower right.\n"
        self.assertEqual(rules(text, "curatorial") & {"banned", "opening"}, set())


class OptOuts(unittest.TestCase):
    PAGE = page("The registry stores a hash.", ["What it does", "Alternatives", "Deletion", "Gas"])

    def test_opt_out_with_a_reason(self):
        kept = self.PAGE.replace("## Alternatives", "<!-- writing: allow defensive-heading, the page compares the two -->\n## Alternatives")
        self.assertNotIn("defensive-heading", rules(kept))
        inline = self.PAGE.replace("## Alternatives", "## Alternatives <!-- writing: allow defensive-heading, compared on purpose -->")
        self.assertEqual(rules(inline) & {"defensive-heading", "opt-out"}, set())

    def test_opt_out_needs_a_reason_and_a_known_rule(self):
        bare = self.PAGE.replace("## Alternatives", "<!-- writing: allow defensive-heading -->\n## Alternatives")
        self.assertTrue({"opt-out", "defensive-heading"} <= rules(bare))
        self.assertIn("opt-out", rules(self.PAGE + "<!-- writing: allow everything, because -->\nText.\n"))


class Strings(unittest.TestCase):
    def test_json_fields_get_their_voice(self):
        ck = checker()
        text = '{\n  "title": "Explore the artist",\n  "label": "The work explores memory.",\n  "id": "robust"\n}\n'
        found = ck.check_json(text, "records/x.json", {"title": "interface", "label": "curatorial"})
        by = {(h["field"], h["rule"]) for h in found}
        self.assertIn(("/title", "vague-action"), by)
        self.assertIn(("/label", "vague-verb"), by)
        self.assertFalse(any(h["field"] == "/id" for h in found))
        self.assertEqual({h["line"] for h in found if h["field"] == "/label"}, {3})

    def test_json_numbers_take_ascii_digits_only(self):
        found = CK.check_json('{"caption": "plain", "n": 1\u0662}', "c.json", {"caption": "interface"})
        self.assertEqual({h["rule"] for h in found}, {"unreadable"})
        self.assertEqual(CK.check_json('{"caption": "plain", "n": -1.5e3}', "c.json", {"caption": "interface"}), [])

    def test_word_lists_reach_json_strings(self):
        for skip in ("all", ["banned"]):
            ck = checker(word_lists={"c.json": skip})
            found = ck.check_json('{"caption": "a robust seal"}', "c.json", {"caption": "interface"})
            self.assertNotIn("banned", {h["rule"] for h in found}, skip)
        self.assertIn("banned", {h["rule"] for h in CK.check_json('{"caption": "a robust seal"}', "c.json",
                                                                 {"caption": "interface"})})

    def test_wildcard_field(self):
        found = CK.check_json('{"a": {"b": "Oops! Something went wrong."}}', "en.json", {"*": "interface"})
        self.assertTrue({"vague-error", "exclaim"} <= {h["rule"] for h in found})


if __name__ == "__main__":
    unittest.main()
