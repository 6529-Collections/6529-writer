# SPDX-License-Identifier: Apache-2.0
"""The `6529-writer` command.

    6529-writer check [FILE...]          every page the config names, or these files
    6529-writer check --diff origin/main  only the lines changed since the merge base
    6529-writer guide --voice curatorial  the core, one voice and its patterns, as Markdown
    6529-writer rules [--voice VOICE]     each rule, its status, what it reads and its voices
    6529-writer commit-msg FILE           a commit message against the developer voice
    6529-writer judge prompt ...          the language judge's prompt for a text
    6529-writer judge score GRADES        a model's grades against the calibration set

Exit status: 0 when no strict rule hits, and 1 when one does. A malformed opt-out comment, and a
file the check opened but could not check (JSON that does not parse, or a file over the size
limit), are strict hits. 2 is for a usage, config or git error, a named file that is missing, and
a file the system refuses to read.
"""

from __future__ import annotations

import argparse
import collections
import json
import os
import pathlib
import sys

from . import __version__, commit, config, gitfiles, guide, judge, patterns, rules
from .check import Checker
from .scope import run_scope

PATTERN_URL = "https://github.com/6529-Collections/6529-writer/blob/v{version}/guide/patterns/{rule}.md"


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(prog="6529-writer", description="The 6529 writing guide, checker and language judge.")
    ap.add_argument("--version", action="version", version=f"6529-writer {__version__}")
    sub = ap.add_subparsers(dest="command")

    c = sub.add_parser("check", help="check pages and strings against the rules")
    c.add_argument("files", nargs="*", help="files to check (default: every file the config names)")
    c.add_argument("--config", type=pathlib.Path, help=f"the config file (default: {config.FILE_NAME} at the repository root)")
    c.add_argument("--diff", metavar="BASE", help="report only lines changed since the merge base with BASE")
    c.add_argument("--since", metavar="COMMIT", help="report only lines changed since COMMIT itself (a push's range)")
    c.add_argument("--selected", action="store_true",
                   help="check only the named files the config selects (for a pre-commit hook)")
    c.add_argument("--strict", metavar="RULES", help="comma-separated rules that fail the run, instead of the config's")
    c.add_argument("--voice", choices=patterns.VOICES, help="check every file in this voice")
    c.add_argument("--format", choices=("text", "github", "json"), default="text")
    c.add_argument("--json", metavar="FILE", help="also write the hits as JSON")
    c.add_argument("--summary", action="store_true", help="print the counts only")
    c.add_argument("--ask", action="store_true", help="print each rule's question above its hits")

    g = sub.add_parser("guide", help="print the guide for one voice")
    g.add_argument("--voice", required=True, choices=patterns.VOICES)
    g.add_argument("--no-patterns", action="store_true", help="leave out the pattern pages")

    sub.add_parser("schema", help="print the editor schema for .6529-writer.json")

    r = sub.add_parser("rules", help="list the rules")
    r.add_argument("--voice", choices=patterns.VOICES)

    s = sub.add_parser("scope", help="show which files a full check selects and their voices")
    s.add_argument("files", nargs="*", help="explain these files, including skipped ones")
    s.add_argument("--config", type=pathlib.Path, help="read this config file")
    s.add_argument("--format", choices=("text", "json"), default="text")

    m = sub.add_parser("commit-msg", help="check a commit message (for a commit-msg hook)")
    m.add_argument("file", type=pathlib.Path)

    j = sub.add_parser("judge", help="the language judge: build a prompt, or score a model against the calibration set")
    jsub = j.add_subparsers(dest="judge_command")
    jp = jsub.add_parser("prompt", help="print the grading prompt for one or more texts")
    jp.add_argument("--voice", required=True, choices=patterns.VOICES)
    jp.add_argument("--source", action="append", type=pathlib.Path, default=[],
                    help="a record or source the text must agree with (repeatable)")
    jp.add_argument("texts", nargs="+", type=pathlib.Path)
    js = jsub.add_parser("score", help="compare a model's grades with the calibration set")
    js.add_argument("grades", type=pathlib.Path, help="JSON lines: {\"id\": ..., \"grade\": N}")
    js.add_argument("--voice", choices=patterns.VOICES, help="score this voice's passages only")
    jc = jsub.add_parser("calibration", help="print the calibration passages as a prompt to grade")
    jc.add_argument("--voice", choices=patterns.VOICES)

    a = ap.parse_args(argv)
    try:
        if a.command == "check":
            return run_check(a)
        if a.command == "guide":
            sys.stdout.write(guide.render(a.voice, with_patterns=not a.no_patterns))
            return 0
        if a.command == "schema":
            from .schema import config_schema

            print(json.dumps(config_schema(), indent=2))
            return 0
        if a.command == "rules":
            return run_rules(a)
        if a.command == "scope":
            return run_scope(a.files, a.config, a.format)
        if a.command == "commit-msg":
            return run_commit(a)
        if a.command == "judge":
            if a.judge_command == "prompt":
                sys.stdout.write(judge.prompt(a.voice, a.texts, a.source))
                return 0
            if a.judge_command == "score":
                return judge.score(a.grades, voice=a.voice)
            if a.judge_command == "calibration":
                sys.stdout.write(judge.calibration_prompt(a.voice))
                return 0
            j.print_help()
            return 2
    except (config.ConfigError, gitfiles.GitError, ValueError, OSError) as e:
        print(f"6529-writer: {e}", file=sys.stderr)
        return 2
    ap.print_help()
    return 2


