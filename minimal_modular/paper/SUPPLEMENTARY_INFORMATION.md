# Supplementary Information

**Manuscript:** Schema-locked extraction with row-count gating and multi-level validation for durability data: an NT BUILD 492 case study.

This document contains the Supplementary Notes and Tables referenced in the main manuscript. For submission, these can be split into separate files (e.g. Supplementary Note 1 as a PDF or DOCX, Supplementary Table S1 as Excel or CSV) as required by the journal.

---

## Supplementary Note 1 — Full extraction prompt (NT BUILD 492)

The following text is the master extraction prompt used for the NT BUILD 492 case study. It is provided to the LLM under the section "Here are your extraction instructions:" together with the schema and source PDF content.

```
SCOPE AND METHOD LOCK
- Extract data ONLY from papers that explicitly report results according to NT BUILD 492 (non-steady-state chloride migration).
- One row = one reported migration coefficient (D_nssm) value from NT BUILD 492.
- Do NOT extract: diffusion coefficients, RCPT, other test methods, back-calculated values, or proxy metrics.
- If the paper does not name NT BUILD 492 or does not report numeric migration coefficients, reject the paper (no rows).

ROW DEFINITION
- Each row corresponds to exactly one numeric NT BUILD 492 migration coefficient reported in tables or figures.
- Do not create multiple rows for the same value (e.g. do not duplicate rows per replicate or per age unless each age has a distinct reported coefficient).
- Count rows from tables first; if values appear only in figures, one row per explicit numeric value.

MISSING VALUES AND LITERAL EXTRACTION
- Use "Missing" for any schema field that is not explicitly stated in the paper.
- Do NOT infer, estimate, or compute values (e.g. do not calculate w/b from water and cement unless the paper gives it).
- Record numbers exactly as reported; use the units specified in the schema (e.g. migration coefficient in 10^-12 m²/s).

SCHEMA DISCIPLINE
- Populate every schema field for every row. Use "Missing" for absent values.
- Do not add or remove columns. Use the exact field names from the schema.

Counting rule / Row count (for pre-analysis):
- Count how many distinct NT BUILD 492 migration coefficient values are reported (one per mix/age/condition combination when each has a reported value).
- Tables are authoritative; repeated values count as one row.
```

---

## Supplementary Note 2 — Full validation prompt (NT BUILD 492)

The following text is the natural-language validation prompt used to generate the executable validation config for the NT BUILD 492 case study. The pipeline compiles these into rules (e.g. using pd.to_numeric for numeric comparisons).

```
- water: between 100 and 300 kg/m³ (numeric).
- cement: between 150 and 600 kg/m³ (numeric).
- w_b_ratio: between 0.3 and 0.8 (numeric).
- migration_coefficient: must be positive (numeric, in 10^-12 m²/s).
- curing_age: non-negative (numeric, days).
- reference: required, non-empty (no "Missing" for reference).
- mix_id: required, non-empty (no "Missing" for mix_id).
- No duplicate mix_id per source (paper-level check).
```

---

## Supplementary Table S1 — Full NT BUILD 492 schema

Extended schema fields (beyond the compact list in main manuscript Table 3). Include any additional columns used in your Excel schema (e.g. binder total, metakaolin, limestone, compressive strength, test methodology). Format: Field name | Type | Description | Units/Format | Example.

| Field name | Type | Description | Units/Format | Example |
|------------|------|-------------|--------------|---------|
| reference | String | Source paper identifier | Text | "Author2020" |
| mix_id | String | Unique identifier for concrete mix | Text | "Mix_A" |
| water | Numeric | Water content | kg/m³ | 180 |
| cement | Numeric | Cement content | kg/m³ | 350 |
| fly_ash | Numeric | Fly ash content | kg/m³ | 50 |
| slag | Numeric | Ground granulated blast-furnace slag | kg/m³ | 100 |
| silica_fume | Numeric | Silica fume content | kg/m³ | 20 |
| aggregates | Numeric | Total aggregate content | kg/m³ | 1800 |
| w_b_ratio | Numeric | Water-to-binder ratio | Dimensionless | 0.45 |
| curing_age | Numeric | Age at testing | days | 28 |
| test_temperature | Numeric | Test temperature | °C | 23 |
| test_solution | String | Test solution composition | Text | "0.3M NaOH" |
| migration_coefficient | Numeric | Non-steady-state migration coefficient | 10^-12 m²/s | 8.5 |
| *(Add further columns as in your actual schema Excel)* | | | | |

---

## Supplementary Table S2 — Per-source extraction outcomes (full listing)

Full list of sources with expected rows, extracted rows, status, and notes. Populate after pipeline run. When the number of sources is large (e.g. >20), this table is provided in the Supplementary Information; the main manuscript retains a short summary (Table 1).

| Source | Expected rows | Extracted rows | Status | Notes |
|--------|---------------|----------------|--------|-------|
| *[Populate from pipeline output; one row per PDF]* | | | | |

---

