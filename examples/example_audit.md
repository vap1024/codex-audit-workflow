# Example audit: tiny catalog

## Scope
Review the synthetic catalog export and its summary.

## Findings
- The fixture contains 12 fictional rows. [Source: sample.csv](sample.csv)
- The export includes a header and 12 data rows. [Source: export.py](../tools/make_brief.py)
- One optional description field is blank in 2 records. This is allowed by the example schema. [Source: sample.csv](sample.csv)

## Verdict
**PASS** for this small fixture. The row count was checked directly against the file. This example does not establish behavior for production data.