def run_check(a: argparse.Namespace) -> int:
    cwd = pathlib.Path.cwd()
    root = gitfiles.repo_root(cwd).resolve()
    cfg = config.load(root, a.config)
    found = patterns.load()
    checker = Checker(cfg, found)
    if a.voice:
        cfg.voices = []
        cfg.default_voice = a.voice
    if a.diff and a.since:
        print("6529-writer: give --diff or --since, not both", file=sys.stderr)
        return 2
    strict = set(a.strict.split(",")) - {""} if a.strict is not None else checker.strict_rules()
    unknown = strict - checker.checked
    if unknown:
        print(f"6529-writer: unknown rule in --strict: {', '.join(sorted(unknown))}", file=sys.stderr)
        return 2
    strict |= {"opt-out", "unreadable"}

    if a.diff:
        changed = gitfiles.changed(root, a.diff)
    elif a.since:
        changed = gitfiles.changed(root, a.since, exact=True)
    else:
        changed = None
    if a.files:
        targets = []
        # With --selected, as the hook runs it, a named file is read only if a full check would
        # read it: git lists it, and the config includes it and does not freeze it.
        listed = set(gitfiles.listed(root)) if a.selected else None
        for f in a.files:
            p = pathlib.Path(f)
            if not p.is_file():
                print(f"6529-writer: {'not a file' if p.exists() else 'no such file'}: {f}", file=sys.stderr)
                return 2
            named = gitfiles.relative(root, p)
            if listed is not None:
                rel = gitfiles.spelling(root, listed, named) if named is not None else None
                if rel is None or cfg.skip_reason(rel) is not None:
                    continue
                targets.append((root / rel, rel))
                continue
            if named is not None and not gitfiles.inside(root, p):
                print(f"6529-writer: {f} is a link out of the repository; name the file it points to",
                      file=sys.stderr)
                return 2
            # A file named by a path outside the repository is read as named, with the defaults
            # its path gives it.
            p = p.resolve()
            rel = p.relative_to(root).as_posix() if p.is_relative_to(root) else p.as_posix()
            # A frozen page stays unread even when named.
            if cfg.is_frozen(rel):
                continue
            targets.append((p, rel))
    else:
        # A changed path can be a link out of the checkout; `listed` skips those, and so does this.
        names = [rel for rel in changed if gitfiles.inside(root, root / rel)] if changed is not None else gitfiles.listed(root)
        targets = [(root / rel, rel) for rel in config.glob_files(root, cfg, names) if (root / rel).is_file()]

    hits: list[dict] = []
    for p, rel in targets:
        try:
            found_hits = checker.check_file(p, rel, a.voice)
        except OSError as e:
            # The file is there but the system refuses to read it: the check could not run.
            print(f"6529-writer: could not read {rel}: {e.strerror or e}", file=sys.stderr)
            return 2
        for h in found_hits:
            if changed is not None and not gitfiles.touches(h, changed.get(rel, set())):
                continue
            h["strict"] = h["rule"] in strict
            hits.append(h)

    report(hits, targets, a, found)
    failing = [h for h in hits if h["strict"]]
    if failing:
        if a.format == "text":
            print(f"\n{len(failing)} hits in strict rules ({', '.join(sorted({h['rule'] for h in failing}))})")
        return 1
    return 0


