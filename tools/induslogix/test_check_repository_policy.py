# SPDX-License-Identifier: GPL-2.0-only
"""Regression checks for the public-fork repository boundary."""

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import check_repository_policy as policy


class WorkspaceLayoutTests(unittest.TestCase):
    def test_embedded_repository_is_rejected_inside_an_allowed_directory(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "tools" / "product" / ".git").mkdir(parents=True)
            with patch.object(policy, "ROOT", root):
                self.assertIn(
                    "tools/product/.git: embedded Git repository is forbidden",
                    policy.check_workspace_layout(),
                )

    def test_unapproved_top_level_directory_is_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "siemint").mkdir()
            (root / "siemint" / "README.md").write_text("private product")
            with patch.object(policy, "ROOT", root):
                self.assertIn(
                    "siemint/: unapproved top-level directory",
                    policy.check_workspace_layout(),
                )

    def test_empty_environment_directory_is_harmless(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / ".codex").mkdir()
            with patch.object(policy, "ROOT", root):
                self.assertEqual([], policy.check_workspace_layout())


if __name__ == "__main__":
    unittest.main()
