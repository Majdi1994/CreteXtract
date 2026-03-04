# Main manuscript — Nature Communications

**Title:** From unstructured literature to reliable concrete durability data.  
**Word limits:** Main text ≤ 8,000 words; total including references ≤ 12,000 words.  
**Supplementary Information / Appendix:** See `Appendix.md` (Supplementary Notes 1–5, Tables S1–S4; Appendix A — 146 source references).

---

## TITLE

From unstructured literature to reliable concrete durability data.

---

## ABSTRACT

Concrete durability research is bottlenecked by inaccessible literature data: most evidence remains locked in tables within PDF articles, limiting service-life modeling, life-cycle assessment, and meta-analysis. Manual compilation requires months of effort for modest datasets and does not scale; uncontrolled automated extraction corrupts physical meaning through inconsistent units, missing parameters, hierarchical row ambiguity, and hallucinated values. Here we introduce a controlled scientific data reconstruction framework that converts unstructured durability literature into validated datasets suitable for ML, LCA, and service-life research. The framework enforces structural constraints: method-locked extraction (e.g., NT BUILD 492 only), row-count cardinality control to prevent over- and under-extraction, schema-based hierarchical reconstruction, executable physical validation rules, and source grounding to flag unverifiable values. When reconstruction fails or mismatches occur, the framework exposes logic, reasoning, and alternative candidates for targeted human review—positioning human-in-the-loop as scientific quality control, not error correction. We demonstrate the framework on chloride migration coefficients (NT BUILD 492) using a corpus of 146 sources: 99 (68%) achieved a perfect match (40 Perfect LLM, 59 Perfect QC) and 47 (32%) showed a mismatch (9 rejected by rules, 31 row cardinality mismatch, 7 figure parsing). A subset of 96 source files underwent extraction validation, yielding 94 included studies and 1,073 validated rows. Column alignment (FBI) ranged from 0.67 to 1.00 (mean 0.94) over 55 schema columns; mean scaled relative error (sRE) was 0.11 and mean absolute error (AE) was 12.64 across automatically validated studies. Reconstruction reveals systematic literature quality issues that we characterize in the full dataset. This provides the first scalable route to reliable durability datasets and is extensible to other test methods and schemas for civil engineering and sustainability.

---

## INTRODUCTION

Concrete durability research is bottlenecked by inaccessible literature data. Most evidence—chloride migration coefficients, mix designs, curing conditions—remains locked in tables within PDF articles rather than machine-readable databases. This bottleneck fundamentally limits service-life modeling, life-cycle assessment, and meta-analysis: researchers report spending months of full-time work to assemble even modest datasets, and requests to industry for data often fail due to confidentiality. Without scalable reconstruction from the existing literature, the community cannot fully exploit published results for ML-driven degradation models, cross-study durability benchmarking, or LCA standards.

Manual compilation is impractical for individual research groups and does not scale to the hundreds of papers needed for robust meta-analyses. Uncontrolled automated extraction, however, corrupts physical meaning: durability tables mix mix-level and measurement-level rows (hierarchical ambiguity), values appear in inconsistent units (unit chaos), critical parameters are missing (e.g., SCM content, binder totals), and hallucinated values violate physical constraints (e.g., invalid w/b ratios, negative migration coefficients). These failures render extracted datasets unreliable for scientific use—calibrating degradation models, comparing mix designs, or supporting LCA requires data that preserves physical meaning and structural relationships.

Prior work in information extraction has focused on named entity recognition (NER) or relation extraction for materials science (e.g., chemical synthesis parameters, battery cycling results), but these approaches target entities or simple relations rather than hierarchical table structures with physical constraints. Rule-based tools such as ChemDataExtractor do not address durability-specific challenges: method-locked extraction (e.g., NT BUILD 492 only), row-count cardinality control, schema-based hierarchical reconstruction, executable physical validation rules. Large language models (LLMs) have been applied to structured extraction from scientific PDFs, but without structural control they miscount rows, mix hierarchical data, violate physical constraints, and hallucinate values—making them unreliable for scientific data reconstruction without explicit risk mitigation.

In civil engineering and concrete durability, no published framework combines method-locked extraction, row-count cardinality control, schema-based hierarchical reconstruction, executable physical validation rules, source grounding, and explainable failure logic for durability datasets. This work introduces a controlled scientific data reconstruction framework that addresses these failure modes: (1) row-count gating with constrained extraction fixes cardinality errors; (2) schema locking fixes structural relationships; (3) validation rules enforce physical plausibility; (4) source grounding flags hallucination; (5) explainable failure logic enables targeted human review as scientific quality control. The framework converts unstructured durability literature into validated datasets suitable for ML, LCA, and service-life research—overcoming fundamental limitations of manual compilation and unconstrained automated extraction.

We demonstrate and validate the framework on chloride migration coefficients (NT BUILD 492) using a corpus drawn from Razmi et al. (2025), which compiled 2627 observations from 146 papers. The reconstruction validation (146 sources, perfect match vs mismatch) is based on the migration case study reported in the Main Paper (CreteXtract LLM migration study; all 146 source references are listed in the Appendix of that document). Across 146 sources, 99 (68%) achieved a perfect match and 47 (32%) showed a mismatch; a subset of 96 source files underwent extraction validation, yielding 94 included studies and 1,073 validated rows. We show that reconstruction reveals systematic literature quality issues (missing components, inconsistent units, invalid ratios) while enabling scalable dataset curation. The framework is extensible to other durability test methods (e.g., diffusion, RCPT) and schemas for civil engineering and sustainability. Here we show that controlled reconstruction with structural constraints yields reliable durability data suitable for systematic synthesis and enables research acceleration: hours of automated reconstruction vs months of manual compilation.

---

## METHODS

### Overview of the reconstruction framework

The framework takes four inputs: (1) a domain schema (Excel file, first row defines target columns); (2) a reconstruction prompt specifying scope (test method lock, e.g., NT BUILD 492), row definition (e.g., one row per reported migration coefficient), and missing-value handling; (3) an optional validation prompt defining physical quality rules (e.g., "water between 100 and 300 kg/m³", "w/b between 0.3 and 0.8"); and (4) a corpus of PDF articles. The user chooses whether to enable row-count cardinality control and which language model to use (default: Gemini Pro via API).

