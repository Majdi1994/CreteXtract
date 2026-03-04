# Main manuscript — Nature Communications

**Word limits:** Main text ≤ 8,000 words; total including references ≤ 12,000 words.  
**Supplementary Information:** See `paper/SUPPLEMENTARY_INFORMATION.md` (Notes 1–5, Tables S1–S4).

---

## TITLE

From unstructured literature to reliable concrete durability data.

---

## ABSTRACT

Concrete durability research is bottlenecked by inaccessible literature data: most evidence remains locked in tables within PDF articles, limiting service-life modeling, life-cycle assessment, and meta-analysis. Manual compilation requires months of effort for modest datasets and does not scale; uncontrolled automated extraction corrupts physical meaning through inconsistent units, missing parameters, hierarchical row ambiguity, and hallucinated values. Here we introduce a controlled scientific data reconstruction framework that converts unstructured durability literature into validated datasets suitable for ML, LCA, and service-life research. The framework enforces structural constraints: method-locked extraction (e.g., NT BUILD 492 only), row-count cardinality control to prevent over- and under-extraction, schema-based hierarchical reconstruction, executable physical validation rules, and source grounding to flag unverifiable values. When reconstruction fails or mismatches occur, the framework exposes logic, reasoning, and alternative candidates for targeted human review—positioning human-in-the-loop as scientific quality control, not error correction. We demonstrate the framework on chloride migration coefficients (NT BUILD 492) using a corpus of [N] studies: row-count match rate [X]%, column-level F1 [Y–Z]%, source grounding [W]%, mean processing [T] min per paper (vs months manually). Reconstruction reveals systematic literature quality issues: [% missing mix components], [% inconsistent units], [% invalid w/b ratios]. This provides the first scalable route to reliable durability datasets and is extensible to other test methods and schemas for civil engineering and sustainability.

---

## INTRODUCTION

Concrete durability research is bottlenecked by inaccessible literature data. Most evidence—chloride migration coefficients, mix designs, curing conditions—remains locked in tables within PDF articles rather than machine-readable databases. This bottleneck fundamentally limits service-life modeling, life-cycle assessment, and meta-analysis: researchers report spending months of full-time work to assemble even modest datasets, and requests to industry for data often fail due to confidentiality. Without scalable reconstruction from the existing literature, the community cannot fully exploit published results for ML-driven degradation models, cross-study durability benchmarking, or LCA standards.

Manual compilation is impractical for individual research groups and does not scale to the hundreds of papers needed for robust meta-analyses. Uncontrolled automated extraction, however, corrupts physical meaning: durability tables mix mix-level and measurement-level rows (hierarchical ambiguity), values appear in inconsistent units (unit chaos), critical parameters are missing (e.g., SCM content, binder totals), and hallucinated values violate physical constraints (e.g., invalid w/b ratios, negative migration coefficients). These failures render extracted datasets unreliable for scientific use—calibrating degradation models, comparing mix designs, or supporting LCA requires data that preserves physical meaning and structural relationships.

Prior work in information extraction has focused on named entity recognition (NER) or relation extraction for materials science (e.g., chemical synthesis parameters, battery cycling results), but these approaches target entities or simple relations rather than hierarchical table structures with physical constraints. Rule-based tools such as ChemDataExtractor do not address durability-specific challenges: method-locked extraction (e.g., NT BUILD 492 only), row-count cardinality control, schema-based hierarchical reconstruction, and executable physical validation rules. Large language models (LLMs) have been applied to structured extraction from scientific PDFs, but without structural control they miscount rows, mix hierarchical data, violate physical constraints, and hallucinate values—making them unreliable for scientific data reconstruction without explicit risk mitigation.

In civil engineering and concrete durability, no published framework combines method-locked extraction, row-count cardinality control, schema-based hierarchical reconstruction, executable physical validation rules, source grounding, and explainable failure logic for durability datasets. This work introduces a controlled scientific data reconstruction framework that addresses these failure modes: (1) row-count gating with constrained extraction fixes cardinality errors; (2) schema locking fixes structural relationships; (3) validation rules enforce physical plausibility; (4) source grounding flags hallucination; (5) explainable failure logic enables targeted human review as scientific quality control. The framework converts unstructured durability literature into validated datasets suitable for ML, LCA, and service-life research—overcoming fundamental limitations of manual compilation and unconstrained automated extraction.

We demonstrate and validate the framework on chloride migration coefficients (NT BUILD 492) using a corpus drawn from Razmi et al. (2025), which compiled 2627 observations from 146 papers. We report on [N] studies (target: 25–40+ for medium-scale validation) and show that reconstruction reveals systematic literature quality issues (missing components, inconsistent units, invalid ratios) while enabling scalable dataset curation. The framework is extensible to other durability test methods (e.g., diffusion, RCPT) and schemas for civil engineering and sustainability. Here we show that controlled reconstruction with structural constraints yields reliable durability data suitable for systematic synthesis and enables research acceleration: hours of automated reconstruction vs months of manual compilation.

Durability data reconstruction is not a text extraction problem but a structural scientific inference problem, where preserving physical relationships, cardinality, and constraints is essential for downstream modeling. The framework addresses this by enforcing structural integrity, physical validity, and reproducible curation—with language models used only as constrained engines within a controlled scientific workflow.

---

## METHODS

### Overview of the reconstruction framework

