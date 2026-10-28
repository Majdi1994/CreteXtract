# CreteXtract controlled reconstruction v0.1.1 candidate

Date: 2026-08-25

Base production commit: `54f0980c360af691c74095d0a954a1eaca9488bc`

Local backup branch: `backup/pre-observation-manifest-v0.1.1-2026-08-25`

Local hardening backup branch:
`backup/pre-release-hardening-v0.1.1-2026-08-25`

Local implementation branch:
`feature/observation-manifest-v0.1.1-release-hardening-2026-08-25`

Status: local release candidate; not pushed to GitHub and not deployed.

## Why this candidate exists

The previous pipeline selected a paper-level row count and divided that number
into anonymous extraction chunks. Every chunk received the full paper without
an explicit list of observations. An LLM could therefore repeat early rows,
omit later durations or exposures, or collapse rows whose visible mixture
fields were equal. Exact-duplicate cleanup could then reduce the final row
count further.

## Implemented boundary

1. A source-grounded observation manifest is generated before cell population.
   In blind mode it independently checks the counter instead of being forced
   to match the counter's hypothesis.
2. Every observation receives an internal `__observation_id` that is kept
   outside the user's locked Excel schema.
3. Extraction chunks contain explicit observation identities, dimensions, and
   evidence locators instead of anonymous row quotas.
4. Recovery calls request only unresolved manifest observations.
5. Every returned extraction row remains in the raw extraction CSV. The audit
   ledger separately identifies the uniquely reconciled controlled subset.
6. Ambiguous, duplicate-ID, missing-ID, and unknown-ID rows remain in the raw
   output and in review artifacts instead of being silently discarded.
7. Exact visible rows with different observation identities are preserved.
8. Exact-looking rows are preserved and flagged by default. Removal requires
   an explicit opt-in policy, and removed contents remain reversible.
9. A lightweight evidence graph records source-to-evidence-to-observation-to-row
   relationships.
10. A read-only Durability Expert reports omissions, incomplete targets,
    identity conflicts, missing evidence, and configured physical-bound
    violations. It cannot edit, impute, reject, or delete rows.
11. Evidence prompt windows prioritize specific locators over generic labels
    across every evidence object. They report and persist any unresolved or
    budget-omitted observation and force the source into review status.
12. Cross-window aliases are collapsed only when their semantic identity and
    exact absolute evidence position match; arbitrary model-declared IDs do not
    define scientific identity.

## Benchmark and production separation

Ground-truth expected counts remain optional internal benchmark inputs. Runs
that use them are labelled `oracle_override` in source metadata.

Blind production runs do not use ground-truth counts or values. They are
labelled `blind_manifest`, `blind_count_only`, or `unconstrained` according to
the actual path used.

Per-run schema roles can be declared in the extraction prompt using strict
control lines such as `CANONICAL_INPUT_FIELDS: mix, age` and
`CANONICAL_TARGET_FIELDS: Cs, D`. Free-form prose is never used to guess which
columns are inputs or targets.

## Generated audit artifacts

For each source, the candidate can generate:

- row-count and observation-manifest JSON;
- cardinality reconciliation JSON and CSV ledger;
- cardinality review-row JSON when ambiguity exists;
- row-integrity report and ledger;
- reversible duplicate-row and quarantined-row JSON when applicable;
- evidence-graph JSON;
- read-only Durability Expert report;
- source metadata identifying the cardinality mode and quality flags.

## Claims that are not authorized

This candidate does not guarantee that blind row counts equal ground truth.

It does not digitize values from plots or reconstruct unreported values.

It does not treat an LLM's domain opinion as evidence.

It does not provide service-life prediction, mix prequalification, or
third-party laboratory decision support.

## Remaining release gates

1. Run a fresh, cache-disabled benchmark on the agreed chloride corpus.
2. Compare blind and oracle-assisted row-count agreement separately.
3. Inspect every cardinality review artifact for the benchmark subset.
4. Compute cell-level metrics only after one-to-one row alignment.
5. Freeze the prompts, schema, provider/model identifiers, configuration, code
   commit, and benchmark outputs used in the conference paper.
6. Push and deploy only after explicit approval and a production backup.