## Supplementary Note 3 — Caching and reproducibility (detail)

**Cache key formats:**
- **Surya (PDF-to-text):** Cache key = hash of file path (absolute or normalized). Same PDF path → same cached text.
- **LLM responses:** Cache key = hash(provider + model + system_prompt + user_prompt). Same inputs → same cached response.
- **Schema inference:** Cache key = hash(Excel file path + context string). Same Excel + same context → same cached schema.
- **Validation config:** Cache key = hash(validation prompt text + schema column list). Same prompt + columns → same cached config.

**Invalidation:** Caches are not automatically invalidated when the pipeline code or model version changes. To force fresh behaviour: disable cache write for the relevant type, or clear the cache directory (e.g. `cache/surya`, `cache/gpt`, `cache/schema`). Run metadata (e.g. in the web tool or log) records provider and model identifier for each extraction and row-count call.

**Determinism:** With cache enabled and temperature=0, re-running with the same inputs (same PDFs, same schema file, same prompt files, same options) produces the same outputs. Seed handling: the pipeline does not set a global Python or numpy seed; LLM APIs are called with temperature=0 to minimize nondeterminism.

**Model version strings:** Recorded in run metadata (e.g. gemini-pro, gemini-2.5-flash, gpt-4). For exact reproducibility, note the API provider and model name/version at the time of the run in your Methods or SI.

---

## Supplementary Note 4 — Baseline implementation details

**Rule-based baseline (conceptual):** Regular expressions and pattern matching applied to table-like structures in the converted PDF text: row boundaries identified by newlines or repeated delimiters; column-specific regex for migration coefficient (e.g. numeric with optional exponent), water, cement, w/b, etc. Manual tuning of patterns per source or per table layout. No LLM. Fails when table layout is non-standard or when values appear only in figures.

**BERT-NER baseline (conceptual):** Fine-tuned BERT (e.g. bert-base-uncased) on manually annotated spans from NT BUILD 492 text (e.g. labels: WATER, CEMENT, MIGRATION_COEFFICIENT, AGE). Entity-level only; row structure and relation extraction (which value belongs to which mix/age) require a separate step (e.g. proximity heuristics or a second model). Requires annotated training data; typically struggles with relation extraction and with table structure. Implementation details (hyperparameters, training size, tokenization) to be reported in the same way as for the LLM pipeline when baseline results are filled in Table 4.

---

## Supplementary Note 5 — Evaluation tolerances and matching definitions

**Numeric matching (ground truth vs extracted):**
- **Relative tolerance:** Two numeric values match if |extracted − ground_truth| / max(|ground_truth|, ε) ≤ 0.01 (1%) with ε = 1e−9 to avoid division by zero.
- **Absolute tolerance:** Alternatively, match if |extracted − ground_truth| ≤ 0.01 (for dimensionless or per-unit values) or ≤ 0.1 in original units (e.g. kg/m³, 10^-12 m²/s). State which is used in Results.
- **Missing / "Missing":** Ground truth missing or extracted "Missing" (or empty) → counted as match for that cell only if both are missing; otherwise treated as mismatch for recall/precision depending on role.

**String matching:**
- **Exact:** After stripping leading/trailing whitespace, comparison is case-sensitive.
- **Normalized:** Whitespace collapsed to single space; optional case-insensitive comparison for categorical fields. State in Results which normalization is used.

**Source grounding (cell in source text):**
- **Text:** Cell value (after normalization of whitespace and case) must appear as a substring in the source PDF text.
- **Numeric:** Extracted numeric is rounded to a stated precision (e.g. 2 decimal places) and the string form must appear in the source text, or the numeric is compared within tolerance to any number parsed from the surrounding source context. The main manuscript states that we do not use fuzzy matching for grounding.

**Row-level accuracy:** A row is correct if and only if every non-null, non-missing field in the extracted row matches the ground truth row (within the tolerances above). Rows are aligned by order or by a key (e.g. mix_id + curing_age) when ground truth is available; state alignment method in Results.

---

## Supplementary Table S3 — Extended validation rules (optional)

Additional natural-language rules and corresponding generated Python expressions, when the full list is longer than the few examples in main manuscript Table 5. Populate from your validation config or from the pipeline’s generated config.

| Natural language prompt | Generated rule (python_expression) | Rule type | Severity |
|------------------------|-----------------------------------|-----------|----------|
| *[Add rows as needed]* | | | |

---

## Supplementary Table S4 — Corpus document list

List of documents (PDFs) or paper identifiers included in the case study corpus. Enables readers to know exactly which sources were used. When PDFs cannot be redistributed, provide document identifiers (e.g. DOI, PMID, or short citation) and, where possible, a link to the reference list (Razmi et al. 2025) or to a public corpus.

| Document ID / Short citation | Expected row count (from ground truth) | Notes |
|------------------------------|----------------------------------------|-------|
| *[Populate from Razmi et al. or your run metadata]* | | |

---

*End of Supplementary Information*
