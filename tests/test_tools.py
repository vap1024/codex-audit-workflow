"""Tests for the audit workflow command-line helpers."""

from __future__ import annotations

import importlib.util
import subprocess
import sys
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

    def test_claim_does_not_match_inside_a_larger_number(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "report.md").write_text("112 records passed. [log](run.log)\n", encoding="utf-8")
            (root / "claims.txt").write_text("12 records passed.\n", encoding="utf-8")
            self.assertEqual(
                check_claims.check_claims(root / "report.md", root / "claims.txt"),
                ["12 records passed."],
            )

    def test_negative_claim_keeps_its_minus_sign(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "report.md").write_text("It was -5 degrees below baseline. [log](run.log)\n", encoding="utf-8")
            (root / "claims.txt").write_text("- -5 degrees below baseline.\n", encoding="utf-8")
            self.assertEqual(check_claims.check_claims(root / "report.md", root / "claims.txt"), [])
            (root / "claims.txt").write_text("-5 degrees below baseline.\n", encoding="utf-8")
            self.assertEqual(check_claims.check_claims(root / "report.md", root / "claims.txt"), [])

    def test_missing_input_file_is_a_clean_cli_error(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "claims.txt").write_text("12 records passed.\n", encoding="utf-8")
            result = subprocess.run(
                [sys.executable, str(ROOT / "tools" / "check_claims.py"),
                 str(root / "missing-report.md"), "--claims", str(root / "claims.txt")],
                capture_output=True, text=True,
            )
            self.assertEqual(result.returncode, 2)
            self.assertIn("missing-report.md", result.stderr)
            self.assertNotIn("Traceback", result.stderr)

    def test_utf8_split_at_sample_boundary_still_counts_as_text(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            payload = b"a" * 8191 + "é".encode("utf-8") + b" tail\n"
            (root / "notes.md").write_bytes(payload)
            self.assertTrue(make_brief.is_text_file(root / "notes.md"))
            self.assertIn("notes.md", make_brief.build_brief(root, 10))

    def test_brief_excludes_its_own_output_file(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "README.md").write_text("# Demo", encoding="utf-8")
            (root / "brief.md").write_text("# Stale brief", encoding="utf-8")
            brief = make_brief.build_brief(root, 10, out=root / "brief.md")
            self.assertIn("README.md", brief)
            self.assertNotIn("brief.md", brief)

    def test_make_brief_unwritable_out_is_a_clean_cli_error(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "README.md").write_text("# Demo", encoding="utf-8")
            result = subprocess.run(
                [sys.executable, str(ROOT / "tools" / "make_brief.py"), str(root),
                 "--out", str(root)],
                capture_output=True, text=True,
            )
            self.assertEqual(result.returncode, 2)
            self.assertNotIn("Traceback", result.stderr)


if __name__ == "__main__":
    unittest.main()
