#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Measure every rule against the labeled test set, write docs/precision.md, and enforce the
thresholds that decide which rules may be strict and where flagged rules run.

    python tools/measure.py            # print the table
    python tools/measure.py --write    # also rewrite docs/precision.md
    python tools/measure.py --check    # exit 1 if a threshold fails or docs/precision.md is stale

The thresholds, and the reasons for them, are in docs/precision.md under "Thresholds".

A hit counts once per passage: a rule either hits a passage or it does not. A hit on a passage
labeled "fail" is a true positive. A hit on a passage labeled "pass" is a false positive, unless
testset/adjudications.jsonl records that a person looked at it and found the fault the rule names
(house style the judge let through, such as an em dash on a page graded 8).
"""

from __future__ import annotations

import argparse
import collections
import json
import math
import pathlib
import re
import sys
import textwrap

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from writer6529 import config, patterns  # noqa: E402
from writer6529.check import Checker  # noqa: E402

TESTSET = ROOT / "testset" / "passages.jsonl"
CASES = ROOT / "testset" / "cases.jsonl"
ADJUDICATIONS = ROOT / "testset" / "adjudications.jsonl"
FAULTS = ROOT / "testset" / "faults.jsonl"
GUIDES = ROOT / "testset" / "guides.jsonl"
OUT = ROOT / "docs" / "precision.md"

# A strict rule may put at most this share of its hits on passing text, rounded down: a rule with
# fewer than 10 hits may have none.
STRICT_MAX_FP = 0.10
# A flagged rule runs in a voice only while at least half its hits there land on failing text,
# once it has this many hits in that voice.
FLAGGED_MIN_PRECISION = 0.5
FLAGGED_MIN_HITS = 5
# A rule becomes strict only on enough independent evidence in the strong sources: this many hits,
# on passages from this many different pages or pull requests, and this many passing passages in
# its voices that it stays quiet on. A zero-hit rule clears the precision bound, so the bound alone
# says nothing about a rule nobody has tested.
PROMOTION_MIN_HITS = 10
PROMOTION_MIN_SOURCES = 3
PROMOTION_MIN_QUIET = 5
# The rules that were strict when 0.9.0 set that bar and are still strict. They keep their status;
# the precision page lists those with less evidence than the bar asks. 0.9.1 made slogan-opener
# and opening-caveat flagged, so they left this set.
STRICT_BEFORE_THE_BAR = frozenset({
    "banned", "defensive-heading", "disclaimer-pile", "emdash", "emoji", "exclaim", "glossary", "ids",
    "mind-reading", "negative-close", "opening", "opt-out", "pointer-ending", "process",
    "self-reference", "unreadable", "what-why",
})
# Rules that need the whole page: measured on whole pages only, never on a passage cut from one.
# Rules no passage in the set can exercise: they need a repository's config, a commit message, an
# opt-out comment or an unreadable file. The table says so instead of reporting zero hits.
NOT_MEASURED = {
    "glossary": "needs a repository's glossary",
    "false-claim": "needs a repository's false claims",
    "commit-subject": "reads commit messages, which the set does not hold",
    "opt-out": "reads opt-out comments, which the set does not hold",
    "unreadable": "reads whole files, which the set does not hold",
}
PAGE_ONLY = {"opening", "opening-fragment", "opening-caveat", "defensive-heading", "rebuttal", "section-opening"}


def load(path: pathlib.Path) -> list[dict]:
    if not path.is_file():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


KINDS = {"string", "passage", "page"}
LABELS = {"fail", "pass"}


def problems_in(row: object) -> list[str]:
    """The fields of one passage that the measurement cannot use. A row with an unknown voice or
    label would count in a total and in no table, so it stops the run instead."""
    if not isinstance(row, dict):
        return ["the row is not an object"]
    out = [f for f in ("id", "text") if not isinstance(row.get(f), str) or not row.get(f)]
    # A list or an object cannot be looked up in a set, so each value must be a string first.
    for field, allowed in (("voice", patterns.VOICES), ("kind", KINDS), ("label", LABELS)):
        if not isinstance(row.get(field), str) or row[field] not in allowed:
            out.append(field)
    return out


def validate(rows: list[dict]) -> None:
    """Every passage is complete, and every ID names one passage. The measurement keys its results
    by ID, so a second row with the same ID, from any source, would replace the first one's hits
    and could move a strict rule's threshold."""
    seen: dict[str, str] = {}
    for r in rows:
        bad = problems_in(r)
        if bad:
            who = r.get("id") if isinstance(r, dict) else None
            raise SystemExit(f"measure.py: passage {who!r} has no usable {', '.join(bad)}")
        if r["id"] in seen:
            raise SystemExit(f"measure.py: passage ID {r['id']!r} appears in both {seen[r['id']]} and {r['source']}")
        seen[r["id"]] = r["source"]


