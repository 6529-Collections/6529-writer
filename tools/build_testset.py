#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build testset/passages.jsonl from the language judge's reviews and from git history.

The output is committed; CI reads it and never runs this script. Run it again when the judge has
graded more text, then run tools/measure.py and commit both results.

    python tools/build_testset.py --reviews DIR --museum PATH --git PATH@COMMIT[,COMMIT] ...

--reviews  the folder of review files (pr-N.md and the like), each one a comment the judge posted
           on a 6529networkmuseum pull request
--museum   a clone of 6529-Collections/6529networkmuseum with the reviewed heads fetched
--git      a public repository and the commits whose Markdown changes were rewrites for the
           writing rules, as before and after pairs

Each line of the output is one passage:

  id      stable ID: the source, the file and the line
  source  "review" (a passage the judge quoted), "replacement" (the judge's text for it),
          "page" (a whole page the judge graded) or "git" (a paragraph a commit rewrote)
  voice   the voice the text was written in
  kind    "string", "passage" or "page"
  label   "fail" or "pass"; a review passage fails when graded under 8, a replacement passes
  grade   the judge's grade, where the judge gave one
  text    the passage, as Markdown
  path    the file the passage comes from, so rules that depend on the file name (README.md) see it
  note    the judge's reason, or the commit subject
  origin  where the passage came from: repository, commit and path
"""

from __future__ import annotations

import argparse
import collections
import hashlib
import json
import pathlib
import re
import subprocess
import sys

MUSEUM = "6529-Collections/6529networkmuseum"
HEAD = re.compile(r"Head reviewed: `([0-9a-f]{7,40})`")
PASSAGE = re.compile(r"^\*\*`([^`]+)`(?:[^*]*)\*\*\s*(?:\((.*)\))?\s*$")
GRADE = re.compile(r"\bgrade (\d+)\b|^(\d+)(?:;|:| \()|^(\d+)$")
TABLE_ROW = re.compile(r"^\|\s*`([^`]+\.md)`\s*\|\s*(\d+)\b")
FACT = re.compile(r"\[fact:[^\]]*\]")
PAGE_MAX = 40_000
# What the builder left out, and why; printed after each build.
SKIPPED: "collections.Counter[str]" = collections.Counter()


def git(repo: pathlib.Path, *args: str) -> str | None:
    try:
        out = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, check=True)
    except subprocess.CalledProcessError:
        return None
    return out.stdout.decode("utf-8", errors="replace")


def unquote(lines: list[str]) -> str:
    """The text of a block quote, as Markdown again."""
    out = []
    for line in lines:
        out.append(re.sub(r"^>\s?", "", line))
    return "\n".join(out).strip()


def voice_of(path: str) -> str:
    return "curatorial"


def kind_of(path: str, text: str) -> str:
    words = len(text.split())
    if text.lstrip().startswith(("#", "|", "- ", "1. ")):
        return "passage"
    if path.endswith(".json") or path.endswith(".ts") or path.endswith(".py") or words <= 12:
        return "string"
    return "passage"


# Reviews of rendered pages, which quote a page title and its first paragraph on one line.
TITLE_NOTATION = {"fe-museum-rebuild"}
TITLE_DASH = re.compile(r"^([^—.\n]{3,90}) — ([A-Z0-9*_\"“].*)$", re.S)


def title_split(text: str) -> str:
    """The reviews of rendered pages quote a page's title and its first paragraph on one line,
    joined by a dash: "Moving the record on chain — In August 2026 ...". Split them back into a
    heading and a paragraph, so the dash of the notation is not read as the page's own."""
    m = TITLE_DASH.match(text.strip())
    if m and len(m.group(1).split()) <= 12:
        return f"# {m.group(1).strip()}\n\n{m.group(2).strip()}"
    return text


def pid(*parts: str) -> str:
    return hashlib.sha256("\0".join(parts).encode()).hexdigest()[:12]


def reviews(folder: pathlib.Path) -> list[dict]:
    out: list[dict] = []
    for review in sorted(folder.glob("*.md")):
        if review.name == "judge-brief.md":
            continue
        lines = review.read_text(encoding="utf-8").splitlines()
        i = 0
        while i < len(lines):
            m = PASSAGE.match(lines[i].strip())
            if not m:
                i += 1
                continue
            path, note = m.group(1), (m.group(2) or "").strip()
            grade = None
            g = GRADE.search(note)
            if g:
                grade = int(next(x for x in g.groups() if x))
            j = i + 1
            before: list[str] = []
            while j < len(lines) and not lines[j].startswith("Replace with") and not PASSAGE.match(lines[j].strip()):
                if lines[j].startswith(">"):
                    before.append(lines[j])
                elif before and lines[j].strip() == "":
                    before.append(">")
                j += 1
            after: list[str] = []
            if j < len(lines) and lines[j].startswith("Replace with"):
                k = j + 1
                while k < len(lines) and (lines[k].startswith(">") or not lines[k].strip()):
                    if lines[k].startswith(">"):
                        after.append(lines[k])
                    elif after:
                        after.append(">")
                    k += 1
                j = k
            text = unquote(before)
            if review.stem in TITLE_NOTATION:
                text = title_split(text)
            line = re.search(r"lines? (\d+)", lines[i])
            where = f"{review.stem}:{path}:{line.group(1) if line else '?'}"
            if text and grade is not None:
                out.append({
                    "id": "r-" + pid(where, text), "source": "review", "voice": voice_of(path),
                    "kind": kind_of(path, text), "label": "fail" if grade < 8 else "pass", "grade": grade,
                    "text": text, "note": note, "origin": f"{MUSEUM} review {review.stem}, {path}", "path": path,
                })
            repl = unquote(after).strip() if after else ""
            repl = re.sub(r"[ \t]{2,}", " ", repl)
            if review.stem in TITLE_NOTATION:
                repl = title_split(repl)
            if FACT.search(repl):
                # A replacement with a missing fact marked is a draft, not passing text.
                SKIPPED["replacement with a [fact: ...] mark"] += 1
                repl = ""
            if repl and text:
                out.append({
                    "id": "p-" + pid(where, repl), "source": "replacement", "voice": voice_of(path),
                    "kind": kind_of(path, repl), "label": "pass", "grade": None,
                    "text": repl, "note": f"the judge's replacement for {note}" if note else "the judge's replacement",
                    "origin": f"{MUSEUM} review {review.stem}, {path}", "path": path,
                })
            i = max(j, i + 1)
    return out


def pages(folder: pathlib.Path, museum: pathlib.Path) -> list[dict]:
    """Whole pages the judge graded, read at the head the review names."""
    out: list[dict] = []
    seen: set[tuple[str, str]] = set()
    for review in sorted(folder.glob("*.md")):
        text = review.read_text(encoding="utf-8")
        head = HEAD.search(text)
        if not head:
            continue
        sha = head.group(1)
        for line in text.splitlines():
            m = TABLE_ROW.match(line.strip())
            if not m:
                continue
            path, grade = m.group(1), int(m.group(2))
            body = git(museum, "show", f"{sha}:{path}")
            if body is None or not body.strip():
                SKIPPED["page missing at the reviewed head"] += 1
                continue
            if len(body) > PAGE_MAX:
                SKIPPED[f"page over {PAGE_MAX:,} characters"] += 1
                continue
            key = (path, hashlib.sha256(body.encode()).hexdigest())
            if key in seen:
                continue
            seen.add(key)
            out.append({
                "id": "g-" + pid(review.stem, path, sha), "source": "page", "voice": "curatorial", "kind": "page",
                "label": "fail" if grade < 8 else "pass", "grade": grade, "text": body,
                "note": f"graded {grade} in review {review.stem}",
                "origin": f"{MUSEUM}@{sha} {path}", "path": path,
            })
    return out


def paragraphs(text: str) -> list[str]:
    paras, cur = [], []
    for line in text.splitlines():
        if line.strip():
            cur.append(line)
        elif cur:
            paras.append("\n".join(cur))
            cur = []
    if cur:
        paras.append("\n".join(cur))
    return paras


def history(spec: str) -> list[dict]:
    """Paragraphs a commit removed (before) and added (after) in its Markdown pages."""
    repo_s, _, commits = spec.rpartition("@")
    repo = pathlib.Path(repo_s)
    remote = (git(repo, "remote", "get-url", "origin") or "").strip()
    name = re.sub(r"^.*github\.com[:/]|\.git$", "", remote) or repo.name
    voice = "solidity" if name.endswith("6529-provenance") else "technical"
    out: list[dict] = []
    for commit in commits.split(","):
        subject = (git(repo, "log", "-1", "--format=%s", commit) or "").strip()
        files = (git(repo, "diff", "--name-only", f"{commit}^", commit, "--", "*.md") or "").split()
        for path in files:
            # Word lists and frozen pages: the guide, the glossary, the changelog and the dated
            # design record, which the repositories' own checks skip.
            if path.endswith(("WRITING.md", "glossary.md", "CHANGELOG.md", "CLAUDE.md")) or "history/" in path:
                continue
            old = git(repo, "show", f"{commit}^:{path}") or ""
            new = git(repo, "show", f"{commit}:{path}") or ""
            old_p, new_p = paragraphs(old), paragraphs(new)
            gone = [p for p in old_p if p not in new_p]
            came = [p for p in new_p if p not in old_p]
            for label, group in (("fail", gone), ("pass", came)):
                for p in group:
                    if p.lstrip().startswith(("#", "|", "```", "<!--")) or len(p.split()) < 8:
                        continue
                    out.append({
                        "id": "h-" + pid(name, commit, path, p), "source": "git", "voice": voice, "kind": "passage",
                        "label": label, "grade": None, "text": p,
                        "note": f"{'removed' if label == 'fail' else 'added'} by \"{subject}\"",
                        "origin": f"{name}@{commit[:10]} {path}", "path": path,
                    })
    return out


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--reviews", type=pathlib.Path, required=True)
    ap.add_argument("--museum", type=pathlib.Path, required=True)
    ap.add_argument("--git", action="append", default=[], metavar="PATH@COMMIT[,COMMIT]")
    ap.add_argument("--out", type=pathlib.Path, default=pathlib.Path(__file__).resolve().parent.parent / "testset" / "passages.jsonl")
    a = ap.parse_args(argv)
    rows = reviews(a.reviews) + pages(a.reviews, a.museum)
    for spec in a.git:
        rows += history(spec)
    seen, unique = set(), []
    for r in rows:
        key = (r["source"], r["text"])
        if key in seen:
            continue
        seen.add(key)
        unique.append(r)
    unique.sort(key=lambda r: (r["source"], r["origin"], r["id"]))
    a.out.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in unique), encoding="utf-8")
    counts: dict[tuple[str, str], int] = {}
    for r in unique:
        counts[(r["source"], r["label"])] = counts.get((r["source"], r["label"]), 0) + 1
    for (source, label), n in sorted(counts.items()):
        print(f"{source:<12} {label:<5} {n}")
    print(f"{len(unique)} passages written to {a.out}")
    for why, n in sorted(SKIPPED.items()):
        print(f"left out: {n} {why}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
