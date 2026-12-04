# SPDX-License-Identifier: Apache-2.0
"""The language judge's prompts and calibration.

The judge is a language model given the rubric, the core guide, the voice's pages, graded
examples and the texts. 6529 Writer builds the prompt; any model can answer it. `judge score`
compares a model's grades on the calibration passages with the agreed grades, so a team can check
that 8 means the same thing on its model as it does here.
"""

from __future__ import annotations

import collections
import json
import pathlib
import random
import re
import sys

from . import __version__, patterns
from .guide import PARENT, body, voice_page

# A Markdown code-fence line, such as ```json, that a pasted answer may keep.
FENCE_LINE = re.compile(r"^\s*(`{3,}|~{3,})\s*[A-Za-z0-9_-]*\s*$")

# How far a model may stray from the agreed grades, in each voice, and still be used as the judge.
MAX_MEAN_ERROR = 1.0
MIN_PASS_AGREEMENT = 0.9
# Same-side agreement can hide a class: with 2 passing texts among 11, a model that fails one of
# them still agrees on 91%. So a voice needs this many scored passing and failing passages, and the
# model must agree on this share of each class.
MIN_PER_CLASS = 5
MIN_CLASS_AGREEMENT = 0.8
EXAMPLES_PER_VOICE = 6
# The calibration prompt lists passages in this fixed shuffle, so their order says nothing of
# their grades and every run sees the same prompt.
SEED = 6529


def calibration(root: pathlib.Path | None = None) -> list[dict]:
    root = root or patterns.data_root()
    path = root / "judge" / "calibration" / "passages.jsonl"
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def scored(root: pathlib.Path | None = None, voice: str | None = None) -> list[dict]:
    """The passages a model is scored on: agreed, not shown as prompt examples."""
    return [p for p in calibration(root) if p["status"] == "agreed" and not p["example"]
            and (voice is None or p["voice"] == voice)]


def examples(voice: str, root: pathlib.Path | None = None) -> list[dict]:
    """Up to six graded examples for the voice's prompt, spread from failing to passing. They are
    never among the scored passages."""
    found = [p for p in calibration(root) if p["voice"] == voice and p["example"]]
    found.sort(key=lambda p: (p["grade"], p["id"]))
    if len(found) <= EXAMPLES_PER_VOICE:
        return found
    step = (len(found) - 1) / (EXAMPLES_PER_VOICE - 1)
    return [found[round(i * step)] for i in range(EXAMPLES_PER_VOICE)]


def _example(p: dict) -> str:
    out = [f"Kind: {p['kind']}. Grade: {p['grade']}. Why: {p['why']}", ""]
    if p.get("context"):
        out += [f"Context, from the record: {p['context']}", ""]
    out += ["<text>", p["text"], "</text>"]
    if p.get("replacement"):
        label = ("Replacement, which passes once each marked fact is filled from the record:"
                 if "[fact:" in p["replacement"] else "Replacement that passes:")
        out += ["", label, "", "<text>", p["replacement"], "</text>"]
    return "\n".join(out)


def policy(voices: list[str], root: pathlib.Path) -> list[str]:
    """The rules a grader reads: the rubric, the core guide and each voice, with its parent."""
    parts = ["# The rubric\n", body(root / "judge" / "rubric.md", level=1, root=root), "# The core guide\n",
             body(root / "guide" / "core.md", level=1, root=root)]
    seen: list[str] = []
    for v in voices:
        for page in ([PARENT[v]] if v in PARENT else []) + [v]:
            if page not in seen:
                seen.append(page)
    for v in seen:
        parts += [f"# The {v} voice\n", body(voice_page(root, v), level=1, root=root)]
    return parts


def prompt(voice: str, texts: list[pathlib.Path], sources: list[pathlib.Path], root: pathlib.Path | None = None) -> str:
    root = root or patterns.data_root()
    parts = [body(root / "judge" / "prompt.md")] + policy([voice], root) + ["# Graded examples\n"]
    parts += [f"## Example {i}\n\n{_example(p)}\n" for i, p in enumerate(examples(voice, root), 1)]
    if sources:
        parts.append("# Sources the text must agree with\n")
        for s in sources:
            parts.append(f"## `{s.as_posix()}`\n\n<source>\n{s.read_text(encoding='utf-8')}\n</source>\n")
    parts.append("# Texts to grade\n")
    for t in texts:
        numbered = "\n".join(f"{n:>4}  {line}" for n, line in enumerate(t.read_text(encoding="utf-8").splitlines(), 1))
        parts.append(f"## `{t.as_posix()}`\n\n<text>\n{numbered}\n</text>\n")
    parts.append(f"<!-- 6529 Writer {__version__}, judge prompt for the {voice} voice -->\n")
    return "\n".join(parts)


def calibration_prompt(voice: str | None, root: pathlib.Path | None = None) -> str:
    """The scored passages without their grades, in a fixed shuffle, as one prompt. The model
    answers with one JSON line per passage: {"id": ..., "grade": N}."""
    root = root or patterns.data_root()
    found = scored(root, voice)
    random.Random(SEED).shuffle(found)
    voices = [voice] if voice else sorted({p["voice"] for p in found}, key=patterns.VOICES.index)
    parts = [body(root / "judge" / "calibration-prompt.md")] + policy(voices, root) + ["# Passages to grade\n"]
    for p in found:
        context = f"Context, from the record: {p['context']}\n\n" if p.get("context") else ""
        parts.append(f"## {p['id']}\n\nVoice: {p['voice']}. Kind: {p['kind']}.\n\n{context}<text>\n{p['text']}\n</text>\n")
    parts.append(f"<!-- 6529 Writer {__version__}, calibration prompt, {len(found)} passages -->\n")
    return "\n".join(parts)