def report(hits: list[dict], targets: list, a: argparse.Namespace, found: dict) -> None:
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(hits, indent=1) + "\n", encoding="utf-8")
    if a.format == "json":
        print(json.dumps(hits, indent=1))
        return
    if a.format == "github":
        for h in hits:
            level = "error" if h["strict"] else "warning"
            ask = found[h["rule"]].ask if h["rule"] in found else ""
            url = PATTERN_URL.format(version=__version__, rule=h["rule"])
            field = f" ({h['field']})" if h.get("field") else ""
            message = escape_data(f"{h['text']}{field}. {ask} {url}")
            print(f"::{level} file={escape_property(h['file'])},line={h['line']},endLine={h['end']},"
                  f"title={escape_property('6529 Writer ' + h['rule'])}::{message}")
        summary = os.environ.get("GITHUB_STEP_SUMMARY")
        if summary:
            with open(summary, "a", encoding="utf-8") as out:
                out.write(step_summary(hits, found, bool(a.diff or a.since)))
        return
    if not a.summary:
        last_rule = None
        for h in sorted(hits, key=lambda h: (h["rule"], h["file"], h["line"])) if a.ask else hits:
            if a.ask and h["rule"] != last_rule:
                last_rule = h["rule"]
                print(f"\n{h['rule']}: {found[h['rule']].ask if h['rule'] in found else ''}")
            mark = " (strict)" if h["strict"] else ""
            field = f" {h['field']}" if h.get("field") else ""
            print(f"{h['file']}:{h['line']}:{field} {h['rule']}{mark}: {h['text']}")
    by_rule = collections.Counter(h["rule"] for h in hits)
    by_file = collections.Counter(h["file"] for h in hits)
    print(f"\n{len(hits)} hits in {len(by_file)} of {len(targets)} files")
    for rule, n in sorted(by_rule.items(), key=lambda x: (-x[1], x[0])):
        print(f"  {rule:<18} {n}")


def escape_data(text: str) -> str:
    """A workflow command's message, escaped as GitHub Actions reads it."""
    return text.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")


def escape_property(text: str) -> str:
    """A workflow command's property value: a comma or a colon in a file name would end it."""
    return escape_data(text).replace(":", "%3A").replace(",", "%2C")


def cell(text: str) -> str:
    """Text for a Markdown table cell."""
    return " ".join(text.replace("\\", "\\\\").replace("|", "\\|").replace("`", "\\`").split())


def step_summary(hits: list[dict], found: dict, diff: bool) -> str:
    strict = [h for h in hits if h["strict"]]
    scope = "on the lines this change touches" if diff else "in every file the config names"
    lines = [f"### 6529 Writer {__version__}\n",
             f"{len(strict)} strict and {len(hits) - len(strict)} flagged hits {scope}.\n"]
    if hits:
        lines += ["| File | Line | Rule | Text |", "| --- | --- | --- | --- |"]
        for h in hits[:200]:
            where = cell(h["file"] + (f" {h['field']}" if h.get("field") else ""))
            rule = f"**{h['rule']}**" if h["strict"] else h["rule"]
            lines.append(f"| {where} | {h['line']} | {rule} | {cell(h['text'])} |")
        if len(hits) > 200:
            lines.append(f"\n{len(hits) - 200} more hits are in the job log.")
    return "\n".join(lines) + "\n"


def rule_kind(rule: str) -> str:
    """What a rule reads: a word rule reads sentences and can be skipped by `word_lists`."""
    if rule in rules.WORD_RULE_IDS:
        return "word"
    if rule in rules.PAGE_RULE_IDS:
        return "page"
    return {"commit-subject": "commit", "opt-out": "file", "unreadable": "file"}.get(rule, "judge")


def run_rules(a: argparse.Namespace) -> int:
    for p in sorted(patterns.load().values(), key=lambda p: (guide.ORDER[p.status], p.id)):
        if a.voice and a.voice not in p.voices:
            continue
        voices = "all voices" if len(p.voices) == len(patterns.VOICES) else ", ".join(v for v in patterns.VOICES if v in p.voices)
        print(f"{p.id:<20} {p.status:<11} {rule_kind(p.id):<7} {voices}")
    return 0


def run_commit(a: argparse.Namespace) -> int:
    message = a.file.read_text(encoding="utf-8", errors="replace")
    hits, body = commit.check_message(message)
    cfg = config.load(gitfiles.repo_root(pathlib.Path.cwd()))
    checker = Checker(cfg, patterns.load())
    if body.strip():
        # The body is read as one string: word and phrase rules, no page structure.
        hits += checker.check_string(body, "COMMIT_EDITMSG", 3, "developer", "body")
    for h in hits:
        print(f"commit message: {h['rule']}: {h['text']}")
    strict = checker.strict_rules()
    return 1 if any(h["rule"] in strict for h in hits) else 0


if __name__ == "__main__":
    sys.exit(main())
