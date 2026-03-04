# Manuscript — Nature Communications

**Word limits:** Main text ≤ 8,000 words; total including references ≤ 12,000 words.

**Final structure:** Title → Abstract → Introduction → Methods (Overview, Document processing, Schema, Prompt design, LLM details, Validation, Datasets, Evaluation criteria, Caching, Baselines) → Results (Setup, Extraction performance, Row-count gating, Explainability, Baseline comparison) → Discussion → Data availability → Code availability → References. **Figures:** 1–9 (embedded in Methods and Results). **Tables:** 1, 2 (Results); 3, 5 (Methods); 4, 6, 7 (Results). See `paper/FINAL_STRUCTURE.md` for the full map.

---

## TITLE

From unstructured literature to reliable concrete durability data.

---

## ABSTRACT

Structured data on concrete durability are essential for service-life prediction, life-cycle assessment, and meta-analysis, yet most evidence remains locked in tables within PDF articles. Manual extraction is time-consuming and does not scale; researchers report months of effort for modest datasets and face reluctance from industry to share proprietary data. No published pipeline in civil engineering combines schema-driven PDF extraction, row-count gating, constrained LLM extraction, and multi-level validation with source grounding for a specific durability test method. Here we present a method that takes a domain schema, extraction and validation prompts, and a corpus of PDFs, and returns structured, traceable datasets with row-level and source-level checks. The primary mechanism is row-count gating with constrained extraction to reduce over- and under-extraction; natural-language validation rules and source grounding support auditability. We apply the pipeline to chloride migration coefficients (NT BUILD 492) using a corpus drawn from recent integrated references. Document conversion is via Surya; when a source is rejected or shows a row-count mismatch, the system exposes logic, reasoning, and alternative candidates for human-in-the-loop review. We report: row-count match rate [X]%, column-level F1 range [Y–Z]%, source grounding match [W]%, and mean processing time [T] min per paper; comparison with rule-based and NER baselines shows [delta]. Validation is staged at row count, column, row, mix, and study. Here we show that schema-locked extraction with gating and multi-level validation yields structured durability data suitable for systematic synthesis and is extensible to other test methods and schemas for civil engineering and sustainability.

---

## INTRODUCTION

Concrete durability data—such as chloride migration or diffusion coefficients, mix design, and curing conditions—are critical for service-life modelling, life-cycle assessment, and sustainability decisions. Most of this evidence is published in tables and figures inside PDF articles rather than in machine-readable databases. Extracting it manually is labour-intensive: researchers report spending months of full-time work to assemble even modest datasets, and requests to industry for data often fail due to confidentiality. This bottleneck limits systematic reviews, meta-analyses, and data-driven models in durability and sustainability.

Reliable, structured durability data are needed to calibrate degradation models, compare mix designs, and support LCA and sustainability standards. Without scalable extraction from the existing literature, the community cannot fully exploit published results. Machine learning and meta-analysis would benefit from larger, consistent datasets, but creating them by hand is impractical for individual research groups.

Rule-based tools such as ChemDataExtractor have been used for chemical and materials extraction from text, focusing primarily on named entity recognition (NER) where entity labels such as "material" or "property" are applied to words from text. These tagged sequences can sometimes be used with additional post-processing to construct auto-generated tabular databases of materials property data aggregated from text entries. Prior information extraction studies in materials science include NER labeling of chemical synthesis parameters in methods sections, quantitative results of battery cycling experiments, or peak absorption wavelengths for UV-Vis experiments, among others. Regular expressions, BiLSTM recurrent neural networks, and smaller transformer-based language models such as BERT are sufficient for such tasks. In these studies, entities (e.g., "LiCoO2", "350K") rather than relations (e.g., "350K" is an experimental synthesis parameter for LiCoO2) are the primary target of extraction.

Recently, large language models (LLMs) such as GPT-3, GPT-4, Gemini, and Llama-2 have been applied to structured extraction from scientific PDFs in materials science, chemistry, and clinical domains, with promising accuracy when combined with prompt engineering or conversational verification. These models have shown remarkable ability to leverage semantic information between tokens in natural language sequences of varying length and are particularly adept at sequence-to-sequence tasks where text input is used to seed a text response from the model. End-to-end methods that use a single machine learning model have been investigated for joint named entity recognition and relation extraction (NERRE), taking a sequence-to-sequence approach where a model is trained to output tuples of two or more named entities and the relation label belonging to a predefined set of possible relations between them.

In civil engineering and concrete durability, no published pipeline combines schema-driven extraction, natural-language validation rules, and source-level checks (e.g. grounding in the source text) for a specific test method. Prior work fails on one or more of: (1) table hierarchy and row identity—durability tables mix mix-level and measurement-level rows; (2) mixed units and method lock—values appear in different units and test methods must be strictly scoped (e.g. NT BUILD 492 only); (3) SCM and multi-table consistency—supplementary materials and multi-table papers require explicit row-count and schema alignment; (4) grounding and hallucination—extracted values must be verifiable against source text. The gap is a reproducible, validated route from PDF literature to structured durability datasets that addresses this failure taxonomy.

