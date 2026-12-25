# Changelog

## Unreleased

- `check_claims.py`: match claims only at token boundaries (a claim of 12 no longer matches a report line stating 112), preserve a leading minus sign on negative claims, and report missing/unreadable input files as a clean error naming the path instead of a traceback.
- `make_brief.py`: text files with a multibyte UTF-8 character split at the 8192-byte sample boundary are no longer misclassified as binary; the `--out` file is excluded from its own inventory; write failures are clean errors.
- Add GitHub Actions CI (Python 3.11/3.12: unit tests plus the README claims example).
