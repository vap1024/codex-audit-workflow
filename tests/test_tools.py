"""Tests for the audit workflow command-line helpers."""

from __future__ import annotations

import importlib.util
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load_module(name: str, file: Path):
    """Load a standalone tool module from its file path."""
    spec = importlib.util.spec_from_file_location(name, file)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


make_brief = load_module("make_brief", ROOT / "tools" / "make_brief.py")
check_claims = load_module("check_claims", ROOT / "tools" / "check_claims.py")


class AuditWorkflowTests(unittest.TestCase):
    """Exercise brief generation and numeric claim checks."""

    def test_brief_lists_text_and_ignores_binary_and_git(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "sample"
            (root / ".git").mkdir(parents=True)
            (root / "docs").mkdir()
            (root / "README.md").write_text("# Demo", encoding="utf-8")
            (root / "docs" / "notes.md").write_text("notes", encoding="utf-8")
            (root / "image.bin").write_bytes(b"\x00\x01")
            (root / ".git" / "ignored.txt").write_text("ignored", encoding="utf-8")
            brief = make_brief.build_brief(root, 10)
            self.assertIn("README.md", brief)
            self.assertIn("docs/notes.md", brief)
            self.assertNotIn("image.bin", brief)
            self.assertNotIn("ignored.txt", brief)

    def test_claim_requires_source_link_on_matching_line(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            report = root / "report.md"
            claims = root / "claims.txt"
            report.write_text("There are 12 records.\nThe run took 3 seconds. [log](run.log)\n", encoding="utf-8")
            claims.write_text("There are 12 records.\nThe run took 3 seconds.", encoding="utf-8")
            self.assertEqual(check_claims.check_claims(report, claims), ["There are 12 records."])

    def test_claim_without_numbers_is_ignored(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "report.md").write_text("An ordinary statement.", encoding="utf-8")
            (root / "claims.txt").write_text("An ordinary statement.", encoding="utf-8")
            self.assertEqual(check_claims.check_claims(root / "report.md", root / "claims.txt"), [])


if __name__ == "__main__":
    unittest.main()