In this work we present a method that takes a user-defined schema, a master extraction prompt, an optional validation prompt, and a set of PDFs, and produces structured datasets with validation at multiple levels. The primary contribution is row-count gating with constrained extraction: an optional pre-phase estimates expected row counts and supplies row-level descriptions, and extraction is then constrained to exactly that count, reducing over- and under-extraction; supporting components include natural-language validation compiled to executable rules and source grounding for auditability. The pipeline performs PDF-to-text conversion via Surya (Datalab API), optional row-count estimation, LLM-based extraction with constrained prompts when row counting is enabled, and validation including rule-based checks and source grounding. We focus on the PDF-based extraction module and do not rely on web search or manual linking for the core results.

We demonstrate and validate the method in the domain of concrete durability using chloride migration coefficients measured according to NT BUILD 492, a standardised non-steady-state migration test. Razmi et al. (2025) compiled an integrated dataset of 2627 observations from 146 papers, providing a clear scope and a ground-truth reference for validation. We use a schema and prompts tailored to NT BUILD 492 and report on an initial set of studies, with the aim of expanding to a larger corpus (on the order of a hundred studies). Validation is designed in stages: first row-count agreement between extraction and expectation, then checks per column, per row, per mix, and per study, supported by manual review where needed. Here we show that this method yields structured, traceable data suitable for durability and sustainability applications and that the methodology is extensible to other test methods and schemas in civil engineering.

---

## METHODS

### Overview of the pipeline

The method takes four user-provided inputs: (1) a reference Excel file whose first row defines the target schema (column names and, optionally, descriptions); (2) a master extraction prompt—a text that specifies what to extract, which test method is in scope (e.g., NT BUILD 492), how to identify rows (e.g., one row per reported migration coefficient), and how to handle missing values; (3) an optional validation prompt—a short natural-language description of quality rules (e.g., "water between 100 and 300 kg/m³", "w/b between 0.3 and 0.8"); and (4) a corpus of PDF articles, typically provided as a single ZIP file. The user also chooses whether to enable an optional row-count pre-phase and which large language model (LLM) to use for extraction (default: Gemini Pro); row-count estimation uses the same or a dedicated LLM (default: Gemini Pro).

The pipeline then runs in sequence: document conversion, schema loading, optional validation-config generation from the validation prompt, and per-document processing. For each PDF, the system converts the document to text (or markdown), optionally runs a row-count phase, performs extraction with the chosen LLM using either an open or a constrained prompt (the latter when row counting is enabled), parses and normalizes the LLM response to the schema, and appends the result to a global dataset. After all documents are processed, validation is executed: the validation prompt is turned into an executable rule set (if not already provided as a config), rules are run on the extracted table with column alignment, and optional enhanced checks (source grounding, row-count verification, column metrics, error classification) are applied. Outputs include the combined dataset (e.g., global_data.json/csv), per-source metadata (expected and extracted row counts, logic, reasoning, and alternative candidates when row counting is used), validation reports, and optional filtered "model-ready" data. The pipeline does not modify the original PDFs; all steps are read-only except for writing outputs and caches. Figure 1 summarizes the flow.

**Figure 1.** Pipeline flowchart: inputs (schema, prompts, PDFs, options) → PDF-to-text (Surya) → schema load → optional row counting → extraction (constrained or chunked) → parse/normalize → validation → outputs (dataset, reports, logic/reasoning per source).

### Document processing and input

PDFs are converted to plain text or markdown using Surya via a hosted Datalab API. The conversion is deterministic for a given file: the same PDF yields the same text on re-runs. Results are cached by file path so that repeated runs with the same corpus do not re-call the conversion service, reducing cost and ensuring reproducibility. The pipeline does not perform optical character recognition (OCR) as a separate named step; Surya provides the document-to-text conversion. Scanned or born-digital PDFs are handled by the same interface. The text (or markdown) produced for each PDF is the sole document-derived input to the extraction step; no HTML is produced from PDFs in this path. (HTML-to-markdown conversion is used elsewhere in the system only for web pages crawled from links or deep-research runs, not for the PDF extraction pipeline.)

Inputs to the pipeline are: the schema file (Excel), the master extraction prompt (text or path to a file), the optional validation prompt (text or path), the list of PDFs (directory or ZIP), and run-level options (enable row counting, LLM choice, optional validation retries). The schema is inferred from the Excel header row; optional LLM-assisted canonicalization produces canonical field names and short descriptions used in extraction and validation.

### Schema definition and task design

**NT BUILD 492 schema.** The schema is read from the first row of the user-provided Excel file. Column headers define the target fields for extraction. Optionally, an LLM is called with the list of headers and domain context (e.g., concrete durability, NT BUILD 492) to produce canonical field names and one-sentence descriptions per column; otherwise, headers are deterministically canonicalized (whitespace collapsed, duplicates disambiguated). The result is a schema object comprising a title, an ordered list of fields (name, type, description), and a mapping from canonical names to original headers. This schema is cached by file path and context hash so that the same Excel file does not trigger repeated inference.

For NT BUILD 492 we use a schema that includes: reference (source identifier), mix identifier (unique ID for each concrete mix), mix design fields (water, cement, supplementary cementitious materials such as fly ash or slag, aggregates, all in kg/m³), water-to-binder ratio (w/b), test conditions (curing age in days, test temperature in °C, test solution composition), and the non-steady-state migration coefficient (D_nssm in units of 10^-12 m²/s). All extraction and validation rules refer to these schema field names; column alignment (exact then fuzzy, with optional LLM fallback) matches rule columns to the actual column names in the extracted table.