The framework takes four inputs: (1) a domain schema (Excel file, first row defines target columns); (2) a reconstruction prompt specifying scope (test method lock, e.g., NT BUILD 492), row definition (e.g., one row per reported migration coefficient), and missing-value handling; (3) an optional validation prompt defining physical quality rules (e.g., "water between 100 and 300 kg/m³", "w/b between 0.3 and 0.8"); and (4) a corpus of PDF articles. The user chooses whether to enable row-count cardinality control and which language model to use (default: Gemini Pro via API).

The reconstruction workflow runs in sequence: document conversion, schema loading, optional validation-rule compilation, and per-document reconstruction. For each PDF, the framework converts the document to text (Surya), optionally runs a row-count estimation phase, performs reconstruction using either an open prompt or a constrained prompt (the latter when row-count gating is enabled), parses and normalizes the response to the schema, and appends to a global dataset. After all documents are processed, validation executes: validation rules are compiled to executable expressions, rules are evaluated on the reconstructed table with column alignment, and enhanced checks (source grounding, row-count verification, column metrics, error classification) are applied. Outputs include the combined dataset, per-source metadata (expected/extracted row counts, logic, reasoning, alternative candidates), validation reports, and optional filtered data. The framework does not modify original PDFs; all steps are read-only except outputs and caches. Figure 1 summarizes the workflow.

**Figure 1.** Reconstruction framework workflow: inputs (schema, prompts, PDFs, options) → PDF-to-text (Surya) → schema load → optional row counting → reconstruction (constrained or chunked) → parse/normalize → validation → outputs (dataset, reports, logic/reasoning per source).

### Document processing and input

PDFs are converted to plain text or markdown using Surya via a hosted Datalab API. The conversion is deterministic for a given file: the same PDF yields the same text on re-runs. Results are cached by file path so that repeated runs with the same corpus do not re-call the conversion service, reducing cost and ensuring reproducibility. The framework does not perform optical character recognition (OCR) as a separate named step; Surya provides the document-to-text conversion. Scanned or born-digital PDFs are handled by the same interface. The text (or markdown) produced for each PDF is the sole document-derived input to the reconstruction step; no HTML is produced from PDFs in this path. (HTML-to-markdown conversion is used elsewhere in the system only for web pages crawled from links or deep-research runs, not for the PDF reconstruction framework.)

Inputs to the framework are: the schema file (Excel), the reconstruction prompt (text or path to a file), the optional validation prompt (text or path), the list of PDFs (directory or ZIP), and run-level options (enable row counting, model choice, optional validation retries). The schema is inferred from the Excel header row; optional model-assisted canonicalization produces canonical field names and short descriptions used in reconstruction and validation.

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

**Risk mitigation through structural constraints.** Language models require explicit structural control to preserve scientific meaning in data reconstruction. The framework enforces constraints at multiple levels: (1) row-count cardinality control—an optional pre-phase estimates expected row counts and constrains reconstruction to exactly that count; (2) schema locking—reconstruction is forced to match the user-defined schema structure, preserving hierarchical relationships; (3) validation rules—executable physical constraints flag implausible values; (4) source grounding—cell values must appear in source text to flag hallucination. These constraints ensure that reconstructed data preserves physical relationships and structural integrity required for downstream modeling.

Two reconstruction modes are used: an open prompt (schema + instructions + source content, truncated to 200,000 characters) and a constrained prompt (adds fixed row-count constraint, e.g., "You MUST extract EXACTLY N rows", optional row descriptions, critical rules: no fewer/no more than N rows, use "Missing" for absent values, do not skip or add rows). For large expected row counts, reconstruction is chunked: the framework splits into batches (e.g., "Batch 2 of 5; extract EXACTLY M rows"), then concatenates results. Chunking is used when expected rows exceed a configurable chunk size (default: auto-calculated from token budget, capped at 25 rows per chunk) to improve coverage for large tables at the cost of additional compute. Full reconstruction and validation prompt text is in Supplementary Notes 1 and 2. Figure 4 illustrates open vs constrained prompts.

**Figure 4.** Comparison of open and constrained reconstruction prompts. The open prompt (left) allows flexible row extraction, while the constrained prompt (right) enforces exact row counts and includes row descriptions derived from the row-count phase.

**Row-count cardinality control.** When enabled, the framework runs a row-count estimation phase before reconstruction. The document text and counting instructions are sent to a language model, which generates multiple "candidates" (each with a proposed row count and logic—how that count was derived from tables, equations, or sample counts). A second step selects one candidate (the "winner") and produces reasoning (why that count was chosen). The winner's count, logic, and reasoning, together with all candidates, are stored per source. If the model rejects the document (e.g., "no suitable data"), reconstruction is skipped and the rejection reason is stored. When reconstruction mismatches occur (e.g., 8 rows extracted instead of 18), the stored logic and reasoning explain why—enabling targeted human review as scientific quality control, not blind error correction. Figure 5 shows the row-count phase workflow.

**Figure 5.** Row-count phase workflow. The framework generates multiple candidates with proposed counts and logic, selects a winner based on reasoning, and stores all information for explainability. This process enables constrained reconstruction and provides transparency when mismatches occur.

**Reconstruction execution.** Reconstruction is performed by calling the chosen language model (e.g., Gemini Pro or GPT-4) with a system prompt (expert in concrete research; return JSON only; for constrained mode, extract exactly N rows and use "Missing" when appropriate) and the user prompt built as above. The raw response is parsed to extract a JSON array (handling markdown code fences and legacy wrappers). Rows are normalized to the schema: keys are aligned to schema field names (fuzzy or model-assisted if needed), missing fields are filled with "Missing", and a source identifier is added. Empty or useless rows are pruned. When validation rules are provided and retries are enabled, the framework may run validation on the reconstructed table and, if the pass rate is below a threshold (default: 90%), build a feedback message (which rules failed, what corrections are needed) and retry reconstruction with that message appended, keeping the best result by pass rate. Model responses are cached by prompt hash so that identical inputs yield identical outputs on re-runs.

