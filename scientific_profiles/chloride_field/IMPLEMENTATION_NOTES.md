# Runtime-control correction notes

This v0.1.3 correction is based on production commit `c044530ec77ca9689ac92acfa6946e3afbc0ad64`. It addresses general runtime defects found during the 33-study diagnostic audit and contains no study identifiers, expected row counts, or ground-truth values.

## Corrected behavior

- The production `evidence_routed` workflow is preserved and now shares one explicit authorization check for deterministic profile reconstruction.
- Evidence location is removed from semantic observation identity. Repeated table, figure, caption, supplement, and prose appearances can be merged while all locators remain in provenance.
- True repeats remain distinct only when specimen, replicate, profile, surface, orientation, or another semantic dimension is explicit.
- A machine-readable scope contract can exclude explicitly out-of-scope observations and block unresolved scope classifications.
- Downward revision of a preliminary count is permitted only when the entire difference is accounted for by explicit scope exclusions and/or identity aliases, with no unresolved scope fields.
- A prompt-level `MANIFEST_FAILURE_POLICY=fail` prevents fallback to uncontrolled count-only extraction.
- Only uniquely reconciled manifest IDs enter the exported dataset. Missing, unknown, duplicate, positional, and ambiguous identities remain in cardinality review artifacts.
- Prompt-level duplicate control removes canonical exact duplicates at source, corpus, and validated-output scans.
- Paired-target validation quarantines rows lacking either declared target.
- Source and run metadata distinguish raw candidates, controlled identities, resolved rows, review rows, exclusions, aliases, and exported rows.

## Scientific boundary

These changes improve enforcement and auditability; they do not establish benchmark performance. Performance must be measured only after a fresh frozen run and post-freeze comparison with the ground truth.
