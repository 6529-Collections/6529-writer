# SPDX-License-Identifier: Apache-2.0
"""The language judge's prompt and calibration.

The judge is a language model given judge/prompt.md, judge/rubric.md, the voice's guide page and
graded examples from judge/calibration/. 6529 Writer builds the prompt; any model can answer it.
`judge score` compares a model's grades on the calibration passages with the agreed grades, so a
team can check that 8 means the same thing on its model as it does here.
"""

from __future__ import annotations

import json
import pathlib
import sys

from . import __version__, patterns
from .guide import body, voice_page

# How far a model may stray from the agreed grades and still be used as the judge. The pass
# line is what matters most, so it carries the tighter limit.
MAX_MEAN_ERROR = 1.0
MIN_PASS_AGREEMENT = 0.9
EXAMPLES_PER_VOICE = 6


def calibration(root: pathlib.Path | None = None) -> list[dict]:
    root = root or patterns.data_root()
    path = root / "judge" / "calibration" / "passages.jsonl"
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def examples(voice: str, root: pathlib.Path | None = None) -> list[dict]:
    """Graded examples for the prompt: for the voice, a spread from failing to passing."""
    found = [p for p in calibration(root) if p["voice"] == voice and p.get("example")]
    found.sort(key=lambda p: p["grade"])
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
        out += ["", "Replacement that passes:", "", "<text>", p["replacement"], "</text>"]
    return "\n".join(out)


def prompt(voice: str, texts: list[pathlib.Path], sources: list[pathlib.Path], root: pathlib.Path | None = None) -> str:
    root = root or patterns.data_root()
    parts = [
        body(root / "judge" / "prompt.md"),
        "# The rubric\n",
        body(root / "judge" / "rubric.md", level=1),
        f"# The {voice} voice\n",
        body(voice_page(root, voice), level=1),
        "# Graded examples\n",
    ]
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
    """The calibration passages without their grades, as one prompt. The model answers with one
    JSON line per passage: {"id": ..., "grade": N}."""
    root = root or patterns.data_root()
    found = [p for p in calibration(root) if voice is None or p["voice"] == voice]
    parts = [
        body(root / "judge" / "prompt.md"),
        "# The rubric\n",
        body(root / "judge" / "rubric.md", level=1),
        "# Passages to grade\n",
        "Grade each passage on its own, by the rubric and the voice named with it. Some passages are "
        "short strings, such as a heading or a status word: grade them as strings. Answer with one JSON "
        "line per passage and nothing else: {\"id\": \"...\", \"grade\": N}.\n",
    ]
    for p in found:
        context = f"Context, from the record: {p['context']}\n\n" if p.get("context") else ""
        parts.append(f"## {p['id']}\n\nVoice: {p['voice']}. Kind: {p['kind']}.\n\n{context}<text>\n{p['text']}\n</text>\n")
    return "\n".join(parts)


def score(path: pathlib.Path, root: pathlib.Path | None = None, voice: str | None = None) -> int:
    """Compare a model's grades with the agreed ones: for one voice, or for the whole set."""
    agreed = {p["id"]: p for p in calibration(root) if voice is None or p["voice"] == voice}
    given: dict[str, float] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip().strip(",")
        if not line.startswith("{"):
            continue
        row = json.loads(line)
        given[str(row["id"])] = float(row["grade"])
    missing = sorted(set(agreed) - set(given))
    both = [i for i in agreed if i in given]
    if not both:
        print("judge score: no calibration IDs in the grades file", file=sys.stderr)
        return 2
    errors = [abs(given[i] - agreed[i]["grade"]) for i in both]
    same_side = [(given[i] >= 8) == (agreed[i]["grade"] >= 8) for i in both]
    mean = sum(errors) / len(errors)
    agreement = sum(same_side) / len(same_side)
    print(f"{len(both)} passages graded, {len(missing)} missing")
    print(f"mean distance from the agreed grade: {mean:.2f} (at most {MAX_MEAN_ERROR})")
    print(f"same side of the pass mark: {agreement:.0%} (at least {MIN_PASS_AGREEMENT:.0%})")
    for voice in sorted({agreed[i]["voice"] for i in both}):
        ids = [i for i in both if agreed[i]["voice"] == voice]
        v_mean = sum(abs(given[i] - agreed[i]["grade"]) for i in ids) / len(ids)
        v_side = sum((given[i] >= 8) == (agreed[i]["grade"] >= 8) for i in ids) / len(ids)
        print(f"  {voice:<11} {len(ids):>3} passages, mean distance {v_mean:.2f}, same side {v_side:.0%}")
    worst = sorted(both, key=lambda i: -abs(given[i] - agreed[i]["grade"]))[:10]
    for i in worst:
        if given[i] != agreed[i]["grade"]:
            print(f"  {i}: agreed {agreed[i]['grade']}, given {given[i]:g}: {agreed[i]['why']}")
    ok = mean <= MAX_MEAN_ERROR and agreement >= MIN_PASS_AGREEMENT and not missing
    print("calibrated" if ok else "not calibrated: do not use this model as the judge until it is")
    return 0 if ok else 1
