# Technologies in the Pipeline + Framing “10 Correct, 5 with Issues”

Two things: (1) how to present your 10/15 result honestly and still strongly, and (2) a full list of technologies (LLMs, APIs, algorithms, functions) for the paper and thesis.

---

## Part 1: Framing “10 Correct, 5 with Issues” (Including Row Count)

### Your situation (blunt is fine)

- **15 papers** were a **first batch**; you are **including more papers** as per NT BUILD 492. The paper reports on a corpus of **N** papers; **provide the final score when all papers for the case study are ready.**
- **Corpus size:** Each study takes on the order of **~15 min** for full processing; 142 studies ≈ **35 hours**. You may use a feasible subset or run the full set; report the score for that final N.

- **Impact (defensible):** **Quantify what you can:** pipeline time (e.g. N studies in ~X hours, ~15 min per study). **Avoid subjective human estimates** (e.g. "4–6 months") — reviewers can attack who, how many hours/week, what counts as "extraction." **Safer options:** (1) Lead with pipeline time only: "We process N studies in approximately X hours." (2) Conservative bound: "Even at 1 hour per study for manual extraction, 142 studies would require 142+ hours; the pipeline completes in ~35 hours." (3) Cite a source if you find one that reports person-time for manual extraction in a similar domain. (4) Soften: "The pipeline substantially reduces the time required compared to manual extraction" — no specific human number.
- In the initial batch: **10** with correct or near-correct extraction; **5** (or 7, depending on row-count mismatch count) with issues — e.g. **row count** (under/over extraction), and possibly layout, PDF conversion, or tables in figures.

### Why this is still publishable

- **Two-thirds success** on a first case study is a valid result; you are not claiming 100%.
- **Explicit limitations** (row count, layout, etc.) strengthen the paper: they show you ran a real evaluation and report what failed.
- **Row-count issues** are a known challenge (LLM must predict or match N); your pipeline already has optional row-count gating and constrained extraction — you can present the 5 as “remaining failure modes” and discuss causes.

### How to present it in the paper

1. **Results – numbers**
   - Frame as an expanding case study: e.g. “We apply the pipeline to a corpus of NT BUILD 492 migration references; we report here on an initial/expanded set of N papers.” (15 was a start; you are including more papers as per NT BUILD 492.)
   - Add one short table where useful: Paper/Source, Status (correct / partial / issues), Main issue (e.g. row count mismatch), Extracted vs expected rows. Do **not** headline low quality scores (e.g. 35/100); keep those as internal/targeting metrics.

2. **Results – limitations subsection**
   - Dedicate a short subsection to the five papers.
   - For **row count**: “In five sources, the extracted row count did not match the expected count (from row-count gating or manual expectation), leading to under-extraction or over-extraction. Causes include: tables split across pages, merged cells, or the LLM inferring a different notion of ‘row’ than the standard.”
   - If other issues apply: “Additional issues included tables present only in figures (figure content not extracted), complex layout, or ambiguous units.”
   - One sentence: “These cases illustrate that the pipeline is not universal; we recommend manual review or schema refinement for such sources.”

3. **Discussion**
   - “Our case study shows that the pipeline performs well on the majority of papers (10/15) when schema and prompts are aligned with the document structure; the remaining failures are largely attributable to row-count ambiguity, layout, or non-text elements (figures).”
   - Optional: “Future work could address row-count reliability via improved layout detection or human-in-the-loop confirmation of N.”

4. **Abstract**
   - One sentence only: e.g. “In a case study on 15 papers from 140 NT BUILD 492 references, 10 yielded correct or near-complete extraction; five showed issues related to row count or layout, which we discuss as limitations.”

**Bottom line:** Be explicit: “10 correct, 5 with issues (e.g. row count).” Report it in a table and a limitations subsection where useful. Frame the study as expanding (more papers, NT BUILD 492); do not headline low quality scores (e.g. 35/100)—use internal metrics only to describe the pipeline and target manual review.

---

## Part 2: Technologies Implemented in the Algorithm

Use this for the **Methods** section and for your thesis (e.g. “Technologies” or “Implementation” chapter).

---

### 2.1 External services and APIs

