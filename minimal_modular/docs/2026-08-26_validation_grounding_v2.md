# Validation Grounding v2

## Purpose

This revision corrects a scientific validity defect in the enhanced-validation layer. The previous implementation treated every value that was not found as one literal PDF token as a certain hallucination. That is invalid for:

- categorical codes derived from source labels;
- ratios calculated from reported operands;
- scientific-notation and unit normalization;
- synthesized bibliographic labels;
- rows carrying a verified evidence locator;
- optional fields that the source does not report; and
- reference fields intentionally populated only on the first row of a source block.

The evidence router and extraction behavior are unchanged.

## Metric definitions

Validation now reports independent metrics rather than collapsing them into one number:

1. **Evidence support**: fraction of populated cells supported by a literal match, an authorized transformation, or a verified row locator.
2. **Literal text match**: diagnostic fraction found as literal PDF tokens. It is explicitly not a hallucination rate.
3. **Cell-level provenance completeness**: fraction with a literal match or a fully resolved authorized transformation. A schema-declared transformation without operand-level links remains evidence-supported but provenance-incomplete.
4. **Effective coverage**: populated cells plus intentional block-metadata continuation blanks divided by all schema cells.
5. **Populated-cell quality**: deterministic rule/grounding score over populated cells only. Missingness is excluded and reported as coverage instead.
6. **Internal row-count agreement**: agreement with the pre-extraction planning count. It is not external benchmark accuracy.

The deterministic validation score uses:

- rule pass rate: 30%;
- evidence support: 20%;
- internal row-count agreement: 15%;
- outlier checks: 10%; and
- cell-level provenance completeness: 25%.

The LLM may write an advisory narrative, but it cannot override this score.

## Grounding states

- `direct_literal`
- `authorized_transformation`
- `declared_transformation`
- `metadata_match`
- `row_evidence_only`
- `unresolved`

Only `unresolved` cells enter the `NOT_FOUND_IN_SOURCE` error class. A literal miss alone is not an error.

## Study 11 replay

The completed Study 11 archive from 2026-08-26 was replayed without another extraction run:

| Metric | Previous validator | Grounding v2 replay |
|---|---:|---:|
| Populated cells | 163 | 163 |
| Evidence-supported | 54 | 163 |
| Literal text matches | 54 | 54 |
| False `NOT_FOUND_IN_SOURCE` errors | 109 | 0 |
| Cell-level provenance complete | not reported | 91/163 (55.8%) |
| Effective coverage | not separated | 180/216 (83.3%) |
| Intentional reference continuation blanks | penalized | 17 |
| Optional unreported `T`/`Csw` cells | penalized | 36 coverage gaps |

The replay does not claim 100% benchmark accuracy. It says that no populated cell is contradicted by the available checks, while operand-level provenance for 72 schema-declared ratios remains incomplete.

## Runtime and compatibility

- No additional OCR or LLM call is introduced.
- Existing evidence-router flags and shadow/enforcement behavior are unchanged.
- Existing report fields remain available; new fields are additive.
- Legacy JSON reports remain loadable with conservative defaults.
- The UI labels the model-written assessment as advisory and identifies deterministic metrics explicitly.

