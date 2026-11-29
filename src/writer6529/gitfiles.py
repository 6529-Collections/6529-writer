# SPDX-License-Identifier: Apache-2.0
"""Which files the check reads, and which of their lines a change touched."""

from __future__ import annotations

import pathlib
import re
import subprocess

ALL = None  # Every line of the file is new.
HUNK = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@")


class GitError(RuntimeError):
    pass


def _git(root: pathlib.Path, *args: str) -> str:
    try:
        out = subprocess.run(["git", *args], cwd=root, capture_output=True, check=True)
    except FileNotFoundError as e:
        raise GitError("git is not installed") from e
    except subprocess.CalledProcessError as e:
        raise GitError(f"git {' '.join(args)}: {e.stderr.decode('utf-8', 'replace').strip()}") from e
    return out.stdout.decode("utf-8", errors="surrogateescape")


def repo_root(start: pathlib.Path) -> pathlib.Path:
    try:
        return pathlib.Path(_git(start, "rev-parse", "--show-toplevel").strip())
    except GitError:
        return start


def listed(root: pathlib.Path) -> list[str]:
    """Every file git lists, tracked or new and not ignored; without git, every file under root."""
    try:
        out = _git(root, "ls-files", "-z", "--cached", "--others", "--exclude-standard")
        return sorted({rel for rel in out.split("\0") if rel and (root / rel).is_file()})
    except GitError:
        return sorted(p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file() and ".git" not in p.parts)


def changed(root: pathlib.Path, base: str) -> dict[str, set[int] | None]:
    """The lines each file changed since it left `base`: committed, staged and unstaged changes
    against the merge base, and every line of a new untracked file."""
    try:
        start = _git(root, "merge-base", base, "HEAD").strip()
    except GitError:
        start = base
    out = _git(root, "diff", "-U0", "--no-color", "--no-ext-diff", "--find-renames", start)
    lines: dict[str, set[int] | None] = {}
    current: str | None = None
    for line in out.splitlines():
        if line.startswith("+++ "):
            path = line[4:].strip()
            current = None if path == "/dev/null" else path[2:] if path.startswith("b/") else path
            if current is not None:
                lines.setdefault(current, set())
        elif current is not None and (m := HUNK.match(line)):
            first, count = int(m.group(1)), int(m.group(2) or "1")
            got = lines[current]
            if got is not None:
                got.update(range(first, first + count))
    for rel in _git(root, "ls-files", "-z", "--others", "--exclude-standard").split("\0"):
        if rel:
            lines[rel] = ALL
    return lines


def touches(hit: dict, lines: set[int] | None) -> bool:
    if lines is ALL:
        return True
    return any(n in lines for n in range(hit["line"], hit.get("end", hit["line"]) + 1))
