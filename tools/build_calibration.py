#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Choose judge/calibration/passages.jsonl from the test set: texts the language judge graded,
spread across the scale, with the judge's reason and, for a failing passage, its replacement.

    python tools/build_calibration.py

The choice is deterministic: for each grade from 2 to 7, the review passages are sorted by ID and
taken in turn from different reviews, up to PER_GRADE; passing texts are the shortest whole pages
graded 8 or 9. Grade-1 passages are left out: each was graded 1 for an untrue statement, which a
model can only find with the record beside the text, and calibration grades language alone.

Those passages are all curatorial. The other voices' passages are graded by hand in
judge/calibration/voices.jsonl, each with who graded it, and are appended as they are.
"""

from __future__ import annotations

import collections
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
PER_GRADE = 5
PASSING = 8
MAX_CHARS = 2400
EXAMPLES = {2, 4, 6, 7, 8, 9}
JUDGE = "the language judge, in its reviews of Museum pull requests on 29 November 2026"


def main() -> int:
    rows = [json.loads(line) for line in (ROOT / "testset" / "passages.jsonl").read_text(encoding="utf-8").splitlines()]
    replacement = {}
    for r in rows:
        if r["source"] == "replacement":
            replacement[(r["origin"], r["note"].removeprefix("the judge's replacement for "))] = r["text"]
    chosen: list[dict] = []
    for grade in range(2, 8):
        pool = sorted((r for r in rows if r["source"] == "review" and r["grade"] == grade
                       and len(r["text"]) <= MAX_CHARS and "untrue" not in r["note"].lower()), key=lambda r: r["id"])
        seen: collections.Counter = collections.Counter()
        picked = []
        for rnd in range(3):
            for r in pool:
                review = r["origin"].split(" review ")[1].split(",")[0]
                if seen[review] == rnd and r not in picked and len(picked) < PER_GRADE:
                    picked.append(r)
                    seen[review] += 1
        for i, r in enumerate(picked):
            chosen.append({
                "id": f"cal-{grade}-{i + 1}", "voice": r["voice"], "kind": r["kind"], "grade": grade,
                "why": r["note"], "text": r["text"],
                "replacement": replacement.get((r["origin"], r["note"]), ""), "context": "",
                "example": grade in EXAMPLES and i == 0, "origin": r["origin"], "graded_by": JUDGE,
            })
    pages = sorted((r for r in rows if r["source"] == "page" and r["grade"] and r["grade"] >= 8
                    and len(r["text"]) <= 3200), key=lambda r: (len(r["text"]), r["id"]))
    for i, r in enumerate(pages[:PASSING]):
        chosen.append({
            "id": f"cal-pass-{i + 1}", "voice": r["voice"], "kind": "text", "grade": r["grade"],
            "why": f"passed: {r['note']}", "text": r["text"], "replacement": "", "context": "",
            "example": i < 2, "origin": r["origin"], "graded_by": JUDGE,
        })
    voices = ROOT / "judge" / "calibration" / "voices.jsonl"
    if voices.is_file():
        chosen += [json.loads(line) for line in voices.read_text(encoding="utf-8").splitlines() if line.strip()]
    out = ROOT / "judge" / "calibration" / "passages.jsonl"
    out.write_text("".join(json.dumps(c, ensure_ascii=False) + "\n" for c in chosen), encoding="utf-8")
    print(f"{len(chosen)} calibration passages: " + ", ".join(
        f"{g}: {sum(1 for c in chosen if c['grade'] == g)}" for g in sorted({c['grade'] for c in chosen})))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