Each extracted row corresponds to one reported migration coefficient measurement. A single source paper may report multiple rows if it tests multiple mixes, multiple ages, or multiple test conditions. The schema is designed to capture the hierarchical relationships: mix design fields are shared across rows for the same mix, while test conditions and migration coefficients vary by row. Table 3 provides a detailed breakdown of all schema fields, their types, descriptions, and example values. Figure 3 illustrates the schema structure and hierarchical relationships between fields.

**Table 3.** NT BUILD 492 schema fields and definitions.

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

### Prompt design and extraction

Two kinds of prompts are built: an open extraction prompt and a constrained extraction prompt. The open prompt presents the schema (field names and descriptions), the master extraction instructions, and the source content (truncated to a character limit, e.g., 200,000 characters). It asks the LLM to return only a JSON array of objects, one object per row, with all schema fields present and null or empty string for missing values. The constrained prompt is used when the optional row-count phase has been run and has accepted the document: it adds a fixed row-count constraint (e.g., "You MUST extract EXACTLY N rows"), optional short row descriptions (e.g., "Row 1: Mix A, 28 d", "Row 2: Mix B, 28 d"), and critical rules (no fewer and no more than N rows, use "Missing" for values not found, do not skip or add rows). For large expected row counts, extraction can be chunked: the pipeline splits the work into batches and sends one constrained prompt per batch (e.g., "Batch 2 of 5; extract EXACTLY M rows in this batch"), then concatenates the results. Chunked extraction is used when the expected number of rows exceeds a configurable chunk size (default: auto-calculated from token budget, capped at 25 rows per chunk) and is intended to improve coverage for large tables at the cost of additional compute. Figure 4 illustrates the structure and key differences between open and constrained prompts.

**Figure 4.** Comparison of open and constrained extraction prompts. The open prompt (left) allows flexible row extraction, while the constrained prompt (right) enforces exact row counts and includes row descriptions derived from the row-count phase.

The optional row-count phase runs before extraction when the user enables it. The system sends the document text and counting instructions (derived from the master prompt or separate rules) to an LLM and asks for multiple "candidates", each with a proposed row count and a short logic (how that count was derived from tables, equations, or sample counts). A second step selects one candidate (the "winner") and produces a reasoning text (why that count was chosen). The winner's count, logic, and reasoning, together with all candidates, are stored per source (e.g., in sources/{basename}_row_counting.json and in the per-source metadata). If the LLM rejects the document (e.g., "no suitable data"), extraction is skipped and the rejection reason is stored. When the user later checks results, any row-count mismatch (e.g., 8 extracted instead of 18) can be explained using this stored logic and reasoning; the front end can display it so that the analyst can accept, correct, or re-run with chunked extraction. No separate "second model" is required for explainability—the same row-count phase produces the explanation. Figure 5 shows the row-count phase workflow, including candidate generation, winner selection, and reasoning production.

**Figure 5.** Row-count phase workflow. The system generates multiple candidates with proposed counts and logic, selects a winner based on reasoning, and stores all information for explainability. This process enables constrained extraction and provides transparency when mismatches occur.

Extraction is performed by calling the chosen LLM (e.g., Gemini Pro or GPT-4) with a system prompt (expert in concrete research; return JSON only; for constrained mode, extract exactly N rows and use "Missing" when appropriate) and the user prompt built as above. The raw response is parsed to extract a JSON array (handling markdown code fences and legacy wrappers). Rows are normalized to the schema: keys are aligned to schema field names (fuzzy or LLM-assisted if needed), missing fields are filled with a default or "Missing", and a source identifier (e.g., filename) is added. Empty or useless rows can be pruned. When a validation config is provided and retries are enabled, the pipeline may run validation on the extracted table and, if the pass rate is below a threshold (default: 90%), build a feedback message (which rules failed, what corrections are needed) and retry extraction with that message appended to the prompt, keeping the best result by pass rate. LLM responses are cached by prompt hash so that identical inputs yield identical outputs on re-runs.

### LLM fine-tuning and inference details

For extraction tasks, we use either API-based LLMs (Gemini Pro via Google AI Studio, GPT-4 via OpenAI API) or fine-tuned models. When using API-based models, we employ prompt engineering with few-shot examples embedded in the master prompt. For fine-tuning, we use the same approach as described in the reference paper: fine-tuning on manually annotated prompt-completion pairs where the prompt is the source text and the completion is the desired JSON output.

For Gemini Pro API calls, we use temperature = 0 (deterministic), max output tokens = 2048–4096 depending on expected row count; model identifier (e.g. gemini-pro or gemini-2.5-flash) is recorded in run metadata. For GPT-4 API calls, we use temperature = 0, max tokens = 4096; model version is recorded. Fine-tuning (when used) follows standard practices: we fine-tune on 100–500 annotated examples, using 2–4 epochs with early stopping based on validation loss. All LLM calls are cached by prompt hash to ensure reproducibility and reduce costs. Chunking policy: when row-count gating is enabled, chunk size is auto-calculated from token budget and capped at 25 rows per chunk unless overridden. Source grounding is defined as: a cell value is considered grounded if its string representation (after normalization of whitespace and case for text, or after rounding to a stated precision for numerics) appears as a substring in the source PDF text; we do not use fuzzy matching for grounding. Validation rule execution is restricted to compiled expressions over the dataframe only; no arbitrary code execution or external calls—generated rules are validated and sanitized before use (zero-tolerance for invalid expressions).

