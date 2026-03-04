# Project Files Guide – CretExtract (minimal_modular)

This document explains **what each file and folder does** in the PDF extraction pipeline. Use it to navigate the codebase and to describe the methodology in the paper.

---

## 1. Folder structure at a glance

```
minimal_modular/
├── extract.py              ← Main entry point (CLI)
├── server.py               ← API server (used by frontend; out of paper scope)
├── schema_inference.py     ← Excel → schema (field names, descriptions)
├── pdf_converter.py        ← PDF → text (Surya OCR)
├── prompt_builder.py       ← Builds extraction prompts (initial + constrained)
├── llm_client.py           ← Calls LLM APIs (Gemini, OpenAI, etc.)
├── row_counter.py          ← Optional: pre-extraction row-count phase
├── retry_orchestrator.py   ← Extraction with validation feedback and retries
├── response_parser.py      ← Parses LLM JSON response
├── normalizer.py           ← Normalizes and aligns entries to schema
├── generate_validation_config.py  ← Natural language → validation rules (LLM)
├── validation_feedback.py ← Builds feedback prompt when validation fails
├── validate.py             ← Standalone validation CLI (on existing data)
├── cache_utils.py          ← Caching (OCR, LLM, schema)
├── csv_utils.py            ← CSV read/write helpers
├── config.py               ← API keys, provider, model settings
├── config.example.py       ← Example config (no secrets)
├── api_logger.py           ← Logging for API/server use
├── models.py               ← DB models (for server; out of paper scope)
├── database.py             ← DB access (for server; out of paper scope)
├── validation/             ← Validation package (rules, grounding, reports)
│   ├── configs/            ← Pre-built validation configs (e.g. nt_build_492.json)
│   └── *.py                ← Rule engine, grounding, metrics, AI report, etc.
├── paper/                  ← Paper layout, references, Nature guidelines
├── docs/                   ← User guides, architecture, API docs
├── cache/                  ← Runtime caches (surya, gpt, schema)
├── exports/                ← Per-run outputs (when run via server)
└── ipc/                    ← Per-run instructions/logs (when run via server)
```

---

## 2. Core pipeline (paper-relevant)

### 2.1 `extract.py`
- **Role:** Main CLI entry point. Orchestrates the full run.
- **What it does:** Parses arguments (--pdfs, --excel, --instructions, --validation-config, etc.); loads schema; optionally generates validation config from --validation-text; discovers PDFs; for each PDF: converts to text, optionally runs row counting, builds prompt, calls LLM via retry_orchestrator, parses and normalizes, appends to global data; writes global_data.json/csv; runs validation post-processing (rule engine + enhanced validation); writes validated_data, validation reports, progress.
- **Paper:** Described as “overall pipeline” / “orchestrator” in Methods.

### 2.2 `schema_inference.py`
- **Role:** Defines the **output schema** from the Excel file.
- **What it does:** Reads the first row of the Excel file (column headers). Optionally calls an LLM with domain context (concrete durability, NT BUILD 492) to produce **canonical field names** and short **descriptions** for each column. Fallback: deterministic canonicalization without LLM. Result is cached. Output: schema dict (title, fields with name/type/description, fieldMapping).
- **Paper:** “Schema definition” subsection: Excel headers + optional instructions → canonical fields and descriptions.

### 2.3 `pdf_converter.py`
- **Role:** Converts PDFs to plain text for the LLM.
- **What it does:** Uses Surya OCR via the Datalab API. Reads from cache if enabled; writes to cache after conversion. Returns a single text string per PDF.
- **Paper:** “Document processing” subsection: PDF → text via Surya OCR; caching for reproducibility and cost.

### 2.4 `prompt_builder.py`
- **Role:** Builds the **extraction prompts** sent to the LLM.
- **What it does:** Defines `SYSTEM_PROMPT` (expert in concrete research; extract if suitable; return JSON only) and `CONSTRAINED_SYSTEM_PROMPT` (extract exactly N rows; use “Missing” when not found). `synthesize_extraction_prompt`: schema + instructions + source text → user prompt for “open” extraction. `synthesize_constrained_extraction_prompt`: same plus row-count constraint (and optional row descriptions, chunk index/total) for constrained extraction.
- **Paper:** “Prompt design and extraction”: initial vs constrained prompts; schema and instructions in the user prompt.

