# Chloride-field confirmatory rerun protocol

## Release inputs

- Schema: `CreteXtract_Chloride_Field_12_Column_Schema_v1.0.xlsx`
- Extraction prompt: `CreteXtract_Chloride_Field_Extraction_Prompt_v1.9_Runtime_Controlled.txt`
- Validation prompt: `CreteXtract_Chloride_Field_Validation_Prompt_v1.5_Runtime_Controlled.txt`
- Runtime: the commit containing this protocol or its generated Git bundle

## Deployment check

Run the deterministic tests from `minimal_modular` before deployment:

```bash
python -m unittest -v \
  test_controlled_reconstruction \
  test_target_aware_regression \
  test_row_integrity \
  test_profile_reconstruction \
  test_figure_value_recovery
```

Confirm that `output/schema_mapping.json` records:

- `extractionMode` as `evidence_routed`;
- the declared `reconstructionMethod`;
- `manifestFailurePolicy` as `fail`; and
- `integrityPolicy.remove_exact_duplicates` as `true`.

## Frozen 33-study run

1. Deploy the corrected runtime.
2. Start a fresh run with all 33 PDFs, the locked schema, and the two versioned prompts above.
3. Do not supply `EXPECTED_ROW_COUNTS_PATH`, `--expected-row-counts-file`, ground-truth rows, or any benchmark-derived source filter.
4. Use a fresh output directory. Retain provider/model identifiers, prompts, converted source text, manifests, cardinality ledgers, reconstruction audits, integrity ledgers, validation artifacts, and runtime logs.
5. Archive the complete run before opening the ground truth.

The six previously diagnosed studies are regression cases, not a blinded validation set. Report them separately. Treat the remaining 27 studies as the confirmatory subset and all 33 as the corpus-level result.

## Mandatory denominator report

For every source and for the corpus, report these stages separately:

1. preliminary counter rows;
2. raw manifest observations;
3. identity aliases collapsed;
4. scope-excluded and scope-unresolved observations;
5. controlled manifest identities;
6. extraction candidates returned;
7. uniquely reconciled rows;
8. identity-review rows;
9. rows with a paired numeric Cs-D target set; and
10. validated exported rows.

Do not describe candidates, review rows, or unresolved rows as successful extractions.

## Post-freeze benchmark scoring

After the run is frozen, compare source-level cardinality with ground truth and report:

- exact source cardinality agreement, `n/33` and percent;
- mean and median absolute row-count error;
- normalized absolute row-count error, `sum(abs(predicted-reference))/sum(reference)`;
- signed total row error;
- over-counted, under-counted, and exact sources; and
- the same metrics for the 27-study confirmatory subset.

For cell scoring, use identity-constrained order-invariant assignment. Report the uniquely attributable subset separately from group-level optimal assignment. Never use row position as identity, and never let the adverse assignment replace the primary optimal-assignment result; it is a sensitivity bound.

## Failure interpretation

A source that fails the manifest, identity, scope, reconstruction, or target-pair gate must remain visible as partial or failed. Fail-closed behavior is a valid scientific outcome. It must not be converted into count-only extraction or removed from the corpus denominator.