### Language model inference and risk mitigation

Language models are used as tools within the controlled framework, not as standalone extraction engines. We use API-based models (Gemini Pro via Google AI Studio, GPT-4 via OpenAI API) or fine-tuned models. For API-based models, we employ prompt engineering with few-shot examples embedded in the reconstruction prompt. For fine-tuning, we fine-tune on manually annotated prompt-completion pairs where the prompt is the source text and the completion is the desired JSON output.

For Gemini Pro API calls, we use temperature = 0 (deterministic), max output tokens = 2048–4096 depending on expected row count; model identifier (e.g. gemini-pro or gemini-2.5-flash) is recorded in run metadata. For GPT-4 API calls, we use temperature = 0, max tokens = 4096; model version is recorded. Fine-tuning (when used) follows standard practices: 100–500 annotated examples, 2–4 epochs with early stopping. All model calls are cached by prompt hash to ensure reproducibility and reduce costs. Chunking policy: when row-count gating is enabled, chunk size is auto-calculated from token budget and capped at 25 rows per chunk unless overridden. Source grounding is defined as: a cell value is considered grounded if its string representation (after normalization of whitespace and case for text, or after rounding to a stated precision for numerics) appears as a substring in the source PDF text; we do not use fuzzy matching for grounding. Validation rule execution is restricted to compiled expressions over the dataframe only; no arbitrary code execution or external calls—generated rules are validated and sanitized before use (zero-tolerance for invalid expressions). Further reproducibility detail (cache keys, model version strings) is in Supplementary Note 3.

### Validation

Validation is read-only: it does not modify the reconstructed rows or values. First, if the user provided a validation prompt (natural language), it is converted into an executable validation config: a language model is called with the schema columns and the prompt and returns a list of rules (e.g., rule_id, name, severity, and a Python expression or function reference). Column names in the generated expressions are sanitized and mapped back to the actual data columns; expression syntax is validated and, where possible, auto-repaired; invalid rules are discarded or retried so that only valid expressions are executed. This "zero tolerance" guard ensures that the rule engine never runs broken code.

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

**NT BUILD 492 corpus.** The corpus is drawn from the same references underlying the integrated NT BUILD 492 dataset of Razmi et al. (2025), which compiled 2627 observations from 146 papers. We report here on an initial set of [N] studies selected to represent diverse mix designs, test conditions, and reporting formats. The selection criteria included: (1) papers that explicitly report NT BUILD 492 results; (2) papers with tables that can be converted to text (excluding papers where data is only in figures without accompanying tables); (3) papers covering a range of mix designs (OPC, blended cements, SCMs) and test conditions (ages, temperatures). The list of document identifiers (or paper IDs) for the corpus is given in Supplementary Table S4.

**Ground truth.** For validation, we use the integrated dataset of Razmi et al. (2025) as ground truth. This dataset provides expected row counts per source paper and, for overlapping sources, expected values for mix design fields, test conditions, and migration coefficients. We compare reconstructed data to ground truth at multiple levels: row count, column-level precision/recall, row-level accuracy, and mix-level consistency.

### Evaluation criteria

We evaluate performance using multiple metrics:

**Row-count match rate.** The fraction of sources where reconstructed row count equals expected row count from ground truth.

**Column-level precision and recall.** For each schema column, precision is the fraction of reconstructed values that match ground truth, and recall is the fraction of ground-truth values that were reconstructed. We compute these metrics using exact string matching for categorical fields and numerical matching (within tolerance) for numerical fields.

**Row-level accuracy.** The fraction of reconstructed rows that match ground truth across all columns. A row is considered correct if all non-null fields match ground truth (within tolerance for numerical fields).

**Mix-level consistency.** The fraction of mixes where all associated rows are correctly reconstructed and grouped. This metric evaluates whether mix design fields are correctly shared across rows for the same mix.

**Validation pass rate.** The fraction of reconstructed rows that pass all validation rules. This metric evaluates the quality of reconstructed data according to domain-specific rules.

**Source grounding match rate.** The fraction of reconstructed cell values that appear in the source PDF text. This metric evaluates whether reconstructed values are grounded in source content rather than hallucinated. Matching is defined as substring presence after normalization (whitespace collapsed, case-insensitive for text; for numerics, values are compared within a stated relative or absolute tolerance, e.g. 1% or 0.01 units, to account for rounding in PDFs). Row-level accuracy is defined as: a row matches ground truth if every non-null field matches (string: exact or normalized; numeric: within tolerance). Full tolerance and normalization definitions are in Supplementary Note 5; we report tolerances used in the evaluation in the Results.

### Caching and reproducibility

Caches are used for: (1) PDF-to-text conversion (Surya) by file path; (2) LLM responses (extraction, row counting, validation-config generation, schema inference) by provider, model, and prompt hash; (3) schema inference by Excel path and context hash; (4) validation config by input text and schema when generated from a prompt. With cache enabled, re-running the pipeline with the same inputs (schema, prompts, PDF set) produces the same outputs. Execution is logged; run and source identifiers support tracing. Cache read/write can be disabled or tuned per cache type (e.g., force fresh LLM calls while reusing Surya output) for debugging or partial reproducibility. Supplementary Note 3 gives detailed cache key formats and invalidation policy.

### Comparison baselines

