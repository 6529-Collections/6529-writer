# SPDX-License-Identifier: Apache-2.0
"""The pattern pages under guide/patterns/: one page per rule, read for each rule's status,
voices and the question a finding asks.

A pattern page starts like this:

    # Trailing clause

    > Rule `trailing` · flagged · all voices

    ...

    Ask: What does the clause add that a second sentence would not say plainly?

The status is `strict` (fails CI on a changed line), `flagged` (printed for a person to read) or
`judge only` (no check: the language judge grades it). The voices are "all voices", "all voices
but interface", or a list such as "curatorial and editorial".
"""

from __future__ import annotations

import dataclasses
import pathlib
import re

VOICES = ("developer", "solidity", "technical", "interface", "editorial", "curatorial")
STATUSES = ("strict", "flagged", "judge only")

META = re.compile(r"^(?:>\s*)?Rule `([a-z0-9-]+)` · (strict|flagged|judge only) · (.+?)\.?\s*$")
ASK = re.compile(r"^Ask: (.+)$")


@dataclasses.dataclass(frozen=True)
class Pattern:
    id: str
    title: str
    status: str
    voices: frozenset[str]
    ask: str
    path: pathlib.Path

    @property
    def checked(self) -> bool:
        return self.status != "judge only"


def data_root() -> pathlib.Path:
    """The folder that holds guide/ and judge/: inside the installed package, or the repository
    root of a source checkout."""
    here = pathlib.Path(__file__).resolve().parent
    for root in (here, here.parent.parent):
        if (root / "guide" / "patterns").is_dir():
            return root
    raise FileNotFoundError("6529 Writer: guide/patterns not found next to the package or in the checkout")


def parse_voices(text: str) -> frozenset[str]:
    text = text.strip().lower()
    if text == "all voices":
        return frozenset(VOICES)
    if text.startswith("all voices but "):
        out = set(VOICES) - set(_names(text[len("all voices but "):]))
        return frozenset(out)
    return frozenset(_names(text))


def _names(text: str) -> list[str]:
    names = [n.strip() for n in re.split(r",|\band\b", text) if n.strip()]
    unknown = [n for n in names if n not in VOICES]
    if unknown:
        raise ValueError(f"unknown voice: {', '.join(unknown)}")
    return names


def parse(path: pathlib.Path) -> Pattern:
    title, meta, ask = "", None, ""
    for line in path.read_text(encoding="utf-8").splitlines():
        if not title and line.startswith("# "):
            title = line[2:].strip()
        elif meta is None and (m := META.match(line.strip())):
            meta = m
        elif not ask and (m := ASK.match(line.strip())):
            ask = m.group(1).strip()
    if not title or meta is None or not ask:
        raise ValueError(f"{path.name}: a pattern page needs a title, a 'Rule `id` · status · voices' line and an 'Ask:' line")
    if meta.group(1) != path.stem:
        raise ValueError(f"{path.name}: the rule ID `{meta.group(1)}` does not match the file name")
    return Pattern(meta.group(1), title, meta.group(2), parse_voices(meta.group(3)), ask, path)


_CACHE: dict[pathlib.Path, dict[str, Pattern]] = {}


def load(root: pathlib.Path | None = None) -> dict[str, Pattern]:
    folder = (root or data_root()) / "guide" / "patterns"
    if folder not in _CACHE:
        found = {}
        for p in sorted(folder.glob("*.md")):
            if p.name.lower() == "readme.md":
                continue
            pat = parse(p)
            found[pat.id] = pat
        _CACHE[folder] = found
    return _CACHE[folder]
