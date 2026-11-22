#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Enforce the IndusLogix public-fork licensing boundary.

This is a guardrail, not a substitute for legal review. It rejects obvious
proprietary material and private product areas in this GPL repository.
"""

from __future__ import annotations

import argparse
import os
import pathlib
import subprocess
import sys


ROOT = pathlib.Path(__file__).resolve().parents[2]
FORBIDDEN_ROOTS = {"closed-source", "enterprise", "private", "proprietary"}
ALLOWED_TOP_LEVEL_DIRECTORIES = {
    ".devcontainer", ".github", ".vscode", "api", "docs", "etc",
    "framework", "packages", "ruleset", "src", "tests", "tools", "wodles",
}
FORBIDDEN_MARKERS = (
    "SPDX-License-Identifier: LicenseRef-" + "Proprietary",
    "CONFIDENTIAL AND " + "PROPRIETARY",
    "INDUSLOGIX " + "CONFIDENTIAL",
)
TEXT_SUFFIXES = {
    ".c", ".cc", ".cmake", ".cpp", ".cxx", ".go", ".h", ".hh", ".hpp",
    ".hxx", ".java", ".js", ".json", ".md", ".py", ".rs", ".sh",
    ".ts", ".xml", ".yaml", ".yml",
}


def git_paths(*args: str) -> list[pathlib.Path]:
    result = subprocess.run(
        ["git", "ls-files", "-z", *args],
        cwd=ROOT,
        check=True,
        stdout=subprocess.PIPE,
    )
    return [pathlib.Path(item.decode("utf-8")) for item in result.stdout.split(b"\0") if item]


def check_paths(paths: list[pathlib.Path], scan_content: bool) -> list[str]:
    errors: list[str] = []
    for relative in paths:
        if relative.parts and relative.parts[0].casefold() in FORBIDDEN_ROOTS:
            errors.append(f"{relative}: proprietary/private top-level area is forbidden")
            continue

        path = ROOT / relative
        if not scan_content or not path.is_file() or path.suffix.casefold() not in TEXT_SUFFIXES:
            continue
        try:
            content = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        for marker in FORBIDDEN_MARKERS:
            if marker.casefold() in content.casefold():
                errors.append(f"{relative}: forbidden proprietary marker: {marker}")
    return errors


def check_tracked_markers() -> list[str]:
    errors: list[str] = []
    for marker in FORBIDDEN_MARKERS:
        result = subprocess.run(
            ["git", "grep", "-I", "-i", "-n", "-F", marker, "--", "."],
            cwd=ROOT,
            check=False,
            stdout=subprocess.PIPE,
            text=True,
        )
        if result.returncode not in (0, 1):
            raise subprocess.CalledProcessError(result.returncode, result.args)
        for match in result.stdout.splitlines():
            errors.append(f"{match}: forbidden proprietary marker")
    return errors


def check_workspace_layout() -> list[str]:
    """Reject product checkouts and embedded Git histories, even when ignored."""
    errors: list[str] = []
    for path in ROOT.iterdir():
        if path.is_dir() and path.name != ".git" and path.name not in ALLOWED_TOP_LEVEL_DIRECTORIES:
            if any(path.iterdir()):
                errors.append(f"{path.name}/: unapproved top-level directory")

    for current, directories, _files in os.walk(ROOT, followlinks=False):
        if pathlib.Path(current) == ROOT:
            if ".git" in directories:
                directories.remove(".git")
        elif ".git" in directories:
            relative = pathlib.Path(current).relative_to(ROOT)
            errors.append(f"{relative}/.git: embedded Git repository is forbidden")
            directories.remove(".git")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--all", action="store_true", help="check all tracked and untracked files")
    args = parser.parse_args()

    tracked = git_paths("--cached")
    errors = check_paths(tracked, scan_content=False)
    errors.extend(check_tracked_markers())
    errors.extend(check_workspace_layout())
    if args.all:
        untracked = git_paths("--others", "--exclude-standard")
        errors.extend(check_paths(untracked, scan_content=True))
    if errors:
        print("Repository policy check failed:", file=sys.stderr)
        for error in errors:
            print(f"- {error}", file=sys.stderr)
        return 1
    print("Repository policy check passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
