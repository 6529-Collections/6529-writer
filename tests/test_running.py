# SPDX-License-Identifier: Apache-2.0
"""Running the checker: which lines a change touched, which files a run reads, and how a run
fails. Each test holds a fix from the review of 0.5.0."""

from __future__ import annotations

import contextlib
import io
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from writer6529 import cli, config, gitfiles, patterns  # noqa: E402
from writer6529.check import Checker  # noqa: E402

ENV = {**os.environ, "PYTHONPATH": str(ROOT / "src"), "PYTHONIOENCODING": "utf-8",
       "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com",
       "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.com"}
ENV.pop("GITHUB_STEP_SUMMARY", None)
ZERO = "0" * 40


def git(cwd: pathlib.Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=cwd, env=ENV, check=True, capture_output=True,
                          text=True, encoding="utf-8").stdout.strip()


def run(cwd: pathlib.Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, "-m", "writer6529", *args], cwd=cwd, env=ENV,
                          capture_output=True, text=True, encoding="utf-8")


def symlink(link: pathlib.Path, target: pathlib.Path, test: unittest.TestCase) -> None:
    try:
        link.symlink_to(target)
    except OSError:
        test.skipTest("this system cannot make a symbolic link")


class Repo(unittest.TestCase):
    """A throwaway repository with one committed page."""

    PAGE = "# Kiln\n\nThe kiln fires the glaze.\n"

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.top = pathlib.Path(self.tmp.name).resolve()
        self.repo = self.top / "repo"
        self.repo.mkdir()
        git(self.repo, "init", "-q", "-b", "main")
        self.write("README.md", self.PAGE)
        self.commit("r: first")

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, rel: str, text: str) -> None:
        path = self.repo / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text.encode("utf-8"))

    def commit(self, message: str) -> None:
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-q", "-m", message)

    def check(self, *args: str) -> subprocess.CompletedProcess:
        return run(self.repo, "check", *args)


class MnemonicPrefix(Repo):
    """The diff flags --diff reads name fixed a/ and b/ prefixes, whatever the user's git config
    says. With diff.mnemonicPrefix on, git writes w/ in place of b/, and the parser used to look
    for a file named w/README.md and find no changed file."""

    def test_a_changed_file_is_still_found_with_the_setting_on(self):
        git(self.repo, "config", "diff.mnemonicPrefix", "true")
        self.write("README.md", "# Kiln\n\nThe kiln fires the glaze. We leverage a robust tool.\n")
        self.assertEqual(gitfiles.changed(self.repo, "HEAD")["README.md"], {3})
        out = self.check("--diff", "HEAD")
        self.assertEqual(out.returncode, 1, out.stdout + out.stderr)
        self.assertIn("README.md:3: banned", out.stdout)

    def test_lines_between_two_changes_do_not_count_as_changed(self):
        """diff.interHunkContext merges two nearby hunks into one; the lines between them are then
        wrongly counted as changed. Only the changed lines may count."""
        git(self.repo, "config", "diff.interHunkContext", "5")
        self.write("README.md", "# Kiln\n\nFirst line.\nSecond line.\nThird line.\n"
                   "Fourth line.\nFifth line.\nThe end.\n")
        self.commit("r: grow the page")
        self.write("README.md", "# Kiln\n\nFirst line, changed.\nSecond line.\nThird line.\n"
                   "Fourth line.\nA robust line.\nThe end.\n")
        self.assertEqual(gitfiles.changed(self.repo, "HEAD")["README.md"], {3, 7})
        out = self.check("--diff", "HEAD")
        self.assertIn("README.md:7: banned", out.stdout)

    def test_converted_text_does_not_move_line_numbers(self):
        """A textconv filter makes the line numbers belong to the converted text, not to the
        file. The file on disk is what counts."""
        git(self.repo, "config", "diff.t2.textconv", "sed 's/First/1st/; 1a converted line'")
        self.write(".gitattributes", "*.t2 diff=t2\n")
        self.commit("a: mark the file")
        self.write("notes.t2", "First line. We leverage a robust tool.\nSecond line.\n")
        self.commit("r: add the file")
        self.write("notes.t2", "First line. We leverage a robust tool.\nSecond line, changed.\n")
        self.assertEqual(gitfiles.changed(self.repo, "HEAD")["notes.t2"], {2})
        out = self.check("--diff", "HEAD")
        # The banned word is on disk on line 1, which did not change, so nothing may be reported.
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        self.assertNotIn("converted line", out.stdout)