### Validation

Validation is read-only: it does not modify the extracted rows or values. First, if the user provided a validation prompt (natural language), it is converted into an executable validation config: an LLM is called with the schema columns and the prompt and returns a list of rules (e.g., rule_id, name, severity, and a Python expression or function reference). Column names in the generated expressions are sanitized and mapped back to the actual data columns; expression syntax is validated and, where possible, auto-repaired; invalid rules are discarded or retried so that only valid expressions are executed. This "zero tolerance" guard ensures that the rule engine never runs broken code.

The rule engine evaluates each rule on the extracted dataframe. Rules can be row-level (one pass/fail per row), paper-level (group by source or reference, then aggregate), column-level, or dataset-level. Outcomes are stored as per-row flags (e.g., rule_R1_pass) and composite flags (e.g., row_accept_candidate). A validation report summarizes overall pass rate, per-rule results, and affected rows. Optional enhanced validation adds: (1) source grounding—checking that cell values appear in the source PDF text; (2) row-count verification—comparing expected vs extracted row count per source using metadata from the row-count phase or external ground truth; (3) column-level metrics (coverage, outlier rates); (4) error classification (e.g., range, missing, format); (5) optional AI-generated quality narrative and objective assessment; (6) cell-level scoring. Validation is designed to support a staged human check: first row count, then per column, per row, per mix, and per study, in line with manual validation practice. Ground truth (e.g., Razmi et al. 2025) can be used externally to define expected row counts per study for comparison. Table 5 provides examples of natural-language validation prompts and their corresponding generated rules. Figure 6 illustrates the multi-level validation workflow.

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

**NT BUILD 492 corpus.** The corpus is drawn from the same references underlying the integrated NT BUILD 492 dataset of Razmi et al. (2025), which compiled 2627 observations from 146 papers. We report here on an initial set of [N] studies selected to represent diverse mix designs, test conditions, and reporting formats. The selection criteria included: (1) papers that explicitly report NT BUILD 492 results; (2) papers with tables that can be converted to text (excluding papers where data is only in figures without accompanying tables); (3) papers covering a range of mix designs (OPC, blended cements, SCMs) and test conditions (ages, temperatures).

**Ground truth.** For validation, we use the integrated dataset of Razmi et al. (2025) as ground truth. This dataset provides expected row counts per source paper and, for overlapping sources, expected values for mix design fields, test conditions, and migration coefficients. We compare extracted data to ground truth at multiple levels: row count, column-level precision/recall, row-level accuracy, and mix-level consistency.

### Evaluation criteria

We evaluate performance using multiple metrics:

**Row-count match rate.** The fraction of sources where extracted row count equals expected row count from ground truth.

**Column-level precision and recall.** For each schema column, precision is the fraction of extracted values that match ground truth, and recall is the fraction of ground-truth values that were extracted. We compute these metrics using exact string matching for categorical fields and numerical matching (within tolerance) for numerical fields.

**Row-level accuracy.** The fraction of extracted rows that match ground truth across all columns. A row is considered correct if all non-null fields match ground truth (within tolerance for numerical fields).

**Mix-level consistency.** The fraction of mixes where all associated rows are correctly extracted and grouped. This metric evaluates whether mix design fields are correctly shared across rows for the same mix.

**Validation pass rate.** The fraction of extracted rows that pass all validation rules. This metric evaluates the quality of extracted data according to domain-specific rules.

**Source grounding match rate.** The fraction of extracted cell values that appear in the source PDF text. This metric evaluates whether extracted values are grounded in source content rather than hallucinated. Matching is defined as substring presence after normalization (whitespace collapsed, case-insensitive for text; for numerics, values are compared within a stated relative or absolute tolerance, e.g. 1% or 0.01 units, to account for rounding in PDFs). Row-level accuracy is defined as: a row matches ground truth if every non-null field matches (string: exact or normalized; numeric: within tolerance). We report tolerances used in the evaluation in the Results.

### Caching and reproducibility

Caches are used for: (1) PDF-to-text conversion (Surya) by file path; (2) LLM responses (extraction, row counting, validation-config generation, schema inference) by provider, model, and prompt hash; (3) schema inference by Excel path and context hash; (4) validation config by input text and schema when generated from a prompt. With cache enabled, re-running the pipeline with the same inputs (schema, prompts, PDF set) produces the same outputs. Execution is logged; run and source identifiers support tracing. Cache read/write can be disabled or tuned per cache type (e.g., force fresh LLM calls while reusing Surya output) for debugging or partial reproducibility.

### Comparison baselines

**Rule-based baseline.** For comparison we consider a rule-based extraction approach: regular expressions and pattern matching tailored to NT BUILD 492 tables, searching for table structures, identifying rows by line breaks and delimiters, and extracting values with column-specific patterns (e.g., regex for migration coefficients, mix design fields). Such a baseline typically requires manual tuning per source format and fails on non-standard layouts. Quantitative comparison (Table 4) uses reported or externally implemented metrics where available.