### 2.5 `llm_client.py`
- **Role:** Single interface to call different LLM providers.
- **What it does:** Supports OpenAI, Gemini, Anthropic, DeepSeek. Model chosen via config or env (e.g. LLM_PROVIDER, GEMINI_MODEL). Builds request (system + user message), calls provider API, returns response in a unified format. Uses cache_utils for caching. Handles truncation detection (for fallback to another model).
- **Paper:** “Prompt design and extraction” / “Techniques”: multi-provider LLM; caching.

### 2.6 `row_counter.py`
- **Role:** **Optional** pre-extraction phase: decide how many rows to extract (or reject the document).
- **What it does:** One LLM call with the PDF text and extraction instructions. Asks for multiple “candidates” (each with a row count and short logic). Same LLM picks the best candidate. Output: winner count (and optional row descriptions), or “rejected” with a reason. Used only when --enable-row-counting is set. Feeds into constrained extraction (exact N rows) or skips the PDF if rejected.
- **Paper:** “Prompt design and extraction”: optional row-count phase; reject or constrain extraction.

### 2.7 `retry_orchestrator.py`
- **Role:** Runs extraction with optional **validation feedback** and retries.
- **What it does:** Calls the LLM with the current prompt; parses response; normalizes entries; if a validation config is provided and max_retries > 0, runs the rule engine on the extracted dataframe. If validation fails, calls validation_feedback to build a feedback prompt and retries with that prompt. Returns ExtractionResult (entries, status, validation_summary, quality_flags). Handles truncation by optionally calling a fallback LLM.
- **Paper:** “Prompt design and extraction”: retry with validation feedback; quality flags.

### 2.8 `response_parser.py`
- **Role:** Turns the LLM’s text response into structured data.
- **What it does:** Extracts JSON from the reply (handles markdown code blocks). Parses JSON array of objects. Can detect “early rejection” (e.g. “no suitable data”) and return status + reason. Used together with parse_extraction_response for the retry flow.
- **Paper:** “Prompt design and extraction”: parse LLM response; normalization and alignment to schema.

### 2.9 `normalizer.py`
- **Role:** Cleans and aligns extracted rows to the schema.
- **What it does:** Takes raw parsed entries and schema field list; aligns keys to schema (e.g. fuzzy match); normalizes values; prunes empty rows; adds __source (filename). Ensures every row has the same set of columns as the schema.
- **Paper:** “Prompt design and extraction”: normalization and alignment to schema.

### 2.10 `generate_validation_config.py`
- **Role:** Turns **natural-language validation requirements** into an executable validation config.
- **What it does:** User provides a text description (e.g. “Water must be positive”, “w/b between 0.3 and 0.8”). LLM is called with the schema columns and a fixed format; it returns a JSON config with rules (rule_id, name, severity, python_expression, etc.). Then: column name sanitization, expression syntax validation, auto-repair, optional per-rule LLM fix. Saves validation_config.json. “Zero tolerance”: only valid expressions are kept.
- **Paper:** “Validation”: natural-language requirements → LLM-generated rules → syntax validation and auto-repair.

### 2.11 `validation_feedback.py`
- **Role:** Builds the **retry prompt** when extraction fails validation.
- **What it does:** Takes validation report (which rules failed, which rows). Produces a short summary (e.g. “Rule R_01 failed on 3 rows”) and a prompt addition so the LLM can correct the extraction on retry.
- **Paper:** “Prompt design and extraction”: validation feedback for retries.

### 2.12 `validate.py`
- **Role:** Standalone CLI to run **validation only** on an existing dataset.
- **What it does:** Loads global_data.json (or similar), loads a validation config, runs the rule engine and (optionally) enhanced validation, writes validation reports and validated_data. Used when you already have extracted data and want to re-validate or try another config.
- **Paper:** Optional; can be mentioned as “validation can be re-run on existing extractions”.

---

## 3. Validation package (`validation/`)

