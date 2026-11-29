# SPDX-License-Identifier: Apache-2.0
"""Which files the check reads, and which of their lines a change touched."""

from __future__ import annotations

import pathlib
import re
import subprocess

ALL = None  # Every line of the file is new.
HUNK = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@")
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
    try:
        return _git(start, "rev-parse", "--is-inside-work-tree").strip() == "true"
    except GitError:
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


def changed(root: pathlib.Path, base: str, exact: bool = False) -> dict[str, set[int] | None]:
    """The lines each file changed: committed, staged and unstaged changes, and every line of a
    new untracked file.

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
    out = _git(root, "diff", "-U0", "--no-color", "--no-ext-diff", "--text", "--find-renames", start)
    lines: dict[str, set[int] | None] = {}
    current: str | None = None
    # Split on LF only: str.splitlines also splits on U+2028 and other separators a file name
    # can hold.
    for line in out.split("\n"):
        line = line.removesuffix("\r")
        if line.startswith("+++ "):
            path = unquote(line[4:].rstrip("\t"))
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