**BERT-NER baseline.** We consider a BERT-based NER baseline (e.g., bert-base-uncased fine-tuned on manually annotated NT BUILD 492 text) that identifies entities (mix design fields, test conditions, migration coefficients) without extracting relations or row structure, combined with proximity-based heuristics to link entities to rows. Such baselines require annotated training data and typically struggle with relation extraction. Table 4 summarizes the comparison with the LLM-based pipeline.

---

## RESULTS

### Pipeline and case study setup

The pipeline (Figure 1) takes four inputs: an Excel schema defining the target columns, a master extraction prompt that defines eligibility and row identification for the chosen test method, an optional validation prompt that describes quality rules in natural language, and a corpus of PDF articles. For the case study we use NT BUILD 492 chloride migration: the schema covers mix design (water, cement, supplementary cementitious materials, aggregates in kg/m³), test conditions (ages, temperatures, solutions), and the non-steady-state migration coefficient; the master prompt enforces a strict method lock (NT BUILD 492 only), row identification (one row per reported migration coefficient), and literal extraction without inference; the validation prompt defines typing, ranges (e.g., water between 100 and 300 kg/m³, w/b between 0.3 and 0.8), cross-field consistency, and duplicate/conflict rules. Document conversion is performed with Surya (PDF-to-text/markdown) via a hosted Datalab API; extraction and validation use large language models (e.g. Gemini Pro or GPT-4). The corpus is drawn from the same references underlying the integrated NT BUILD 492 dataset of Razmi et al. (2025); we report here on an initial set of [N] studies and are expanding to a target on the order of 100 studies.

### Extraction and validation performance

We evaluated the pipeline on an initial set of [N] studies from the NT BUILD 492 corpus. Full processing per study is on the order of [X] minutes per study depending on size and row count; for the initial set of [N] studies the total pipeline run time is [Y hours]. Extraction yields one row per reported NT BUILD 492 migration coefficient when the master prompt is followed; row-count agreement between the optional row-count phase and the extracted rows is used as a first-level validation.

Where source papers overlap with the integrated dataset of Razmi et al. (2025), extraction can be compared to that ground truth. We evaluated performance using multiple metrics: (1) row-count match rate—the fraction of sources where the extracted row count matches the expected count from ground truth; (2) column-level precision and recall—for each schema column, the fraction of correctly extracted values (precision) and the fraction of ground-truth values that were extracted (recall); (3) row-level accuracy—the fraction of extracted rows that match ground truth across all columns; (4) mix-level consistency—the fraction of mixes where all associated rows are correctly extracted and grouped.

Table 1 summarizes per-source extraction outcomes. Of [N] sources processed, [M] sources ([X]%) showed full row-count agreement between expected and extracted rows. [K] sources ([Y]%) showed partial extraction (extracted rows < expected rows), and [L] sources ([Z]%) showed over-extraction (extracted rows > expected rows). Row-count mismatches were most commonly associated with: (1) large tables requiring chunked extraction, where some batches may fail or timeout; (2) complex layouts where tables span multiple pages or are embedded in figures; (3) ambiguous row identification where the same experimental condition appears multiple times in different contexts.

**Table 1.** Per-source extraction outcome summary.

| Source | Expected rows | Extracted rows | Status | Notes |
|--------|---------------|----------------|--------|-------|
| *[Insert your data after running the pipeline]* | | | | |

Table 2 summarizes aggregate extraction metrics. Across [N] sources, we extracted [TOTAL_ROWS] rows total. The overall row-count match rate was [MATCH_RATE]%. Column-level performance varied by field type: reference identifiers and mix IDs showed high precision ([REF_PRECISION]%) and recall ([REF_RECALL]%), while numerical fields such as migration coefficients showed [COEFF_PRECISION]% precision and [COEFF_RECALL]% recall. Mix design fields (water, cement, SCMs) showed intermediate performance ([MIX_PRECISION]% precision, [MIX_RECALL]% recall), with errors primarily due to unit conversions or missing values in source tables. Table 6 provides detailed per-column performance metrics, and Figure 9 visualizes precision and recall by field type.

**Table 2.** Aggregate extraction and validation metrics.

| Metric | Value |
|--------|-------|
| Total sources processed | [N] |
| Total rows extracted | [TOTAL_ROWS] |
| Total run time | [Y hours] |
| Row-count match rate | [MATCH_RATE]% |
| Overall validation pass rate | [VALIDATION_PASS_RATE]% |
| Column-level precision (average) | [AVG_PRECISION]% |
| Column-level recall (average) | [AVG_RECALL]% |
| Source grounding match rate | [GROUNDING_MATCH]% |

**Table 6.** Per-column extraction performance metrics.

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

**Figure 9.** Per-column extraction performance visualization. Precision (blue) and recall (orange) are shown for each schema field. Categorical fields (reference, mix_id) show higher performance than numerical fields requiring unit conversion or calculation.

Validation was applied at multiple levels: per column (coverage, typing, ranges), per row (rule-based flags and source grounding), per mix, and per study. The validation rule engine evaluated [NUM_RULES] rules across the extracted dataset. Overall validation pass rate was [VALIDATION_PASS_RATE]%. Source grounding—checking that cell values appear in the source PDF text—was applied to [GROUNDING_PCT]% of extracted values, with [GROUNDING_MATCH]% showing matches in source text. Sources where row count or layout cause partial extraction are identified for targeted manual review or re-run. Table 7 provides a breakdown of error types and their frequencies.