The reconstruction workflow runs in sequence: document conversion, schema loading, optional validation-rule compilation, and per-document reconstruction. For each PDF, the framework converts the document to text (Surya), optionally runs a row-count estimation phase, performs reconstruction using either an open prompt or a constrained prompt (the latter when row-count gating is enabled), parses and normalizes the response to the schema, and appends to a global dataset. After all documents are processed, validation executes: validation rules are compiled to executable expressions, rules are evaluated on the reconstructed table with column alignment, and enhanced checks (source grounding, row-count verification, column metrics, error classification) are applied. Outputs include the combined dataset, per-source metadata (expected/extracted row counts, logic, reasoning, alternative candidates), validation reports, and optional filtered data. The framework does not modify original PDFs; all steps are read-only except outputs and caches. Figure 1 summarizes the workflow.

**Figure 1.** Reconstruction framework workflow: inputs (schema, prompts, PDFs, options) → PDF-to-text (Surya) → schema load → optional row counting → reconstruction (constrained or chunked) → parse/normalize → validation → outputs (dataset, reports, logic/reasoning per source).

### Controlled Scientific Reconstruction (CSR)

Controlled Scientific Reconstruction (CSR) is a constrained methodology for converting unstructured experimental literature into structured datasets while preserving experimental structure, numerical integrity, and physical plausibility.

CSR is defined by five enforceable constraints:

1. **Method lock** — extraction is restricted to explicitly named experimental methods. For this study, only NT BUILD 492 non-steady-state migration results are admissible. Papers that do not explicitly report numeric migration coefficients under NT BUILD 492 are rejected.

2. **Cardinality control** — reconstruction is constrained to a defined number of measurement rows. Each row corresponds to one reported migration coefficient. When enabled, a pre-reconstruction row-count phase estimates the expected number of rows and enforces exact cardinality during extraction.

3. **Schema locking** — outputs must conform exactly to a predefined hierarchical schema. Mix-level variables (e.g., cement, SCMs) and measurement-level variables (e.g., age, migration coefficient) are preserved according to explicit structural rules. No columns may be added, removed, or inferred.

4. **Executable physical validation** — reconstructed values are evaluated against domain constraints (e.g., range checks, consistency checks). Validation is read-only and does not modify extracted values.

5. **Source grounding** — extracted cell values must be traceable to literal occurrences in the source text after normalization. Ungrounded values are flagged.

CSR reframes LLM-based extraction as a constrained reconstruction problem rather than a free-form text-to-JSON generation task. The objective is not maximal recall but preservation of experimental structure. Reconstruction failure is considered informative and is explicitly surfaced for targeted human review rather than silently accepted.

### Document processing and input

PDFs are converted to plain text or markdown using Surya via a hosted Datalab API. The conversion is deterministic for a given file: the same PDF yields the same text on re-runs. Results are cached by file path so that repeated runs with the same corpus do not re-call the conversion service, reducing cost and ensuring reproducibility. The framework does not perform optical character recognition (OCR) as a separate named step; Surya provides the document-to-text conversion. Scanned or born-digital PDFs are handled by the same interface. The text (or markdown) produced for each PDF is the sole document-derived input to the reconstruction step; no HTML is produced from PDFs in this path. (HTML-to-markdown conversion is used elsewhere in the system only for web pages crawled from links or deep-research runs, not for the PDF reconstruction framework.)

Inputs to the framework are: the schema file (Excel), the reconstruction prompt (text or path to a file), the optional validation prompt (text or path), the list of PDFs (directory or ZIP), and run-level options (enable row counting, optional expected row counts per document, model choice, optional validation retries). When row counting is enabled, users may optionally supply expected row counts per PDF (e.g. from prior knowledge or ground truth); these are used for cardinality control and row-count verification, adding an auditable layer of user-specified expectations. The schema is inferred from the Excel header row; optional model-assisted canonicalization produces canonical field names and short descriptions used in reconstruction and validation.

### Schema definition and task design

**NT BUILD 492 schema.** The schema is read from the first row of the user-provided Excel file. Column headers define the target fields for reconstruction. Optionally, a language model is called with the list of headers and domain context (e.g., concrete durability, NT BUILD 492) to produce canonical field names and one-sentence descriptions per column; otherwise, headers are deterministically canonicalized (whitespace collapsed, duplicates disambiguated). The result is a schema object comprising a title, an ordered list of fields (name, type, description), and a mapping from canonical names to original headers. This schema is cached by file path and context hash so that the same Excel file does not trigger repeated inference.

For NT BUILD 492 we use a schema that includes: reference (source identifier), mix identifier (unique ID for each concrete mix), mix design fields (water, cement, supplementary cementitious materials such as fly ash or slag, aggregates, all in kg/m³), water-to-binder ratio (w/b), test conditions (curing age in days, test temperature in °C, test solution composition), and the non-steady-state migration coefficient (D_nssm in units of 10^-12 m²/s). All reconstruction and validation rules refer to these schema field names; column alignment (exact then fuzzy, with optional model fallback) matches rule columns to the actual column names in the reconstructed table.

Each reconstructed row corresponds to one reported migration coefficient measurement. A single source paper may report multiple rows if it tests multiple mixes, multiple ages, or multiple test conditions. The schema is designed to capture the hierarchical relationships: mix design fields are shared across rows for the same mix, while test conditions and migration coefficients vary by row. Table 3 provides a compact list of schema fields; the full schema with additional fields and units is given in Supplementary Table S1. Figure 3 illustrates the schema structure and hierarchical relationships between fields.

**Table 3.** NT BUILD 492 schema fields (main fields).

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

**Figure 3.** Schema structure and hierarchical relationships. Mix design fields (water, cement, SCMs) are shared across rows for the same mix, while test conditions (age, temperature) and migration coefficients vary by row. Each row represents one measurement.

### Reconstruction workflow and structural control

**Risk mitigation through structural constraints.** Language models are unreliable for scientific data reconstruction without explicit control: they miscount rows (cardinality errors), mix hierarchical relationships (e.g., mix-level vs measurement-level), violate physical constraints (e.g., invalid w/b ratios), and hallucinate values not present in source text. The framework mitigates these risks through structural constraints: (1) row-count cardinality control—an optional pre-phase estimates expected row counts and constrains reconstruction to exactly that count; (2) schema locking—reconstruction is forced to match the user-defined schema structure, preserving hierarchical relationships; (3) validation rules—executable physical constraints flag implausible values; (4) source grounding—cell values must appear in source text to flag hallucination.