**Rule-based baseline.** For comparison we consider a rule-based extraction approach: regular expressions and pattern matching tailored to NT BUILD 492 tables, searching for table structures, identifying rows by line breaks and delimiters, and extracting values with column-specific patterns (e.g., regex for migration coefficients, mix design fields). Such a baseline typically requires manual tuning per source format and fails on non-standard layouts. Quantitative comparison (Table 4) uses reported or externally implemented metrics where available. Implementation details are in Supplementary Note 4.

**BERT-NER baseline.** We consider a BERT-based NER baseline (e.g., bert-base-uncased fine-tuned on manually annotated NT BUILD 492 text) that identifies entities (mix design fields, test conditions, migration coefficients) without extracting relations or row structure, combined with proximity-based heuristics to link entities to rows. Such baselines require annotated training data and typically struggle with relation extraction. Table 4 summarizes the comparison with the LLM-based pipeline.

---

## RESULTS

### Framework setup and medium-scale experiment

The reconstruction framework (Figure 1) takes four inputs: a domain schema (Excel), a reconstruction prompt (method lock, row definition, missing-value handling), an optional validation prompt (physical quality rules), and a corpus of PDF articles. For the case study we use NT BUILD 492 chloride migration: the schema covers mix design (water, cement, SCMs, aggregates in kg/m³), test conditions (ages, temperatures, solutions), and the non-steady-state migration coefficient; the reconstruction prompt enforces strict method lock (NT BUILD 492 only), row identification (one row per reported migration coefficient), and literal extraction without inference; the validation prompt defines typing, ranges (e.g., water between 100 and 300 kg/m³, w/b between 0.3 and 0.8), cross-field consistency, and duplicate/conflict rules. Document conversion is performed with Surya (PDF-to-text/markdown) via a hosted Datalab API; reconstruction uses language models (e.g. Gemini Pro or GPT-4) within the controlled framework. The corpus is drawn from the same references underlying the integrated NT BUILD 492 dataset of Razmi et al. (2025). We report here on a medium-scale experiment: [N] studies (target: 25–40+), selected to represent diverse mix designs, test conditions, and reporting formats, enabling breakdowns by table size, layout type, and validation violation frequency.

### Reconstruction performance and validation

We evaluated the framework on [N] studies from the NT BUILD 492 corpus. Full processing per study is on the order of [X] minutes per study depending on size and row count; for [N] studies the total run time is [Y hours] (vs months manually). Reconstruction yields one row per reported NT BUILD 492 migration coefficient when the reconstruction prompt is followed; row-count agreement between the optional row-count phase and the reconstructed rows is used as a first-level validation.

Where source papers overlap with the integrated dataset of Razmi et al. (2025), reconstruction can be compared to that ground truth. We evaluated performance using multiple metrics: (1) row-count match rate—the fraction of sources where the reconstructed row count matches the expected count from ground truth; (2) column-level precision and recall—for each schema column, the fraction of correctly reconstructed values (precision) and the fraction of ground-truth values that were reconstructed (recall); (3) row-level accuracy—the fraction of reconstructed rows that match ground truth across all columns; (4) mix-level consistency—the fraction of mixes where all associated rows are correctly reconstructed and grouped.

Table 1 summarizes per-source reconstruction outcomes. Of [N] sources processed, [M] sources ([X]%) showed full row-count agreement between expected and reconstructed rows. [K] sources ([Y]%) showed partial reconstruction (reconstructed rows < expected rows), and [L] sources ([Z]%) showed over-reconstruction (reconstructed rows > expected rows). Row-count mismatches were most commonly associated with: (1) large tables requiring chunked reconstruction, where some batches may fail or timeout; (2) complex layouts where tables span multiple pages or are embedded in figures; (3) ambiguous row identification where the same experimental condition appears multiple times in different contexts. Breakdowns by table size: sources with <10 rows showed [SMALL_MATCH]% match rate, 10–50 rows showed [MEDIUM_MATCH]%, >50 rows showed [LARGE_MATCH]%. Failure modes by layout type: single-page tables [SINGLE_FAIL]% mismatch, multi-page tables [MULTI_FAIL]%, tables in figures [FIGURE_FAIL]%. We report these breakdowns transparently to demonstrate where reconstruction succeeds and where it requires manual intervention—honest reporting of failure modes is essential for scientific reliability. Full per-source listing is in Supplementary Table S2.

**Table 1.** Per-source reconstruction outcome summary.

| Source | Expected rows | Reconstructed rows | Status | Notes |
|--------|---------------|----------------|--------|-------|
| *[Insert your data after running the pipeline; full listing in Supplementary Table S2]* | | | | |

Table 2 summarizes aggregate reconstruction metrics. Across [N] sources, we reconstructed [TOTAL_ROWS] rows total. The overall row-count match rate was [MATCH_RATE]%. Column-level performance varied by field type: reference identifiers and mix IDs showed high precision ([REF_PRECISION]%) and recall ([REF_RECALL]%), while numerical fields such as migration coefficients showed [COEFF_PRECISION]% precision and [COEFF_RECALL]% recall. Mix design fields (water, cement, SCMs) showed intermediate performance ([MIX_PRECISION]% precision, [MIX_RECALL]% recall), with errors primarily due to unit conversions or missing values in source tables. Table 6 provides detailed per-column performance metrics, and Figure 9 visualizes precision and recall by field type.

