# Source precedence and bounded source-reported validation

## Purpose

This update corrects the Study 11 regression without replacing the existing
CreteXtract architecture.  It adds conservative controls around the existing
row counter, observation manifest, extraction, and enhanced-validation stages.

The observed regression had three independent causes:

1. an explicit Table 1 `w/b` value was replaced by a recalculated value;
2. deterministic validation treated row-level evidence as sufficient despite
   that direct-value conflict; and
3. two advisory LLM reports and a repeated manifest inspection added several
   minutes without improving extraction authority.

## Scientific invariants

1. A source-reported value for the requested field has precedence over a
   value recomputed from related quantities.
2. A derived value is allowed only when the direct field is absent and the
   extraction instructions authorize the transformation.
3. Row-level evidence cannot erase a detected direct-value conflict.
4. A schema-declared calculation is provenance-complete only when every
   operand has an explicit, source-verified provenance record.
5. Advisory LLM narratives never determine the deterministic score and are
   not required for a run to complete.
6. Figure processing remains governed by the evidence router.  Complete
   table/text targets do not enter figure parsing or profile reconstruction.

## Source-reported fast path

The fast path is active only when all of the following are true:

- `EVIDENCE_ROUTER_V2=true`;
- `EVIDENCE_ROUTER_V2_ENFORCE=true`;
- `SOURCE_REPORTED_FAST_PATH=true`;
- the extraction prompt resolves to `EXTRACTION_MODE: source_reported` (or the
  source-reported default); and
- the winning row count is no greater than
  `SOURCE_REPORTED_FAST_PATH_LIMIT` (default 30).

The first LLM response contains both the competing count hypotheses and the
winning observation manifest.  CreteXtract accepts that inline manifest only
when all observations have exact source-verifiable locators, the declared
targets have availability states, the count is complete, `has_more=false`, the
response is not truncated, and the entire source was within the inspected
150,000-character window.

Table evidence verification is anchored to the exact table label and a
bounded table region.  This preserves group labels that are printed once for
multiple continuation rows.  Synthetic ordinals such as `Row 11` are removed
from the evidence test because they are not source locators.  An explicit age
in a locator must occur inside the anchored table region.

If any check fails, CreteXtract automatically calls the pre-existing bounded
manifest workflow.  Profile-reconstruction mode, long sources, and manifests
over the configured limit always retain the existing workflow.

For a small valid source-reported paper such as Study 11, the intended critical
path is therefore:

1. one combined count + manifest inspection;
2. one manifest-constrained extraction; and
3. deterministic local validation.

## Validation controls

The enhanced validation pipeline always produces source grounding, row-count
agreement, column metrics, error classification, and cell scoring locally.

Two additional model-generated narratives are now optional:

```text
ENABLE_AI_VALIDATION_NARRATIVE=false
ENABLE_OBJECTIVE_ASSESSMENT=false
VALIDATION_ADVISORY_TIMEOUT_SECONDS=60
```

If either narrative is enabled, its request uses the advisory timeout rather
than the extraction-scale provider timeout.  The deterministic score remains
authoritative.  Disabled stages still write stable JSON reports that explicitly
state no advisory model call was made.

## Direct-value conflict audit

For recognized water/binder columns, the grounding layer conservatively scans
explicitly labelled water-to-binder values.  A populated value that is neither
a literal source match nor numerically equal to any explicitly reported value
is emitted as:

```text
DIRECT_VALUE_CONFLICT
```

The cell receives a score of zero, the error is not double-counted as a generic
literal miss, and the candidate source values are retained in the grounding
artifact for review.

## Study 11 canary gates

Do not promote the patch based only on test completion.  A fresh, read-cache-off
Study 11 run must meet all of these gates:

- status `complete`;
- exactly 18 observations;
- all 36 declared `Cs`/`D` targets present and source-supported;
- `w/b` copied as 0.66 for PC, 0.54 for P/PFA, and 0.48 for P/GBS;
- no direct-value conflicts;
- `manifest_generation_mode` equals `counter_inline`;
- router reports figure processing skipped because all targets are complete;
- no `ROW_COUNT_MISMATCH` flag when planned and extracted counts both equal 18;
- optional advisory stages report disabled; and
- wall-clock runtime no greater than 5 minutes under normal provider service.

`T` and `Csw` remain blank for Study 11 because the uploaded paper does not
report numeric exposure temperature or seawater chloride concentration.  GT
values for these fields require an independently supplied provenance source
and are excluded from the source-only extraction-accuracy denominator.

If the runtime gate fails, inspect per-call timings before changing scientific
logic.  Provider latency and extraction retries are operational failures, not
reasons to weaken evidence or cardinality checks.