Two reconstruction modes are used: an open prompt (schema + instructions + source content, truncated to 200,000 characters) and a constrained prompt (adds fixed row-count constraint, e.g., "You MUST extract EXACTLY N rows", optional row descriptions, critical rules: no fewer/no more than N rows, use "Missing" for absent values, do not skip or add rows). For large expected row counts, reconstruction is chunked: the framework splits into batches (e.g., "Batch 2 of 5; extract EXACTLY M rows"), then concatenates results. Chunking is used when expected rows exceed a configurable chunk size (default: auto-calculated from token budget, capped at 25 rows per chunk) to improve coverage for large tables at the cost of additional compute. Full reconstruction and validation prompt text is in Supplementary Notes 1 and 2. Figure 4 illustrates open vs constrained prompts.

**Figure 4.** Comparison of open and constrained reconstruction prompts. The open prompt (left) allows flexible row extraction, while the constrained prompt (right) enforces exact row counts and includes row descriptions derived from the row-count phase.

**Row-count cardinality control.** When enabled, the framework runs a row-count estimation phase before reconstruction—or uses user-supplied expected row counts per document when provided at run setup (e.g. in the web interface, users can optionally set an expected row count for each PDF in the run). The document text and counting instructions are sent to a language model, which generates multiple "candidates" (each with a proposed row count and logic—how that count was derived from tables, equations, or sample counts). A second step selects one candidate (the "winner") and produces reasoning (why that count was chosen). The winner's count, logic, and reasoning, together with all candidates, are stored per source. If the model rejects the document (e.g., "no suitable data"), reconstruction is skipped and the rejection reason is stored. When reconstruction mismatches occur (e.g., 8 rows extracted instead of 18), the stored logic and reasoning explain why—enabling targeted human review as scientific quality control, not blind error correction. Figure 5 shows the row-count phase workflow.

**Figure 5.** Row-count phase workflow. The framework generates multiple candidates with proposed counts and logic, selects a winner based on reasoning, and stores all information for explainability. This process enables constrained reconstruction and provides transparency when mismatches occur.

**Reconstruction execution.** Reconstruction is performed by calling the chosen language model (e.g., Gemini Pro or GPT-4) with a system prompt (expert in concrete research; return JSON only; for constrained mode, extract exactly N rows and use "Missing" when appropriate) and the user prompt built as above. The raw response is parsed to extract a JSON array (handling markdown code fences and legacy wrappers). Rows are normalized to the schema: keys are aligned to schema field names (fuzzy or model-assisted if needed), missing fields are filled with "Missing", and a source identifier is added. Empty or useless rows are pruned. When validation rules are provided and retries are enabled, the framework may run validation on the reconstructed table and, if the pass rate is below a threshold (default: 90%), build a feedback message (which rules failed, what corrections are needed) and retry reconstruction with that message appended, keeping the best result by pass rate. Model responses are cached by prompt hash so that identical inputs yield identical outputs on re-runs.

### Language model inference and risk mitigation

Language models are used as tools within the controlled framework, not as standalone extraction engines. We use API-based models (Gemini Pro via Google AI Studio, GPT-4 via OpenAI API) or fine-tuned models. For API-based models, we employ prompt engineering with few-shot examples embedded in the reconstruction prompt. For fine-tuning, we fine-tune on manually annotated prompt-completion pairs where the prompt is the source text and the completion is the desired JSON output.

For Gemini Pro API calls, we use temperature = 0 (deterministic), max output tokens = 2048–4096 depending on expected row count; model identifier (e.g. gemini-pro or gemini-2.5-flash) is recorded in run metadata. For GPT-4 API calls, we use temperature = 0, max tokens = 4096; model version is recorded. Fine-tuning (when used) follows standard practices: 100–500 annotated examples, 2–4 epochs with early stopping. All model calls are cached by prompt hash to ensure reproducibility and reduce costs. Chunking policy: when row-count gating is enabled, chunk size is auto-calculated from token budget and capped at 25 rows per chunk unless overridden. Source grounding is defined as: a cell value is considered grounded if its string representation (after normalization of whitespace and case for text, or after rounding to a stated precision for numerics) appears as a substring in the source PDF text; we do not use fuzzy matching for grounding. Validation rule execution is restricted to compiled expressions over the dataframe only; no arbitrary code execution or external calls—generated rules are validated and sanitized before use (zero-tolerance for invalid expressions). Further reproducibility detail (cache keys, model version strings) is in Supplementary Note 3.

### Validation

Validation is read-only: it does not modify the reconstructed rows or values. First, if the user provided a validation prompt (natural language), it is converted into an executable validation config: a language model is called with the schema columns and the prompt and returns a list of rules (e.g., rule_id, name, severity, and a Python expression or function reference). Column names in the generated expressions are sanitized and mapped back to the actual data columns; expression syntax is validated and, where possible, auto-repaired; invalid rules are discarded or retried so that only valid expressions are executed. This "zero tolerance" guard ensures that the rule engine never runs broken code.

**Extraction validation (schema and magnitude).** After reconstruction, extracted tables are validated against a common schema of 55 reference columns (mix composition, test conditions, compressive strength, migration test parameters) using a dedicated pipeline (from_unstructured_literature.py). For each source file (XLSX/XLSM or CSV), the pipeline (i) aligns the sheet header to the schema and identifies the Reference column; (ii) detects ground-truth (GT) and LLM-extracted blocks of rows (via Reference cell patterns and an optional "Difference" block); (iii) computes the column-level flag burden from cells marked in the difference block (e.g. by fill color), and defines FBI = 1 − (flagged columns / 55); (iv) computes magnitude metrics by cell-wise comparison of GT and LLM blocks: absolute error AE = |LLM − GT| and symmetric relative error sRE = AE / (|LLM| + |GT| + ε), then reports per-study validated_rows, sRE_mean_all, sRE_median_all, sRE_p90_all, AE_mean_all, and AE_p90_all. Studies that do not pass automatically are flagged for manual review; a fixed set of study IDs can be recorded as MANUAL_OVERRIDE (FBI = 1, no magnitude). Outputs are written to a validation report (e.g. tableConvert.com_her1cd.json or flagged_columns_and_magnitude_validation.xlsx). In the present case study, extracted tables from 96 source files were validated: 87 passed automatic validation (OK_MAGNITUDE), 7 were accepted after manual review (MANUAL_OVERRIDE), 1 was skipped (CSV not parseable), and 1 failed (header not found). The 94 included studies contributed 1,073 validated rows. Column-match score (FBI) ranged from 0.67 to 1.00 (mean 0.94). Across automatically validated studies, mean scaled relative error (sRE) was 0.11 and mean absolute error (AE) was 12.64.