| Technology | Role | Where in code / config |
|------------|------|-------------------------|
| **Surya (PDF → text)** | PDF-to-text/markdown conversion via Datalab API (Surya; supports text extraction and OCR for scanned PDFs) | `pdf_converter.py`; accessed via **Datalab API** (`datalab_sdk.DatalabClient`) |
| **Datalab API** | Hosted service that provides Surya conversion | `config.py`: `DATALAB_API_KEY`; `pdf_converter.py`: `DatalabClient(api_key=...).convert(pdf_path)` |
| **OpenAI API** | LLM for extraction, schema inference, validation config generation, row counting (if configured) | `config.py`: `OPENAI_API_KEY`, `OPENAI_MODEL` (e.g. `gpt-4o`); `llm_client.py`: `call_openai_api` |
| **Google Gemini API** | LLM (default for extraction and row counting in your setup) | `config.py`: `GEMINI_API_KEY`, `GEMINI_MODEL` (e.g. `gemini-3-pro-preview`); `llm_client.py`: `call_gemini_api` |
| **Anthropic Claude API** | Optional alternative LLM | `config.py`: `ANTHROPIC_*`; `llm_client.py`: `call_anthropic_api` |
| **DeepSeek API** | Optional alternative LLM (OpenAI-compatible) | `config.py`: `DEEPSEEK_*`; `llm_client.py`: `call_deepseek_api` |

---

### 2.2 Large language models (LLMs) used

**Default (from `config.py`):**

- **Primary provider:** `LLM_PROVIDER` (default `"gemini"`).
- **Default models:**
  - **Extraction:** `GEMINI_MODEL` = `gemini-3-pro-preview` (or overridden by `EXTRACT_MODEL`).
  - **Row counting** (optional): same provider by default; model from `ROWCOUNT_MODEL` or provider default.
  - **Validation config generation:** `VALIDATION_LLM_PROVIDER` or `LLM_PROVIDER` (e.g. Gemini).

**Overridable via environment (see `extract.py`):**

- `EXTRACT_PROVIDER`, `EXTRACT_MODEL` — extraction step.
- `ROWCOUNT_PROVIDER`, `ROWCOUNT_MODEL` — row-count phase (if enabled).
- `TRUNCATION_FALLBACK_MODEL` — e.g. `gemini-2.5-flash` when the primary response is truncated.

**Models supported in `llm_client.MODEL_REGISTRY` (selection):**

- **OpenAI:** gpt-5.2, gpt-4o, gpt-4o-mini, gpt-4-turbo, gpt-4, gpt-3.5-turbo, o1, o1-mini, o3, o3-mini, o4-mini.
- **Google:** gemini-3-pro-preview, gemini-3-flash-preview, gemini-2.5-pro, gemini-2.5-flash, gemini-2.0-flash, gemini-1.5-pro, gemini-1.5-flash, gemini-pro.
- **Anthropic:** claude-opus-4-5, claude-sonnet-4-5, claude-sonnet-4, claude-haiku-3-5, claude-3-opus, claude-3-sonnet, claude-3-haiku, claude-3-5-sonnet, claude-3-5-haiku.
- **DeepSeek:** deepseek-chat, deepseek-reasoner, deepseek-coder.

So in the paper you can say: “We use large language models (e.g. Google Gemini 2.5/3 Pro or OpenAI GPT-4o) for schema inference, row-count gating (optional), extraction, and validation-rule generation; the exact model is configurable.”

---

### 2.3 Core algorithms and logic

