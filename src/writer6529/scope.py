# SPDX-License-Identifier: Apache-2.0
"""Show the file selection and voice mappings of a full repository check."""

from __future__ import annotations

import json
import os
import pathlib

from . import config, gitfiles


def run_scope(files: list[str], config_path: pathlib.Path | None, output_format: str) -> int:
    root = gitfiles.repo_root(pathlib.Path.cwd()).resolve()
    cfg = config.load(root, config_path)
    listed = gitfiles.listed(root)
    rows = []
    if files:
        # Keep git's spelling of paths on case-insensitive file systems.
        names = {pathlib.Path(rel): rel for rel in listed}
        for name in files:
            path = pathlib.Path(os.path.abspath(name))
            if not path.is_relative_to(root):
                # Git may return the long Windows name for a checkout reached through a short name.
                path = path.parent.resolve() / path.name
            if not path.is_relative_to(root):
                raise ValueError(f"outside the repository: {name}")
            if not path.is_file():
                raise ValueError(f"not a file: {name}")
            key = path.relative_to(root)
            rel = names.get(key)
            if rel is None:
                # A Windows path compares without case; a macOS file system also ignores case, but
                # its paths compare with it. Find git's spelling, and check it is the same file.
                folded = {r.casefold(): r for r in listed}
                candidate = folded.get(key.as_posix().casefold())
                if candidate is not None and (root / candidate).samefile(path):
                    rel = candidate
            if rel is None:
                rows.append({"path": key.as_posix(), "kind": "skipped", "reason": "outside the repository file list"})
            elif (reason := cfg.skip_reason(rel)) is not None:
                rows.append({"path": rel, "kind": "skipped", "reason": reason})
            else:
                rows.append(describe(cfg, rel))
    else:
        rows = [describe(cfg, rel) for rel in config.glob_files(root, cfg, listed)]

    if output_format == "json":
        print(json.dumps(rows, indent=2))
    elif not rows:
        print("No files selected.")
    else:
        for row in rows:
            if row["kind"] == "json":
                detail = json.dumps(row["fields"], ensure_ascii=False) if row["fields"] else "no string fields configured"
            else:
                detail = row.get("voice") or row["reason"]
            print(f"{row['path']}\t{row['kind']}\t{detail}")
    return 0


def describe(cfg: config.Config, rel: str) -> dict:
    if rel.endswith(".json"):
        return {"path": rel, "kind": "json", "fields": cfg.json_fields(rel) or {}}
    return {"path": rel, "kind": "page", "voice": cfg.voice_for(rel)}
