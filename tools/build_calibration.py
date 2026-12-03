#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build judge/calibration/passages.jsonl: graded texts in every voice, each with its grade, the
reason, who graded it, any second opinion, and whether it is agreed.

    python tools/build_calibration.py           # write the file
    python tools/build_calibration.py --check   # exit 1 if the file differs from what it builds

Sources, all in the repository:

- testset/passages.jsonl: the curatorial passages, chosen the same way each time. For each grade
  from 2 to 7, review passages are sorted by ID and taken in turn from different reviews, up to
  PER_GRADE; passing texts are the shortest whole pages graded 8 or 9. Grade-1 review passages are
  left out: each grade of 1 rests on a record, a page or a template around the passage (an untrue
  statement, a placeholder shown as content), and the set does not hold them.
- judge/calibration/voices.jsonl: the other voices' passages, graded on rubric 1.0 by 6529 Writer
  for the owner, who delegated the grading.
- judge/calibration/opinions.jsonl: second opinions on passages, with who gave them.
- judge/calibration/rulings.jsonl: grades that supersede an earlier one, with the evidence. The
  rulings apply in the order of the file, and each earlier grade stays in the passage's history,
  so a second ruling on a passage keeps the first. A ruling may give `prior`, the grade it
  replaces; the build stops if the passage holds another grade by then. It gives `opinions`, the
  number of opinions on the passage it settles, in file order; a later opinion can dispute the
  passage again. A ruling or an opinion on an ID the set does not hold stops the build.