class RemovedLines(Repo):
    """T19: a change that only removes lines touches the lines on both sides of the gap."""

    JSON_CONFIG = {"json": [{"files": ["local.json"], "fields": {"label": "curatorial"}}]}

    def test_a_json_file_that_loses_its_closing_brace(self):
        self.write(".6529-writer.json", json.dumps(self.JSON_CONFIG))
        self.write("local.json", '{\n"label": "Kiln"\n}\n')
        self.commit("r: add the record")
        self.write("local.json", '{\n"label": "Kiln"\n')
        out = self.check("--diff", "HEAD")
        self.assertEqual(out.returncode, 1, out.stdout + out.stderr)
        self.assertIn("local.json:1: unreadable", out.stdout)

    def test_a_json_file_that_loses_its_opening_brace(self):
        self.write(".6529-writer.json", json.dumps(self.JSON_CONFIG))
        self.write("local.json", '{\n"label": "Kiln"\n}\n')
        self.commit("r: add the record")
        self.write("local.json", '"label": "Kiln"\n}\n')
        out = self.check("--diff", "HEAD")
        self.assertEqual(out.returncode, 1, out.stdout + out.stderr)
        self.assertIn("unreadable", out.stdout)

    def test_the_lines_on_both_sides_of_the_gap(self):
        self.write("page.md", "# Page\n\nA robust line.\nThe second line.\nThe third line.\nThe last line.\n")
        self.commit("r: add the page")
        self.write("page.md", "# Page\n\nA robust line.\nThe third line.\nThe last line.\n")
        self.assertEqual(gitfiles.changed(self.repo, "HEAD")["page.md"], {3, 4})
        out = self.check("--diff", "HEAD")
        self.assertEqual(out.returncode, 1, out.stdout + out.stderr)
        self.assertIn("page.md:3: banned", out.stdout)

    def test_a_hit_away_from_the_gap_is_not_reported(self):
        self.write("page.md", "# Page\n\nA robust line.\nThe second line.\nThe third line.\nThe last line.\n")
        self.commit("r: add the page")
        self.write("page.md", "# Page\n\nA robust line.\nThe second line.\nThe last line.\n")
        self.assertEqual(gitfiles.changed(self.repo, "HEAD")["page.md"], {4, 5})
        out = self.check("--diff", "HEAD")
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        self.assertNotIn("banned", out.stdout)

    def test_lines_removed_from_the_start_touch_the_new_first_line(self):
        self.write("page.md", "# Page\n\nA robust line.\n")
        self.commit("r: add the page")
        self.write("page.md", "A robust line.\n")
        self.assertEqual(gitfiles.changed(self.repo, "HEAD")["page.md"], {0, 1})
        self.assertIn("page.md:1: banned", self.check("--diff", "HEAD").stdout)


class Selected(Repo):
    """T31: --selected reads a named file only when a full check would."""

    def test_an_ignored_page(self):
        self.write(".gitignore", "ignored.md\n")
        self.write("ignored.md", "# I\n\nA robust page.\n")
        self.commit("r: ignore a page")
        scope = run(self.repo, "scope", "ignored.md")
        self.assertIn("skipped", scope.stdout)
        out = self.check("--selected", "ignored.md")
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        self.assertNotIn("banned", out.stdout)
        # Named without --selected, the file is read.
        self.assertEqual(self.check("ignored.md").returncode, 1)

    def test_a_staged_page_is_read(self):
        self.write("new.md", "# N\n\nA robust page.\n")
        git(self.repo, "add", "new.md")
        out = self.check("--selected", "new.md")
        self.assertEqual(out.returncode, 1, out.stdout + out.stderr)
        self.assertIn("new.md:3: banned", out.stdout)

    def test_a_page_outside_the_repository(self):
        (self.top / "outside.md").write_text("# O\n\nA robust page.\n", encoding="utf-8")
        out = self.check("--selected", str(self.top / "outside.md"))
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)

    def test_a_page_the_config_excludes_or_freezes(self):
        self.write(".6529-writer.json", '{"include": ["docs/**/*.md"], "frozen": {"docs/old.md": "history"}}')
        self.write("notes.md", "# N\n\nA robust page.\n")
        self.write("docs/old.md", "# O\n\nA robust page.\n")
        self.write("docs/new.md", "# D\n\nA robust page.\n")
        self.commit("r: pages in and out of the config")
        for name in ("notes.md", "docs/old.md"):
            with self.subTest(name=name):
                out = self.check("--selected", name)
                self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
                self.assertNotIn("banned", out.stdout)
        self.assertEqual(self.check("--selected", "docs/new.md").returncode, 1)