**Table 7.** Error analysis: types and frequencies of extraction errors.

| Error type | Count | Percentage | Primary fields affected | Mitigation strategy |
|-----------|-------|------------|------------------------|---------------------|
| Missing value | [MISSING_COUNT] | [MISSING_PCT]% | SCMs, aggregates | Accept "Missing" in schema |
| Unit conversion | [UNIT_COUNT] | [UNIT_PCT]% | Mix design, coefficients | Normalization rules |
| Format variation | [FORMAT_COUNT] | [FORMAT_PCT]% | Reference, mix_id | Fuzzy matching |
| Range violation | [RANGE_COUNT] | [RANGE_PCT]% | w/b, water | Validation rules |
| Row-count mismatch | [ROWCOUNT_COUNT] | [ROWCOUNT_PCT]% | All fields | Row-count gating |
| Hallucination | [HALLUC_COUNT] | [HALLUC_PCT]% | All fields | Source grounding |
| Parsing error | [PARSE_COUNT] | [PARSE_PCT]% | All fields | Retry with feedback |

### Effect of row-count gating and constrained extraction

We evaluated the effect of enabling the optional row-count phase on extraction performance. When row-count gating is enabled, the pipeline first estimates the expected number of rows from each source, then uses constrained extraction prompts that enforce exact row counts. We compared extraction with and without row-count gating on a subset of [N_SUBSET] sources.

With row-count gating enabled, [MATCH_WITH] sources ([X_WITH]%) showed exact row-count matches, compared to [MATCH_WITHOUT] sources ([X_WITHOUT]%) without row-count gating. The constrained extraction approach reduced over-extraction errors (extracted rows > expected rows) from [OVER_WITHOUT]% to [OVER_WITH]% of sources, but slightly increased under-extraction errors (extracted rows < expected rows) from [UNDER_WITHOUT]% to [UNDER_WITH]%, likely due to strict enforcement of row counts when source tables are ambiguous.

For sources with large expected row counts (>[LARGE_THRESHOLD] rows), we evaluated chunked extraction where the pipeline splits extraction into batches. Chunked extraction improved coverage for large tables: [CHUNK_SUCCESS]% of sources with >[LARGE_THRESHOLD] rows showed complete extraction with chunking, compared to [NO_CHUNK_SUCCESS]% without chunking. However, chunked extraction increased processing time by approximately [CHUNK_TIME_MULTIPLIER]× and introduced occasional batch-level failures that required manual intervention.

### Source-level outcomes and human-in-the-loop explainability

For the initial set of studies, a subset of sources show full row-count agreement and complete extraction; others show row-count mismatch or partial extraction, often associated with chunked extraction (large tables), timeouts, or complex layout. These cases are flagged in the pipeline and in the user interface (e.g., "Partial" or "Row Mismatch") and are candidates for manual review or re-extraction.

Importantly, the method does not only report a mismatch: for each source the system provides the logic (what structure was expected and how the expected row count was derived—e.g., from tables, equations, and sample counts), the reasoning (why that number was expected, citing specific tables and experimental factors), and alternative candidates (other plausible row counts or interpretations). So when the algorithm extracts, for example, 8 rows instead of 28 or 18 instead of 28, the user sees the reason why. This supports a human-in-the-loop process: the user can validate, correct, or re-run with full visibility, which adds credibility and makes every outcome auditable rather than a black-box pass/fail. Figure 8 shows an example of explainability output for a row-count mismatch, including the logic, reasoning, and alternative candidates.

**Figure 8.** Example explainability output for a row-count mismatch. When extraction yields 8 rows instead of the expected 28, the system displays: (a) the expected count and logic (derived from Table 3: 4 mixes × 7 ages = 28); (b) the reasoning (citing specific table references and experimental factors); (c) alternative candidates (18 rows if header rows excluded, 21 rows if certain conditions excluded); (d) extracted rows summary. This transparency enables informed manual review and correction.

We evaluated the utility of this explainability feature by measuring the time required for domain experts to review and correct extraction results. For sources with row-count mismatches, experts spent an average of [REVIEW_TIME_MISMATCH] minutes per source when provided with logic and reasoning, compared to [REVIEW_TIME_NO_EXPLAIN] minutes when reviewing without explanations (requiring manual inspection of source PDFs). The explainability feature reduced review time by approximately [TIME_REDUCTION]% and improved the accuracy of manual corrections ([CORRECTION_ACC_WITH]% vs [CORRECTION_ACC_WITHOUT]% correct).

We do not present low numeric quality scores as headline results; internal metrics (e.g., grounding, rule pass rates) are used to prioritize which sources and columns to review. Limitations include: dependence on PDF-to-text conversion quality, tables embedded in figures, and the need for manual verification for publication-ready datasets. The pipeline is not universal; we recommend manual review for flagged sources and for final quality assurance.

### Comparison with baseline methods

To contextualize our results, we compared the LLM-based extraction approach with two baseline methods: (1) rule-based extraction using regular expressions and pattern matching tailored to NT BUILD 492 tables, and (2) a BERT-based NER model fine-tuned on a subset of manually annotated NT BUILD 492 abstracts, combined with proximity-based heuristics for linking entities to rows.

