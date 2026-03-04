# Clear Workflows and Plain-Language Guide

This document translates the technical implementation (configs, validation layers, retries, APIs) into **clear workflows** and **plain text** so the method can be described and reproduced without jargon.

---

## 1. End-to-End User Workflow (What the Human Does)

**Step 1 — Provide inputs**
- Upload a **ZIP file** containing all PDF papers.
- Provide the **master (extraction) prompt**: what to extract and how (e.g. “extract NT BUILD 492 migration data; one row per mix”).
- Provide the **validation logic prompt**: rules in plain language (e.g. “water 100–300 kg/m³”, “w/b between 0.3 and 0.8”).
- Turn **row counting** on or off (when on, the system first asks the model how many rows to expect per paper).
- Choose the **language model** (default: Gemini; alternatives: OpenAI, Anthropic, DeepSeek).

**Step 2 — Run**
- Start the run. The system converts each PDF to text, infers the schema from the reference Excel, optionally runs row counting, then extracts data (one paper at a time; ~15 minutes per paper is a typical order of magnitude).
- If validation is enabled, the system checks extracted data against the rules generated from the validation prompt and can retry with feedback.

**Step 3 — Check results (human-in-the-loop)**
- **First check:** Compare **expected vs extracted row count** per study (using ground truth or the system’s own row-count output).
- **If row count matches:** Manually check the paper and then go column by column (lines, then columns).
- **If row count does not match:** The system has already stored the **logic** (and reasoning and other candidates) for that paper; the user reads that and can re-run with **chunked extraction** (second layer) for that study if needed.

No code changes are required for this flow; it is what the server and extract pipeline implement.

---

## 2. Validation: From Text to Rules to Reports (Clear Workflow)

**What “validation” means here**
- Checking that extracted numbers and fields obey domain rules (e.g. ranges, required fields, consistency).

**How the user drives it**
- The user does **not** write JSON or code. They provide a **validation logic prompt**: a short text (e.g. “Water must be between 100 and 300 kg/m³; w/b between 0.3 and 0.8; all binder components must sum correctly”).

**What the system does**
1. **Generate rules from text**  
   The validation prompt is sent to an LLM together with the schema (column names). The LLM returns a **validation config** (list of rules: name, severity, and a small expression per rule).  
   *Code: `generate_validation_config.py`* — natural language → JSON config; includes column sanitization, expression checks, and optional auto-repair.

2. **Turn rules into pass/fail per row**  
   Each rule is evaluated on the extracted table (row by row, or by paper when the rule is “paper-level”). The result is a pass/fail flag per row (and per rule).  
   *Code: `validation/rule_engine.py`, `validation/rule_library.py`, `validation/validation_utils.py`*

3. **Produce reports**  
   The system writes a **validation report**: overall pass rate, which rules failed, and per-row flags (e.g. “row_accept_candidate”). Optionally it runs **enhanced validation**: source grounding, row-count check, column metrics, error classification, AI summary.  
   *Code: `validate.py` (standalone), `validation/enhanced_validation.py`*

**Plain-language summary**
- User writes **what** must hold (in text).  
- System turns that into **rules** and runs them on the extracted data.  
- User gets a **report** (pass rate, failed rules, which rows are acceptable).

---

## 3. Validation Feedback and Retries (Clear Workflow)

**When does feedback happen?**
- Only when **validation is enabled** and **retries are allowed** (e.g. `--retries 2`). After extraction, the system runs the validation rules. If the pass rate is below the threshold (e.g. 90%), it does **not** throw the data away; it builds a **feedback message** and calls the LLM again with that message.

**What is in the feedback?**
- A short summary: “Validation failed; pass rate X%; the following rules failed: …”
- For each failed rule (up to a limit): rule id, scope, severity, and a short message (e.g. “Missing data for: Water, w/b” or “N rows failed validation”).
- A list of **required corrections** in plain language: “Re-read the PDF; extract actual numeric values; ensure required fields are filled; check units and formats.”

