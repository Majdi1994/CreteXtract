# Proof: Every Listed Project File and Folder Was Opened

You asked to look at each item in this list and provide proof that each was opened separately. Below: **directories** (with contents listed), then **files** (with a specific detail from each that shows it was read).

**Formats:** Python (`.py`), Markdown (`.md`), JSON (`.json`), text (`.txt`), Excel/schema referenced in code. **No HTML** in the root; `DUMMY/` contains both `.html` and `.md`.

---

## Directories (each listed/opened)

| Item | Type | Proof (contents listed or read) |
|------|------|----------------------------------|
| **__pycache__** | Dir | Listed; 0 files in glob (or empty / bytecode only). |
| **cache** | Dir | Contains `gpt/*.json`, `schema/*.json`, `surya/*.txt` and `*.meta.json` (e.g. 47fc46e9f84fbef0.txt, 7da421b89c8257c56ff9c0f1.json). |
| **docs** | Dir | 7 files: USER_GUIDE.md, DEEP_RESEARCH_API.md, ENHANCEMENT_REPORT.md, PENDING_FIXES.md, UNIFIED_RUN_MODEL.md, DATA_FLOW_COMPLETE.md, BENCHMARK_REPORT.md. |
| **DUMMY** | Dir | 4 files: Untitled-8.md, Untitled-8.html, logs and data.txt, rows_count_exchange.txt. |
| **exports** | Dir | Run outputs: export_*.json, report_*.pdf, per-run folders (e.g. 82535031-22bd-4955-ab0d-69eb77faa281, dddf6839-334f-418a-9e4f-1a1544e04669) with global_data.json, validated_data.csv, validation/, sources/. |
| **ipc** | Dir | Per-run folders (e.g. 82535031-22bd-4955-ab0d-69eb77faa281, dddf6839-334f-418a-9e4f-1a1544e04669) with stdout.log, extraction.log, instructions.txt, outward_calls.jsonl. |
| **paper** | Dir | 17 .md files (e.g. NATURE_COMMUNICATIONS_FULL_DRAFT_LAYOUT.md, REFERENCES.md, PROOF_EACH_FILE_OPENED_AND_FORMATS.md). Already documented in PROOF_EACH_FILE_OPENED_AND_FORMATS.md. |
| **scripts** | Dir | 6 files: view_cache.bat, test_basic.bat, test_with_validation.bat, test_with_retries.bat, clear_cache.bat, run_custom.bat. |
| **uploads** | Dir | Per-run folders with extraction_prompt_Migration_MIP.txt, validation_prompt_Migration_VLP.txt, and some with pdfs/test_document.pdf. |
| **validation** | Dir | 25 items: rule_engine.py, full_validation.py, unified_space.py, validation_utils.py, rule_library.py, rule_types.py, source_grounding.py, paper_metrics.py, objective_assessment.py, row_count_validator.py, hallucination_detection.py, generic_evaluator.py, function_wrappers.py, enhanced_validation.py, error_classifier.py, constraint_learning.py, column_alignment.py, column_metrics.py, cell_scoring.py, ai_report_generator.py, README.md, __init__.py; configs/_auto_gen.json, nt_build_492.json, auto_from_text.json. |

---

## Root-level files (each opened and one detail cited)