def load_extra(paths: list[pathlib.Path]) -> list[dict]:
    """Passages kept outside the repository. Each gets an internal ID from its file and line, so
    two rows that share an ID keep their own hits. A problem names the file, the line and the
    field, never the passage's text or ID, which may come from a repository that is not public."""
    rows = []
    for n, path in enumerate(paths, 1):
        for line_no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except ValueError:
                raise SystemExit(f"measure.py: --extra file {n}, line {line_no}: not valid JSON") from None
            bad = problems_in(row)
            if bad:
                raise SystemExit(f"measure.py: --extra file {n}, line {line_no}: no usable {', '.join(bad)}")
            rows.append({**row, "id": f"x{n}-{line_no}", "source": "extra"})
    return rows


# The sources the thresholds rest on: the judge's own verdicts, rewrites made for these rules, and
# hand-made cases. Rewrites in other repositories followed their own conventions, and the
# calibration grades are 6529 Writer's; both are reported apart.
STRONG = {"review", "replacement", "page", "git", "case"}
WEAK = {"rewrites", "strings", "comments"}
# The weak sources' columns under "Other evidence": a source and a voice each.
WEAK_COLUMNS = (("rewrites", "developer"), ("strings", "interface"), ("comments", "solidity"), ("rewrites", "technical"),
                ("strings", "curatorial"))
GUIDE_SOURCE = "guides"
CALIBRATION = ROOT / "judge" / "calibration" / "passages.jsonl"
# Calibration kinds that are one string in an interface or a log, read as a string is.
STRING_KINDS = {"error message", "log message", "custom error", "revert string", "empty state", "error toast", "toast",
                "hint", "link label", "meta description", "success message", "validation error", "alt text", "tooltip"}


def calibration_rows() -> list[dict]:
    """The agreed calibration passages in the voices the test set lacks, read as test passages: a
    grade under 8 fails. Curatorial passages come from the test set already, and commit messages
    go through a check the measurement does not run."""
    out = []
    for c in load(CALIBRATION):
        if c["voice"] == "curatorial" or c["status"] != "agreed" or "commit" in c["kind"]:
            continue
        out.append({
            "id": "k-" + c["id"], "source": "calibration", "voice": c["voice"],
            "kind": "string" if c["kind"] in STRING_KINDS else "passage",
            "label": "fail" if c["grade"] < 8 else "pass", "grade": c["grade"], "text": c["text"],
            "note": c["why"], "path": "README.md" if "README" in c["kind"] else "page.md", "origin": c["origin"],
        })
    return out


def second_grades() -> dict[str, int]:
    """Outside the curatorial voice: the passages, the second opinions by Codex and by Claude agents,
    and the rulings by the owner and by the maintaining agent, as judge/calibration/ records them.
    A ruling settles a dispute when a second opinion differed from the grade it replaced by two or
    more, or fell on the other side of 8. The agent's other rulings are counted apart: in 0.10.0 it
    ruled on one grade that no second opinion disputed, after models graded it lower."""
    rows = [c for c in load(CALIBRATION) if c["voice"] != "curatorial"]
    opinions = {c["id"]: c.get("opinions", []) for c in rows}
    rulings = [r for r in load(CALIBRATION.parent / "rulings.jsonl") if r["id"] in opinions]
    by = lambda prefix: sum(1 for c in rows if any(o["grader"].startswith(prefix) for o in c.get("opinions", [])))

    def disputes(r: dict, prefix: str) -> bool:
        prior = r.get("prior")
        return prior is None or any(
            o["grader"].startswith(prefix) and (abs(o["grade"] - prior) >= 2 or (o["grade"] >= 8) != (prior >= 8))
            for o in opinions[r["id"]])

    owner = {r["id"] for r in rulings if "punk6529" in r["graded_by"]}
    agent = [r for r in rulings if "punk6529" not in r["graded_by"]]
    settled = {r["id"] for r in agent if disputes(r, "Claude")}
    return {"passages": len(rows), "codex": by("Codex"), "claude": by("Claude"), "owner": len(owner),
            "agent": len(settled), "agent_later": sum(1 for r in agent if not disputes(r, "Claude"))}


