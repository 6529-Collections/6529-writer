# SPDX-License-Identifier: Apache-2.0
"""Which files the check reads, and which of their lines a change touched."""

from __future__ import annotations

import os
import pathlib
import re
import subprocess
from collections.abc import Collection

ALL = None  # Every line of the file is new.
HUNK = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@")
HUNK_LEN = re.compile(r"^@@ -\d+(?:,(\d+))? \+\d+(?:,(\d+))? @@")
ESCAPES = {"a": "\a", "b": "\b", "t": "\t", "n": "\n", "v": "\v", "f": "\f", "r": "\r", '"': '"', "\\": "\\"}


class GitError(RuntimeError):
    pass


def _git(root: pathlib.Path, *args: str) -> str:
    try:
        out = subprocess.run(["git", "-c", "core.quotePath=off", *args], cwd=root, capture_output=True, check=True)
    except FileNotFoundError as e:
        raise GitError("git is not installed") from e
    except subprocess.CalledProcessError as e:
        raise GitError(f"git {' '.join(args)}: {e.stderr.decode('utf-8', 'replace').strip()}") from e
    return out.stdout.decode("utf-8", errors="surrogateescape")


def is_repo(start: pathlib.Path) -> bool:
    """True in a git work tree, and False in a folder that no repository holds. When git cannot
    answer for a folder with a `.git` in it or above it, because git is missing or refuses the
    repository, the error stops the check: reading such a folder as plain files would read the
    files git ignores and miss what the change touched."""
    try:
        return _git(start, "rev-parse", "--is-inside-work-tree").strip() == "true"
    except GitError:
        here = start.resolve()
        if any((folder / ".git").exists() for folder in (here, *here.parents)):
            raise
        return False


def repo_root(start: pathlib.Path) -> pathlib.Path:
    """The repository's top folder, or `start` when it is not in a repository: the check then
    reads the folder as it is."""
    if not is_repo(start):
        return start
    return pathlib.Path(_git(start, "rev-parse", "--show-toplevel").strip())


def inside(root: pathlib.Path, path: pathlib.Path) -> bool:
    """True when `path`, links resolved, is within `root`."""
    try:
        path.resolve().relative_to(root.resolve())
        return True
    except ValueError:
        return False


def relative(root: pathlib.Path, name: str | pathlib.Path) -> str | None:
    """`name`, a path from the current folder, as a path from `root`, or None when it is outside
    root. A link at the end of the path is not followed: the result names the link itself."""
    root = root.resolve()
    path = pathlib.Path(os.path.abspath(name))
    if not path.is_relative_to(root):
        # Git gives the long Windows name of a checkout that the current folder reaches through a
        # short one, such as C:\PROGRA~1.
        path = path.parent.resolve() / path.name
    return path.relative_to(root).as_posix() if path.is_relative_to(root) else None


def spelling(root: pathlib.Path, listed_files: Collection[str], rel: str) -> str | None:
    """Git's spelling of `rel` among the listed files, or None when git does not list it. Windows
    and macOS file systems ignore case, so a path that differs from git's only in case is the
    listed file when both name the same file."""
    if rel in listed_files:
        return rel
    for candidate in listed_files:
        if candidate.casefold() == rel.casefold():
            try:
                if (root / candidate).samefile(root / rel):
                    return candidate
            except OSError:
                pass
    return None


def listed(root: pathlib.Path) -> list[str]:
    """Every file git lists, tracked or new and not ignored; outside a repository, every file
    under root. A link that leads out of the checkout is not read."""
    if is_repo(root):
        out = _git(root, "ls-files", "-z", "--cached", "--others", "--exclude-standard")
        names = {rel for rel in out.split("\0") if rel}
    else:
        names = {p.relative_to(root).as_posix() for p in root.rglob("*") if ".git" not in p.parts}
    return sorted(rel for rel in names if (root / rel).is_file() and inside(root, root / rel))


