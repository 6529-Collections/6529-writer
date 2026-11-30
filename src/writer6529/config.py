# SPDX-License-Identifier: Apache-2.0
"""A repository's 6529 Writer config: `.6529-writer.json` at the repository root.

Every key is optional. docs/configuration.md describes each one; this module holds the defaults
and the checks that keep a typo from silently turning a rule off.
"""

from __future__ import annotations

import dataclasses
import fnmatch
import functools
import json
import pathlib
import re

from .patterns import VOICES

FILE_NAME = ".6529-writer.json"
KEYS = {
    "$schema", "writer", "voices", "default_voice", "include", "frozen", "word_lists", "glossary",
    "glossary_patterns", "proper_nouns", "strict", "relax", "raise", "json", "false_claims", "comment",
}
# Words that are names of things in 6529 repositories, not the flagged adjective: "Safe" is the
# multisig wallet. A repository adds its own.
DEFAULT_PROPER_NOUNS = ("Safe",)


class ConfigError(ValueError):
    pass


@dataclasses.dataclass
class JsonFields:
    files: list[str]
    fields: dict[str, str]


@dataclasses.dataclass
class Config:
    root: pathlib.Path
    voices: list[tuple[str, str]] = dataclasses.field(default_factory=list)
    default_voice: str = "technical"
    include: list[str] = dataclasses.field(default_factory=lambda: ["**/*.md"])
    frozen: dict[str, str] = dataclasses.field(default_factory=dict)
    word_lists: dict[str, object] = dataclasses.field(default_factory=dict)
    glossary: str | None = None
    glossary_patterns: list[str] = dataclasses.field(default_factory=list)
    proper_nouns: list[str] = dataclasses.field(default_factory=lambda: list(DEFAULT_PROPER_NOUNS))
    strict: list[str] | None = None
    relax: dict[str, str] = dataclasses.field(default_factory=dict)
    raise_: list[str] = dataclasses.field(default_factory=list)
    json: list[JsonFields] = dataclasses.field(default_factory=list)
    false_claims: list[dict[str, str]] = dataclasses.field(default_factory=list)
    path: pathlib.Path | None = None

    def voice_for(self, rel: str) -> str:
        for pattern, voice in self.voices:
            if match(rel, pattern):
                return voice
        return self.default_voice

    def is_frozen(self, rel: str) -> bool:
        return self.frozen_reason(rel) is not None

    def frozen_reason(self, rel: str) -> str | None:
        return next((reason for pattern, reason in self.frozen.items() if match(rel, pattern)), None)

    def skip_reason(self, rel: str) -> str | None:
        """Why a full check skips a listed file, or None when the config selects it."""
        reason = self.frozen_reason(rel)
        if reason is not None:
            return f"frozen: {reason}"
        if self.is_included(rel) or (rel.endswith(".json") and self.json_fields(rel) is not None):
            return None
        return "no include or JSON file pattern matches"

    def is_included(self, rel: str) -> bool:
        return any(match(rel, pattern) for pattern in self.include)

    def word_list_skip(self, rel: str) -> object:
        for pattern, rules in self.word_lists.items():
            if match(rel, pattern):
                return rules
        return ()

    def json_fields(self, rel: str) -> dict[str, str] | None:
        for spec in self.json:
            if any(match(rel, pattern) for pattern in spec.files):
                return spec.fields
        return None


def match(rel: str, pattern: str) -> bool:
    """A path pattern: `**` crosses folders, `*` does not, and a pattern ending in `/` names a
    folder at any depth."""
    if pattern.endswith("/"):
        return f"/{pattern}" in f"/{rel}" or rel.startswith(pattern)
    return _glob(pattern).fullmatch(rel) is not None


@functools.lru_cache(maxsize=256)
def _glob(pattern: str) -> re.Pattern[str]:
    out, i = "", 0
    while i < len(pattern):
        if pattern.startswith("**/", i):
            out += "(?:.*/)?"
            i += 3
        elif pattern.startswith("**", i):
            out += ".*"
            i += 2
        elif pattern[i] == "*":
            out += "[^/]*"
            i += 1
        elif pattern[i] == "?":
            out += "[^/]"
            i += 1
        else:
            out += re.escape(pattern[i])
            i += 1
    return re.compile(out)