**What the LLM sees on retry**
- A block: “RETRY ATTEMPT 1/2 — Your previous extraction FAILED validation. Correct the errors below.”
- Then the feedback block.
- Then the **original extraction instructions**.
- Then “CRITICAL INSTRUCTIONS FOR THIS RETRY: read the feedback, extract actual values, verify format and range, return complete valid data.”

**Plain-language summary**
- Extraction runs once; if validation fails, the system **tells the model what went wrong** in structured, readable form and asks for one (or more) **retries** with that feedback. The best result (by pass rate) is kept.

*Code: `validation_feedback.py` (`generate_validation_feedback`, `build_retry_prompt`); `retry_orchestrator.py` (loop that calls validation, then feedback, then retry).*

---

## 4. Standalone Validation (Validate Existing Data)

**When to use**
- You already have a JSON (or CSV) of extracted data and want to **re-run validation** with the same or different rules, without re-extracting.

**What you do**
- Run:  
  `python validate.py --data your_data.json --config validation/configs/nt_build_492.json --output validation_results`
- Optionally export only rows that pass:  
  `--export-validated clean_data.json`

**What you get**
- A **validation report** (e.g. overall pass rate, list of failed rules).
- **Per-row flags** (which rules each row passed or failed).
- **Per-paper metrics** if the config uses a paper-group column (e.g. EQI, completeness).
- Optionally a **clean dataset** containing only rows that pass the composite “accept” condition.

**Plain-language summary**
- Input: one table (JSON/CSV). Config: which rules to run. Output: report + optional “model-ready” table.

*Code: `validate.py`.*

---

## 5. Row Counting and Constrained vs Chunked Extraction (Clear Workflow)

**Row counting (optional)**
- When enabled, **before** extracting from a PDF, the system asks the model: “How many data rows should we extract from this paper?” The model can return several **candidates** (each with a count and short logic). A second step picks one candidate (winner). That **winner count** (and its logic and reasoning) is stored.
- If the model **rejects** the paper (e.g. “no suitable data”), extraction is skipped and the rejection reason is stored.
- The stored **logic** and **reasoning** are what the user sees when the extracted row count does not match expectations (e.g. “we extracted 8 instead of 18 because…”).

**Constrained extraction**
- When row counting is accepted and the winner count is N, the **extraction prompt** is built so that the model is asked to extract **exactly N rows** (with optional short row descriptions). This reduces under- or over-extraction.

**Chunked extraction (second layer)**
- When the expected number of rows is **large** (above a chunk size), the system splits the work into **batches**. For each batch it asks for a fixed number of rows (with optional row descriptions). This “second layer” is more powerful and takes more time; it is used when the user or the system decides to re-run with chunking (e.g. after seeing a row-count mismatch).

**Plain-language summary**
- Optional **pre-step**: “How many rows?” → stored count + logic.  
- **First extraction**: exactly that many rows (or one batch if chunked).  
- If the user sees a **mismatch**, they read the stored logic and can trigger **chunked extraction** for that paper.

*Code: `row_counter.py`, `extract.py`, `prompt_builder.py`.*

---

## 6. How the LLM Response Becomes a Table (Clear Workflow)

**What the LLM returns**
- Text that usually contains a **JSON array** of objects (one object per row). Sometimes the text has markdown code fences (e.g. ```json … ```); sometimes there is a wrapper like `{"status": "accepted", "data": [...]}`.

**What the system does**
1. **Parse** the response: strip fences, find the JSON array (or the `data` array), handle legacy formats.  
   *Code: `response_parser.py` — `parse_extraction_response`, `parse_json_from_text`.*

2. **Normalize** the rows: align keys to the schema (same column names as the Excel schema); fill missing fields (with empty or “Missing”); optionally use fuzzy/LLM alignment for mismatched keys. Add a **source** column (e.g. PDF filename).  
   *Code: `normalizer.py`.*