class GradesError(ValueError):
    pass


def read_grades(path: pathlib.Path) -> dict[str, int]:
    """One JSON object per line, {"id": "...", "grade": N}, N an integer from 1 to 10. Blank lines
    and code-fence lines are skipped; anything else is an error."""
    given: dict[str, int] = {}
    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        # A chat app often wraps the answer in ```json ... ```; a person pastes it as it came.
        if not line.strip() or FENCE_LINE.match(line):
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError as e:
            raise GradesError(f"line {n}: not JSON: {e.msg}") from e
        if not isinstance(row, dict) or set(row) - {"id", "grade"} or "id" not in row or "grade" not in row:
            raise GradesError(f"line {n}: each line is {{\"id\": ..., \"grade\": N}} and nothing else")
        grade = row["grade"]
        if not isinstance(row["id"], str) or isinstance(grade, bool) or not isinstance(grade, int) or not 1 <= grade <= 10:
            raise GradesError(f"line {n}: the id is a string and the grade an integer from 1 to 10")
        if row["id"] in given:
            raise GradesError(f"line {n}: {row['id']} is graded twice")
        given[row["id"]] = grade
    return given


def score(path: pathlib.Path, root: pathlib.Path | None = None, voice: str | None = None) -> int:
    """0 when the model is calibrated in every voice scored, 1 when it is not, 2 for a grades file
    that cannot be read or does not match the calibration set."""
    agreed = {p["id"]: p for p in scored(root, voice)}
    try:
        given = read_grades(path)
    except (GradesError, OSError) as e:
        print(f"judge score: {e}", file=sys.stderr)
        return 2
    extra = sorted(set(given) - set(agreed))
    if extra:
        print(f"judge score: {len(extra)} IDs are not scored passages{' in this voice' if voice else ''}: "
              f"{', '.join(extra[:5])}", file=sys.stderr)
        return 2
    missing = sorted(set(agreed) - set(given))
    ok = not missing
    print(f"{len(given)} of {len(agreed)} passages graded" + (f"; missing: {', '.join(missing[:5])}" if missing else ""))
    by_voice: dict[str, list[str]] = collections.defaultdict(list)
    for i in given:
        by_voice[agreed[i]["voice"]].append(i)
    for v in sorted(by_voice, key=patterns.VOICES.index):
        ids = by_voice[v]
        mean = sum(abs(given[i] - agreed[i]["grade"]) for i in ids) / len(ids)
        side = sum((given[i] >= 8) == (agreed[i]["grade"] >= 8) for i in ids) / len(ids)
        passing = [i for i in ids if agreed[i]["grade"] >= 8]
        failing = [i for i in ids if agreed[i]["grade"] < 8]
        approvals = sum(given[i] >= 8 for i in failing)
        rejections = sum(given[i] < 8 for i in passing)
        pass_agree = (len(passing) - rejections) / len(passing) if passing else 0.0
        fail_agree = (len(failing) - approvals) / len(failing) if failing else 0.0
        enough = len(passing) >= MIN_PER_CLASS and len(failing) >= MIN_PER_CLASS
        good = (enough and mean <= MAX_MEAN_ERROR and side >= MIN_PASS_AGREEMENT
                and pass_agree >= MIN_CLASS_AGREEMENT and fail_agree >= MIN_CLASS_AGREEMENT)
        ok = ok and good
        verdict = "" if good else ("  TOO FEW REFERENCES" if not enough else "  NOT CALIBRATED")
        kept_pass = f"passing kept {pass_agree:.0%} of {len(passing)}" if passing else "no passing references"
        kept_fail = f"failing kept {fail_agree:.0%} of {len(failing)}" if failing else "no failing references"
        print(f"  {v:<11} {len(ids):>3} passages: mean distance {mean:.2f}, same side of 8 {side:.0%}, "
              f"{kept_pass}, {kept_fail}{verdict}")
        if not any(agreed[i]["control"] for i in ids):
            # Codex's review of 0.9.0: three voices have no truth control, so their result says
            # nothing of the cap at 1 for an untrue statement.
            print(f"  {'':<11} no truth control in this voice: the score does not show that the model "
                  f"grades an untrue statement 1")
    for i in sorted(i for i in given if agreed[i]["control"]):
        if given[i] != 1:
            ok = False
            print(f"  truth control {i} ({agreed[i]['voice']}): graded {given[i]}, must be 1: {agreed[i]['why']}")
    # Every passage on the other side of 8, then the largest other distances, up to ten lines.
    crossed = sorted((i for i in given if (given[i] >= 8) != (agreed[i]["grade"] >= 8)),
                     key=lambda i: -abs(given[i] - agreed[i]["grade"]))
    for i in crossed:
        print(f"  {i}: agreed {agreed[i]['grade']}, given {given[i]}, other side of 8: {agreed[i]['why']}")
    others = sorted((i for i in given if i not in crossed and given[i] != agreed[i]["grade"]),
                    key=lambda i: -abs(given[i] - agreed[i]["grade"]))[:max(0, 10 - len(crossed))]
    for i in others:
        print(f"  {i}: agreed {agreed[i]['grade']}, given {given[i]}: {agreed[i]['why']}")
    print("calibrated" if ok else "not calibrated: do not use this model as the judge until it is")
    return 0 if ok else 1
