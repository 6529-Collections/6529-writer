#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build testset/passages.jsonl from the language judge's reviews and from git history.

The output is committed; CI reads it and never runs this script. Run it again when the judge has
graded more text, then run tools/measure.py and commit both results.

    python tools/build_testset.py --reviews DIR --museum PATH --git PATH@COMMIT[,COMMIT] ...
        [--rewrites [VOICE=]PATH@COMMIT,...] [--strings [VOICE=]PATH@COMMIT,...] [--comments [VOICE=]PATH@COMMIT,...]

--reviews  the folder of review files (pr-N.md and the like), each one a comment the judge posted
           on a 6529networkmuseum pull request
--museum   a clone of 6529-Collections/6529networkmuseum with the reviewed heads fetched
--rewrites  like --git, for a public repository whose commits rewrote Markdown for their own reasons;
            the voice defaults to technical
--strings   a public repository and the commits that rewrote strings in its JSON message files
--comments  a public repository and the commits that rewrote comments or NatSpec in its source
--git      a public repository and the commits whose Markdown changes were rewrites for the
           writing rules, as before and after pairs

Each line of the output is one passage:

  id      stable ID: the source, the file and the line
  source  "review" (a passage the judge quoted), "replacement" (the judge's text for it),
          "page" (a whole page the judge graded), "git" (a paragraph a commit rewrote for the
          writing rules), "rewrites" (a paragraph another repository rewrote), "strings" (an
          interface string) or "comments" (a code comment or NatSpec block)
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
import difflib
import hashlib
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile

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


# The repositories whose text may enter the published test set: public ones, named by their
# GitHub remote. A build that writes inside this repository reads no other.
PUBLIC_SOURCES = pathlib.Path(__file__).resolve().parent.parent / "testset" / "public-sources.json"


def github_name(repo: pathlib.Path) -> str | None:
    """OWNER/NAME from the clone's origin remote on GitHub, or None when it has none."""
    remote = (git(repo, "remote", "get-url", "origin") or "").strip()
    m = re.match(r"^(?:https://github\.com/|git@github\.com:|ssh://git@github\.com/)([^/]+/[^/]+?)(?:\.git)?/?$", remote)
    return m.group(1) if m else None


def in_work_tree(folder: pathlib.Path) -> bool | None:
    """True when the folder is inside a git working tree, False when git says it is not, and None
    when neither can be told. A `.git` folder or file in the folder or above it settles it without
    git, so a git that fails for another reason, such as ownership or permissions, does not read
    as "outside"."""
    if any((p / ".git").exists() for p in [folder, *folder.parents]):
        return True
    try:
        done = subprocess.run(["git", "-C", str(folder), "rev-parse", "--is-inside-work-tree"],
                              capture_output=True, text=True)
    except OSError:
        return None
    if done.returncode == 0:
        return done.stdout.strip() == "true"
    return False if "not a git repository" in done.stderr else None


def check_inputs(specs: list[str], reviews_dir: pathlib.Path | None, museum: pathlib.Path | None) -> list[str]:
    """What is missing among the build's inputs. A failed git command reads as an empty diff, so
    a missing clone, commit or review folder would otherwise give a smaller set that looks whole."""
    problems = []
    if reviews_dir is not None:
        if not reviews_dir.is_dir() or not any(f.name != "judge-brief.md" for f in reviews_dir.glob("*.md")):
            problems.append(f"--reviews {reviews_dir}: no review files")
    if museum is not None and git(museum, "rev-parse", "--git-dir") is None:
        problems.append(f"--museum {museum}: not a git clone")
    for spec in specs:
        _, repo, _, commits = parse_spec(spec)
        if git(repo, "rev-parse", "--git-dir") is None:
            problems.append(f"{repo}: not a git clone")
            continue
        if not commits:
            problems.append(f"{spec}: names no commit")
        for c in commits:
            if git(repo, "rev-parse", "--verify", "--quiet", f"{c}^{{commit}}") is None:
                problems.append(f"{repo}: no commit {c}")
            elif git(repo, "rev-parse", "--verify", "--quiet", f"{c}^^{{commit}}") is None:
                # Every reader compares a commit with its parent. A shallow clone stops at a commit
                # whose parent it does not hold, and the comparison would read as no change.
                problems.append(f"{repo}: no parent of commit {c}; fetch more history")
    return problems


def unpublished(specs: list[str], museum: pathlib.Path | None) -> list[str]:
    """The inputs a build into the repository may not read: clones whose GitHub remote is not in
    testset/public-sources.json, which lists the public repositories the test set draws on."""
    # GitHub reads owner and name without regard to case, so the comparison does too.
    allowed = {name.casefold() for name in json.loads(PUBLIC_SOURCES.read_text(encoding="utf-8"))["repositories"]}
    repos = [parse_spec(spec)[1] for spec in specs] + ([museum] if museum is not None else [])
    refused = []
    for repo in repos:
        name = github_name(repo)
        if name is None or name.casefold() not in allowed:
            refused.append(f"{repo} ({name or 'no GitHub remote'})")
    return refused


def write_new(path: pathlib.Path, text: str) -> None:
    """Write through a new file that replaces the old one, so a path that shares its contents
    with another file, such as a hard link to a tracked file, never changes that file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
        os.replace(tmp, path)
    except BaseException:
        pathlib.Path(tmp).unlink(missing_ok=True)
        raise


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


VOICES = ("developer", "solidity", "technical", "interface", "editorial", "curatorial")


def parse_spec(spec: str) -> tuple[str | None, pathlib.Path, str, list[str]]:
    """`[VOICE=]PATH@COMMIT[,COMMIT]`: the voice, the repository, its name on GitHub and the commits."""
    voice = None
    m = re.match(r"^([a-z]+)=(.*)$", spec)
    if m and m.group(1) in VOICES:
        voice, spec = m.group(1), m.group(2)
    repo_s, _, commits = spec.rpartition("@")
    repo = pathlib.Path(repo_s)
    remote = (git(repo, "remote", "get-url", "origin") or "").strip()
    name = re.sub(r"^.*github\.com[:/]|\.git$", "", remote) or repo.name
    return voice, repo, name, [c for c in commits.split(",") if c]


def history(spec: str, source: str = "git") -> list[dict]:
    """Paragraphs a commit removed (before) and added (after) in its Markdown pages. `git` rows
    come from rewrites made for the writing rules; `rewrites` rows from other repositories'
    rewrites, made for their own reasons, which the measurement counts as weaker evidence."""
    voice, repo, name, commit_list = parse_spec(spec)
    voice = voice or ("solidity" if name.endswith("6529-provenance") else "technical")
    commits = ",".join(commit_list)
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
                        "id": ("h-" if source == "git" else "w-") + pid(name, commit, path, p), "source": source, "voice": voice,
                        "kind": "passage",
                        "label": label, "grade": None, "text": p,
                        "note": f"{'removed' if label == 'fail' else 'added'} by \"{subject}\"",
                        "origin": f"{name}@{commit[:10]} {path}", "path": path,
                    })
    return out


FOREIGN = re.compile(r"\b(el|la|los|las|un|una|con|para|sobre|y|und|der|die|das|mit|ein|eine|des|du|le|les|et|une)\b", re.I)


def english(text: str) -> bool:
    return len(FOREIGN.findall(text)) < 2 and sum(c.isascii() for c in text) >= 0.97 * len(text)


def flatten(node: object, prefix: str = "") -> list[tuple[str, str]]:
    if isinstance(node, dict):
        return [kv for k, v in node.items() for kv in flatten(v, f"{prefix}/{k}")]
    return [(prefix, node)] if isinstance(node, str) else []


# A message catalog the file name marks as English: museum.en-US.json, about.en-GB.json, en.json.
ENGLISH_CATALOG = re.compile(r"(^|[/._-])en([-_][A-Za-z]{2})?\.json$")
# The Museum site's own copy: keys whose first segment is `museum` (museum.title, museum/title).
MUSEUM_KEY = re.compile(r"^museum([./]|$)")


def strings(spec: str) -> list[dict]:
    """Interface strings a commit rewrote in its English JSON message catalogs: the same key, an
    old value (fail) and a new one (pass). Only strings of three words or more, reworded rather
    than replaced (difflib similarity from 0.3 to 0.95). A file counts as a catalog when its name
    marks it English (`.en-US.json`). `english()` is a heuristic on top, which drops a value with
    other languages' common words or under 97% ASCII. A key whose first segment is `museum` is
    the Museum site's own copy, which the guide gives the curatorial voice."""
    voice, repo, name, commits = parse_spec(spec)
    out: list[dict] = []
    for commit in commits:
        subject = (git(repo, "log", "-1", "--format=%s", commit) or "").strip()
        for path in (git(repo, "diff", "--name-only", f"{commit}^", commit, "--", "*.json") or "").split():
            if not ENGLISH_CATALOG.search(path):
                SKIPPED["JSON file that is not an English message catalog"] += 1
                continue
            try:
                old = dict(flatten(json.loads(git(repo, "show", f"{commit}^:{path}") or "{}")))
                new = dict(flatten(json.loads(git(repo, "show", f"{commit}:{path}") or "{}")))
            except ValueError:
                SKIPPED["message file that is not valid JSON"] += 1
                continue
            for key in sorted(old.keys() & new.keys()):
                a, b = old[key], new[key]
                if a == b or a.lower() == b.lower() or min(len(a.split()), len(b.split())) < 3:
                    continue
                if not (english(a) and english(b)):
                    SKIPPED["string not in English"] += 1
                    continue
                if not 0.3 <= difflib.SequenceMatcher(None, a, b).ratio() < 0.95:
                    continue
                v = voice or ("curatorial" if MUSEUM_KEY.match(key.lstrip("/")) else "interface")
                for label, text in (("fail", a), ("pass", b)):
                    out.append({
                        "id": "s-" + pid(name, commit, path, key, text), "source": "strings", "voice": v,
                        "kind": "string", "label": label, "grade": None, "text": text,
                        "note": f"{'replaced' if label == 'fail' else 'written'} by \"{subject}\"",
                        "origin": f"{name}@{commit[:10]} {path} {key}", "path": path,
                    })
    return out


COMMENT_FILES = ("*.sol", "*.ts", "*.tsx", "*.js", "*.py")
COMMENT_LINE = re.compile(r"^\s*(///?|#|\*(?!/))\s?(.*)$")


def comment_blocks(source: str) -> list[str]:
    """The comment blocks of a source file as prose: runs of `//`, `///` or `#` lines, and the
    lines of a `/** ... */` block, with the markers and NatSpec tags taken off."""
    blocks, cur = [], []
    for line in source.splitlines():
        stripped = line.strip()
        if stripped.startswith(("/**", "/*")) or stripped.endswith("*/"):
            stripped = stripped.strip("/*").strip()
            if stripped:
                cur.append(stripped)
            if line.strip().endswith("*/") and cur:
                blocks.append(" ".join(cur)); cur = []
            continue
        m = COMMENT_LINE.match(line)
        if m:
            text = re.sub(r"^@(notice|dev|param \w+|return|inheritdoc \w+|custom:\S+)\s*", "", m.group(2).strip())
            if text:
                cur.append(text)
        elif cur:
            blocks.append(" ".join(cur)); cur = []
    if cur:
        blocks.append(" ".join(cur))
    return [b for b in blocks if len(b.split()) >= 8]


def comments(spec: str) -> list[dict]:
    """Comment blocks a commit removed (fail) and added (pass) in source files: NatSpec in the
    solidity voice, code comments in the developer voice unless the spec gives one."""
    voice, repo, name, commits = parse_spec(spec)
    out: list[dict] = []
    for commit in commits:
        subject = (git(repo, "log", "-1", "--format=%s", commit) or "").strip()
        for path in (git(repo, "diff", "--name-only", f"{commit}^", commit, "--", *COMMENT_FILES) or "").split():
            old = comment_blocks(git(repo, "show", f"{commit}^:{path}") or "")
            new = comment_blocks(git(repo, "show", f"{commit}:{path}") or "")
            v = voice or ("solidity" if path.endswith(".sol") else "developer")
            for label, group in (("fail", [b for b in old if b not in new]), ("pass", [b for b in new if b not in old])):
                for b in group:
                    out.append({
                        # A comment is read as a string: word rules only, no page structure.
                        "id": "c-" + pid(name, commit, path, b), "source": "comments", "voice": v, "kind": "string",
                        "label": label, "grade": None, "text": b,
                        "note": f"{'removed' if label == 'fail' else 'added'} by \"{subject}\"",
                        "origin": f"{name}@{commit[:10]} {path}", "path": path,
                    })
    return out


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--reviews", type=pathlib.Path)
    ap.add_argument("--museum", type=pathlib.Path)
    ap.add_argument("--git", action="append", default=[], metavar="[VOICE=]PATH@COMMIT[,COMMIT]")
    ap.add_argument("--rewrites", action="append", default=[], metavar="[VOICE=]PATH@COMMIT[,COMMIT]")
    ap.add_argument("--strings", action="append", default=[], metavar="[VOICE=]PATH@COMMIT[,COMMIT]")
    ap.add_argument("--comments", action="append", default=[], metavar="[VOICE=]PATH@COMMIT[,COMMIT]")
    ap.add_argument("--out", type=pathlib.Path, default=pathlib.Path(__file__).resolve().parent.parent / "testset" / "passages.jsonl")
    a = ap.parse_args(argv)
    repo_root = pathlib.Path(__file__).resolve().parent.parent
    if (a.reviews is None) != (a.museum is None):
        ap.error("give both --reviews and --museum for a full build, or neither for a partial one")
    specs = a.git + a.rewrites + a.strings + a.comments
    missing = check_inputs(specs, a.reviews, a.museum)
    if missing:
        ap.error("missing inputs, so the build would be incomplete:\n  " + "\n  ".join(missing))
    inside = any(out == repo_root or repo_root in out.parents for out in (a.out.absolute(), a.out.resolve()))
    if inside:
        # The repository is public, and so is anything written into it once it is committed.
        # Every clone the build reads must be a public repository the manifest lists.
        refused = unpublished(specs, a.museum)
        if refused:
            ap.error("a build into the repository reads only the repositories in testset/public-sources.json; "
                     "build to a file outside any git working tree instead:\n  " + "\n  ".join(refused))
    if a.reviews is None:
        # A build without the judge's reviews is partial, such as one of private repositories'
        # text for measure.py --extra. It never replaces the test set, and never lands in a git
        # working tree, where it could be committed: checked on the path as given and on the
        # path its links resolve to. A folder git cannot place counts as inside.
        if inside:
            ap.error("without --reviews and --museum, --out must name a file outside the repository")
        for out in (a.out.absolute(), a.out.resolve()):
            folder = next((p for p in [out.parent, *out.parent.parents] if p.exists()), None)
            where = in_work_tree(folder) if folder is not None else False
            if where is None:
                ap.error(f"without --reviews and --museum, --out must be outside any git working tree, and git "
                         f"cannot tell whether {folder} is in one")
            if where:
                ap.error(f"without --reviews and --museum, --out must not be inside a git working tree: {folder}")
        rows = []
    else:
        rows = reviews(a.reviews) + pages(a.reviews, a.museum)
    for spec in a.git:
        rows += history(spec)
    for spec in a.rewrites:
        rows += history(spec, "rewrites")
    for spec in a.strings:
        rows += strings(spec)
    for spec in a.comments:
        rows += comments(spec)
    seen, unique = set(), []
    for r in rows:
        key = (r["source"], r["text"])
        if key in seen:
            continue
        seen.add(key)
        unique.append(r)
    unique.sort(key=lambda r: (r["source"], r["origin"], r["id"]))
    write_new(a.out, "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in unique))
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
