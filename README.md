# codex-audit-workflow

![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue) ![License: MIT](https://img.shields.io/badge/license-MIT-green) ![Tests](https://img.shields.io/badge/tests-10%2F10%20passing-brightgreen)


A small standard-library toolkit for a **Builder vs Auditor** workflow. One agent makes a change; an independent agent receives a file-based brief and checks the result against explicit requirements. Separation makes it easier to catch unsupported claims, missed files, and builder assumptions before accepting work.

## Quick start

Requires Python 3.11 or newer. The tools have no runtime dependencies.

```console
python tools/make_brief.py path/to/project --out brief.md
python tools/check_claims.py audit.md --claims numeric_claims.txt
```

`make_brief.py` lists text files only, highlights key documents and configurations, and appends the brief template. Use `--max-files` to cap the inventory. `check_claims.py` takes one claim per line and checks that a matching numeric claim appears on a report line containing a Markdown or HTTP source link.

## Example

```console
python tools/make_brief.py . --max-files 40 --out brief.md
python tools/check_claims.py examples/example_audit.md --claims examples/claims.txt
```

The second command exits with status 1 when a numeric claim is missing from the report or lacks a source link on the same line.

## Failure log

- **Synthetic case A:** A report said “12 sample records passed” but listed only 11 rows. The auditor recounted the fixture and marked the claim FAIL.
- **Synthetic case B:** A generated brief omitted `settings.toml` because the builder listed only Markdown files. The auditor compared the tree with the configuration inventory and requested a corrected brief.

## Tests

The tests use `unittest` and are also collectable by pytest:

```console
python -m unittest discover -s tests -v
python -m pytest
```

Built with Codex, October 2026