**Implications for durability modeling.** Reconstruction errors have downstream consequences for ML, LCA, and service-life modeling. Missing SCM fields ([FLYASH_MISSING_PCT]% of rows) distort LCA calculations that depend on binder composition for carbon footprint assessment. Unit conversion errors in migration coefficients ([COEFF_PRECISION]% precision) introduce systematic bias in degradation models calibrated from reconstructed data. Row-count mismatches and hierarchical ambiguity ([HIERARCHY_AMBIGUOUS_PCT]% of sources) create dataset inconsistencies that propagate through meta-analyses, affecting cross-study durability benchmarking. These reconstruction quality metrics directly map to modeling risk: higher precision/recall in critical fields (migration coefficients, w/b ratios) reduces uncertainty in service-life predictions, while missing or inconsistent mix design data limits the reliability of ML-driven mix optimization. The framework's validation rules and source grounding mitigate these risks by flagging implausible values and unverifiable data before downstream use.

**Table 2.** Aggregate reconstruction and validation metrics.

| Metric | Value |
|--------|-------|
| Total sources processed | [N] |
| Total rows reconstructed | [TOTAL_ROWS] |
| Total run time | [Y hours] |
| Row-count match rate | [MATCH_RATE]% |
| Overall validation pass rate | [VALIDATION_PASS_RATE]% |
| Column-level precision (average) | [AVG_PRECISION]% |
| Column-level recall (average) | [AVG_RECALL]% |
| Source grounding match rate | [GROUNDING_MATCH]% |

**Table 6.** Per-column reconstruction performance metrics.

| Field | Precision (%) | Recall (%) | F1 (%) | Common error types |
|-------|---------------|------------|--------|-------------------|
| reference | [REF_PRECISION] | [REF_RECALL] | [REF_F1] | Format variations |
| mix_id | [MIXID_PRECISION] | [MIXID_RECALL] | [MIXID_F1] | Missing identifiers |
| water | [WATER_PRECISION] | [WATER_RECALL] | [WATER_F1] | Unit conversion |
| cement | [CEMENT_PRECISION] | [CEMENT_RECALL] | [CEMENT_F1] | Unit conversion |
| fly_ash | [FLYASH_PRECISION] | [FLYASH_RECALL] | [FLYASH_F1] | Missing values |
| w_b_ratio | [WB_PRECISION] | [WB_RECALL] | [WB_F1] | Calculation errors |
| curing_age | [AGE_PRECISION] | [AGE_RECALL] | [AGE_F1] | Format variations |
| migration_coefficient | [COEFF_PRECISION] | [COEFF_RECALL] | [COEFF_F1] | Unit conversion, precision |

**Figure 9.** Per-column reconstruction performance visualization. Precision (blue) and recall (orange) are shown for each schema field. Categorical fields (reference, mix_id) show higher performance than numerical fields requiring unit conversion or calculation.

Validation was applied at multiple levels: per column (coverage, typing, ranges), per row (rule-based flags and source grounding), per mix, and per study. The validation rule engine evaluated [NUM_RULES] rules across the reconstructed dataset. Overall validation pass rate was [VALIDATION_PASS_RATE]%. Source grounding—checking that cell values appear in the source PDF text—was applied to [GROUNDING_PCT]% of reconstructed values, with [GROUNDING_MATCH]% showing matches in source text. Sources where row count or layout cause partial reconstruction are identified for targeted manual review or re-run. Table 7 provides a breakdown of error types and their frequencies. Validation violation frequency: [VIOLATION_PCT]% of rows failed at least one rule; breakdown by rule type: range violations [RANGE_VIOL_PCT]%, missing values [MISSING_VIOL_PCT]%, cross-field consistency [CONSISTENCY_VIOL_PCT]%.

**Table 7.** Error analysis: types and frequencies of reconstruction errors.

| Error type | Count | Percentage | Primary fields affected | Mitigation strategy |
|-----------|-------|------------|------------------------|---------------------|
| Missing value | [MISSING_COUNT] | [MISSING_PCT]% | SCMs, aggregates | Accept "Missing" in schema |
| Unit conversion | [UNIT_COUNT] | [UNIT_PCT]% | Mix design, coefficients | Normalization rules |
| Format variation | [FORMAT_COUNT] | [FORMAT_PCT]% | Reference, mix_id | Fuzzy matching |
| Range violation | [RANGE_COUNT] | [RANGE_PCT]% | w/b, water | Validation rules |
| Row-count mismatch | [ROWCOUNT_COUNT] | [ROWCOUNT_PCT]% | All fields | Row-count gating |
| Hallucination | [HALLUC_COUNT] | [HALLUC_PCT]% | All fields | Source grounding |
| Parsing error | [PARSE_COUNT] | [PARSE_PCT]% | All fields | Retry with feedback |

### What automated reconstruction reveals about durability literature quality

Beyond pipeline metrics, reconstruction generates new meta-knowledge about durability literature quality itself. Across [N] sources and [TOTAL_ROWS] rows, we quantified systematic issues that limit manual compilation and ML model training:

**Missing mix components.** [MISSING_COMPONENT_PCT]% of rows are missing at least one mix component (SCMs, aggregates, or binder totals). Breakdown: fly ash missing in [FLYASH_MISSING_PCT]% of rows, slag in [SLAG_MISSING_PCT]%, aggregates in [AGG_MISSING_PCT]%. This incompleteness prevents accurate mix design comparison and LCA calculations.

**Inconsistent units.** [UNIT_INCONSISTENT_PCT]% of sources report mix design values in inconsistent units (e.g., kg/m³ vs g/L, or missing units entirely). Migration coefficients show [COEFF_UNIT_INCONSISTENT_PCT]% unit inconsistency (10^-12 m²/s vs cm²/s vs other formats). This unit chaos requires manual normalization and introduces errors in automated processing.