def unquote(path: str) -> str:
    """A path as git prints it in a diff header: plain, or in double quotes with C escapes."""
    if not (path.startswith('"') and path.endswith('"')):
        return path
    body, out, i = path[1:-1], bytearray(), 0
    while i < len(body):
        c = body[i]
        if c == "\\" and i + 1 < len(body):
            n = body[i + 1]
            if n in "01234567":
                out.append(int(body[i + 1:i + 4], 8))
                i += 4
                continue
            out += ESCAPES.get(n, n).encode("utf-8")
            i += 2
            continue
        out += c.encode("utf-8", errors="surrogateescape")
        i += 1
    return out.decode("utf-8", errors="replace")


def _hunk_length(hunk_header: str) -> int:
    """How many added and removed lines the hunk header counts: the sums of both
    counts in "@@ -a,b +c,d @@", where a missing count means one line."""
    m = HUNK_LEN.match(hunk_header)
    if not m:
        return 0
    return sum(int(c) if c else 1 for c in m.groups())


def changed(root: pathlib.Path, base: str, exact: bool = False) -> dict[str, set[int] | None]:
    """The lines each file changed: committed, staged and unstaged changes, and every line of a
    new untracked file. Where a change only removes lines, the line before the gap and the line
    after it count as changed: they now meet, and the file can read differently there, as a JSON
    file does without its closing brace.

    By default the comparison starts at the merge base of `base` and HEAD, as a pull request's
    does. With `exact` it starts at `base` itself, as a push's does: the commit the branch
    pointed to before, a force-push included."""
    if not is_repo(root):
        raise GitError(f"{root} is not a git repository, so it has no changed lines")
    if exact:
        _git(root, "cat-file", "-e", f"{base}^{{commit}}")
        start = base
    else:
        try:
            start = _git(root, "merge-base", base, "HEAD").strip()
        except GitError as e:
            raise GitError(f"no merge base between {base} and HEAD; fetch the full history "
                           f"(fetch-depth: 0) or compare with --since") from e
    # The parser below reads fixed parts of this output: the b/ prefix of each file name, one
    # hunk per change, and the file as it is on disk. Pin them here, so a user's git config
    # (diff.mnemonicPrefix, diff.noprefix, diff.interHunkContext, a textconv filter) cannot
    # change what the parser sees.
    out = _git(root, "diff", "-U0", "--no-color", "--no-ext-diff", "--text", "--find-renames",
               "--src-prefix=a/", "--dst-prefix=b/", "--inter-hunk-context=0", "--no-textconv",
               start)
    lines: dict[str, set[int] | None] = {}
    current: str | None = None
    # Content lines left in the hunk being read. A line that starts with "+++ " is a
    # file header only between hunks: inside a hunk it is an added line whose text
    # starts with "++ ", and the hunk header says how many lines the hunk holds.
    left = 0
    # Split on LF only: str.splitlines also splits on U+2028 and other separators a file name
    # can hold.
    for line in out.split("\n"):
        line = line.removesuffix("\r")
        if line.startswith("+++ ") and not left:
            path = unquote(line[4:].rstrip("\t"))
            current = None if path == "/dev/null" else path[2:] if path.startswith("b/") else path
            if current is not None:
                lines.setdefault(current, set())
        elif current is not None and (m := HUNK.match(line)):
            first, count = int(m.group(1)), int(m.group(2) or "1")
            got = lines[current]
            if got is not None:
                # A hunk that only removes lines ("+N,0") names the line before the gap, or 0 at
                # the start of the file.
                got.update(range(first, first + count) if count else (first, first + 1))
            # Lines this hunk still holds: added and removed ones (context lines are off with
            # -U0, and "\ No newline at end of file" follows an added or removed line).
            left = _hunk_length(line)
        elif current is not None and left:
            # A content line of the current hunk: one added ("+") or removed ("-") line.
            if line[:1] in ("+", "-"):
                left -= 1
    for rel in _git(root, "ls-files", "-z", "--others", "--exclude-standard").split("\0"):
        if rel:
            lines[rel] = ALL
    return lines


def touches(hit: dict, lines: set[int] | None) -> bool:
    if lines is ALL:
        return True
    return any(n in lines for n in hit.get("lines") or range(hit["line"], hit.get("end", hit["line"]) + 1))
