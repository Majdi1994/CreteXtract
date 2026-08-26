# Evidence Router v2 — backward-compatible foundation

## Baseline and rollback

- Frozen pre-router commit: `5a134d9` (`Enforce source-grounded diffusion units`).
- Working branch: `fix/profile-reconstruction`.
- Production default: the existing manifest-driven figure/profile path.
- Shadow flag: `EVIDENCE_ROUTER_V2=true` and
  `EVIDENCE_ROUTER_V2_ENFORCE=false` computes/writes the new audit but retains
  legacy candidate execution.
- Canary enforcement: set `EVIDENCE_ROUTER_V2_ENFORCE=true` only after shadow
  equivalence review.
- Rollback: set `EVIDENCE_ROUTER_V2=false` and restart the service. No data
  migration, schema rollback, or cache deletion is required.

The locked user schema, observation identity rules, row cardinality controls,
source-grounding rules, reconstruction method, validation configuration, and
export formats are unchanged.

## Routing order

Routing is performed independently for each manifested observation and each
declared target field after primary extraction:

1. **Already complete:** retain the source-grounded value and do no further
   work for that target.
2. **Supplementary evidence:** report the exact source DOI, URL, or filename
   when present; mark affected observations `awaiting_supplementary_file`.
3. **Table/main text:** these are handled by primary extraction. A still-missing
   table/text target is sent to review, not silently redirected to a figure.
4. **Direct figure value:** queue only a still-missing target explicitly marked
   `figure_only` (or equivalently grounded to a reported figure value).
5. **Profile reconstruction:** queue only a still-missing target explicitly
   marked `derived` while `EXTRACTION_MODE=profile_reconstruction`.
6. **Unresolved:** preserve the row and audit the reason. Do not infer a route.

An observation can have mixed field-level provenance. For example, a reported
`Cs` can remain table-derived while a missing `D` is queued for direct figure
recovery.

## Scientific safety properties

- No ground-truth file or validation value is an input to routing.
- A nonmissing target cell never triggers figure recovery or profile fitting.
- Duplicate or missing observation identity blocks expensive processing because
  a recovered value could not be attached safely.
- Profile fitting still requires explicit per-run authorization and an explicit
  reconstruction method.
- Supplementary DOI, URL, and filename values are copied only from source text;
  none are synthesized.
- The router is read-only: no extraction, estimation, digitization, fitting,
  imputation, rejection, or row deletion occurs inside it.

## Sidecar artifacts

When enabled, each source writes:

- `<source>_pre_recovery_evidence_routing.json`
- `<source>_pre_recovery_supplementary_sources.json`
- `<source>_evidence_routing.json`
- `<source>_supplementary_sources.json`

The source metadata includes pre- and post-recovery routing summaries. The
extracted workbook/CSV schema is not extended.

## Release gates

The flag must remain off in production until all of the following are shown:

1. all existing deterministic tests pass;
2. table-complete fixtures produce zero figure/profile candidates;
3. supplementary, direct-figure, reconstruction, mixed-provenance, and
   ambiguous-identity fixtures route as specified;
4. the Study 15 shadow run preserves observation identities and scientific
   acceptance results while reducing redundant full-PDF calls;
5. a frozen unseen corpus (minimum 12 studies, at least three per evidence mode)
   passes the predefined accuracy and runtime gates;
6. canary runs retain immediate flag-based fallback to the legacy path.

This foundation release implements deterministic routing and auditing. It does
not yet implement panel evidence packets, bounded concurrency, run heartbeats,
or hard-deadline partial preservation; those remain subsequent releases behind
their own controls.