### 3.1 Core rule execution
- **`rule_types.py`** – Data structures: RuleSeverity, RuleScope, RuleDefinition, ValidationConfig, ValidationReport, ValidationResult.
- **`rule_engine.py`** – Loads validation config; runs each rule (expression-based or function-based) on the dataframe; aggregates pass/fail per row and per rule; produces ValidationReport (summary, row_results, paper_results).
- **`generic_evaluator.py`** – Safely evaluates Python expressions (e.g. `pd.to_numeric(df['col'], errors='coerce') > 0`) on the dataframe; used by the rule engine.
- **`function_wrappers.py`** – Helpers so that rule_library functions match the interface expected by the rule engine.
- **`rule_library.py`** – Predefined validation functions (e.g. physics rules for NT BUILD 492: binder total, aggregate consistency, w/b range, Dnssm range). Used by configs that reference function names instead of raw expressions.
- **`column_alignment.py`** – Matches column names in the validation config to columns in the data (exact, fuzzy, optional LLM fallback). Ensures rules run on the right columns even if names differ slightly.
- **`validation_utils.py`** – Load/save validation config; format summary text; merge validation flags into the dataframe; create composite flags (e.g. row_accept_candidate); filter accepted rows.

### 3.2 Enhanced validation (post-extraction)
- **`enhanced_validation.py`** – **Orchestrator** for all “extra” validation steps after the rule engine: source grounding, row-count validation, column metrics, error classification, AI report, objective assessment, cell scoring. Writes reports to the validation/ subfolder. Returns EnhancedValidationReport (scores, counts).
- **`source_grounding.py`** – For (a subset of) extracted cells: checks whether the value appears in the source PDF text. Uses unified_space (word positions) and hallucination_detection. Produces grounding score and per-cell “found / not found”.
- **`unified_space.py`** – Builds a coordinate space of words from PDFs (e.g. for grounding and spatial checks).
- **`hallucination_detection.py`** – Estimates likelihood that a value is “hallucinated” (not grounded in source); used in grounding and reporting.
- **`row_count_validator.py`** – Compares expected vs actual row counts per source; reports mismatches.
- **`column_metrics.py`** – Coverage, outlier rates, etc. per column.
- **`error_classifier.py`** – Classifies validation failures into error types (e.g. range, missing, format).
- **`ai_report_generator.py`** – Uses an LLM to produce a short narrative “AI validation report” and a quality score from the validation outputs.
- **`objective_assessment.py`** – Generates an objective assessment (grade, narrative) from the validation results.
- **`cell_scoring.py`** – Cell-level scores; can be aggregated for table/row quality.
- **`paper_metrics.py`** – Per-paper (per-source) metrics.
- **`constraint_learning.py`** – Optional / experimental (constraint learning from data).
- **`full_validation.py`** – Wraps rule engine + enhanced steps into one “full” pipeline (used when you want a single entry point for all validation).

### 3.3 Configs
- **`validation/configs/nt_build_492.json`** – Pre-built validation config for NT BUILD 492 chloride migration (physics, schema, statistical rules). Used for the case study in the paper.
- **`validation/configs/auto_from_text.json`**, **`_auto_gen.json`** – Examples or auto-generated configs (e.g. from --validation-text).

**Paper:** “Validation” subsection: rule-based validation (rule_engine, rule_library, column_alignment, validation_utils); enhanced validation (source_grounding, row_count_validator, column_metrics, error_classifier, ai_report_generator, objective_assessment, cell_scoring); configs (e.g. nt_build_492.json).

---

## 4. Utilities and config

- **`cache_utils.py`** – Get/set caches for: Surya (PDF text), GPT (LLM responses), schema. Used by pdf_converter, llm_client, schema_inference. Supports cache-stats and clear-cache (via extract.py).
- **`csv_utils.py`** – Helpers to write CSV (e.g. global_data.csv, per-source CSVs) with consistent columns and __source.
- **`config.py`** – LLM provider, model names, API keys, timeouts, Datalab (Surya) API key. Read by llm_client, pdf_converter, etc.
- **`config.example.py`** – Template config without secrets; for setup only.
- **`api_logger.py`** – Initializes logging; used when extract is run from the server (e.g. execution ID, log files).

---

## 5. Server and app (out of paper scope)

- **`server.py`** – HTTP API server used by the frontend to start runs, get progress, list exports. Calls extract logic (e.g. subprocess or import). Not part of the “PDF extraction module” for the paper.
- **`models.py`** – Database models (runs, exports, etc.) for the server.
- **`database.py`** – Database connection and operations for the server.
- **`html2md.py`**, **`extract_html.py`** – HTML/Markdown or web content handling; not the main PDF pipeline described in the paper.

