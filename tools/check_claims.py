"""Check numeric audit claims for same-line source links."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

NUMBER_RE = re.compile(r"(?<![A-Za-z])\d+(?:[,.]\d+)?%?(?![A-Za-z])")
SOURCE_RE = re.compile(r"\[[^\]]+\]\([^\)]+\)|https?://\S+|<https?://[^>]+>", re.IGNORECASE)


def normalize(text: str) -> str:
    """Normalize whitespace and case for claim matching."""
    return " ".join(text.split()).casefold()


def parse_claim_line(line: str) -> str:
    """Strip at most one bullet marker, preserving a leading minus sign."""
    claim = line.strip()
    if claim.startswith(("- ", "* ")):
        claim = claim[2:].strip()
    return claim


def claim_matches_line(claim: str, line: str) -> bool:
    """Match a claim only at token boundaries, so 12 never matches inside 112."""
    needle = normalize(claim)
    pattern = r"(?<![0-9A-Za-z-])" + re.escape(needle) + r"(?![0-9A-Za-z])"
    return re.search(pattern, normalize(line)) is not None


def check_claims(report_path: Path, claims_path: Path) -> list[str]:
    """Return numeric claims without a matching same-line source link."""
    report_lines = report_path.read_text(encoding="utf-8").splitlines()
    claims = [parse_claim_line(line) for line in claims_path.read_text(encoding="utf-8").splitlines()]
    missing: list[str] = []
    for claim in claims:
        if not claim or claim.startswith("#") or not NUMBER_RE.search(claim):
            continue
        matches = [line for line in report_lines if claim_matches_line(claim, line)]
        if not any(SOURCE_RE.search(line) for line in matches):
            missing.append(claim)
    return missing


def main() -> int:
    """Run the checker and return a failing exit status when needed."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path, help="audit report in Markdown")
    parser.add_argument("--claims", required=True, type=Path, help="UTF-8 file with one claim per line")
    args = parser.parse_args()
    try:
        missing = check_claims(args.report, args.claims)
    except (OSError, UnicodeDecodeError) as exc:
        path = getattr(exc, "filename", None) or args.report
        print(f"error: cannot read {path}: {exc}", file=sys.stderr)
        return 2
    if missing:
        print("Numeric claims missing a matching same-line source link:")
        for claim in missing:
            print(f"- {claim}")
        return 1
    print("All numeric claims have matching source links.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
