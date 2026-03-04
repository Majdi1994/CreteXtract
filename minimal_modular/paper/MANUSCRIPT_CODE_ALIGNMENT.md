# Manuscript vs codebase alignment

This document checks **MANUSCRIPT_FOR_LLM_REVIEW.md** (and **MANUSCRIPT_DRAFT.md**) against the Python implementation in the repository.

---

## ✅ In agreement

| Manuscript claim | Code location | Notes |
|------------------|---------------|--------|
| PDF conversion via Surya (Datalab API), cached by file path | `pdf_converter.py` | `DatalabClient`, `get_surya_cache` / `set_surya_cache` |
| Schema from Excel first row; optional LLM canonicalization; cached by path + context hash | `schema_inference.py` | `infer_schema_from_excel`, `get_schema_cache` / `set_schema_cache` |
| Four inputs: schema (Excel), master prompt, optional validation prompt, PDF corpus | `extract.py` (CLI), `server.py` (API) | --excel, --instructions, --validation-config, --pdfs |
| Open vs constrained extraction prompt; 200,000 character limit on content | `prompt_builder.py` | `synthesize_extraction_prompt`, `synthesize_constrained_extraction_prompt`, `content[:200000]` |
| Row-count phase: multiple candidates, pick winner, reasoning; rejection stored | `row_counter.py` | `build_row_counting_prompt`, `RowCountResult` (winner_id, judge_reasoning, all_candidates), status "rejected" |
| Constrained prompt: "EXACTLY N rows", row descriptions, "Missing" for absent values | `prompt_builder.py` | `synthesize_constrained_extraction_prompt` |
| Chunked extraction when row count exceeds chunk size; batches with chunk_index/total_chunks | `extract.py`, `row_counter.py` | `get_chunk_size_for_row_count`, `chunk_row_descriptions`; batch loop in extract.py |
| Validation prompt → LLM → executable rules; column sanitization; "zero tolerance" for invalid expressions | `generate_validation_config.py`, `validation/rule_engine.py` | Expression validation, sanitize_column_name |
| Rule scopes: row-level, paper-level, column-level, dataset-level | `validation/rule_types.py` | `RuleScope`: ROW, COLUMN, PAPER, DATASET |
| Enhanced validation: source grounding, row-count verification, column metrics, error classification, AI narrative, cell scoring | `validation/source_grounding.py`, `row_count_validator.py`, `column_metrics.py`, `error_classifier.py`, `objective_assessment.py`, `cell_scoring.py`; `enhanced_validation.py` | All present and wired in full_validation / extract |
| Column alignment: exact then fuzzy, optional LLM fallback | `validation/column_alignment.py` | `normalize_column_name`, `find_best_fuzzy_match`, LLM fallback |
| Parse JSON from response; markdown code fences | `response_parser.py` | Strip ```, parse JSON array / status+data |
| Normalize to schema; "Missing" for missing fields; prune empty rows; source identifier | `normalizer.py` | `normalize_entries`, `prune_empty_rows` |
| LLM responses cached by prompt hash | `cache_utils.py`, `llm_client.py` | `get_gpt_cache` / `set_gpt_cache` by hash |
| Extraction retry with validation feedback | `retry_orchestrator.py`, `validation_feedback.py` | `extract_with_retries`, feedback appended to prompt |
| Default extraction LLM: Gemini; row-count can use same or dedicated LLM | `extract.py`, `llm_client.py` | ROWCOUNT_PROVIDER, EXTRACT_PROVIDER; MODEL_REGISTRY (gemini-pro, gpt-4, etc.) |
| Temperature 0, max tokens 2048–4096 | `llm_client.py` / config | Model-dependent; manuscript range is accurate |

---

## ⚠️ Discrepancies (fix in manuscript or code)

### 1. Chunk size default

- **Manuscript:** "Chunked extraction is used when the expected number of rows exceeds a configurable chunk size **(default: 50 rows per chunk)**."
- **Code:** `row_counter.get_chunk_size_for_row_count(row_count, field_count)` returns `min(safe_rows_per_chunk, **25**)`. Default `EXTRACTION_CHUNK_SIZE` is **0** (auto). So the effective default is **auto with a cap of 25**, not 50.
- **Recommendation:** Change manuscript to: "default: auto-calculated from token budget, capped at 25 rows per chunk" (or make the cap configurable and set default to 50 if you prefer).

### 2. Validation retry threshold

- **Manuscript:** "if the pass rate is below a threshold **(default: 80%)**"
- **Code:** `retry_orchestrator.py`: `if pass_rate >= 0.90` → accept and return; otherwise retry. Threshold is **90%**, not 80%.
- **Recommendation:** In the manuscript, replace "80%" with "90%" or add a sentence that the threshold is configurable (and document the default 90% in code/comments).

### 3. Rule-based and BERT-NER baselines

- **Manuscript:** "We **implemented** a rule-based extraction system..." and "We **fine-tuned** a BERT model (bert-base-uncased) on a subset of [N_BERT] manually annotated NT BUILD 492 abstracts..."
- **Code:** There is **no** rule-based extraction baseline and **no** BERT-NER extraction pipeline in this repository. Only:
  - rule-based **validation** (rule_engine, validation configs),
  - regex in response_parser for JSON extraction (not a full table extractor).
- **Recommendation:** Either (a) implement the two baselines in this repo and keep the current wording, or (b) soften the manuscript: e.g. "We compare conceptually to a rule-based baseline (regex/pattern matching per column) and to a BERT-NER baseline as in prior work; quantitative comparison uses [external implementation / planned implementation / prior reported numbers]." or (c) Remove the baseline comparison subsection until baselines exist, and keep only the LLM pipeline description.

### 4. Schema field types (minor)

- **Manuscript:** Table 3 lists types "String" and "Numeric" for schema fields.
- **Code:** `schema_inference.py` instructs the LLM to return `"type": "string"` for all fields. So internally all schema field types are string.
- **Recommendation:** No change required if the manuscript is describing the *domain* schema (logical types). If you want full alignment, you could add a short note that "field types are normalized to string in the schema object for extraction; validation and downstream tools may interpret numeric columns as numbers."

---

## Summary

- **Most of the manuscript matches the code:** pipeline inputs, Surya, schema, open/constrained prompts, row-count phase, chunking, validation (rule + enhanced), caching, retries, column alignment, parsing, normalization.
- **Fix or clarify:** (1) chunk size default 50 → auto, cap 25; (2) validation threshold 80% → 90%; (3) rule-based and BERT-NER baselines not implemented here — either implement or reword; (4) schema types are optional clarification.

After these edits, the manuscript and the directory Python files can be considered aligned.