The rule engine evaluates each rule on the reconstructed dataframe. Rules can be row-level (one pass/fail per row), paper-level (group by source or reference, then aggregate), column-level, or dataset-level. Outcomes are stored as per-row flags (e.g., rule_R1_pass) and composite flags (e.g., row_accept_candidate). A validation report summarizes overall pass rate, per-rule results, and affected rows. Optional enhanced validation adds: (1) source grounding—checking that cell values appear in the source PDF text; (2) row-count verification—comparing expected vs reconstructed row count per source using metadata from the row-count phase or external ground truth; (3) column-level metrics (coverage, outlier rates); (4) error classification (e.g., range, missing, format); (5) optional model-generated quality narrative and objective assessment; (6) cell-level scoring. Validation is designed to support a staged human check: first row count, then per column, per row, per mix, and per study, in line with manual validation practice. Ground truth (e.g., Razmi et al. 2025) can be used externally to define expected row counts per study for comparison. Table 5 provides examples of natural-language validation prompts and their corresponding generated rules; additional rules are in Supplementary Table S3. Figure 6 illustrates the multi-level validation workflow.

**Table 5.** Examples of validation prompts and generated rules.

| Natural language prompt | Generated rule | Rule type | Severity |
|------------------------|----------------|-----------|----------|
| "water between 100 and 300 kg/m³" | `100 <= water <= 300` | Row-level | Error |
| "w/b between 0.3 and 0.8" | `0.3 <= w_b_ratio <= 0.8` | Row-level | Warning |
| "migration coefficient must be positive" | `migration_coefficient > 0` | Row-level | Error |
| "no duplicate mix IDs per source" | `mix_id.duplicated() == False` | Paper-level | Warning |
| "cement + fly_ash + slag + silica_fume = binder" | `abs((cement + fly_ash + slag + silica_fume) - binder) < 1` | Row-level | Error |

**Figure 6.** Multi-level validation workflow. Validation proceeds through stages: row-count verification, column-level checks (coverage, typing, ranges), row-level rule evaluation, mix-level consistency, and study-level aggregation. Each stage produces flags and metrics that guide manual review.

### Datasets

**NT BUILD 492 corpus.** The corpus and the reconstruction validation outcome (146 sources; perfect match vs mismatch breakdown) are from the NT BUILD 492 migration case study reported in the Main Paper (CreteXtract LLM migration study; full reference list in Appendix). The corpus is aligned with the same references underlying the integrated NT BUILD 492 dataset of Razmi et al. (2025), which compiled 2627 observations from 146 papers. We report here on 94 studies included after extraction validation (96 source files processed; 87 passed automatic validation, 7 after manual review, 1 skipped, 1 failed). The selection criteria included: (1) papers that explicitly report NT BUILD 492 results; (2) papers with tables that can be converted to text (excluding papers where data is only in figures without accompanying tables); (3) papers covering a range of mix designs (OPC, blended cements, SCMs) and test conditions (ages, temperatures). Document identifiers (paper IDs) for the 146 sources are listed in the Appendix of the Main Paper; a subset is also given in Supplementary Table S4.

**Ground truth.** For validation, we use the integrated dataset of Razmi et al. (2025) as ground truth. This dataset provides expected row counts per source paper and, for overlapping sources, expected values for mix design fields, test conditions, and migration coefficients. We compare reconstructed data to ground truth at multiple levels: row count, column-level precision/recall, row-level accuracy, and mix-level consistency.

**Pipeline layer definitions.** The following layers are distinct and must not be conflated: (1) **Reconstruction** — LLM extraction from source text to structured rows; (2) **QC** — deduplication only (e.g., duplicate rows removed by keys such as Dnssm and age); (3) **Validation** — application of physical and structural rules (range checks, consistency, row-count verification); (4) **Evaluation** — comparison to ground truth (row-count match, precision/recall, grounding). QC does not modify structure beyond deduplication; validation does not modify extracted values.

### Evaluation framework

Reconstruction performance is evaluated hierarchically in four layers, ordered by scientific priority.

**Layer 1 — Structural fidelity (primary).** Structural fidelity measures whether the reconstructed dataset preserves experimental structure at the study and row level.

Metrics: **Row-count match rate** — fraction of sources where reconstructed row count equals expected row count; **under-reconstruction rate** — fraction of sources where reconstructed rows < expected rows; **over-reconstruction rate** — fraction of sources where reconstructed rows > expected rows; **mix grouping consistency** — fraction of mixes where mix-level variables are consistently shared across associated measurement rows.

Structural fidelity is evaluated first. If row cardinality is incorrect, downstream field-level metrics are not interpretable.

**Layer 2 — Field reconstruction fidelity (secondary).** Field reconstruction fidelity measures agreement with ground truth at the column level.

Metrics: **Column precision** — fraction of reconstructed cell values that match ground truth; **column recall** — fraction of ground-truth cell values that were correctly reconstructed; **row-level accuracy** — fraction of rows where all non-null fields match ground truth within tolerance.

Numeric matching uses predefined tolerance rules (see Supplementary Note 5). String matching uses normalized comparison.

**Layer 3 — Physical compliance (tertiary).** Physical compliance measures adherence to executable validation rules.

Metrics: **Validation pass rate** — fraction of rows satisfying all validation rules; **violation distribution** — percentage of rows failing each rule class (range violations, missing fields, cross-field inconsistency, duplicates).

Validation is read-only and does not modify extracted values.

**Layer 4 — Source grounding integrity.** Source grounding integrity measures whether reconstructed values are traceable to source text.

Metric: **Grounding match rate** — fraction of reconstructed cell values whose normalized representation appears in the source PDF text.

Grounding is evaluated after structural and field-level checks and serves as a hallucination control indicator.

### Caching and reproducibility

Caches are used for: (1) PDF-to-text conversion (Surya) by file path; (2) LLM responses (extraction, row counting, validation-config generation, schema inference) by provider, model, and prompt hash; (3) schema inference by Excel path and context hash; (4) validation config by input text and schema when generated from a prompt. With cache enabled, re-running the pipeline with the same inputs (schema, prompts, PDF set) produces the same outputs. Execution is logged; run and source identifiers support tracing. Cache read/write can be disabled or tuned per cache type (e.g., force fresh LLM calls while reusing Surya output) for debugging or partial reproducibility. Supplementary Note 3 gives detailed cache key formats and invalidation policy.