3. **Prune** empty rows (optional) so that rows with no useful data are dropped.

4. **Append** to the global table and write **global_data.json** (and CSV). Per-source metadata (row count, logic, reasoning) is written to **sources/*_metadata.json** and **sources/*_row_counting.json**.

**Plain-language summary**
- Model outputs text → system finds the list of rows → aligns columns to schema → cleans and saves one table (and per-source metadata).

---

## 7. Validation Architecture (Rules, Scopes, Outputs) — Plain Description

**Rules**
- Each rule has: an id, a name, a **scope** (row, paper, column, or dataset), a **severity** (error, warning, etc.), and a **condition**. The condition is either a small Python expression on the dataframe (e.g. “column between 0 and 100”) or a **function** from a rule library (e.g. “binder total in range”, “completeness above threshold”).

**Scopes**
- **Row:** The rule is evaluated for each row; result is a pass/fail per row.  
- **Paper:** Rows are grouped by a “paper” column (e.g. Reference); the rule is evaluated per group (e.g. “at least 95% of rows in this paper pass constraint X”).  
- **Column / Dataset:** For column- or dataset-level checks (e.g. global stats).

**Outputs**
- **Validation report**: overall pass rate, per-rule pass/fail, messages.  
- **Row flags**: one column per rule (e.g. `rule_P2_pass`), plus composite flags like `row_physics_ok` and `row_accept_candidate`.  
- **Paper metrics**: e.g. EQI, completeness, paper_accept.  
- **Filtered data**: rows where `row_accept_candidate` is true are “model-ready.”

**Plain-language summary**
- Rules are defined in a config (from text via LLM or hand-written). The engine runs them by row and by paper and writes a report and flags; you can then keep only rows that pass.

*Code: `ARCHITECTURE.md`, `validation/rule_types.py`, `validation/rule_engine.py`, `validation/validation_utils.py`.*

---

## 8. Multiple LLM Providers (Clear Workflow)

**What the user can choose**
- Which **provider** to use for extraction (e.g. Gemini, OpenAI, Anthropic, DeepSeek). Default in code is **Gemini**.  
- Row counting can use a **different** provider (default in server: Gemini) so that row counting stays on Gemini even if extraction uses another provider.

**What the system does**
- A single **client** (`llm_client.py`) talks to all providers. The request (system prompt + user prompt) is sent to the chosen provider’s API; the response is normalized to a common shape (e.g. `choices[0].message.content`).  
- Caching is per (provider, model, prompt hash) so that re-runs do not re-call the API for the same inputs.

**Plain-language summary**
- User picks “which model” (and optionally “which model for row counting”). The rest of the pipeline is unchanged; only the API endpoint and keys change.

*Code: `config.py`, `llm_client.py`, `MULTI_PROVIDER.md`.*

---

## 9. Caching (Clear Workflow)

**What is cached**
- **PDF → text** (Surya conversion): so the same PDF is not sent again.  
- **LLM responses** (extraction, validation config generation, schema inference, etc.): so the same prompt does not trigger a new call.  
- **Schema inference**: Excel + instructions → schema.  
- **Validation config**: text → rules (when generated by LLM).

**How the user can control it**
- **No cache read:** e.g. `--no-cache-read` so that every call is fresh (writes can still be cached for next time).  
- **Granular flags** (when run via server or env): turn read/write on or off per cache type (surya, llm, schema, validation).  
- **Cache stats / clear:** `--cache-stats`, `--clear-cache` to inspect or wipe caches.

**Plain-language summary**
- Repeated runs reuse PDF text and LLM answers when inputs are unchanged, to save time and cost. User can force fresh runs or clear caches when needed.

*Code: `cache_utils.py`, `README.md`.*

---

## 10. Report Generation (PDF Reports)

**What it does**
- Builds a **PDF report** for a run: run metadata, configuration, extracted data summary, validation results and metrics, and data tables with layout that avoids overflow/overlap.

**When it is used**
- When the user or the server requests a run report (e.g. after extraction and validation). The report is for humans (reading and archiving), not for the algorithm.

**Plain-language summary**
- One-click (or one-call) summary of the run and its results in PDF form.

*Code: `report_generator.py`.*

---

## 11. Tests (What They Guarantee in Plain Language)

- **test_validation_with_data.py**: Runs the validation rule engine on a **real** small dataframe (real column names and values from NT BUILD 492 context) and checks that rules execute and pass/fail as expected.  
- **test_retry_system.py**: Checks the **retry loop**: bad data fails validation, feedback is built, retry prompt includes that feedback; good data passes. Uses real config and real rule engine (no mocks).  
- **test_validation_functions.py**: Exercises individual validation rules or helpers.  
- **test_llm_providers.py**: Checks that each configured LLM provider (e.g. OpenAI, Gemini) can be called and returns a valid response.  
- **test_e2e_api.py**: **End-to-end** over HTTP: create run, upload ZIP and prompts, start extraction, poll until done, check that output files exist and that content is valid (L6/L7: correctness and round-trip). No direct filesystem access to backend; real data.  
- **test_conversion_dummy.py**: Converts a sample HTML file to Markdown (HTML→Markdown path).  
- **test_filter_fix.py**: Ensures filtering (e.g. by source or by validation flags) behaves correctly.

**Plain-language summary**
- Tests ensure: validation rules run correctly on real-shaped data; the retry-with-feedback loop works; providers are callable; the full API workflow produces valid outputs; and conversion/filtering behave as intended.

---

## 12. Server / API (High-Level Workflow)

**What the server does**
- Exposes **HTTP API** for: creating runs, uploading ZIP and prompt files, starting extraction, polling status, downloading results.  
- For each run it stores: ZIP path, paths to extraction and validation prompt files, flags (e.g. row counting, validation enabled), LLM provider, and run status.  
- It **spawns** `extract.py` as a subprocess with the right arguments (--pdfs, --excel, --instructions, --validation-text, --enable-row-counting, etc.) and sets environment variables (LLM_PROVIDER, ROWCOUNT_PROVIDER, EXTRACT_PROVIDER, cache flags, API keys).  
- When extraction finishes, the server updates run status and can trigger report generation or enhanced validation.

**Plain-language summary**
- The web app is a **wrapper**: it collects the same inputs the user would pass on the command line (ZIP, prompts, flags, LLM choice), runs the same pipeline (extract.py), and returns status and output files. All “technical hardships” of validation, row counting, and retries are unchanged; they are just triggered by the server instead of the CLI.

*Code: `server.py`.*

---

## 13. Schema Inference (Clear Workflow)

**Input**
- A **reference Excel file** (e.g. template or ground-truth table). The first row is taken as column headers. Optional: short **instructions** (e.g. “concrete durability, NT BUILD 492”).

**What the system does**
- Reads headers; optionally calls an LLM to **canonicalize** names and write a short **description** per column (for use in extraction prompts). Result is a **schema** object: title, list of fields (name, type, description), and mapping from canonical name to original header.  
- Result is **cached** (by Excel path + context hash) so the same Excel does not trigger a new LLM call.

**Plain-language summary**
- Excel defines **which columns** the output table has and (optionally) **what they mean** in natural language. The pipeline uses this for every extraction and for validation column alignment.

*Code: `schema_inference.py`.*

---

## 14. PDF to Text (Document Conversion)

**What the system does**
- Sends each PDF to a **document conversion** service (Surya via Datalab API). The service returns **text** (or Markdown). That text is what the LLM sees; there is no separate “OCR” step name in the code—just “PDF to text” or “document conversion.”  
- Results are **cached** by PDF path so the same file is not converted again.

**Plain-language summary**
- Each PDF is turned into one text document; that text is the only input from the paper for extraction and row counting.

*Code: `pdf_converter.py`.*

---

## 15. File-by-File Role (Quick Reference)

| File | Role in plain language |
|------|-------------------------|
| **validation_feedback.py** | Builds the message that tells the LLM what validation failed and how to correct it on retry. |
| **validate.py** | Standalone script: load a table + validation config → run rules → write report and optional clean dataset. |
| **response_parser.py** | Takes LLM text output and extracts the list of rows (JSON array), handling fences and legacy formats. |
| **report_generator.py** | Produces the PDF run report (metadata, config, validation summary, tables). |
| **row_counter.py** | Optional pre-phase: ask model “how many rows?”; store count, logic, reasoning; reject or constrain extraction. |
| **retry_orchestrator.py** | Runs extraction; if validation is enabled and pass rate is low, builds feedback and retries; returns best result. |
| **schema_inference.py** | Excel headers (+ optional instructions) → schema (field names and descriptions) for extraction and validation. |
| **prompt_builder.py** | Builds the exact text sent to the LLM: schema, instructions, source text, and (when used) row-count constraint and row descriptions. |
| **generate_validation_config.py** | Validation logic prompt + schema → validation config (rules); includes validation and auto-repair of expressions. |
| **normalizer.py** | Aligns raw parsed rows to schema columns; fills missing fields; adds __source. |
| **pdf_converter.py** | PDF → text (Surya/Datalab); uses cache. |
| **llm_client.py** | Single interface to call OpenAI, Gemini, Anthropic, DeepSeek; handles caching and truncation. |
| **config.py** | Provider choice, model names, API keys, timeouts (no secrets in repo; use env or config DB). |
| **cache_utils.py** | Get/set caches for Surya, LLM, schema, validation; user/scoped directories; read/write flags. |
| **server.py** | HTTP API and run management; passes user inputs to extract.py and returns outputs. |
| **extract.py** | Main pipeline: discover PDFs, convert, schema, optional row counting, extraction (with retries), validation, write outputs. |
| **ARCHITECTURE.md** | Describes validation framework: config → rule engine → row/paper scopes → reports and flags. |
| **README.md** | Installation, CLI overview, pipeline workflow, validation, caching, configuration. |
| **QUICKSTART_VALIDATION.md** | Short guide: validate existing data, extract+validate, create custom validation from NT BUILD 492 template. |
| **COMMAND_LINE_USAGE.md** | Exact commands for standalone validation and extract+validate; config structure; examples. |
| **MULTI_PROVIDER.md** | How to switch LLM provider (e.g. Gemini vs OpenAI); one place to set (config/env). |
| **PROJECT_FILES_GUIDE.md** | What each file and folder does; pipeline order; validation package layout. |

---

## 16. Suggested Wording for the Paper

- **Method — Inputs:** “The user provides a ZIP of PDFs, a master extraction prompt, a validation logic prompt (in natural language), and enables or disables row-count pre-analysis. The language model for extraction can be chosen (default: Gemini).”
- **Method — Validation:** “Validation rules are generated from the validation logic prompt using an LLM, then validated for syntax and optionally auto-repaired. Extracted data are evaluated against these rules; failed rules are summarized and, when retries are enabled, fed back to the LLM to improve extraction.”
- **Method — Human-in-the-loop:** “After a run, the analyst first checks row counts per study against ground truth. If the count matches, they verify the table line- and column-wise. If not, they consult the stored reasoning and row-count logic for that study and may re-run with chunked extraction.”
- **Strengths:** “The system exposes the model’s row-count logic and reasoning when counts disagree, and supports validation-driven retries with structured feedback, enabling a human-in-the-loop workflow that is interpretable and correctable.”

This document translates all referenced technical components into **clear workflows** and **plain text** suitable for methods, supplementary material, or reproducibility statements.