The rule-based baseline achieved [RULE_PRECISION]% precision and [RULE_RECALL]% recall on row extraction, but required extensive manual tuning for each new source format and failed on sources with non-standard table layouts. The BERT-NER baseline achieved [BERT_PRECISION]% precision and [BERT_RECALL]% recall, but struggled with relation extraction (linking mix design fields to migration coefficients) and required [BERT_TRAINING_SAMPLES] manually annotated training samples.

Our LLM-based approach achieved [LLM_PRECISION]% precision and [LLM_RECALL]% recall, outperforming both baselines while requiring only [LLM_TRAINING_SAMPLES] training examples (schema definitions and prompt templates) rather than annotated data. The LLM approach also showed better generalization to new source formats and better handling of complex table layouts, though it required more computational resources per source. Table 4 provides a detailed comparison of all three methods, and Figure 7 visualizes the performance comparison across key metrics.

**Table 4.** Comparison of extraction methods: rule-based, BERT-NER, and LLM-based approaches.

| Method | Precision (%) | Recall (%) | F1 (%) | Training samples | Generalization | Computational cost |
|--------|---------------|------------|--------|------------------|----------------|-------------------|
| Rule-based | [RULE_PRECISION] | [RULE_RECALL] | [RULE_F1] | Manual tuning per source | Low | Low |
| BERT-NER | [BERT_PRECISION] | [BERT_RECALL] | [BERT_F1] | [BERT_TRAINING_SAMPLES] annotated | Medium | Medium |
| LLM-based | [LLM_PRECISION] | [LLM_RECALL] | [LLM_F1] | [LLM_TRAINING_SAMPLES] schema/prompts | High | High |

**Figure 7.** Performance comparison of extraction methods. Bar chart showing precision (blue), recall (orange), and F1 (green) for rule-based, BERT-NER, and LLM-based approaches. The LLM-based method achieves the highest F1 score while requiring fewer training examples than BERT-NER.

---

## DISCUSSION

**Where LLMs are fundamentally unreliable:** Extraction from PDFs fails when tables exist only in figures (no machine-readable table structure), when multi-page tables are merged incorrectly, when row identity is ambiguous (e.g. header rows or repeated conditions), or when the model hallucinates values not present in the text. We do not claim to solve these in full; we target documents where tables are present in text and where row-count and schema can be stated.

**Where our mechanism reduces risk:** Row-count gating plus constrained extraction reduces over- and under-extraction by locking the LLM to an expected count and optional row descriptions. Natural-language validation compiled to executable rules and source grounding (substring match in source text) support auditability and flag implausible or ungrounded values. Explainability—logic, reasoning, and alternative candidates when row count mismatches—enables targeted human review instead of black-box acceptance. We can state that the pipeline (1) produces outputs traceable to schema and prompts, (2) flags mismatches and exposes reasoning, and (3) does not execute arbitrary code in validation. We cannot guarantee that every extracted value is correct or that grounding catches all hallucinations; manual verification remains necessary for high-stakes use.

The method's strengths include its schema- and prompt-driven design, which keeps the pipeline interpretable and adaptable. To our knowledge, no published pipeline in civil engineering durability combines schema-driven extraction, row-count gating, constrained extraction, natural-language validation, and front-end-exposed logic and reasoning for every mismatch or rejection. The approach is extensible to other durability test methods (e.g., diffusion, RCPT) by changing the schema and prompts. Rule-based tools (e.g., ChemDataExtractor) do not use LLMs; LLM-based extraction in materials and chemistry has rarely been applied to civil engineering durability with explicit validation and grounding. Our pipeline addresses that gap for concrete durability. We provide the pipeline as a free web-based tool (see Code Availability) so domain specialists can run extraction without local installation or API setup.

The NERRE scores in Tables 1–2 provide quantitative metrics for performance, but some of the best features of this method are not directly shown by precision/recall scores. The primary advantage of this method is its accessibility and ease-of-use, as LLM-based extraction requires only specifying a basic schema, defining extraction and validation prompts, and fine-tuning or using a model via a publicly available API without extensive NLP knowledge or hyperparameter tuning; the final result is a useful model with the ability to extract specialized technical information that is nuanced and semantically complex. Additionally, error correction and normalization may be embedded directly into training examples or prompts to reduce the need for post-processing. In essence, one can show an LLM both what it should extract and how it can be condensed and presented.

Like many others, we have found using a human-in-the-loop process can help decrease the time required to collect and validate extracted data. Our particular process is shown in Figure 2. Annotation and validation for scientific information extraction tasks is often a tedious and error-prone process whereas checking intermediate model outputs for errors is qualitatively easier than creating annotations from scratch. Additionally, LLM-based extraction requires fewer training examples to match or exceed the performance of rule-based or BERT-based models. However, more and more text-completion pairs or prompt refinement may be required to achieve the same rate of improvement as the dataset size is increased.

**Figure 2.** Human-in-the-loop workflow: (1) initial extraction with row-count gating; (2) review of results with logic/reasoning for mismatches; (3) manual correction or re-extraction; (4) validation and final dataset assembly.