def hits_of(r: dict, checker: Checker) -> list[dict]:
    """The checker's hits on one passage, read the way the measurement reads it."""
    if r["kind"] == "string":
        return checker.check_string(r["text"], "string", 1, r["voice"], r.get("field", "text"))
    hits = checker.check_markdown(r["text"], r.get("path") or "page.md", r["voice"])
    return hits if r["kind"] == "page" else [h for h in hits if h["rule"] not in PAGE_ONLY]


def run(rows: list[dict], checker: Checker) -> dict[str, list[str]]:
    """The rules that hit each passage."""
    return {r["id"]: sorted({h["rule"] for h in hits_of(r, checker)}) for r in rows}


def adjudications(rows: list[dict], fired: dict[str, list[str]], checker: Checker) -> set[tuple[str, str]]:
    """The (passage, rule) pairs a ruling counts as true. Each ruling must name a passing passage
    the rule hits on the line the ruling cites, say "fault", and record who ruled, when, the line
    and the reason. A hit elsewhere in the passage is not the one the ruling read."""
    by_id = {r["id"]: r for r in rows}
    out: set[tuple[str, str]] = set()
    for x in load(ADJUDICATIONS):
        key = (x.get("id"), x.get("rule"))
        problems = [field for field in ("id", "rule", "verdict", "why", "ruled_by", "date", "line") if not x.get(field)]
        if problems:
            raise SystemExit(f"testset/adjudications.jsonl: {key} lacks {', '.join(problems)}")
        if x["verdict"] != "fault":
            raise SystemExit(f"testset/adjudications.jsonl: {key}: the verdict is \"fault\"")
        if key in out:
            raise SystemExit(f"testset/adjudications.jsonl: {key} appears twice")
        r = by_id.get(x["id"])
        if r is None or r["label"] != "pass" or x["rule"] not in fired.get(x["id"], []):
            raise SystemExit(f"testset/adjudications.jsonl: {key} is not a hit on a passing passage")
        if not str(x["line"]).isdigit():
            raise SystemExit(f"testset/adjudications.jsonl: {key}: the line is {x['line']!r}, not a line number")
        spans = [(h["line"], h.get("end", h["line"])) for h in hits_of(r, checker) if h["rule"] == x["rule"]]
        if not any(first <= int(x["line"]) <= last for first, last in spans):
            raise SystemExit(f"testset/adjudications.jsonl: {key} cites line {x['line']}, and the rule hits "
                             f"line {', '.join(str(a) for a, _ in spans)}")
        out.add(key)
    return out


def measure(rows: list[dict], fired: dict[str, list[str]], adjudicated: set[tuple[str, str]]):
    """Per rule and per voice: (true positives, false positives, adjudicated)."""
    table: dict[str, dict[str, list[int]]] = collections.defaultdict(lambda: collections.defaultdict(lambda: [0, 0, 0]))
    false_hits: dict[str, list[str]] = collections.defaultdict(list)
    for r in rows:
        for rule in fired[r["id"]]:
            for key in (r["voice"], "all"):
                cell = table[rule][key]
                if r["label"] == "fail":
                    cell[0] += 1
                elif (r["id"], rule) in adjudicated:
                    cell[0] += 1
                    cell[2] += 1
                else:
                    cell[1] += 1
            if r["label"] == "pass" and (r["id"], rule) not in adjudicated:
                false_hits[rule].append(r["id"])
    return table, false_hits


def unmatched_reasons(rows: list[dict], faults: list[dict]) -> list[dict]:
    """Failing review passages whose reason no fault expression matches: they count in no row of
    the recall table, so the table says how many there are."""
    return [r for r in rows if r["source"] == "review" and r["label"] == "fail"
            and not any(f["re"].search(r.get("note") or "") for f in faults)]


def named_faults(rows: list[dict], found) -> tuple[list[dict], dict[str, list[dict]]]:
    """The faults the judge named in each review's reason, from testset/faults.jsonl: which
    passages name each fault. A fault lists the rules meant to catch it, or none."""
    faults = load(FAULTS)
    # `found` holds every pattern page, judge-only ones included, keyed by its ID; `rules` must
    # name pages the checker runs, and `pattern` any page, since a gap links to a judge-only one.
    checked = {p.id for p in found.values() if p.checked}
    for f in faults:
        unknown = [f"rule {r}" for r in f["rules"] if r not in checked]
        if f["pattern"] and f["pattern"] not in found:
            unknown.append(f"page {f['pattern']}")
        if unknown:
            raise SystemExit(f"testset/faults.jsonl: {f['fault']!r} names no such rule or page: {', '.join(unknown)}")
        f["re"] = re.compile(f["match"], re.I)
    named: dict[str, list[dict]] = collections.defaultdict(list)
    for r in rows:
        if r["source"] != "review" or r["label"] != "fail":
            continue
        for f in faults:
            if f["re"].search(r.get("note") or ""):
                named[f["fault"]].append(r)
    return faults, named