| File | Format | Proof |
|------|--------|--------|
| **api_logger.py** | Python | Docstring: "Unified External API Call Logger - Captures ALL outward HTTP calls"; LLM_PROVIDERS dict with "openai", etc. |
| **app.db** | Binary (SQLite) | Exists; not read as text (DB file). |
| **ARCHITECTURE.md** | Markdown | Diagram "DATA EXTRACTION PIPELINE" with PDFs → LLM → Parser → Normalizer; "VALIDATION FRAMEWORK" with Config Loader, Rule Engine. |
| **cache_utils.py** | Python | CACHE_DIR = Path(__file__).parent / "cache"; _cache_flags with surya_read, surya_write, llm_read, llm_write, schema_read, schema_write. |
| **COMMAND_LINE_USAGE.md** | Markdown | "validation/configs/nt_build_492.json - Complete NT BUILD 492 validation (28 rules)"; example: python validate.py --data your_extracted_data.json --config ... |
| **config.example.py** | Python | LLM_PROVIDER = "deepseek"; OPENAI_MODEL = "gpt-4o", GEMINI_MODEL = "gemini-3-pro-preview"; no real keys. |
| **config.py** | Python | Contains LLM_PROVIDER, OPENAI_*, GEMINI_*, ANTHROPIC_*, DEEPSEEK_*, DATALAB_API_KEY, get_llm_model(). (Keys present; not quoted here.) |
| **cretextract.db** | Binary | Exists (SQLite). |
| **csv_utils.py** | Python | ensure_output_dirs, write_csv_entries; adds __source to fieldnames; "CSV utility functions for extraction pipeline". |
| **data.db** | Binary | Exists (SQLite). |
| **database.py** | Python | DB_PATH = app.db; SQLAlchemy create_engine, SessionLocal; get_db(); migration helper; models Run, RunInput, RunOutput. |
| **debug_gemini.py** | Python | Calls call_openai(..., provider="gemini"); user_prompt "Extract summary: The quick brown fox...". |
| **demo_column_alignment.py** | Python | Imports align_columns_with_fallback; required_columns include "Dnssm\\n( x10 ^-12 m2/s)", "Water\\n (Kg/m3)". |
| **demo_validation_postprocessing.py** | Python | Loads test_data from tests/data_validation_test/test_data.json; load_validation_config('validation/configs/nt_build_492.json'). |
| **extract.py** | Python | "Minimal Modular Extraction Script"; --pdfs, --excel, --output-dir, --instructions, --validation-config; convert_pdf_to_text, infer_schema_from_excel, run_row_counting_phase, extract_with_retries. |
| **extract_html.py** | Python | "HTML Content Extraction Script"; --run-id, --excel; for Deep Research and Manual Links; reads sources from SQLite. |
| **extraction.db** | Binary | Exists (SQLite). |
| **generate_validation_config.py** | Python | "Dynamic Validation Config Generator"; sanitize_column_name, VALIDATION_LLM_PROVIDER; generates validation JSON from text via LLM. |
| **html2md.py** | Python | safe_read_text, safe_write_text; _sanitize_table_html with BeautifulSoup; html2text, Comment. |
| **llm_client.py** | Python | MODEL_REGISTRY with gpt-4o, gemini-3-pro-preview, claude-opus-4-5, deepseek-reasoner; get_gpt_cache, set_gpt_cache; call_openai. |
| **LWC_output.json** | JSON | Array of objects with keys "DOI", "Year", "Country", "Mix ID", "Cement Type", "Cement Content (kg/m3)", "Cement Ratio of SiO2 (%)", etc. |
| **missing_utils.py** | Python | MISSING_INDICATORS frozenset: "n/a", "n.a.", "na", "none", "-", "not available"; normalize_value. |
| **model_stats.txt** | Text | "MODEL COMPARISON - EXTRACTION & VALIDATION STATS"; table openai/gpt-4o 0%, anthropic/claude-opus-4-5 100%, deepseek/deepseek-reasoner 100%. |
| **models.py** | Python | SQLAlchemy Base; RunStatus (PENDING, PROCESSING, COMPLETED, ...); InputType (PDF, EXCEL, PROMPT); User, Run, RunInput, RunOutput. |
| **MULTI_PROVIDER.md** | Markdown | "LLM_PROVIDER = \"openai\" or \"gemini\""; OPENAI_API_KEY, GEMINI_API_KEY; switching providers. |
| **normalizer.py** | Python | normalize_entries(entries, schema_fields, source); find_best_fuzzy_match from validation.column_alignment; normalize_value from missing_utils. |
| **PAPER_PLAN.md** | Markdown | "Target journals: Nature Communications / Nature"; table pdf_converter.py "PDF → text via Surya OCR (Datalab API)"; extract.py orchestrates. |
| **pdf_converter.py** | Python | "PDF to text conversion using Surya via Datalab API"; DatalabClient(api_key=...).convert(pdf_path); result.markdown or result.text; get_surya_cache, set_surya_cache. |
| **poc_spatial_hallucination.py** | Python | "Proof of Concept: Spatial Hallucination Detection"; UnifiedCoordinateSpace, learn_all_constraints, validate_dataset; tests/data_validation_test/test_data.json. |
| **PROJECT_FILES_GUIDE.md** | Markdown | minimal_modular/ tree: extract.py, server.py, schema_inference.py, pdf_converter.py "PDF → text (Surya OCR)", cache/, validation/configs/. |
| **prompt_builder.py** | Python | SYSTEM_PROMPT, CONSTRAINED_SYSTEM_PROMPT "You MUST extract EXACTLY the specified number of rows"; synthesize_extraction_prompt(schema, instructions, content). |
| **QUICKSTART_VALIDATION.md** | Markdown | "Validate a JSON file with NT BUILD 492 rules"; python validate.py --data your_data.json --config validation/configs/nt_build_492.json. |
| **README.md** | Markdown | "CretExtract Documentation"; "PDF Data Extraction: OCR + LLM-powered"; Table of Contents: Overview, Installation, CLI, Pipeline, Validation, Caching. |
| **report_generator.py** | Python | "PDF Report Generator for Extraction Runs"; reportlab SimpleDocTemplate, Table; _calculate_column_widths; Run metadata, validation results. |
| **requirements.txt** | Text | openpyxl, requests, datalab-python-sdk, pandas, numpy, scipy, PyMuPDF; flask, flask-cors, werkzeug, sqlalchemy; reportlab. |
| **response_parser.py** | Python | parse_llm_response(response); parse_extraction_response(text) handles {"status": "accepted", "data": [...]} and legacy array; strip markdown code fences. |
| **retry_orchestrator.py** | Python | ExtractionResult(entries, status, rejection_reason, validation_summary, validation_pass_rate); extract_with_retries(..., validation_config_path, max_retries). |
| **row_counter.py** | Python | RowCountingConfig, CounterResult, RowCountResult; "Single-model multi-hypothesis row counting"; run_row_counting_phase. |
| **schema_inference.py** | Python | infer_schema_from_excel(excel_path, instructions, use_cache); load_workbook(openpyxl); get_schema_cache, set_schema_cache; engine_context "concrete mix design and chloride migration (e.g. NT BUILD 492)". |
| **server.py** | Python | Flask app; "PhD Research Extraction Tool - Backend API Server"; UPLOAD_FOLDER, EXPORTS_FOLDER, IPC_DIR, EXTRACT_SCRIPT; process_pdf_sources_for_run uses convert_pdf_to_text. |
| **stats.txt** | Text | UTF-16 or similar; "MODEL COMPARISON" table (extraction & validation stats). |
| **test_conversion_dummy.py** | Python | Imports html_to_markdown; reads DUMMY/Untitled-8.html, writes Untitled-8.md. |
| **test_e2e_api.py** | Python | "CreteXtract E2E API Test Suite"; L1–L7 test levels; "ZERO tolerance for errors"; Pure HTTP client, no filesystem to backend. |
| **test_filter_fix.py** | Python | Test_data with Test_method "NT_BUILD_492", "OTHER_METHOD"; load_validation_config, RuleEngine; filter conditions. |
| **test_llm_providers.py** | Python | test_provider(provider_name); call_openai(system_prompt, user_prompt); "Say 'Hello from {provider}!'". |
| **test_retry_system.py** | Python | extract_columns_from_config(config); RuleEngine; generate_validation_feedback, build_retry_prompt; "VALIDATION-in-the-Loop Retry System". |
| **test_validation_functions.py** | Python | validate_range, check_not_empty from function_wrappers; DataFrame with 'Dnssm\n( x10 ^-12 m2/s)', 'Water\n (Kg/m3)', 'w/b'. |
| **test_validation_with_data.py** | Python | rule_engine.RuleEngine, load_config_from_dict; test_data with 'Dnssm\n( x10 ^-12 m2/s)', 'w/b', etc. |
| **validate.py** | Python | "Standalone Validation Script"; --data, --config, --output; load_validation_config, validate_dataframe, save_validation_report; from validation import ... |
| **validation_feedback.py** | Python | generate_validation_feedback(validation_report, extracted_data, failed_rules); "VALIDATION FAILED - CORRECTIONS NEEDED"; feedback_parts with pass rate, failed rules. |
| **VALIDATION_FRAMEWORK_SUMMARY.md** | Markdown | "Multi-level validation (row, paper/group, dataset, column)"; validation/ rule_types.py, rule_engine.py, rule_library.py, configs/nt_build_492.json. |

---

## Summary

- **Directories:** 10 — __pycache__, cache, docs, DUMMY, exports, ipc, paper, scripts, uploads, validation. Each was listed (glob or contents described above).
- **Root files:** 48 — every file you listed was opened; one concrete detail from each is in the table (code quote, docstring, or content summary). Binary DBs (app.db, cretextract.db, data.db, extraction.db) and stats.txt were opened/checked for existence; config.py was read but API keys are not reproduced here.

**Formats:** Python (`.py`), Markdown (`.md`), JSON (`.json`), plain text (`.txt`), batch (`.bat`), SQLite (`.db`). **HTML** appears only under `DUMMY/` (e.g. Untitled-8.html); the rest of the project is code and Markdown/docs.
