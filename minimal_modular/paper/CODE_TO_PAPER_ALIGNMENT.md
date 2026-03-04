# Code-to-Paper Alignment Plan

This document aligns the **actual codebase** (Python files, config, validation, server, IPC, etc.) with the paper narrative. **No code or config files were modified**; this is a read-only mapping and a plan for how to incorporate the implementation into the paper.

---

## 1. Human-in-the-Loop Process (As Implemented in Code)

### 1.1 Human inputs (before run)

| Step | What the human provides | Where in code |
|------|--------------------------|---------------|
| 1 | **ZIP folder** containing all PDFs | `server.py`: form field `pdfsZip`; extracted to `pdfs_dir`; passed to `spawn_extraction_process(..., pdfs_dir=...)` and then to `extract.py --pdfs` |
| 2 | **Master (initial) extraction prompt** | `server.py`: `extraction_prompt` file upload → saved as `extraction_prompt_*` in run upload dir; content read and passed as `instructions` to `spawn_extraction_process(..., instructions=...)`; `extract.py --instructions` |
| 3 | **Validation logic prompt** | `server.py`: `validation_prompt` file upload → `validation_prompt_path`; passed to extract as `--validation-text`; used to generate validation config and run rule-based validation post-extraction |
| 4 | **Enable row counting** | `server.py`: form `enableRowCounting` (true/false) → DB `enable_row_counting`; `spawn_extraction_process(..., enable_row_counting=...)` → `extract.py --enable-row-counting` |
| 5 | **LLM choice** | `server.py`: form `llmProvider` (default from `config.LLM_PROVIDER`, which is **"gemini"** in `config.py`); env `LLM_PROVIDER` and `EXTRACT_PROVIDER` set from it; **row counting** uses `ROWCOUNT_PROVIDER` (server sets default **"gemini"**) so row counting is Gemini by default even if user picks another provider for extraction |

So in code: **ZIP + master prompt + validation prompt + enable row counting + LLM choice (default Gemini)** — matches the user’s described flow.

### 1.2 Run (algorithm)

- **Entry point:** `extract.py` invoked as subprocess by `server.py` with the flags above.
- **Row counting (when enabled):** `row_counter.run_row_counting_phase()`:
  - Builds prompt from instructions (counting rules) + paper content (`row_counter.build_row_counting_prompt`).
  - LLM returns multiple **candidates** (each with `id`, `count`, `logic`); pick step selects **winner** and produces **reasoning**.
  - Result saved to `sources/{basename}_row_counting.json` (logic, reasoning, all_counts, candidates).
  - If **rejected**, extraction is skipped and rejection reason is saved.
- **Extraction:**
  - If row counting **accepted** and `winner_count > 0`: if **chunked extraction** is enabled and `total_rows > chunk_size`, extraction uses **chunked batches** (`prompt_builder.synthesize_constrained_extraction_prompt` with `chunk_index`/`total_chunks`); otherwise one constrained single call.
  - Per-source metadata is written to `sources/*_metadata.json`: `row_count`, `row_count_logic`, `row_count_reasoning`, `all_candidates`, `expected_row_count`, `row_count_mismatch`, etc.
- **Validation (optional):** If `--validation-text` was provided, validation config is generated from that text (`generate_validation_config`), then rule-based validation runs; `retry_orchestrator.extract_with_retries` can retry with validation feedback.

So: **row counting → (optional) chunked extraction for large row counts → constrained extraction; logic/reasoning/candidates persisted** for the human to inspect.

### 1.3 Human checks results (after run)

- **First layer – row count:** Human (or UI) compares **expected** vs **extracted** row count per study.
  - **Expected** comes from: row counting phase (saved in `*_metadata.json` as `expected_row_count` / `row_count`) or from **ground truth** (e.g. Razmi et al. Data.xlsx) when validating.
  - **Extracted** = number of rows actually extracted for that source.
  - **Code support:** `validation/row_count_validator.validate_row_counts()` reads `sources/*_metadata.json` and compares `expected_row_count`/`row_count` to actual counts per source; produces `RowCountValidationReport` (per-source match/mismatch, accuracy). So “check number of rows” is implemented as row count validation against metadata (and can be compared to ground truth externally).