class Links(Repo):
    """T68: a config or a named file inside the checkout that is a link out of it is not read."""

    def setUp(self):
        super().setUp()
        self.outside = self.top / "outside.json"
        self.outside.write_text(json.dumps({"raise": ["banned"]}), encoding="utf-8")

    def test_a_config_found_at_the_root(self):
        symlink(self.repo / ".6529-writer.json", self.outside, self)
        out = self.check()
        self.assertEqual(out.returncode, 2, out.stdout + out.stderr)
        self.assertIn("link out of the repository", out.stderr)
        self.assertEqual(run(self.repo, "scope").returncode, 2)

    def test_a_config_named_inside_the_repository(self):
        symlink(self.repo / "writer.json", self.outside, self)
        out = self.check("--config", "writer.json")
        self.assertEqual(out.returncode, 2, out.stdout + out.stderr)
        self.assertIn("link out of the repository", out.stderr)

    def test_a_config_named_by_a_path_outside_is_read(self):
        self.outside.write_text(json.dumps({"raise": ["bannde"]}), encoding="utf-8")
        out = self.check("--config", str(self.outside))
        self.assertIn("bannde", out.stderr)

    def test_a_named_page_that_links_out(self):
        page = self.top / "secret.md"
        page.write_text("# S\n\nA robust secret.\n", encoding="utf-8")
        symlink(self.repo / "link.md", page, self)
        out = self.check("link.md")
        self.assertEqual(out.returncode, 2, out.stdout + out.stderr)
        self.assertNotIn("secret", out.stdout)
        self.assertIn("link out of the repository", out.stderr)


class Failures(Repo):
    """T20: a file the check cannot open stops it with exit status 2 and names the file."""

    def main(self, *args: str) -> tuple[int, str]:
        err = io.StringIO()
        cwd = os.getcwd()
        os.chdir(self.repo)
        try:
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err):
                code = cli.main(list(args))
        finally:
            os.chdir(cwd)
        return code, err.getvalue()

    def test_a_file_the_system_refuses_to_read(self):
        refuse = PermissionError(13, "Permission denied")
        with mock.patch.object(Checker, "check_file", side_effect=refuse):
            code, err = self.main("check", "README.md")
        self.assertEqual(code, 2)
        self.assertIn("could not read README.md: Permission denied", err)
        with mock.patch.object(Checker, "check_file", side_effect=refuse):
            self.assertEqual(self.main("check")[0], 2)

    def test_a_folder_named_as_a_file(self):
        (self.repo / "docs").mkdir()
        out = self.check("docs")
        self.assertEqual(out.returncode, 2)
        self.assertIn("not a file: docs", out.stderr)
        self.assertIn("no such file: missing.md", self.check("missing.md").stderr)

    def test_a_config_that_is_not_utf8(self):
        (self.repo / ".6529-writer.json").write_bytes(b'{"comment": "caf\xe9"}')
        out = self.check()
        self.assertEqual(out.returncode, 2, out.stdout + out.stderr)
        self.assertIn(".6529-writer.json: could not be read", out.stderr)


class OptOutLists(unittest.TestCase):
    """T46: an empty entry in an opt-out's rule list is malformed."""

    CK = Checker(config.Config(root=ROOT), patterns.load(ROOT))

    def hits(self, comment: str) -> list[dict]:
        page = f"# P\n\nA robust page that keeps the word. {comment}\n"
        return [h for h in self.CK.check_markdown(page, "p.md", "technical") if h["rule"] in ("banned", "opt-out")]

    def test_an_empty_entry_before_the_colon(self):
        for comment in ("<!-- writing: allow banned,, : trade name -->", "<!-- writing: allow banned, : trade name -->",
                        "<!-- writing: allow , banned: trade name -->"):
            with self.subTest(comment=comment):
                found = self.hits(comment)
                self.assertEqual(sorted(h["rule"] for h in found), ["banned", "opt-out"])
                self.assertIn("empty entry", next(h["text"] for h in found if h["rule"] == "opt-out"))

    def test_an_empty_entry_in_the_older_form(self):
        found = self.hits("<!-- writing: allow banned, , flagged, trade name -->")
        self.assertIn("opt-out", {h["rule"] for h in found})

    def test_valid_lists_still_parse(self):
        for comment in ("<!-- writing: allow banned: trade name -->", "<!-- writing: allow banned, flagged: trade name -->",
                        "<!-- writing: allow banned, trade name -->"):
            with self.subTest(comment=comment):
                self.assertEqual(self.hits(comment), [])