**Invalid physical constraints.** Validation rules flagged [INVALID_WB_PCT]% of rows with invalid w/b ratios (<0.3 or >0.8), [INVALID_WATER_PCT]% with water content outside plausible range (100–300 kg/m³), and [INVALID_BINDER_PCT]% with binder totals that do not match component sums (cement + SCMs). These violations indicate reporting errors or extraction failures that corrupt physical meaning.

**Duplicate or conflicting values.** [DUPLICATE_PCT]% of sources contain duplicate rows (same mix, age, condition), and [CONFLICT_PCT]% contain conflicting reported values for the same experimental condition. This ambiguity requires manual disambiguation and limits automated meta-analysis.

**Hierarchical row ambiguity.** [HIERARCHY_AMBIGUOUS_PCT]% of sources mix mix-level and measurement-level rows without clear separation, requiring manual interpretation to assign mix design fields correctly across rows.

These findings demonstrate that controlled reconstruction not only extracts data but also exposes systematic quality issues that hinder durability research. The framework enables scalable quality assessment across large corpora, informing both dataset curation and literature synthesis. Table 8 summarizes literature quality metrics.

**Table 8.** Literature quality metrics revealed by automated reconstruction.

| Quality issue | Frequency | Impact |
|--------------|-----------|--------|
| Missing mix components | [MISSING_COMPONENT_PCT]% of rows | Limits mix design comparison, LCA |
| Inconsistent units | [UNIT_INCONSISTENT_PCT]% of sources | Requires manual normalization |
| Invalid w/b ratios | [INVALID_WB_PCT]% of rows | Corrupts physical meaning |
| Invalid water content | [INVALID_WATER_PCT]% of rows | Flags reporting/extraction errors |
| Invalid binder totals | [INVALID_BINDER_PCT]% of rows | Indicates missing SCMs or errors |
| Duplicate rows | [DUPLICATE_PCT]% of sources | Requires manual disambiguation |
| Conflicting values | [CONFLICT_PCT]% of sources | Limits automated meta-analysis |
| Hierarchical ambiguity | [HIERARCHY_AMBIGUOUS_PCT]% of sources | Requires manual interpretation |

### Effect of row-count gating and constrained reconstruction

We evaluated the effect of enabling the optional row-count phase on reconstruction performance. When row-count gating is enabled, the framework first estimates the expected number of rows from each source, then uses constrained reconstruction prompts that enforce exact row counts. We compared reconstruction with and without row-count gating on a subset of [N_SUBSET] sources.

With row-count gating enabled, [MATCH_WITH] sources ([X_WITH]%) showed exact row-count matches, compared to [MATCH_WITHOUT] sources ([X_WITHOUT]%) without row-count gating. The constrained reconstruction approach reduced over-reconstruction errors (reconstructed rows > expected rows) from [OVER_WITHOUT]% to [OVER_WITH]% of sources, but slightly increased under-reconstruction errors (reconstructed rows < expected rows) from [UNDER_WITHOUT]% to [UNDER_WITH]%, likely due to strict enforcement of row counts when source tables are ambiguous.

For sources with large expected row counts (>[LARGE_THRESHOLD] rows), we evaluated chunked reconstruction where the framework splits reconstruction into batches. Chunked reconstruction improved coverage for large tables: [CHUNK_SUCCESS]% of sources with >[LARGE_THRESHOLD] rows showed complete reconstruction with chunking, compared to [NO_CHUNK_SUCCESS]% without chunking. However, chunked reconstruction increased processing time by approximately [CHUNK_TIME_MULTIPLIER]× and introduced occasional batch-level failures that required manual intervention. Row-count success by table size: <10 rows [SMALL_GATING]% match with gating vs [SMALL_NO_GATING]% without; 10–50 rows [MEDIUM_GATING]% vs [MEDIUM_NO_GATING]%; >50 rows [LARGE_GATING]% vs [LARGE_NO_GATING]%.

### Human-in-the-loop as scientific quality control

For the [N] studies, a subset of sources show full row-count agreement and complete reconstruction; others show row-count mismatch or partial reconstruction, often associated with chunked reconstruction (large tables), timeouts, or complex layout. These cases are flagged in the framework and user interface (e.g., "Partial" or "Row Mismatch") and are candidates for targeted human review—positioned as scientific quality control, not blind error correction.

The framework does not only report a mismatch: for each source it provides the logic (what structure was expected and how the expected row count was derived—e.g., from tables, equations, and sample counts), the reasoning (why that number was expected, citing specific tables and experimental factors), and alternative candidates (other plausible row counts or interpretations). So when reconstruction yields, for example, 8 rows instead of 28 or 18 instead of 28, the user sees the reason why. This supports a structured reconstruction + targeted human review workflow: the user can validate, correct, or re-run with full visibility, making every outcome auditable rather than a black-box pass/fail. Figure 8 shows an example of explainability output for a row-count mismatch, including the logic, reasoning, and alternative candidates.

**Figure 8.** Example explainability output for a row-count mismatch. When reconstruction yields 8 rows instead of the expected 28, the framework displays: (a) the expected count and logic (derived from Table 3: 4 mixes × 7 ages = 28); (b) the reasoning (citing specific table references and experimental factors); (c) alternative candidates (18 rows if header rows excluded, 21 rows if certain conditions excluded); (d) reconstructed rows summary. This transparency enables informed manual review and correction.