- **If rows OK:** Human checks paper and then column-by-column (lines then columns); validation pipeline supports rule-based checks, source grounding, column metrics, error classification, AI report (`validation/enhanced_validation.run_enhanced_validation`).
- **If rows not OK:** The **logic** (and reasoning and other candidates) is already produced by the LLM in the row counting phase and saved in:
  - `sources/{name}_row_counting.json`: `logic`, `reasoning`, `all_counts`, `candidates` (each with count, logic).
  - `sources/*_metadata.json`: `row_count_logic`, `row_count_reasoning`, `all_candidates`.
  - The **front end** can show “we extracted 8 instead of 18 because…” from this data. The **second layer** in code is **chunked extraction**: when the user (or system) re-runs with chunked extraction enabled and a suitable row count, `extract.py` uses batches (more powerful, more time).

So: **first layer = row count check (vs expected/ground truth); if mismatch, show logic/reasoning/candidates from saved JSON; second layer = chunked extraction** — aligned with the user’s description.

---

## 2. Row Counting Logic (Code Summary)

- **`row_counter.py`**
  - `RowCountingConfig`: enabled, provider (default `"gemini"`), model, `max_candidates`.
  - `build_row_counting_prompt`: uses instructions (counting rules) + paper content; asks for multiple candidates with id, count, logic.
  - LLM returns candidates; pick step produces winner_id, winner_count, winner_logic, judge_reasoning.
  - `save_row_counting_result`: writes JSON with logic, reasoning, all_counts, candidates.
  - Rejection → status `"rejected"` and reason; no extraction.
  - `get_chunk_size_for_row_count(total_rows, num_fields)` used by `extract.py` for chunk size when chunked extraction is used.
- **`extract.py`**
  - `--enable-row-counting`; env `ROWCOUNT_PROVIDER` / `ROWCOUNT_MODEL` (default row counting provider from server = gemini).
  - If enabled: run `run_row_counting_phase()`; save to `sources/{base}_row_counting.json`; if rejected, save rejection and skip; if accepted and `winner_count > 0`, then either chunked extraction (if `enable_chunked_extraction` and `total_rows > chunk_size`) or single constrained call.
  - Writes `source_metadata` with row_count, row_count_logic, row_count_reasoning, all_candidates, expected_row_count, row_count_mismatch.
- **`config.py`**
  - `LLM_PROVIDER` default `"gemini"`; row count and extraction can be overridden via env (`ROWCOUNT_PROVIDER`, `EXTRACT_PROVIDER`, etc.).

---

## 3. Mapping Code Components to Paper Sections

| Paper section / concept | Code components (read-only reference) |
|-------------------------|---------------------------------------|
| **Method – Inputs** | ZIP + prompts + row counting flag + LLM: `server.py` (form, DB, `spawn_extraction_process`), `extract.py` (argparse, env). |
| **Method – Document conversion** | `pdf_converter.py` (Surya via Datalab; PDF-to-text, not OCR). |
| **Method – Schema** | `schema_inference.py` (Excel → schema with field descriptions); used for extraction and validation. |
| **Method – Row counting (pre-analysis)** | `row_counter.py` (prompt build, multi-candidate response, pick, save logic/reasoning/candidates); `extract.py` (gate to extraction, metadata writing). |
| **Method – Constrained vs chunked extraction** | `prompt_builder.py` (`synthesize_constrained_extraction_prompt`, chunk_index/total_chunks); `extract.py` (chunked batches when total_rows > chunk_size). |
| **Method – Extraction + retries** | `retry_orchestrator.py` (extract_with_retries, validation feedback); `extract.py` (orchestration). |
| **Method – Validation (rules)** | `generate_validation_config.py` (text → validation config); `validation/rule_engine.py`, `validation/validation_utils.py`; `validation_feedback.py` (feedback for retries). |
| **Method – Enhanced validation** | `validation/enhanced_validation.py` (orchestrator); `validation/row_count_validator.py` (expected vs actual row counts); source grounding, column metrics, error classification, AI report. |
| **Human-in-the-loop** | Row count check (expected vs extracted) → logic/reasoning/candidates from `*_row_counting.json` and `*_metadata.json`; second layer = chunked extraction. UI can surface logic; no code change needed to “provide the logic” — it’s already stored. |
| **Default Gemini** | `config.py` `LLM_PROVIDER = "gemini"`; `server.py` `ROWCOUNT_PROVIDER` default `"gemini"`. |