class ScopeAndCheck(Repo):
    """T65: scope and check stop on the same config errors."""

    def test_both_commands_reject_the_same_configs(self):
        (self.repo / "docs").mkdir()
        for bad, says in (({"raise": ["bannde"]}, "bannde"), ({"relax": {"nonsense": "why"}}, "nonsense"),
                          ({"word_lists": {"a.md": ["opening"]}}, "word rules only"),
                          ({"writer": 17}, '"writer" is a string'), ({"$schema": False}, '"$schema" is a string'),
                          ({"glossary": "docs/missing.md"}, "does not exist"),
                          ({"glossary_patterns": ["(?P<w>a)", "(?P<w>b)"]}, "do not compile together")):
            self.write(".6529-writer.json", json.dumps(bad))
            for command in ("scope", "check"):
                with self.subTest(bad=bad, command=command):
                    out = run(self.repo, command, "README.md")
                    self.assertEqual(out.returncode, 2, out.stdout + out.stderr)
                    self.assertIn(says, out.stderr)

    def test_a_valid_config_passes_both(self):
        self.write(".6529-writer.json", json.dumps({"writer": "0.7", "$schema": "./s.json", "comment": ["any", 1]}))
        self.assertEqual(run(self.repo, "scope", "README.md").returncode, 0)
        self.assertEqual(self.check("README.md").returncode, 0)


class Repository(unittest.TestCase):
    """T69: the check reads a folder as plain files only when no repository holds it."""

    def test_a_folder_with_a_git_that_git_cannot_read(self):
        with tempfile.TemporaryDirectory() as d:
            folder = pathlib.Path(d)
            (folder / ".git").write_text("not a git link\n", encoding="utf-8")
            (folder / "page.md").write_text("# P\n\nA robust page.\n", encoding="utf-8")
            with self.assertRaises(gitfiles.GitError):
                gitfiles.listed(folder)
            out = run(folder, "check")
            self.assertEqual(out.returncode, 2, out.stdout + out.stderr)
            self.assertNotIn("banned", out.stdout)

    def test_git_missing_in_a_checkout(self):
        with tempfile.TemporaryDirectory() as d:
            folder = pathlib.Path(d)
            git(folder, "init", "-q")
            with mock.patch("subprocess.run", side_effect=FileNotFoundError("git")):
                with self.assertRaises(gitfiles.GitError):
                    gitfiles.is_repo(folder)

    def test_a_folder_no_repository_holds(self):
        with tempfile.TemporaryDirectory() as d:
            folder = pathlib.Path(d).resolve()
            if any((p / ".git").exists() for p in (folder, *folder.parents)):
                self.skipTest("the temporary folder is inside a repository")
            with mock.patch("subprocess.run", side_effect=FileNotFoundError("git")):
                self.assertFalse(gitfiles.is_repo(folder))
            (folder / "page.md").write_text("# P\n\nA robust page.\n", encoding="utf-8")
            self.assertEqual(gitfiles.listed(folder), ["page.md"])


def action_script() -> str:
    """The shell the composite action runs, from action.yml."""
    lines = (ROOT / "action.yml").read_text(encoding="utf-8").split("\n")
    start = next(i for i, line in enumerate(lines) if line.strip() == "run: |") + 1
    return "\n".join(line[8:] for line in lines[start:])


def bash_with_env() -> str | None:
    """A bash that sees the environment it is given. On Windows, `bash` on the PATH can be the WSL
    launcher in System32, which starts a Linux shell without the caller's variables, so the test
    tries Git for Windows' bash as well."""
    candidates = [shutil.which("bash")]
    if os.name == "nt" and shutil.which("git"):
        # git.exe sits in Git\cmd, and its bash in Git\bin.
        candidates.append(str(pathlib.Path(shutil.which("git")).resolve().parent.parent / "bin" / "bash.exe"))
    for bash in filter(None, candidates):
        try:
            out = subprocess.run([bash, "--noprofile", "--norc", "-c", 'printf %s "$WRITER_PROBE"'],
                                 env={**os.environ, "WRITER_PROBE": "seen"}, capture_output=True, text=True,
                                 timeout=60)
        except (OSError, subprocess.SubprocessError):
            continue
        if out.stdout == "seen":
            return bash
    return None