| Algorithm / logic | What it does | Where |
|-------------------|--------------|--------|
| **Schema inference** | Maps Excel headers to canonical field names and descriptions; uses LLM with domain context or deterministic fallback | `schema_inference.py`: `infer_schema_from_excel` |
| **Row-count gating** | One LLM call proposes multiple row-count candidates; same LLM selects winner; optional reject or constrain extraction to N rows | `row_counter.py`: `run_row_counting_phase`, `build_row_counting_prompt`, `parse_row_counting_response` |
| **Chunked extraction** | Used **only when simple row counting indicates many rows** (not for small N). Splits into batches (~40 rows); each batch gets a constrained prompt. Sources where extracted count still does not match expected (UI: **Partial** / **Row Mismatch** — "orange bullets") act as a **feedback loop** for manual review or re-run. | `extract.py` (chunk loop); `row_counter.py`: `get_chunk_size_for_row_count` |
| **Constrained extraction** | Prompt enforces “exactly N rows”; optional row descriptions per chunk | `prompt_builder.py`: `synthesize_constrained_extraction_prompt` |
| **Retry with validation feedback** | After extraction, run rule engine; if failures and retries &gt; 0, build feedback prompt and call LLM again | `retry_orchestrator.py`: `extract_with_retries`; `validation_feedback.py`: `generate_validation_feedback`, `build_retry_prompt` |
| **Truncation fallback** | If LLM response is truncated (e.g. `finish_reason == length`), optionally call a fallback model (e.g. gemini-2.5-flash) | `llm_client.py`: `is_truncated`; `extract.py`: `_make_fallback_llm_call`; used inside `extract_with_retries` |
| **Validation from natural language** | User text → LLM generates validation config (rules with Python expressions) → syntax check, auto-repair, optional per-rule LLM fix | `generate_validation_config.py`: `generate_validation_config`, `auto_repair_expression`, `fix_single_rule_with_llm` |
| **Column alignment** | Match rule columns to dataframe columns: exact → fuzzy (e.g. SequenceMatcher, threshold 0.8) → optional LLM-based alignment | `validation/column_alignment.py`: `normalize_column_name`, `fuzzy_match_score`, `find_best_fuzzy_match`, `create_column_mapping` |
| **Rule execution** | Evaluate each rule (Python expression or registered function) on the dataframe; aggregate pass/fail per row and per rule | `validation/rule_engine.py`: `RuleEngine.validate`; `validation/generic_evaluator.py` (safe eval) |
| **Source grounding** | Check whether extracted cell values appear in the source PDF text; uses unified word space and optional hallucination scoring | `validation/source_grounding.py`: `run_source_grounding`; `validation/unified_space.py`; `validation/hallucination_detection.py` |
| **Composite acceptance** | Combine per-rule flags into a single “accept” decision per row (e.g. all errors must pass) | `validation/validation_utils.py`: `create_composite_flags`, `filter_accepted_rows` |

---

### 2.4 Key functions (by module)

**Pipeline entry and control**

- `extract.main` — CLI; orchestrates schema, PDF list, per-PDF conversion, row counting, extraction, validation, outputs.
- `extract.run_validation_postprocess` — Runs rule-based + enhanced validation after extraction.

**Schema and document**

- `schema_inference.infer_schema_from_excel` — Excel → schema (fields, descriptions, mapping).
- `pdf_converter.convert_pdf_to_text` — PDF → text via Surya (Datalab).

**Prompts and LLM**

- `prompt_builder.synthesize_extraction_prompt` — Builds user prompt for open-ended extraction.
- `prompt_builder.synthesize_constrained_extraction_prompt` — Builds user prompt for “exactly N rows” (and optional chunk/row descriptions).
- `llm_client.call_openai` — Single entry point for LLM calls (dispatches by provider/model; uses cache).

**Row counting (optional)**

- `row_counter.build_row_counting_prompt` — Prompt for multi-candidate row count.
- `row_counter.run_row_counting_phase` — Runs LLM, parses candidates, picks winner.
- `row_counter.get_chunk_size_for_row_count` — Chunk size for chunked extraction.

**Extraction and parsing**

- `retry_orchestrator.extract_with_retries` — LLM call + parse + normalize + optional validation + retry with feedback.
- `response_parser.parse_llm_response` — Extract text from LLM response.
- `response_parser.parse_extraction_response` — Parse JSON and detect early rejection.
- `response_parser.parse_json_from_text` — Robust JSON extraction from text (handles markdown).
- `normalizer.normalize_entries` — Align keys to schema, normalize values, prune empties; adds `__source`.

**Validation config (natural language → rules)**

- `generate_validation_config.generate_validation_config` — Main entry: LLM + validation layers.
- `generate_validation_config.sanitize_column_name` — Sanitize column names for expressions.
- `generate_validation_config.validate_expression_syntax` — Check Python expression syntax.
- `generate_validation_config.auto_repair_expression` / `auto_repair_all_expressions` — Fix common expression errors.
- `generate_validation_config.fix_single_rule_with_llm` — Per-rule LLM fix when expression fails.

**Validation execution**

- `validation.rule_engine.RuleEngine.validate` — Run all rules on dataframe; return report.
- `validation.validation_utils.load_validation_config` — Load JSON config into `ValidationConfig`.
- `validation.validation_utils.merge_validation_flags` — Add per-rule flags to dataframe.
- `validation.validation_utils.create_composite_flags` — Build composite accept/reject per row.
- `validation.generic_evaluator` — Safe evaluation of rule expressions (pandas).
- `validation.column_alignment.create_column_mapping` — Map config columns to data columns (exact/fuzzy/LLM).

**Validation – rule library (examples)**