---

## 6. Tests, demos, and debugging

- **`test_*.py`** – Unit/integration tests (e.g. test_validation_functions, test_retry_system, test_llm_providers, test_e2e_api, test_filter_fix, test_validation_with_data, test_conversion_dummy).
- **`demo_*.py`** – Demo scripts (e.g. demo_column_alignment, demo_validation_postprocessing).
- **`debug_gemini.py`** – Debug script for Gemini API.
- **`poc_spatial_hallucination.py`** – Proof-of-concept for spatial/hallucination ideas.
- **`report_generator.py`** – Generates reports (e.g. from validation or runs); may be used by server or exports.
- **`missing_utils.py`** – Small utilities used elsewhere.

You can mention “extensive unit and integration tests” in the paper if useful; no need to list each file.

---

## 7. Other folders and files

- **`paper/`** – Paper-related documents: MANUSCRIPT_LAYOUT.md, NATURE_LAYOUT.md, PAPER_STRUCTURE_INSPIRED.md, REFERENCES.md. For writing the manuscript and references.
- **`docs/`** – User guides, architecture, API docs (USER_GUIDE, ARCHITECTURE, DATA_FLOW_COMPLETE, etc.). Support documentation, not the pipeline code.
- **`cache/`** – Runtime cache storage (surya/, gpt/, schema/). Created and used during runs; can be cleared with --clear-cache.
- **`exports/`** – Outputs when runs are started via the server (one folder per run ID: global_data.json/csv, sources/, validation/, progress.json, etc.).
- **`ipc/`** – Per-run working files (instructions, stdout/extraction logs) when run via the server.
- **`README.md`** – Main user-facing documentation (overview, CLI, workflow, validation, caching).
- **`PAPER_PLAN.md`** – High-level paper plan, file inventory, and questions.
- **`VALIDATION_FRAMEWORK_SUMMARY.md`**, **`QUICKSTART_VALIDATION.md`**, **`COMMAND_LINE_USAGE.md`**, **`MULTI_PROVIDER.md`**, **`ARCHITECTURE.md`** – Extra docs for validation, CLI, providers, and architecture.

---

## 8. Data flow (for the paper figure)

```
Excel (schema) + instructions (+ validation text)
         ↓
schema_inference.py  →  schema (fields, descriptions)
         ↓
PDF folder  →  pdf_converter.py (Surya)  →  text per PDF
         ↓
[Optional] row_counter.py  →  reject or N rows
         ↓
prompt_builder.py  +  llm_client.py  (via retry_orchestrator.py)
         ↓
response_parser.py  →  normalizer.py  →  rows aligned to schema
         ↓
global_data.json / global_data.csv
         ↓
generate_validation_config.py (if from text)  +  validation/ (rule_engine + enhanced_validation)
         ↓
validated_data.json / validated_data.csv  +  validation reports
```

---

## 9. Quick reference: “Where is X?”

| What | Where |
|------|--------|
| Main pipeline entry | `extract.py` |
| Schema from Excel | `schema_inference.py` |
| PDF → text | `pdf_converter.py` |
| Extraction prompts | `prompt_builder.py` |
| LLM calls | `llm_client.py` |
| Row-count phase | `row_counter.py` |
| Retry + validation feedback | `retry_orchestrator.py`, `validation_feedback.py` |
| Parse LLM output | `response_parser.py` |
| Normalize rows | `normalizer.py` |
| Validation from natural language | `generate_validation_config.py` |
| Run validation rules | `validation/rule_engine.py`, `rule_library.py`, `generic_evaluator.py` |
| Column alignment for rules | `validation/column_alignment.py` |
| Source grounding | `validation/source_grounding.py` |
| All enhanced validation steps | `validation/enhanced_validation.py` |
| NT BUILD 492 rules | `validation/configs/nt_build_492.json` |
| Caching | `cache_utils.py` |
| Config (API keys, provider) | `config.py` |
| Standalone validation CLI | `validate.py` |

---

*Use this guide to navigate the project and to describe “Implementation” or “Methods” in the paper.*