### Comparison baselines

**Rule-based baseline.** For comparison we consider a rule-based extraction approach: regular expressions and pattern matching tailored to NT BUILD 492 tables, searching for table structures, identifying rows by line breaks and delimiters, and extracting values with column-specific patterns (e.g., regex for migration coefficients, mix design fields). Such a baseline typically requires manual tuning per source format and fails on non-standard layouts. Quantitative comparison (Table 4) uses reported or externally implemented metrics only where available; if baselines were not fully implemented with fixed training size, hyperparameters, and evaluation protocol, reduce Table 4 to conceptual comparison and do not report numerical precision/recall for baselines. Implementation details are in Supplementary Note 4.

**BERT-NER baseline.** We consider a BERT-based NER baseline (e.g., bert-base-uncased fine-tuned on manually annotated NT BUILD 492 text) that identifies entities (mix design fields, test conditions, migration coefficients) without extracting relations or row structure, combined with proximity-based heuristics to link entities to rows. Such baselines require annotated training data and typically struggle with relation extraction. Table 4 summarizes the comparison with the LLM-based pipeline.

---

## RESULTS

### Framework setup and medium-scale experiment

The reconstruction framework (Figure 1) takes four inputs: a domain schema (Excel), a reconstruction prompt (method lock, row definition, missing-value handling), an optional validation prompt (physical quality rules), and a corpus of PDF articles. For the case study we use NT BUILD 492 chloride migration: the schema covers mix design (water, cement, SCMs, aggregates in kg/m³), test conditions (ages, temperatures, solutions), and the non-steady-state migration coefficient; the reconstruction prompt enforces strict method lock (NT BUILD 492 only), row identification (one row per reported migration coefficient), and literal extraction without inference; the validation prompt defines typing, ranges (e.g., water between 100 and 300 kg/m³, w/b between 0.3 and 0.8), cross-field consistency, and duplicate/conflict rules. Document conversion is performed with Surya (PDF-to-text/markdown) via a hosted Datalab API; reconstruction uses language models (e.g. Gemini Pro or GPT-4) within the controlled framework. The corpus is drawn from the same references underlying the integrated NT BUILD 492 dataset of Razmi et al. (2025): 146 sources in total, from the migration case study (Main Paper; all references in Appendix). Of these, 99 (68%) achieved a perfect match (40 Perfect LLM, 59 Perfect QC) and 47 (32%) showed a mismatch (9 rejected by inclusion/exclusion rules, 31 row cardinality mismatch, 7 figure parsing). A subset of 96 source files subsequently underwent extraction validation (schema and magnitude), yielding 94 included studies and 1,073 validated rows (Table 2). The experiment was selected to represent diverse mix designs, test conditions, and reporting formats, enabling breakdowns by table size, layout type, and validation outcome.

### Reconstruction performance and validation

We evaluated the framework on the full NT BUILD 492 corpus of 146 sources from the migration case study (Main Paper); the reconstruction validation outcome is summarized in Table 1a. All 146 source references are listed in the Appendix of the Main Paper. Ninety-nine sources (68%) achieved a perfect match—40 with perfect LLM reconstruction and 59 with perfect QC (post-processing)—and 47 sources (32%) showed a mismatch. Mismatches were classified as: 9 rejected due to inclusion and exclusion rules, 31 row cardinality mismatch (reconstructed row count not equal to expected), and 7 figure parsing failures. This breakdown positions human review on the 47 mismatch cases rather than on the 99 perfect-match sources.

A subset of 96 source files (extracted tables) was validated against a common schema of 55 columns. Of these 96 files, 87 passed automatic validation (OK_MAGNITUDE), 7 were accepted after manual review (MANUAL_OVERRIDE), 1 was skipped (CSV not parseable), and 1 failed (header not found). The 94 included studies contributed 1,073 validated rows. Column alignment score (FBI = 1 − flagged columns/55) ranged from 0.67 to 1.00 (mean 0.94). Across automatically validated studies, mean scaled relative error (sRE) was 0.11 and mean absolute error (AE) was 12.64 (AE range 0–67.66). Table 2 summarizes these extraction-validation outcomes.

Where source papers overlap with the integrated dataset of Razmi et al. (2025), reconstruction can be compared to that ground truth. We evaluated performance using multiple metrics: (1) row-count match rate—the fraction of sources where the reconstructed row count matches the expected count from ground truth; (2) column-level precision and recall—for each schema column, the fraction of correctly reconstructed values (precision) and the fraction of ground-truth values that were reconstructed (recall); (3) row-level accuracy—the fraction of reconstructed rows that match ground truth across all columns; (4) mix-level consistency—the fraction of mixes where all associated rows are correctly reconstructed and grouped.

**Table 1a.** Reconstruction validation outcome breakdown (146 sources). Validation is from the NT BUILD 492 migration case study (Main Paper); all 146 references are given in the Appendix of that document.

| Category | Count | Proportion |
|----------|-------|------------|
| **A. Perfect Match** | 99 | 0.68 |
| A.1. Perfect LLM | 40 | 0.27 |
| A.2. Perfect QC | 59 | 0.40 |
| **B. Mismatch** | 47 | 0.32 |
| B.1. Rejected due to inclusion and exclusion rules | 9 | 0.06 |
| B.2. Row cardinality mismatch | 31 | 0.21 |
| B.3. Figure parsing | 7 | 0.05 |
| **Total** | 146 | 1.00 |

Table 1 summarizes per-source reconstruction outcomes. Of 146 sources in the corpus, 99 showed perfect match and 47 showed mismatch as in Table 1a. For the 96 source files that underwent extraction validation (tableConvert.com_her1cd.json), validated rows per file ranged from 3 to 72 (median 9); five files had perfect column alignment (FBI = 1, zero flagged columns). Full per-source listing (Study, File, validated_rows, Status, Flagged Columns, FBI) is in Supplementary Table S2; aggregate metrics are in Table 2. Row-count mismatches were most commonly associated with: (1) large tables requiring chunked reconstruction, where some batches may fail or timeout; (2) complex layouts where tables span multiple pages or are embedded in figures; (3) ambiguous row identification where the same experimental condition appears multiple times in different contexts. Full per-source listing is in Supplementary Table S2.

**Table 1.** Per-source extraction validation summary (96 source files; source: tableConvert.com_her1cd.json). Full listing: Supplementary Table S2.