---

## 4. How to Incorporate This into the Paper

### 4.1 Methods

- **Inputs:** Describe exactly as in §1.1: user provides a ZIP of PDFs, master extraction prompt, validation logic prompt, enables row counting, and selects LLM (default Gemini). No need to name files; “master prompt” and “validation logic prompt” are enough.
- **Pipeline order:** Document conversion (PDF-to-text) → schema (from reference Excel) → optional row counting pre-phase (multi-candidate, pick winner, store logic/reasoning) → extraction (constrained single or chunked by row count) → optional validation (rule-based from validation prompt, then enhanced metrics).
- **Row counting:** State that the system asks the LLM for multiple row-count candidates with justification; selects one and stores the chosen logic and reasoning; this output is available for the analyst when checking row counts (explainability).
- **Chunked extraction:** Describe as the second-layer strategy when many rows are expected: extraction is run in batches with explicit row-count constraints per batch (more compute, better coverage for large tables).
- **Validation:** Rule-based validation is driven by a textual “validation logic” prompt (converted to rules); enhanced validation includes row count checks (expected vs extracted), source grounding, column metrics, and optional AI summary. Ground truth (e.g. Razmi et al.) is used externally to define “expected” row counts per study where applicable.

### 4.2 Results / Evaluation

- **Row count:** Report accuracy of expected vs extracted (e.g. from `RowCountValidationReport`: sources_with_mismatch, row_count_accuracy); when there is a mismatch, note that the system exposes the model’s logic and reasoning for that study.
- **Human-in-the-loop:** Short subsection (or paragraph) stating: after the run, the analyst first checks row counts (vs ground truth or expected); if correct, proceeds to line/column checks; if incorrect, consults the stored logic/reasoning and may re-run with chunked extraction for that study.

### 4.3 Figures / Tables (optional)

- **Pipeline figure:** One diagram: Inputs (ZIP, prompts, flags, LLM) → PDF-to-text → Schema → Row counting (optional) → Extraction (constrained or chunked) → Validation → Outputs (tables + logic/reasoning for inspection). This matches the code flow.
- **Table:** “Code components supporting the method” with 2 columns: Paper step (e.g. “Row counting pre-phase”, “Chunked extraction”, “Validation”) and Implementation (e.g. `row_counter.run_row_counting_phase`, chunked `synthesize_constrained_extraction_prompt`, `run_enhanced_validation`). No need to modify code; this is documentation.

---

## 5. Files Read (No Edits Made)

The following were read to build this alignment (no changes applied):

- **Root / config:** `config.py`, `extract.py` (argparse, row counting gate, chunked extraction, metadata), `row_counter.py` (full), `prompt_builder.py` (open + constrained), `retry_orchestrator.py`, `schema_inference.py`, `server.py` (spawn_extraction_process, form handling, env defaults), `generate_validation_config.py`, `normalizer.py`.
- **Validation:** `validation/__init__.py`, `validation/enhanced_validation.py`, `validation/row_count_validator.py`.
- **Referenced in flow:** `pdf_converter.py` (Surya), `validation_feedback.py`, validation rule_engine and validation_utils (via imports and prior context).

This plan keeps the paper aligned with the **actual** human-in-the-loop and row-counting behaviour in the code and gives a clear path to incorporate it into Methods, Results, and optional figures/tables.