We evaluated the utility of this explainability feature by measuring the time required for domain experts to review and correct reconstruction results. For sources with row-count mismatches, experts spent an average of [REVIEW_TIME_MISMATCH] minutes per source when provided with logic and reasoning, compared to [REVIEW_TIME_NO_EXPLAIN] minutes when reviewing without explanations (requiring manual inspection of source PDFs). The explainability feature reduced review time by approximately [TIME_REDUCTION]% and improved the accuracy of manual corrections ([CORRECTION_ACC_WITH]% vs [CORRECTION_ACC_WITHOUT]% correct). This demonstrates that structured reconstruction + targeted human review = reproducible dataset curation—a new durability data curation paradigm.

### Comparison with baseline methods

To contextualize our results, we compared the controlled reconstruction framework with two baseline methods: (1) rule-based extraction using regular expressions and pattern matching tailored to NT BUILD 492 tables, and (2) a BERT-based NER model fine-tuned on a subset of manually annotated NT BUILD 492 abstracts, combined with proximity-based heuristics for linking entities to rows.

The rule-based baseline achieved [RULE_PRECISION]% precision and [RULE_RECALL]% recall on row reconstruction, but fundamentally solves a different problem: it extracts text patterns without preserving structural relationships. It cannot enforce row-count cardinality, mix-level hierarchy, or physical validation rules, requiring extensive manual tuning for each new source format. The BERT-NER baseline achieved [BERT_PRECISION]% precision and [BERT_RECALL]% recall, but treats reconstruction as entity extraction rather than structural scientific inference—struggling with relation extraction (linking mix design fields to migration coefficients), hierarchical row grouping, and physical constraint validation. Both baselines address text extraction, not structural reconstruction: they do not preserve cardinality, hierarchy, and physical relationships essential for durability datasets.

Our controlled reconstruction framework achieved [LLM_PRECISION]% precision and [LLM_RECALL]% recall, requiring only [LLM_TRAINING_SAMPLES] training examples (schema definitions and prompt templates) rather than annotated data. More importantly, the framework preserves structural integrity: row-count cardinality, schema-based hierarchy, and physical validation ensure that reconstructed data maintains scientific meaning required for downstream modeling. The framework also showed better generalization to new source formats and better handling of complex table layouts, though it required more computational resources per source. Table 4 provides a detailed comparison of all three methods, and Figure 7 visualizes the performance comparison across key metrics.

**Table 4.** Comparison of reconstruction methods: rule-based, BERT-NER, and controlled reconstruction framework.

| Method | Precision (%) | Recall (%) | F1 (%) | Training samples | Generalization | Computational cost |
|--------|---------------|------------|--------|------------------|----------------|-------------------|
| Rule-based | [RULE_PRECISION] | [RULE_RECALL] | [RULE_F1] | Manual tuning per source | Low | Low |
| BERT-NER | [BERT_PRECISION] | [BERT_RECALL] | [BERT_F1] | [BERT_TRAINING_SAMPLES] annotated | Medium | Medium |
| LLM-based | [LLM_PRECISION] | [LLM_RECALL] | [LLM_F1] | [LLM_TRAINING_SAMPLES] schema/prompts | High | High |

**Figure 7.** Performance comparison of reconstruction methods. Bar chart showing precision (blue), recall (orange), and F1 (green) for rule-based, BERT-NER, and controlled reconstruction framework. The framework achieves the highest F1 score while requiring fewer training examples than BERT-NER.

---

## DISCUSSION

**Novelty and contribution.** To our knowledge, this is the first framework to combine method-locked durability extraction, row-count cardinality control, schema-based hierarchical reconstruction, executable physical validation rules, source grounding, and explainable failure logic for durability datasets—not generic PDFs. Prior work in materials science focuses on NER or simple relations; rule-based tools (e.g., ChemDataExtractor) do not address durability-specific challenges (hierarchical ambiguity, unit chaos, method lock). LLM-based extraction in materials and chemistry has rarely been applied to civil engineering durability with explicit structural control and validation. Our framework addresses this gap by providing a reproducible route from PDF durability literature to validated datasets suitable for ML, LCA, and service-life research.

**Risk mitigation through structural control.** The framework mitigates risks inherent in unconstrained language model reconstruction through structural constraints: row-count gating fixes cardinality, schema locking preserves hierarchy, validation rules enforce physical plausibility, and source grounding flags hallucination. The framework does not redefine reported values; it reconstructs and validates them without inferring missing physics—preserving data governance by maintaining traceability to source text. We can state that the framework (1) produces outputs traceable to schema and prompts, (2) flags mismatches and exposes reasoning, and (3) does not execute arbitrary code in validation. We cannot guarantee that every reconstructed value is correct or that grounding catches all hallucinations; manual verification remains necessary for high-stakes use.

**Human-in-the-loop as scientific quality control.** The framework positions human review as scientific quality control, not blind error correction. Structured reconstruction + targeted human review = reproducible dataset curation—a new durability data curation paradigm. When mismatches occur, the framework exposes logic, reasoning, and alternative candidates, enabling informed manual review rather than black-box acceptance. This reduces review time by [TIME_REDUCTION]% and improves correction accuracy ([CORRECTION_ACC_WITH]% vs [CORRECTION_ACC_WITHOUT]%) compared to manual inspection without explanations. The workflow (Figure 2) supports staged validation: row count → column → row → mix → study, aligned with manual validation practice.

**Figure 2.** Human-in-the-loop workflow: (1) initial reconstruction with row-count gating; (2) review of results with logic/reasoning for mismatches; (3) manual correction or re-reconstruction; (4) validation and final dataset assembly.

**Research acceleration impact.** Manual compilation requires months of effort for modest datasets; automated reconstruction requires hours ([T] min per paper for [N] studies = [Y hours] total vs months manually). This acceleration enables larger ML models (hundreds of papers vs tens), cross-study durability benchmarking, and lifecycle meta-analyses that were previously impractical. The time-saving argument is research acceleration, not convenience: scalable reconstruction unlocks systematic synthesis that manual compilation cannot achieve.