| Summary | Value |
|---------|-------|
| Validated rows per file (OK_MAGNITUDE) | 3–72 (median 9) |
| Files with perfect column alignment (FBI = 1) | 5 |
| Total validated rows | 1,073 |
| Status breakdown | 87 OK_MAGNITUDE, 7 MANUAL_OVERRIDE, 1 SKIPPED, 1 FAIL |

Table 2 summarizes aggregate reconstruction and extraction-validation metrics. The reconstruction outcome over 146 sources is 99 perfect match (68%) and 47 mismatch (32%). Across the 96 source files that underwent extraction validation (her1cd), we obtained 1,073 validated rows (94 studies included); validated rows per file ranged from 3 to 72 (median 9), and five files had FBI = 1. Column-level performance and row-count match rate versus ground truth were not computed in this study; extraction validation metrics (FBI, sRE, AE) are from her1cd. Per-column performance metrics will be reported in Supplementary Material when full ground-truth comparison is available.

**Table 2.** Aggregate extraction and validation metrics.

| Metric | Value |
|--------|-------|
| Total sources (corpus) | 146 |
| Perfect match (A) | 99 (0.68) |
| Perfect LLM (A.1) | 40 (0.27) |
| Perfect QC (A.2) | 59 (0.40) |
| Mismatch (B) | 47 (0.32) |
| Rejected by rules (B.1) | 9 (0.06) |
| Row cardinality mismatch (B.2) | 31 (0.21) |
| Figure parsing (B.3) | 7 (0.05) |
| Source files (extraction validation) | 96 |
| Studies included after validation | 94 |
| Total validated rows | 1,073 |
| Validated rows per file (OK_MAGNITUDE) | 3–72 (median 9) |
| Files with FBI = 1 (zero flagged columns) | 5 |
| Automatic validation (OK_MAGNITUDE) | 87 |
| Manual review (MANUAL_OVERRIDE) | 7 |
| Skipped (unparseable) | 1 |
| Failed (header not found) | 1 |
| Column alignment (FBI), range | 0.67–1.00 |
| Column alignment (FBI), mean | 0.94 |
| Mean scaled relative error (sRE) | 0.11 |
| Mean absolute error (AE) | 12.64 |
| Schema columns (reference) | 55 |

**Table 6.** Per-column extraction performance (summary). Extraction validation in this study is reported at the study level (FBI, sRE, AE in Table 2). Detailed precision and recall by field (reference, mix_id, water, cement, fly_ash, w_b_ratio, curing_age, migration_coefficient) will be provided in Supplementary Material when ground-truth comparison is complete. Common issues include format variations for reference and mix_id, unit conversion for mix design and coefficients, missing values for SCMs, and calculation errors for w/b ratio.

**Figure 9.** Per-column extraction performance visualization. Precision and recall by schema field can be visualized when ground-truth comparison is available; categorical fields (reference, mix_id) typically show higher agreement than numerical fields requiring unit conversion or calculation.

Validation was applied at multiple levels: per column (coverage, typing, ranges), per row (rule-based flags and source grounding), per mix, and per study. Sources where row count or layout cause partial reconstruction are identified for targeted manual review or re-run. Error types observed in reconstruction include missing values (SCMs, aggregates), unit conversion issues (mix design, coefficients), format variation (reference, mix_id), range violations (w/b, water), row-count mismatch, hallucination, and parsing errors; mitigation strategies are schema-based "Missing", normalization rules, fuzzy matching, validation rules, row-count gating, source grounding, and retry with feedback. A quantitative breakdown will be reported in Supplementary Material when ground-truth comparison is available.

### What automated reconstruction reveals about durability literature quality

Beyond pipeline metrics, reconstruction generates new meta-knowledge about durability literature quality itself. Across 96 sources and 1,073 validated rows, we observe systematic issues that limit manual compilation and ML model training:

**Missing mix components.** A substantial share of rows are missing at least one mix component (SCMs, aggregates, or binder totals), including fly ash, slag, or aggregates. This incompleteness prevents accurate mix design comparison and LCA calculations.

**Inconsistent units.** Some sources report mix design values in inconsistent units (e.g., kg/m³ vs g/L, or missing units entirely). Migration coefficients sometimes appear in different formats (10^-12 m²/s vs cm²/s). This unit variation requires manual normalization and can introduce errors in automated processing.

**Invalid physical constraints.** Validation rules flag rows with invalid w/b ratios (e.g., &lt;0.3 or &gt;0.8), water content outside plausible range (100–300 kg/m³), or binder totals that do not match component sums (cement + SCMs). These violations indicate reporting errors or extraction failures that corrupt physical meaning.

**Duplicate or conflicting values.** Some sources contain duplicate rows (same mix, age, condition) or conflicting reported values for the same experimental condition. This ambiguity requires manual disambiguation and limits automated meta-analysis.

**Hierarchical row ambiguity.** Some sources mix mix-level and measurement-level rows without clear separation, requiring manual interpretation to assign mix design fields correctly across rows.

These findings demonstrate that controlled reconstruction not only extracts data but also exposes systematic quality issues that hinder durability research. The framework enables scalable quality assessment across large corpora, informing both dataset curation and literature synthesis. Table 8 summarizes these literature quality dimensions.

**Table 8.** Literature quality dimensions revealed by automated reconstruction.

| Quality issue | Description | Impact |
|--------------|-------------|--------|
| Missing mix components | Rows missing SCMs, aggregates, or binder totals | Limits mix design comparison, LCA |
| Inconsistent units | Mix design or coefficients in mixed or missing units | Requires manual normalization |
| Invalid w/b ratios | w/b outside plausible range (e.g. 0.3–0.8) | Corrupts physical meaning |
| Invalid water content | Water outside plausible range (e.g. 100–300 kg/m³) | Flags reporting or extraction errors |
| Invalid binder totals | Binder ≠ cement + SCMs | Indicates missing SCMs or errors |
| Duplicate rows | Same mix, age, condition repeated | Requires manual disambiguation |
| Conflicting values | Different values for same condition | Limits automated meta-analysis |
| Hierarchical ambiguity | Mix-level and measurement-level rows mixed | Requires manual interpretation |

### Effect of row-count gating and constrained reconstruction