def render_recall(faults, named, fired, unmatched: int = 0, failing: int = 0) -> list[str]:
    lines = [
        "## The faults the judge named",
        "",
        *textwrap.wrap(
            'Every review in the set is curatorial. Each review gives the judge\'s reason for a failing passage, such as "contrast formula; noun pile". [testset/faults.jsonl](../testset/faults.jsonl) maps the words of those reasons to the rules meant to catch each fault. Caught counts the failing passages where one of those rules hits, and recall is Caught divided by Named. The judge names the faults that lowered a grade most and leaves out smaller ones, so a rule\'s other hits are not counted against it here. Rules that read a whole page, such as `opening`, run on whole pages only. A review quotes an excerpt, so the faults that only those rules catch show a low recall. A fault with no rule is a gap: the judge grades it, and no rule finds it. One reason often names several faults, so the Named column counts a passage once per fault it names and does not sum to the number of passages.',
            width=100, break_long_words=False, break_on_hyphens=False),
        "",
        "| Fault the judge named | Named | Caught | Recall | Rules | Pattern |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    order = sorted(faults, key=lambda f: (not f["rules"], -len(named[f["fault"]]), f["fault"]))
    for f in order:
        rows = named.get(f["fault"], [])
        caught = sum(1 for r in rows if set(f["rules"]) & set(fired[r["id"]]))
        recall = f"{caught / len(rows):.2f}" if rows and f["rules"] else "-"
        rules = ", ".join(f"`{x}`" for x in f["rules"]) or "none: a gap"
        page = f"[{f['pattern']}](../guide/patterns/{f['pattern']}.md)" if f["pattern"] else "none"
        lines.append(f"| {f['fault']} | {len(rows)} | {caught if f['rules'] else '-'} | {recall} | {rules} | {page} |")
    lines += [
        "",
        f"Caught credits a passage when one of the fault's rules hits anywhere in it, even away from the",
        f"named fault. {unmatched} of the {failing} failing review passages give a reason that no expression",
        f"in the map matches, so they count in no row.",
    ]
    return lines + [""]


def allowed_fp(hits: int) -> int:
    return math.floor(STRICT_MAX_FP * hits)


def render(rows, table, found, problems, recall_lines=(), other=None, ev=None) -> str:
    counts = collections.Counter((r["source"], r["label"]) for r in rows)
    voices = collections.Counter((r["voice"], r["label"]) for r in rows)
    lines = [
        "# Label precision of each rule",
        "",
        "<!-- Generated by `python tools/measure.py --write` from testset/ and judge/calibration/. Edit the",
        "test set or the rules to change it; CI fails when it is stale. -->",
        "",
        *textwrap.wrap(
            f"A rule's label precision is the share of its hits that land on text labeled as failing, or on "
            f"passing text where a recorded ruling found the rule's fault. "
            f"The [test set](../testset/README.md) holds "
            f"{sum(1 for r in rows if r['source'] not in ('calibration', GUIDE_SOURCE))} passages and "
            f"{sum(1 for r in rows if r['source'] == GUIDE_SOURCE)} examples from public style guides. Of the "
            f"passages, {sum(1 for r in rows if r['source'] in STRONG)} come from the "
            f"[strong sources](../testset/README.md#the-strong-sources) the thresholds rest on, and "
            f"{sum(1 for r in rows if r['source'] in WEAK)} from the `rewrites`, `strings` and "
            f"`comments` sources, which come from commits in other repositories. The measurement also reads "
            f"{sum(1 for r in rows if r['source'] == 'calibration')} graded passages from the language judge's "
            f"[calibration set](../testset/README.md#the-calibration-passages): every undisputed passage outside "
            f"the curatorial voice, except the commit messages. In all, "
            f"{sum(v for (s, l), v in counts.items() if l == 'fail')} fail and "
            f"{sum(v for (s, l), v in counts.items() if l == 'pass')} pass.",
            width=100, break_long_words=False, break_on_hyphens=False),
        "",
        *textwrap.wrap(
            "In the table of sources, `review` holds the passages the judge quoted in its reviews, "
            "`replacement` the text it wrote in their place, and `page` the whole pages it graded. `git` "
            "holds the paragraphs that 6529 Provenance commits rewrote for the guide's rules, and `case` "
            "the passages added by hand. `rewrites`, `strings` and `comments` hold the text other "
            "repositories rewrote, `guides` the public style guides' examples, and `calibration` the "
            "calibration passages.",
            width=100, break_long_words=False, break_on_hyphens=False),
        "",
        "| Source | Fail | Pass |",
        "| --- | --- | --- |",
    ]
    for source in sorted({s for s, _ in counts}):
        lines.append(f"| {source} | {counts[(source, 'fail')]} | {counts[(source, 'pass')]} |")
    lines += ["", "| Voice | Fail | Pass |", "| --- | --- | --- |"]
    for voice in patterns.VOICES:
        if voices[(voice, "fail")] or voices[(voice, "pass")]:
            lines.append(f"| {voice} | {voices[(voice, 'fail')]} | {voices[(voice, 'pass')]} |")
    lines += [
        "",
        "## Each rule",
        "",
        "A rule counts once per passage. A hit on a passage labeled fail counts as true, whether or not the",
        "rule found the fault the passage was failed for. A hit on a passage labeled pass counts as false,",
        "unless a recorded ruling found the fault the rule names there (listed as adjudicated). Label",
        "precision is true hits over all hits. It measures agreement with the passages' labels; it does not",
        "show that each hit is right, and it says nothing of the faults a rule misses. The number in",
        "parentheses after a precision is the count of hits it rests on. A dash means the rule has zero hits",
        "in that column's passages, so they give no precision for it. Passages from one page or pull request",
        "are not independent, so a small count is weak evidence either way.",
        "",
        "The table and the thresholds read only the strong sources: the judge's reviews, replacements and",
        "graded pages, the 6529 Provenance commits that rewrote pages for these rules, and the hand-made",
        "cases.",
        "",
        "| Rule | Status | Hits | True | False | Adjudicated | Label precision | Curatorial | Technical and Solidity |",
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]

    def prec(cell) -> str:
        tp, fp, _ = cell
        return f"{tp / (tp + fp):.2f} ({tp + fp})" if tp + fp else "-"

    for p in sorted(found.values(), key=lambda p: ({"strict": 0, "flagged": 1, "judge only": 2}[p.status], p.id)):
        if not p.checked:
            continue
        if p.id in NOT_MEASURED:
            lines.append(f"| `{p.id}` | {p.status} | not measured: {NOT_MEASURED[p.id]} | | | | | | |")
            continue
        allc = table[p.id]["all"]
        tech = [table[p.id]["technical"][i] + table[p.id]["solidity"][i] for i in range(3)]
        hits = allc[0] + allc[1]
        lines.append(f"| `{p.id}` | {p.status} | {hits} | {allc[0]} | {allc[1]} | {allc[2]} | {prec(allc)} | "
                     f"{prec(table[p.id]['curatorial'])} | {prec(tech)} |")
    lines += [""] + list(recall_lines)
    if other is not None:
        calibration, rewrites, guides, coverage = other
        sg = second_grades()
        lines += [
            "## Other evidence",
            "",
            "The strong sources hold no passage in the developer, editorial or interface voice. Three kinds of",
            "evidence cover those voices: the calibration passages, the passages other repositories rewrote,",
            "and the public style guides' examples, in [Public style guides](#public-style-guides). None of",
            "them counts toward a threshold.",
            "",
            *textwrap.wrap(
                f"The maintaining agent, the Claude agent that keeps this repository and signs its grades as "
                f"\"6529 Writer\", graded the {sg['passages']} calibration passages outside the curatorial "
                f"voice on rubric 1.0. [The judge's README](../judge/README.md#what-the-calibration-set-holds-and-who-graded-it) "
                f"records the second grades since. Codex graded {sg['codex']} of them, and the owner ruled on "
                f"the {sg['owner']} it disputed. Claude agents graded {sg['claude']} blind, and the maintaining "
                f"agent ruled on the {sg['agent']} they disputed. "
                + ({0: "", 1: "It also ruled on one grade that no second grade disputed, after models graded it lower. "}
                   .get(sg["agent_later"], f"It also ruled on {sg['agent_later']} grades that no second grade "
                                           f"disputed, after models graded them lower. "))
                + f"No person has reviewed the agent's rulings, or its grades on the passages the owner did not "
                f"rule on.",
                width=100, break_long_words=False, break_on_hyphens=False),
            "",
            "The rewritten passages are the `rewrites`, `strings` and `comments` sources. They come from commits",
            "in other public 6529 repositories whose subject says they improved the writing. They are README and",
            "docs paragraphs, interface strings in the frontend's message files, and code comments. The old text",
            "counts as failing and the new text as passing. Those commits followed each repository's own",
            "conventions, so the new text can keep a fault the 6529 Writer guide names. A low number in these",
            "columns is a reason for a person to read the rule's hits there, and no rule's status rests on it.",
            "",
            "Each column reads these passages:",
            "",
            "- Calibration: every calibration passage the measurement reads.",
            "- Developer rewrites: the `rewrites` source in the developer voice.",
            "- Interface strings: the `strings` source in the interface voice.",
            "- Solidity comments: the `comments` source in the solidity voice, NatSpec and other comments.",
            "- Technical rewrites: the `rewrites` source in the technical voice.",
            "- Museum site strings: the `strings` under a `museum` key, the Museum site's own copy, in the",
            "  curatorial voice.",
            "- Public style guides: every example from the public style guides.",
            "",
            "Each column but Calibration and Public style guides reads one source in one voice. The five",
            "`comments` passages in the developer voice, three Python comments from 6529 Stream and two TypeScript",
            "comments from the frontend, fall in no column.",
            "",
            "| Rule | Calibration | Developer rewrites | Interface strings | Solidity comments | Technical rewrites | Museum site strings | Public style guides |",
            "| --- | --- | --- | --- | --- | --- | --- | --- |",
        ]
        for p in sorted(found.values(), key=lambda p: p.id):
            if not p.checked or p.id in NOT_MEASURED:
                continue
            cells = ([prec(calibration[p.id]["all"])]
                     + [prec(rewrites[(source, v)][p.id]["all"]) for source, v in WEAK_COLUMNS]
                     + [prec(guides[p.id]["all"])])
            if any(c != "-" for c in cells):
                lines.append(f"| `{p.id}` | " + " | ".join(cells) + " |")
        lines += [
            "",
            "### Public style guides",
            "",
            "[testset/guides.jsonl](../testset/guides.jsonl) holds examples that GOV.UK, Google, 18F and",
            "Digital.gov publish as writing to avoid and writing to use, under open licenses or in the public",
            "domain. Their labels are",
            "independent of 6529, but they follow those organizations' house styles, which differ from one",
            "another (GOV.UK avoids \"can't\"; Google recommends it) and in places from the 6529 Writer guide.",
            "Each row counts, for one voice, the examples the guides call wrong and how many of those any rule",
            "hits, then the examples they call right and how many of those a rule hits anyway.",
            "",
            "| Voice | Wrong | Wrong, hit by a rule | Right | Right, hit by a rule |",
            "| --- | --- | --- | --- | --- |",
        ]
        for voice in patterns.VOICES:
            c = coverage.get(voice)
            if c:
                lines.append(f"| {voice} | {c[0]} | {c[1]} | {c[2]} | {c[3]} |")
        lines.append("")
    lines += [
        "## Thresholds",
        "",
        f"A strict rule fails CI on a changed line. On a Markdown page an author can keep the text only with an",
        f"opt-out comment that gives a reason. A JSON string takes no comment, so keeping it means another voice",
        f"for its field or relaxing the rule ([configuration](configuration.md#json-string-fields)). The",
        f"`opt-out` and `unreadable` hits cannot be kept at all. A false hit therefore costs the author work, and",
        f"a rule that is often wrong can teach people to opt out without reading; the set does not record what",
        f"authors do with a hit. A strict rule is allowed at most {STRICT_MAX_FP:.0%} of its hits counted as false,",
        f"rounded down, so a rule with fewer than 10 hits in the set is allowed none.",
        "",
        f"A flagged rule fails nothing; it prints a hit for a person to read. It still costs that person's",
        f"attention, so a flagged rule runs in a voice only while at least {FLAGGED_MIN_PRECISION:.0%} of its hits",
        f"there land on failing text, once it has {FLAGGED_MIN_HITS} hits in that voice. Below that, the rule's",
        f"pattern page says the judge grades the fault in that voice instead.",
        "",
        "A new rule ships flagged. It becomes strict when it clears the strict threshold on this set and has",
        "run on real pull requests for at least one release, in a release whose changelog names the promotion",
        "([releasing.md](releasing.md#promoting-a-rule)). A rule with no hits clears that threshold, so it",
        f"also needs evidence. It needs at least {PROMOTION_MIN_HITS} hits in the strong sources, on passages from at least",
        f"{PROMOTION_MIN_SOURCES} different pages or pull requests. It also needs at least {PROMOTION_MIN_QUIET} passing passages in its",
        "voices that it stays quiet on.",
        "",
    ]
    thin = sorted((i, e) for i, e in (ev or {}).items() if i in STRICT_BEFORE_THE_BAR and below_the_bar(e))
    if thin:
        lines += [
            *textwrap.wrap(
                "The rules that were strict before release 0.9.0 set that bar stay strict, even below it. "
                "`slogan-opener` and `opening-caveat`, two such rules, are now flagged: they failed accurate "
                "text in pull requests to the 6529 Network Museum. Three strict rules, "
                "`glossary`, `opt-out` and `unreadable`, can hit nothing the set holds. "
                "These strict rules fall short of the bar:",
                width=100, break_long_words=False, break_on_hyphens=False),
            "",
            "| Rule | Hits | Pages or pull requests | Passing passages it stays quiet on |",
            "| --- | --- | --- | --- |",
        ] + [f"| `{i}` | {h} | {src} | {q} |" for i, (h, src, q) in thin] + [""]
    if problems:
        lines += ["## Rules that fail a threshold", ""] + [f"- {p}" for p in problems] + [""]
    return "\n".join(lines)


def source_of(r: dict) -> str:
    """The page or pull request a passage comes from: its origin without a commit or a line number.
    Passages from one page are not independent evidence, at one commit or at several."""
    return re.sub(r":[0-9]+$", "", re.sub(r"@[0-9a-f]{6,40}\b", "", r["origin"]))


def evidence(strong: list[dict], fired: dict[str, list[str]], found) -> dict[str, tuple[int, int, int]]:
    """For each measured strict rule: its hits on the strong sources, the pages or pull requests
    those hits come from, and the passing passages in its voices it stays quiet on."""
    out = {}
    for p in found.values():
        if not p.checked or p.status != "strict" or p.id in NOT_MEASURED:
            continue
        hit = [r for r in strong if p.id in fired[r["id"]]]
        # A page-only rule never runs on an excerpt, so only whole pages show it staying quiet.
        quiet = sum(1 for r in strong if r["label"] == "pass" and r["voice"] in p.voices and p.id not in fired[r["id"]]
                    and (p.id not in PAGE_ONLY or r["kind"] == "page"))
        out[p.id] = (len(hit), len({source_of(r) for r in hit}), quiet)
    return out


def below_the_bar(e: tuple[int, int, int]) -> bool:
    hits, sources, quiet = e
    return hits < PROMOTION_MIN_HITS or sources < PROMOTION_MIN_SOURCES or quiet < PROMOTION_MIN_QUIET


def thresholds(table, found, ev: dict[str, tuple[int, int, int]] | None = None) -> list[str]:
    problems = []
    for p in found.values():
        if not p.checked:
            continue
        tp, fp, _ = table[p.id]["all"]
        if p.status == "strict" and fp > allowed_fp(tp + fp):
            problems.append(f"`{p.id}` is strict with {fp} false hits of {tp + fp}; at most {allowed_fp(tp + fp)} are allowed")
        e = (ev or {}).get(p.id)
        if p.status == "strict" and p.id not in STRICT_BEFORE_THE_BAR and ev is not None:
            if e is None:
                # A rule the set cannot measure has no evidence, so it cannot become strict.
                problems.append(f"`{p.id}` is strict, and the test set holds no evidence for it: it "
                                f"{NOT_MEASURED.get(p.id, 'has no measurement')}")
            elif below_the_bar(e):
                problems.append(f"`{p.id}` is strict on {e[0]} hits from {e[1]} pages or pull requests, quiet on "
                                f"{e[2]} passing passages; becoming strict needs {PROMOTION_MIN_HITS} hits from "
                                f"{PROMOTION_MIN_SOURCES} and {PROMOTION_MIN_QUIET} quiet")
        if p.status == "flagged":
            for voice in sorted(p.voices):
                tp_v, fp_v, _ = table[p.id][voice]
                if tp_v + fp_v >= FLAGGED_MIN_HITS and tp_v / (tp_v + fp_v) < FLAGGED_MIN_PRECISION:
                    problems.append(f"`{p.id}` runs in the {voice} voice at precision {tp_v / (tp_v + fp_v):.2f} "
                                    f"over {tp_v + fp_v} hits")
    return sorted(problems)


def render_extra(rows: list[dict], table, found, fired) -> str:
    """A terminal report on passages kept outside the repository: counts only, never their text,
    so it can be read about private repositories without publishing them."""
    voices = [v for v in patterns.VOICES if any(r["voice"] == v for r in rows)]
    lines = [f"Extra passages: {len(rows)} ({sum(r['label'] == 'fail' for r in rows)} fail, "
             f"{sum(r['label'] == 'pass' for r in rows)} pass). Counts only; nothing here is written to the repository.", "",
             "Voice        fail  caught   pass  hit"]
    for v in voices:
        vr = [r for r in rows if r["voice"] == v]
        fail = [r for r in vr if r["label"] == "fail"]
        ok = [r for r in vr if r["label"] == "pass"]
        lines.append(f"{v:<11} {len(fail):>5} {sum(bool(fired[r['id']]) for r in fail):>7} "
                     f"{len(ok):>6} {sum(bool(fired[r['id']]) for r in ok):>4}")
    lines += ["", "Rule                 " + "".join(f"{v[:11]:>13}" for v in voices)]
    for p in sorted(found.values(), key=lambda p: p.id):
        cells = []
        for v in voices:
            tp, fp, _ = table[p.id][v]
            cells.append(f"{tp / (tp + fp):.2f} ({tp + fp})" if tp + fp else "-")
        if any(c != "-" for c in cells):
            lines.append(f"{p.id:<20} " + "".join(f"{c:>13}" for c in cells))
    return "\n".join(lines)


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--false", metavar="RULE", help="list the passing passages a rule hits")
    ap.add_argument("--extra", action="append", default=[], type=pathlib.Path, metavar="FILE",
                    help="passages kept outside the repository, such as private repositories' text; "
                         "reported to the terminal only, as counts")
    a = ap.parse_args(argv)
    found = patterns.load(ROOT)
    checker = Checker(config.Config(root=ROOT), found)
    if a.extra:
        if a.write or a.check or a.false:
            print("measure.py: --extra reports to the terminal only; it never writes, checks or lists passages",
                  file=sys.stderr)
            return 2
        missing = [str(path) for path in a.extra if not path.is_file()]
        if missing:
            # A missing file would read as no passages and hide behind the others' counts.
            print(f"measure.py: no such file: {', '.join(missing)}", file=sys.stderr)
            return 2
        extra = load_extra(a.extra)
        fired_x = run(extra, checker)
        table_x, _ = measure(extra, fired_x, set())
        print(render_extra(extra, table_x, found, fired_x))
        return 0
    rows = load(TESTSET) + load(CASES) + calibration_rows() + load(GUIDES)
    validate(rows)
    fired = run(rows, checker)
    adjudicated = adjudications(rows, fired, checker)
    strong = [r for r in rows if r["source"] in STRONG]
    table, false_hits = measure(strong, fired, adjudicated)
    calibration, _ = measure([r for r in rows if r["source"] == "calibration"], fired, set())
    # Each column reads one source in one voice, so a code comment in the developer voice never
    # counts as a developer rewrite.
    rewrites = {(source, v): measure([r for r in rows if r["source"] == source and r["voice"] == v], fired, set())[0]
                for source, v in WEAK_COLUMNS}
    guide_rows = [r for r in rows if r["source"] == GUIDE_SOURCE]
    guides, _ = measure(guide_rows, fired, set())
    coverage: dict[str, list[int]] = collections.defaultdict(lambda: [0, 0, 0, 0])
    for r in guide_rows:
        cell = coverage[r["voice"]]
        i = 0 if r["label"] == "fail" else 2
        cell[i] += 1
        cell[i + 1] += bool(fired[r["id"]])
    ev = evidence(strong, fired, found)
    problems = thresholds(table, found, ev)
    faults, named = named_faults(rows, found)
    text = render(rows, table, found, problems, render_recall(faults, named, fired, len(unmatched_reasons(rows, faults)),
                                                           sum(r['source'] == 'review' and r['label'] == 'fail' for r in rows)), (calibration, rewrites, guides, coverage), ev)
    if a.false:
        by_id = {r["id"]: r for r in rows}
        for i in false_hits.get(a.false, []):
            print(f"{i}  {by_id[i]['origin']}\n    {by_id[i]['text'][:300]!r}")
        return 0
    if a.write:
        OUT.write_text(text, encoding="utf-8")
    print(text)
    status = 0
    if problems:
        print("\nthreshold failures:\n" + "\n".join(f"  {p}" for p in problems), file=sys.stderr)
        status = 1
    if a.check and OUT.read_text(encoding="utf-8") != text:
        print("docs/precision.md is stale: run python tools/measure.py --write", file=sys.stderr)
        status = 1
    return status


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