A passage is "disputed" when a second opinion differs by two or more, or falls on the other side
of the pass mark, and no ruling settles it. Disputed passages stay in the file and out of the score.
A passage graded 1 with the record that makes it untrue in its context is a truth control: a
calibrated model must give it 1. IDs are hashes of the passage, so they say nothing of its grade.
"""

from __future__ import annotations

import argparse
import collections
import hashlib
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
CAL = ROOT / "judge" / "calibration"
PER_GRADE = 5
# Passing pages: the shortest the judge graded 8 or 9, up to this many characters. 0.9.0 raised both
# so every voice has at least five scored passing passages (judge.MIN_PER_CLASS).
PASSING = 12
PASSING_MAX_CHARS = 5000
MAX_CHARS = 2400
EXAMPLE_GRADES = {2, 4, 6, 7, 8, 9}
JUDGE = "the language judge, in its reviews of Museum pull requests on 29 November 2026"


def load(path: pathlib.Path) -> list[dict]:
    if not path.is_file():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def pid(voice: str, origin: str, text: str) -> str:
    return "c" + hashlib.sha256(f"{voice}\0{origin}\0{text}".encode()).hexdigest()[:10]


def curatorial(rows: list[dict]) -> list[dict]:
    replacement = {}
    for r in rows:
        if r["source"] == "replacement":
            replacement[(r["origin"], r["note"].removeprefix("the judge's replacement for "))] = r["text"]
    chosen: list[dict] = []
    for grade in range(2, 8):
        pool = sorted((r for r in rows if r["source"] == "review" and r["grade"] == grade
                       and len(r["text"]) <= MAX_CHARS and "untrue" not in r["note"].lower()), key=lambda r: r["id"])
        seen: collections.Counter = collections.Counter()
        picked: list[dict] = []
        for rnd in range(3):
            for r in pool:
                review = r["origin"].split(" review ")[1].split(",")[0]
                if seen[review] == rnd and r not in picked and len(picked) < PER_GRADE:
                    picked.append(r)
                    seen[review] += 1
        for i, r in enumerate(picked):
            chosen.append({"voice": r["voice"], "kind": r["kind"], "grade": grade, "why": r["note"], "text": r["text"],
                           "replacement": replacement.get((r["origin"], r["note"]), ""), "context": "",
                           "example": grade in EXAMPLE_GRADES and i == 0, "origin": r["origin"], "graded_by": JUDGE})
    pages = sorted((r for r in rows if r["source"] == "page" and r["grade"] and r["grade"] >= 8
                    and len(r["text"]) <= PASSING_MAX_CHARS), key=lambda r: (len(r["text"]), r["id"]))
    for i, r in enumerate(pages[:PASSING]):
        chosen.append({"voice": r["voice"], "kind": "text", "grade": r["grade"], "why": f"passed: {r['note']}",
                       "text": r["text"], "replacement": "", "context": "", "example": i < 2,
                       "origin": r["origin"], "graded_by": JUDGE})
    return chosen


def build() -> str:
    rows = load(ROOT / "testset" / "passages.jsonl")
    chosen = curatorial(rows)
    for v in load(CAL / "voices.jsonl"):
        v = {k: v[k] for k in ("voice", "kind", "grade", "why", "text", "replacement", "context", "example",
                               "origin", "graded_by")}
        chosen.append(v)
    for c in chosen:
        c["id"] = pid(c["voice"], c["origin"], c["text"])
    ids = {c["id"] for c in chosen}
    opinions: dict[str, list[dict]] = collections.defaultdict(list)
    for o in load(CAL / "opinions.jsonl"):
        opinions[o["id"]].append({"grader": o["grader"], "grade": o["grade"], "reason": o["reason"]})
    rulings: dict[str, list[dict]] = collections.defaultdict(list)
    for r in load(CAL / "rulings.jsonl"):
        missing = [f for f in ("id", "grade", "graded_by", "why") if not r.get(f)] + (["opinions"] if "opinions" not in r else [])
        if missing:
            raise SystemExit(f"judge/calibration/rulings.jsonl: a ruling on {r.get('id')!r} lacks {', '.join(missing)}")
        rulings[r["id"]].append(r)
    for name, found in (("opinions", opinions), ("rulings", rulings)):
        unknown = sorted(set(found) - ids)
        if unknown:
            raise SystemExit(f"judge/calibration/{name}.jsonl names passages the set does not hold: {', '.join(unknown)}")
    out = []
    for c in chosen:
        c["history"] = []
        c["opinions"] = opinions.get(c["id"], [])
        for ruling in rulings.get(c["id"], []):
            if "prior" in ruling and ruling["prior"] != c["grade"]:
                raise SystemExit(f"judge/calibration/rulings.jsonl: a ruling on {c['id']} replaces grade "
                                 f"{ruling['prior']}, and the passage holds {c['grade']}")
            c["history"].append({"grade": c["grade"], "graded_by": c["graded_by"], "why": c["why"]})
            c["grade"], c["graded_by"], c["why"] = ruling["grade"], ruling["graded_by"], ruling["why"]
            c["context"] = ruling.get("context", c["context"])
        # A ruling settles the opinions it saw. `opinions` in the latest ruling counts them, in file
        # order; an opinion added after it can dispute the passage again.
        latest = rulings[c["id"]][-1] if rulings.get(c["id"]) else None
        settled = 0 if latest is None else latest["opinions"]
        if isinstance(settled, bool) or not isinstance(settled, int) or not 0 <= settled <= len(c["opinions"]):
            # A count above the opinions there are would also settle the ones added later.
            raise SystemExit(f"judge/calibration/rulings.jsonl: a ruling on {c['id']} settles {settled!r} opinions, "
                             f"and the passage has {len(c['opinions'])}")
        disputed = any(abs(o["grade"] - c["grade"]) >= 2 or (o["grade"] >= 8) != (c["grade"] >= 8)
                       for o in c["opinions"][settled:])
        c["status"] = "disputed" if disputed else "agreed"
        c["control"] = c["grade"] == 1 and bool(c["context"]) and c["status"] == "agreed"
        if c["control"] or c["status"] == "disputed":
            c["example"] = False
        out.append(c)
    order = ("id", "voice", "kind", "grade", "status", "control", "example", "why", "text", "replacement",
             "context", "origin", "graded_by", "opinions", "history")
    out.sort(key=lambda c: c["id"])
    return "".join(json.dumps({k: c[k] for k in order}, ensure_ascii=False) + "\n" for c in out)


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--check", action="store_true", help="compare with the committed file; write nothing")
    a = ap.parse_args(argv)
    text = build()
    path = CAL / "passages.jsonl"
    if a.check:
        current = path.read_bytes().decode("utf-8").replace("\r\n", "\n") if path.is_file() else ""
        if current != text:
            print("judge/calibration/passages.jsonl is stale: run python tools/build_calibration.py", file=sys.stderr)
            return 1
        return 0
    path.write_bytes(text.encode("utf-8"))
    rows = [json.loads(line) for line in text.splitlines()]
    print(f"{len(rows)} calibration passages; {sum(r['status'] == 'agreed' for r in rows)} agreed, "
          f"{sum(r['control'] for r in rows)} truth controls, {sum(r['example'] for r in rows)} prompt examples")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