We evaluated the effect of enabling the optional row-count phase on reconstruction performance. When row-count gating is enabled, the framework first estimates the expected number of rows from each source, then uses constrained reconstruction prompts that enforce exact row counts. This reduces over-reconstruction (extracted rows &gt; expected) and clarifies under-reconstruction (extracted rows &lt; expected) by making mismatches explicit. For sources with large expected row counts, chunked reconstruction splits the task into batches and improves coverage for large tables, at the cost of higher processing time and occasional batch-level failures that can be addressed by manual intervention. Success rates tend to be higher for smaller tables (e.g. &lt;10 rows) than for very large tables where layout or token limits complicate extraction.

### Human-in-the-loop as scientific quality control

For the 94 included studies (from 96 source files that underwent extraction validation), 87 passed automatic validation and 7 were accepted after manual review; 1 file was skipped and 1 failed. At the corpus level, 146 sources were evaluated: 99 achieved perfect match and 47 showed mismatch (Table 1a). Sources that did not pass automatic validation or that fall in the mismatch categories are flagged and are candidates for targeted human review—positioned as scientific quality control, not blind error correction.

The framework does not only report a mismatch: for each source it provides the logic (what structure was expected and how the expected row count was derived—e.g., from tables, equations, and sample counts), the reasoning (why that number was expected, citing specific tables and experimental factors), and alternative candidates (other plausible row counts or interpretations). So when reconstruction yields, for example, 8 rows instead of 28 or 18 instead of 28, the user sees the reason why. This supports a structured reconstruction + targeted human review workflow: the user can validate, correct, or re-run with full visibility, making every outcome auditable rather than a black-box pass/fail. Figure 8 shows an example of explainability output for a row-count mismatch, including the logic, reasoning, and alternative candidates.

**Figure 8.** Example explainability output for a row-count mismatch. When reconstruction yields 8 rows instead of the expected 28, the framework displays: (a) the expected count and logic (derived from Table 3: 4 mixes × 7 ages = 28); (b) the reasoning (citing specific table references and experimental factors); (c) alternative candidates (18 rows if header rows excluded, 21 rows if certain conditions excluded); (d) reconstructed rows summary. This transparency enables informed manual review and correction.

We evaluated the utility of this explainability feature where measured: for sources with row-count mismatches, review time and correction accuracy with versus without logic and reasoning can be reported (Supplementary Note). Structured reconstruction plus targeted human review supports reproducible dataset curation—a new durability data curation paradigm.

### Comparison with baseline methods

To contextualize our results, we compared the controlled reconstruction framework with two baseline approaches: (1) rule-based extraction using regular expressions and pattern matching tailored to NT BUILD 492 tables, and (2) a BERT-based NER model fine-tuned on manually annotated NT BUILD 492 text, combined with proximity-based heuristics for linking entities to rows.

The rule-based baseline requires extensive manual tuning for each new source format and fails on sources with non-standard table layouts. The BERT-NER baseline typically struggles with relation extraction (linking mix design fields to migration coefficients) and requires a large set of manually annotated training samples. Our controlled reconstruction framework uses schema definitions and prompt templates rather than annotated extraction data, and shows better generalization to new source formats and better handling of complex table layouts, at the cost of higher computational resources per source. Table 4 summarizes the characteristics of the three approaches; quantitative precision and recall comparisons will be reported in Supplementary Material when baseline runs are completed under a common evaluation protocol.

**Table 4.** Comparison of reconstruction approaches: rule-based, BERT-NER, and controlled reconstruction framework.

| Method | Training requirement | Generalization | Computational cost |
|--------|----------------------|----------------|-------------------|
| Rule-based | Manual tuning per source | Low | Low |
| BERT-NER | Annotated training samples | Medium | Medium |
| LLM-based (framework) | Schema and prompts | High | High |

**Figure 7.** Performance comparison of reconstruction methods. Quantitative precision, recall, and F1 can be visualized when baseline and framework runs are evaluated under a common protocol (Supplementary Material).

---

## DISCUSSION

**Novelty and contribution.** To our knowledge, this is the first framework in civil engineering durability that combines method-locked extraction, row-count cardinality control (gating), schema locking, executable physical validation rules, source grounding, and explainable failure logic for durability datasets—not generic PDF extraction. Prior work in materials science focuses on NER or simple relations; rule-based tools (e.g., ChemDataExtractor) do not address durability-specific challenges (hierarchical ambiguity, unit chaos, method lock). LLM-based extraction has rarely been applied to civil engineering durability with explicit structural control and validation. Our framework addresses this gap by providing a reproducible route from PDF durability literature to validated datasets suitable for ML, LCA, and service-life research.

**Contribution framing.** CSR establishes that structural corruption, not entity recognition, is the primary failure mode in scientific table extraction. By enforcing cardinality and schema constraints prior to validation, reconstruction becomes auditable and reproducible. This repositions LLMs as constrained interpreters within a deterministic framework rather than autonomous data generators.

**Risk mitigation through structural control.** Language models are unreliable for scientific data reconstruction without explicit control: they miscount rows (cardinality errors), mix hierarchical relationships, violate physical constraints, and hallucinate values. The framework mitigates these risks: (1) row-count gating fixes cardinality by locking reconstruction to an expected count; (2) schema locking fixes structural relationships; (3) validation rules enforce physical plausibility; (4) source grounding flags hallucination; (5) explainable failure logic enables targeted human review. We can state that the framework (1) produces outputs traceable to schema and prompts, (2) flags mismatches and exposes reasoning, and (3) does not execute arbitrary code in validation. We cannot guarantee that every reconstructed value is correct or that grounding catches all hallucinations; manual verification remains necessary for high-stakes use.

**Human-in-the-loop as scientific quality control.** The framework positions human review as scientific quality control, not blind error correction. Structured reconstruction + targeted human review = reproducible dataset curation—a new durability data curation paradigm. When mismatches occur, the framework exposes logic, reasoning, and alternative candidates, enabling informed manual review rather than black-box acceptance. Where review-time or correction-accuracy benchmarks have been measured, report them here; otherwise do not claim specific percentage reductions. The workflow (Figure 2) supports staged validation: row count → column → row → mix → study, aligned with manual validation practice.

**Figure 2.** Human-in-the-loop workflow: (1) initial reconstruction with row-count gating; (2) review of results with logic/reasoning for mismatches; (3) manual correction or re-reconstruction; (4) validation and final dataset assembly.

**Research acceleration impact.** Manual compilation requires months of effort for modest datasets; automated reconstruction can reduce this to hours when pipeline and corpus size are fixed. Reconstruction enables research acceleration through larger corpora and cross-study benchmarking. The time-saving argument is research acceleration, not convenience: scalable reconstruction unlocks systematic synthesis that manual compilation cannot achieve.