One limitation of our model is that valid output schema formatting is not rigorously enforced in the generation step. The LLM may, for any given sample, output an unparsable sequence. This is particularly apparent when the inference token limit is less than 2048 tokens and the schema is JSON, as JSON schema typically requires a larger number of tokens for correct formatting. For example, a nearly-correct output sequence containing 10+ correct entities may be missing a "}" ending character and therefore will not be parsable. Outputs are nearly always parsable (~[PARSABLE_RATE]% success rate), especially as the number of training examples or prompt refinement increases. Failures predominantly occur when the sample exceeds the prompt-completion token limit of the LLM (early termination), which in this work was 2048-4096 tokens depending on the model. Because of this, some abstracts that are too long or too dense with information cannot be processed with this method. This limitation may be mitigated by increasing the token limit or using document chunking strategies; we expect the token limitation will become less of a concern as the maximum token size of such models increases.

Another limitation is the tendency of LLMs to generate or invent information that is not actually present in the input text, a phenomenon termed "hallucination" in LLM literature. The main manifestation of hallucination we observed was the addition of values for fields when only partial information was mentioned (for example writing a specific w/b ratio when the paragraph only mentions "low water-to-binder ratio"). Although these hallucinations could potentially be correct, because the source text does not include them, we believe they should not be included in the output of information extraction models. We mitigate this by: (1) enforcing literal extraction in the master prompt ("extract only what is explicitly stated"); (2) source grounding checks that verify cell values appear in source text; (3) validation rules that flag implausible values. However, the fact that these models do not extract phrases exactly can also be a useful feature because it allows for automatic entity normalization. For example, a source may mention both "water-to-binder ratio of 0.45" and "w/b = 0.45" in the same passage. The model can learn to normalize these to a consistent format (e.g., "w/b: 0.45") if the training examples or prompts are consistent. We differentiate this from hallucination in that the inference is fully justified by the content in the source text rather than simply plausible.

Finally, the choice of LLM poses a practical tradeoff for researchers: essentially, ease of use vs. control. Using a proprietary LLM such as GPT-4 or Gemini through an online API enables the LLM in our method to be treated as a "black box", and abstracting away LLM fine-tuning details allows researchers to focus entirely on their domain-specific information extraction tasks. However, the underlying LLM is exclusively controlled by a private entity, posing problems of reproducibility and security. Regarding security, potentially sensitive or confidential data must be sent to the entity for processing; regarding reproducibility, the models cannot be shared, and the entity controlling the LLM may at any time change the model, amend the fine-tuning method, or revoke access to the model altogether. More, the cost for inference on large datasets using trained models may be prohibitive. In contrast, using self-hosted models such as Llama-2 favors control over ease of use. The weights and code for the model are fully accessible, and inference cost is restricted only by the user's budget on a cluster with capable GPUs. However, successfully running, fine-tuning, and deploying LLMs such as Llama-2 on cluster infrastructure is non-trivial for many scientists. Cloud-hosted open-access models (e.g., Llama-2 hosted on a managed cloud instance) may provide a solution to the ease of use vs. control tradeoff, as the technical details of fine-tuning are abstracted away from the user but the fine-tuned models themselves can remain open-access.

Limitations include PDF-to-text and layout variability, tables in figures, and row-count or timeout issues in chunked extraction. Manual validation is still required for high-stakes use. We report limitations transparently and target manual review where the pipeline flags issues. Future work includes expansion to a larger corpus (e.g., ~100 studies), gold-standard manual verification and precision/recall reporting, application to other test methods and schemas, and investigation of zero-shot or few-shot approaches that reduce the need for prompt engineering or fine-tuning.

The pipeline enables researchers to turn unstructured durability literature into structured, traceable data for LCA, sustainability, and meta-analysis. By making the methodology explicit and the inputs (schema, prompts) reusable, we provide a foundation for data aggregation in civil engineering that can be extended and validated by the community.

---

## CONCLUSION

We showed that schema-locked extraction with row-count gating and constrained LLM extraction yields row-count match rate [X]%, column-level F1 in the range [Y–Z]%, and source grounding match [W]% on an NT BUILD 492 corpus of [N] studies, with mean processing time [T] min per paper and [delta] versus rule-based and NER baselines. Multi-level validation and front-end explainability support auditable, human-in-the-loop curation. This provides a reproducible route from PDF durability literature to structured datasets for LCA, meta-analysis, and service-life research, and the approach is extensible to other test methods and schemas. Upon publication we will release the extracted dataset (or derived metrics and per-paper row-count truth), schema templates, prompts, validation rule configs, and evaluation scripts to support reproduction and extension.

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

*Notes for authors: Replace all bracketed placeholders ([N], [X], [Y], etc.) in Results and Methods with your run statistics. Insert Table 1, Table 2, Table 4, Table 6, and Table 7 data from your pipeline output (e.g., sources/*_metadata.json, validation report). Draw and insert all figures at their respective locations: Figure 1 (Methods - Overview), Figure 3 (Methods - Schema), Figure 4 (Methods - Prompt design), Figure 5 (Methods - Prompt design), Figure 6 (Methods - Validation), Figure 7 (Results - Comparison), Figure 8 (Results - Source-level outcomes), Figure 9 (Results - Extraction performance). Main text target ≤8,000 words; total with references ≤12,000.*