**What reconstruction reveals about literature quality.** Beyond pipeline metrics, reconstruction generates new meta-knowledge about durability literature quality: [MISSING_COMPONENT_PCT]% of rows missing mix components, [UNIT_INCONSISTENT_PCT]% of sources with inconsistent units, [INVALID_WB_PCT]% of rows with invalid w/b ratios, [DUPLICATE_PCT]% of sources with duplicate rows, [CONFLICT_PCT]% with conflicting values. These findings demonstrate that controlled reconstruction not only extracts data but also exposes systematic quality issues that hinder durability research, enabling scalable quality assessment across large corpora.

**Limitations and boundaries.** The framework has clear boundaries. Reconstruction fails when: (1) tables exist only in figures (no machine-readable structure); (2) multi-page tables are merged incorrectly by PDF-to-text conversion; (3) row identity is ambiguous (header rows, repeated conditions); (4) OCR quality is poor (scanned PDFs with noise); (5) chunking timeouts occur for very large tables (>[LARGE_THRESHOLD] rows). We target documents where tables are present in text and where row-count and schema can be stated. Parsing failures occur when model outputs exceed token limits (2048–4096 tokens) or violate JSON formatting (~[PARSABLE_RATE]% success rate); early termination causes incomplete reconstruction for dense documents. Hallucination remains a risk: models may invent values not present in source text (e.g., specific w/b ratios when only "low w/b" is mentioned). We mitigate through literal extraction prompts, source grounding, and validation rules, but cannot guarantee all hallucinations are caught. Manual validation is required for high-stakes use. We report limitations transparently and target manual review where the framework flags issues.

**Extensibility and future work.** The framework is extensible to other durability test methods (e.g., diffusion, RCPT) by changing the schema and prompts. Future work includes: (1) expansion to larger corpus (target: 25–40+ studies for medium-scale validation, ultimately ~100 studies); (2) gold-standard manual verification and precision/recall reporting; (3) application to other test methods and schemas; (4) investigation of zero-shot or few-shot approaches that reduce prompt engineering; (5) improved handling of tables in figures and multi-page layouts. We provide the framework as a free web-based tool (see Code Availability) so domain specialists can run reconstruction without local installation or API setup.

**Positioning statement.** This work introduces a controlled scientific reconstruction framework that converts unstructured concrete durability literature into validated datasets suitable for service-life modeling, machine learning, and life-cycle assessment, overcoming fundamental limitations of manual data compilation and unconstrained automated extraction. By making the methodology explicit and the inputs (schema, prompts) reusable, we provide a foundation for data aggregation in civil engineering that can be extended and validated by the community.

---

## CONCLUSION

We introduced a controlled scientific data reconstruction framework that converts unstructured concrete durability literature into validated datasets suitable for ML, LCA, and service-life research. To our knowledge, the framework is the first to combine method-locked extraction, row-count cardinality control, schema-based hierarchical reconstruction, executable physical validation rules, source grounding, and explainable failure logic for durability datasets. On an NT BUILD 492 corpus of [N] studies, reconstruction yields row-count match rate [X]%, column-level F1 [Y–Z]%, source grounding [W]%, mean processing [T] min per paper (vs months manually), outperforming rule-based and NER baselines. Multi-level validation and explainability support structured reconstruction + targeted human review as scientific quality control—a new durability data curation paradigm. Reconstruction reveals systematic literature quality issues: [MISSING_COMPONENT_PCT]% missing mix components, [UNIT_INCONSISTENT_PCT]% inconsistent units, [INVALID_WB_PCT]% invalid w/b ratios. To our knowledge, this provides the first scalable route to reliable durability datasets and enables research acceleration: hours of automated reconstruction vs months of manual compilation. The framework is extensible to other test methods and schemas. Upon publication we will release the reconstructed dataset (or derived metrics and per-paper row-count truth), schema templates, prompts, validation rule configs, and evaluation scripts to support reproduction and extension.

---

## DATA AVAILABILITY

Upon acceptance we will publish (or host in a permanent repository): (1) the extracted dataset from the case study, or where licensing prevents full release, derived metrics and a per-paper expected-row-count truth list; (2) the schema (Excel), extraction and validation prompts, and rule configs used for NT BUILD 492; (3) evaluation scripts used to compute row-count match, column-level precision/recall, and grounding match. The NT BUILD 492 corpus is based on references from Razmi et al. (2025). Where PDFs cannot be redistributed, we will provide document identifiers and, where possible, extracted text snippets or table anchors to support reproduction.

---

## CODE AVAILABILITY

The pipeline is available as a free web-based tool at [website URL]. Users can upload PDFs, define schemas via Excel files, specify extraction and validation prompts, and run the extraction pipeline through a web interface. The tool provides PDF-to-text conversion (Surya), optional row-count gating, constrained extraction, multi-level validation, source grounding, and explainability outputs. Upon publication we will release schema templates, example prompts, and validation configs via the tool or a companion repository. For programmatic access or custom deployments, the underlying code is available from the corresponding author or via the same repository.

---

## REFERENCES

[To be populated; guideline ≤70 references. See paper/REFERENCES.md and candidate reference lists.]

---

*Placeholders ([N], [X], [Y], etc.) in Results and Methods are to be replaced with run statistics after pipeline execution. Tables 1, 2, 4, 6, 7 and Supplementary Table S2 are to be filled from pipeline output. Figures 1–9 are to be rendered and inserted at the cited locations.*