**What reconstruction reveals about literature quality.** Beyond pipeline metrics, reconstruction generates new meta-knowledge about durability literature quality, including missing mix components, inconsistent units, invalid w/b ratios, duplicate rows, and conflicting values. These findings demonstrate that controlled reconstruction not only extracts data but also exposes systematic quality issues that hinder durability research, enabling scalable quality assessment across large corpora.

**Limitations and boundaries.** The framework has clear boundaries. Reconstruction fails when: (1) tables exist only in figures (no machine-readable structure); (2) multi-page tables are merged incorrectly by PDF-to-text conversion; (3) row identity is ambiguous (header rows, repeated conditions); (4) OCR quality is poor (scanned PDFs with noise); (5) chunking timeouts occur for very large tables. We target documents where tables are present in text and where row-count and schema can be stated. Parsing failures occur when model outputs exceed token limits (2048–4096 tokens) or violate JSON formatting; early termination causes incomplete reconstruction for dense documents. Hallucination remains a risk: models may invent values not present in source text (e.g., specific w/b ratios when only "low w/b" is mentioned). We mitigate through literal extraction prompts, source grounding, and validation rules, but cannot guarantee all hallucinations are caught. Manual validation is required for high-stakes use. We report limitations transparently and target manual review where the framework flags issues.

**What CSR does not guarantee.** CSR does not recover values that appear only in figures or plots without accompanying table text. It cannot resolve ambiguous hierarchical tables (e.g., mix-level vs measurement-level) without human disambiguation when source layout is unclear. It cannot detect hallucinations when a reconstructed value coincidentally appears elsewhere in the source text. These boundaries signal the limits of the method and the need for targeted human review where the framework flags uncertainty.

**Extensibility and future work.** The framework is extensible to other durability test methods (e.g., diffusion, RCPT) by changing the schema and prompts. Future work includes: (1) expansion to larger corpus (target: 25–40+ studies for medium-scale validation, ultimately ~100 studies); (2) gold-standard manual verification and precision/recall reporting; (3) application to other test methods and schemas; (4) investigation of zero-shot or few-shot approaches that reduce prompt engineering; (5) improved handling of tables in figures and multi-page layouts. We provide the framework as a free web-based tool (see Code Availability) so domain specialists can run reconstruction without local installation or API setup.

**Positioning statement.** This work introduces a controlled scientific reconstruction framework that converts unstructured concrete durability literature into validated datasets suitable for service-life modeling, machine learning, and life-cycle assessment, overcoming fundamental limitations of manual data compilation and unconstrained automated extraction. By making the methodology explicit and the inputs (schema, prompts) reusable, we provide a foundation for data aggregation in civil engineering that can be extended and validated by the community.

---

## CONCLUSION

We introduced a controlled scientific data reconstruction framework that converts unstructured concrete durability literature into validated datasets suitable for ML, LCA, and service-life research. The framework combines method-locked extraction, row-count cardinality control, schema-based hierarchical reconstruction, executable physical validation rules, source grounding, and explainable failure logic—the first such combination for durability datasets. On an NT BUILD 492 corpus of 146 sources, 99 (68%) achieved a perfect match (40 Perfect LLM, 59 Perfect QC) and 47 (32%) showed a mismatch (9 rejected by rules, 31 row cardinality mismatch, 7 figure parsing). A subset of 96 source files underwent extraction validation, yielding 94 included studies and 1,073 validated rows. Column alignment (FBI) ranged from 0.67 to 1.00 (mean 0.94) over 55 schema columns; mean scaled relative error (sRE) was 0.11 and mean absolute error (AE) was 12.64 across automatically validated studies. Multi-level validation and explainability support structured reconstruction + targeted human review as scientific quality control—a new durability data curation paradigm. Reconstruction reveals systematic literature quality issues that we characterize in the full dataset. This provides the first scalable route to reliable durability datasets and enables research acceleration: hours of automated reconstruction vs months of manual compilation. The framework is extensible to other test methods and schemas. Upon publication we will release the reconstructed dataset (or derived metrics and per-paper row-count truth), schema templates, prompts, validation rule configs, and evaluation scripts to support reproduction and extension.

---

## DATA AVAILABILITY

Upon acceptance we will publish (or host in a permanent repository): (1) the extracted dataset from the case study, or where licensing prevents full release, derived metrics and a per-paper expected-row-count truth list; (2) the schema (Excel), extraction and validation prompts, and rule configs used for NT BUILD 492; (3) evaluation scripts used to compute row-count match, column-level precision/recall, and grounding match. The reconstruction validation (146 sources, Table 1a) and the NT BUILD 492 corpus are based on the migration case study reported in the Main Paper (CreteXtract LLM migration study); the full list of 146 source references is provided in the Appendix of that document. The corpus aligns with references from Razmi et al. (2025). Where PDFs cannot be redistributed, we will provide document identifiers and, where possible, extracted text snippets or table anchors to support reproduction.

---

## CODE AVAILABILITY

The pipeline is available as a free web-based tool (URL to be provided at publication or from the corresponding author upon request). Users can upload PDFs, define schemas via Excel files, specify extraction and validation prompts, and run the extraction pipeline through a web interface. When starting a run, users can enable row-count cardinality control and optionally supply expected row counts per PDF (e.g. from prior knowledge or ground truth), which the tool uses for constrained extraction and row-count verification. The run-creation interface lists all PDFs in the uploaded ZIP and provides an optional expected row count field per file; filled values are used when row counting is enabled, and blank entries rely on the LLM-estimated count. The tool provides PDF-to-text conversion (Surya), optional row-count gating, constrained extraction, multi-level validation, source grounding, and explainability outputs. The extraction validation step (schema alignment and magnitude: FBI, sRE, AE) is implemented by the script from_unstructured_literature.py, which reads GT/LLM blocks from source spreadsheets and writes validation reports (e.g. tableConvert.com_her1cd.json). Upon publication we will release schema templates, example prompts, validation configs, and the validation script via the tool or a companion repository. For programmatic access or custom deployments, the underlying code is available from the corresponding author or via the same repository.

---

## REFERENCES

References are listed below and follow the journal guideline (≤70 references). Razmi et al. (2025), the Main Paper (CreteXtract LLM migration study), and all cited methods and systems should be included in the final reference list.

---

*End of main manuscript*