BASH = bash_with_env()


@unittest.skipUnless(BASH, "the action's script needs a bash that passes the environment through")
class NewBranch(unittest.TestCase):
    """T63: a new branch compares with the default branch as the fetch returns it."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        top = pathlib.Path(self.tmp.name).resolve()
        self.remote, self.local = top / "remote", top / "local"
        self.remote.mkdir()
        git(self.remote, "init", "-q", "-b", "main")
        (self.remote / "README.md").write_text("# R\n", encoding="utf-8")
        git(self.remote, "add", "-A")
        git(self.remote, "commit", "-q", "-m", "r: first")
        git(top, "clone", "-q", str(self.remote), str(self.local))
        self.cloned = git(self.local, "rev-parse", "origin/main")
        # The remote moves on after the clone, so the clone's origin/main is behind.
        (self.remote / "README.md").write_text("# R\n\nMore.\n", encoding="utf-8")
        git(self.remote, "commit", "-q", "-am", "r: more")
        self.latest = git(self.remote, "rev-parse", "HEAD")
        git(self.local, "checkout", "-q", "-b", "feature")
        self.args = top / "args.txt"

    def tearDown(self):
        self.tmp.cleanup()

    def action(self) -> tuple[subprocess.CompletedProcess, list[str]]:
        # A shell function stands in for Python and records the checker's arguments.
        script = 'python() { printf "%s\\n" "$@" > "$ARGS"; }\n' + action_script()
        env = {**ENV, "CONFIG": ".6529-writer.json", "MODE": "changed", "BASE": "", "EVENT": "push",
               "PR_BASE": "", "QUEUE_BASE": "", "PUSH_BEFORE": ZERO, "DEFAULT_BRANCH": "main",
               "LAUNCHER": "run.py", "ARGS": self.args.as_posix()}
        # The flags GitHub Actions gives a `shell: bash` step.
        out = subprocess.run([BASH, "--noprofile", "--norc", "-eo", "pipefail", "-c", script],
                             cwd=self.local, env=env, capture_output=True, text=True, encoding="utf-8")
        args = self.args.read_text(encoding="utf-8").split() if self.args.exists() else []
        return out, args

    def test_the_fetched_commit(self):
        out, args = self.action()
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        self.assertEqual(args[-2:], ["--diff", self.latest])
        self.assertNotIn("::warning", out.stdout)

    def test_a_failed_fetch_names_the_commit_it_uses(self):
        git(self.local, "remote", "set-url", "origin", str(self.remote.parent / "gone"))
        out, args = self.action()
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        self.assertEqual(args[-2:], ["--diff", self.cloned])
        self.assertRegex(out.stdout, rf"::warning title=6529 Writer::could not fetch main; .*{re.escape(self.cloned)}")

    def test_no_default_branch_at_all(self):
        git(self.local, "remote", "set-url", "origin", str(self.remote.parent / "gone"))
        git(self.local, "update-ref", "-d", "refs/remotes/origin/main")
        out, args = self.action()
        self.assertEqual(out.returncode, 2, out.stdout + out.stderr)
        self.assertIn("::error", out.stdout)
        self.assertEqual(args, [])


if __name__ == "__main__":
    unittest.main()


class Context(unittest.TestCase):
    """Two fixes the rule changes needed in the checker (Codex's review of 0.5.0, T40 and T64)."""

    def test_a_tool_named_in_a_comment_is_no_gas_condition(self):
        from writer6529 import config, patterns
        from writer6529.check import Checker
        checker = Checker(config.Config(root=ROOT), patterns.load(ROOT))
        hidden = "# Costs\n\n<!-- Foundry -->\n\nA transfer costs 21000 gas.\n"
        shown = "# Costs\n\nMeasured with Foundry.\n\nA transfer costs 21000 gas.\n"
        self.assertIn("gas-figure", {h["rule"] for h in checker.check_markdown(hidden, "page.md", "technical")})
        self.assertNotIn("gas-figure", {h["rule"] for h in checker.check_markdown(shown, "page.md", "technical")})

    def test_a_hit_with_its_own_lines_touches_only_those(self):
        from writer6529 import gitfiles
        hit = {"line": 3, "end": 9, "lines": [3, 9], "rule": "rebuttal"}
        self.assertFalse(gitfiles.touches(hit, {5}))
        self.assertTrue(gitfiles.touches(hit, {9}))
        self.assertTrue(gitfiles.touches({"line": 3, "end": 9, "rule": "long"}, {5}))