def load(root: pathlib.Path, path: pathlib.Path | None = None) -> Config:
    """Read the config at `path`, or `.6529-writer.json` in `root`, or use the defaults. A config
    named explicitly must exist; the default one is optional."""
    if path is not None and not path.is_file():
        raise ConfigError(f"no config file at {path}")
    path = path or root / FILE_NAME
    if not path.is_file():
        return Config(root=root)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        raise ConfigError(f"{path.name}: not valid JSON: {e}") from e
    if not isinstance(data, dict):
        raise ConfigError(f"{path.name}: the config is a JSON object")
    unknown = set(data) - KEYS
    if unknown:
        raise ConfigError(f"{path.name}: unknown key {', '.join(sorted(unknown))}")
    cfg = Config(root=root, path=path)
    voices = data.get("voices", {})
    if not isinstance(voices, dict):
        raise ConfigError(f"{path.name}: \"voices\" maps a path pattern to a voice")
    for pattern, voice in voices.items():
        _voice(voice, path)
        cfg.voices.append((pattern, voice))
    cfg.default_voice = _voice(data.get("default_voice", "technical"), path)
    cfg.include = _strings(data.get("include", cfg.include), "include", path)
    cfg.frozen = _reasons(data.get("frozen", {}), "frozen", path)
    word_lists = data.get("word_lists", {})
    if not isinstance(word_lists, dict):
        raise ConfigError(f"{path.name}: \"word_lists\" maps a path pattern to \"all\" or a list of rules")
    cfg.word_lists = word_lists
    cfg.glossary = data.get("glossary")
    if cfg.glossary is not None and not (isinstance(cfg.glossary, str) and cfg.glossary.strip()):
        raise ConfigError(f"{path.name}: \"glossary\" is the path of the glossary page")
    cfg.glossary_patterns = _strings(data.get("glossary_patterns", []), "glossary_patterns", path)
    for p in cfg.glossary_patterns:
        _regex(p, "glossary_patterns", path)
    nouns = _strings(data.get("proper_nouns", []), "proper_nouns", path)
    cfg.proper_nouns = list(DEFAULT_PROPER_NOUNS) + [n for n in nouns if n not in DEFAULT_PROPER_NOUNS]
    if "strict" in data:
        cfg.strict = _strings(data["strict"], "strict", path)
    cfg.relax = _reasons(data.get("relax", {}), "relax", path)
    cfg.raise_ = _strings(data.get("raise", []), "raise", path)
    for key, kind in (("json", list), ("false_claims", list)):
        if key in data and not isinstance(data[key], kind):
            raise ConfigError(f"{path.name}: \"{key}\" is a list")
    for spec in data.get("json", []):
        if not isinstance(spec, dict) or "files" not in spec or "fields" not in spec:
            raise ConfigError(f"{path.name}: each \"json\" entry has \"files\" and \"fields\"")
        files = spec["files"] if isinstance(spec["files"], list) else [spec["files"]]
        fields = spec["fields"]
        if not isinstance(fields, dict):
            raise ConfigError(f"{path.name}: \"fields\" maps a JSON key to a voice")
        for voice in fields.values():
            _voice(voice, path)
        cfg.json.append(JsonFields(_strings(files, "json files", path), fields))
    for claim in data.get("false_claims", []):
        if not isinstance(claim, dict) or not isinstance(claim.get("claim"), str) or not isinstance(claim.get("why"), str):
            raise ConfigError(f"{path.name}: each \"false_claims\" entry has \"claim\" (a pattern) and \"why\"")
        _regex(claim["claim"], "false_claims", path)
        cfg.false_claims.append(claim)
    return cfg


def _voice(voice: object, path: pathlib.Path) -> str:
    if voice not in VOICES:
        raise ConfigError(f"{path.name}: unknown voice {voice!r}; the voices are {', '.join(VOICES)}")
    return str(voice)


def _strings(value: object, key: str, path: pathlib.Path) -> list[str]:
    if not isinstance(value, list) or not all(isinstance(v, str) for v in value):
        raise ConfigError(f"{path.name}: \"{key}\" is a list of strings")
    return list(value)


def _reasons(value: object, key: str, path: pathlib.Path) -> dict[str, str]:
    if not isinstance(value, dict) or not all(isinstance(v, str) and v.strip() for v in value.values()):
        raise ConfigError(f"{path.name}: \"{key}\" maps each entry to the reason for it")
    return dict(value)


def _regex(pattern: str, key: str, path: pathlib.Path) -> None:
    try:
        re.compile(pattern)
    except re.error as e:
        raise ConfigError(f"{path.name}: \"{key}\" has a pattern that does not compile: {pattern!r}: {e}") from e


def glob_files(root: pathlib.Path, cfg: Config, listed: list[str]) -> list[str]:
    """The files `listed` (paths relative to root) that the config includes and does not freeze,
    plus the JSON files the config names."""
    return [rel for rel in listed if cfg.skip_reason(rel) is None]


def fnmatch_any(rel: str, patterns: list[str]) -> bool:
    return any(fnmatch.fnmatch(rel, p) for p in patterns)