- `validation.function_wrappers`: `validate_range`, `validate_positive`, `validate_non_negative`, `check_not_empty`, `validate_sum`, `validate_ratio`, `validate_comparison`, `validate_unique`.
- `validation.rule_library`: `detect_outliers_iqr`, `detect_outliers_zscore`, `validate_numeric_parseable`, `detect_duplicates`, `validate_completeness`, `validate_consistent_types`, `compute_completeness_score`, `compute_outlier_rate`.
- NT BUILD 492 config references functions such as `validate_dnssm_range`, `validate_binder_total`, `validate_aggregate_total` (implemented in `rule_library` or `function_wrappers` and registered with the engine).

**Enhanced validation**

- `validation.enhanced_validation.run_enhanced_validation` — Orchestrates source grounding, row-count check, column metrics, error classification, AI report, objective assessment, cell scoring.
- `validation.source_grounding.run_source_grounding` — Compare extracted values to source PDF text.
- `validation.row_count_validator.validate_row_counts` — Compare expected vs actual row counts per source.
- `validation.column_metrics.calculate_column_metrics` — Coverage, outliers, etc.
- `validation.error_classifier.classify_errors` — Classify failures (e.g. range, missing).
- `validation.ai_report_generator.generate_ai_report` — LLM-generated narrative and quality score.
- `validation.objective_assessment.generate_objective_assessment` — Objective grade and narrative.
- `validation.cell_scoring.compute_cell_scores` — Cell-level scores.

**Caching**

- `cache_utils.get_surya_cache` / `set_surya_cache` — PDF text cache.
- `cache_utils.get_gpt_cache` / `set_gpt_cache` — LLM response cache.
- `cache_utils.get_schema_cache` / `set_schema_cache` — Schema cache.

**Feedback for retries**

- `validation_feedback.generate_validation_feedback` — Summarize which rules failed.
- `validation_feedback.build_retry_prompt` — Append feedback to the extraction prompt for retry.

---

### 2.5 Libraries and frameworks (for “Methods” or “Implementation”)

| Category | Technology | Use |
|----------|------------|-----|
| PDF / document conversion | Surya via Datalab SDK | `datalab_sdk.DatalabClient`; PDF → text/markdown |
| LLM APIs | OpenAI, Google Gemini, Anthropic, DeepSeek | HTTP APIs via `requests`; unified interface in `llm_client` |
| Spreadsheet | openpyxl | Excel read in `schema_inference` |
| Data | pandas | DataFrames for validation, alignment, metrics |
| Matching | difflib.SequenceMatcher | Fuzzy column name matching in `column_alignment` |
| Python eval | Built-in compile/exec (guarded) | Validation expression evaluation in `generic_evaluator` |
| Hashing | hashlib | Cache keys (file path, prompt content) in `cache_utils`, `llm_client` |

---

## Part 3: One paragraph you can paste into the paper (Methods)

You can adapt this:

*“The pipeline uses Surya OCR (via the Datalab API) for PDF-to-text conversion; large language models (Google Gemini or OpenAI GPT-4o, configurable) for schema inference from Excel headers, optional row-count gating, structured extraction (with optional constrained prompts for exact row counts and chunking), and generation of validation rules from natural language. Extraction prompts combine the schema, user instructions, and source text; responses are parsed as JSON and normalized to the schema. Validation rules are executed as Python expressions (or registered functions) on a pandas DataFrame, with column alignment by exact match, fuzzy match (e.g. difflib), or LLM-based fallback. Post-extraction validation includes source grounding (checking values against the PDF text), row-count verification, column-level metrics, error classification, and an optional LLM-generated quality report. Caching is applied to PDF conversion, LLM calls, and schema inference to ensure reproducibility and reduce cost.”*

---

## Part 4: Summary table for the thesis

| Layer | Technologies |
|-------|----------------|
| **Document** | Surya (Datalab API), PDF → text/markdown (Surya can perform OCR for scanned PDFs) |
| **LLMs** | Gemini (default), OpenAI GPT-4o, Claude, DeepSeek; configurable per step (extraction, row count, validation config) |
| **Algorithms** | Schema inference (LLM + fallback), row-count gating (multi-candidate + judge), chunked constrained extraction, retry with validation feedback, truncation fallback |
| **Validation** | Natural-language → LLM-generated rules; syntax check and auto-repair; column alignment (exact/fuzzy/LLM); rule engine (pandas); source grounding; row-count check; column metrics; error classification; AI report; objective assessment; cell scoring |
| **Infrastructure** | File-based caching (Surya, LLM, schema); openpyxl; pandas; difflib |

---

*Use Part 1 for the “10 correct, 5 with issues” framing; use Parts 2–4 for “what technologies am I implementing” in the paper and thesis.*
