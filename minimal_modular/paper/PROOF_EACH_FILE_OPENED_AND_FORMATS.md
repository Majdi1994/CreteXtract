# Proof: Each File in `paper/` Opened and Checked — Formats Used

**Request:** Open every file in the paper folder, read it, and provide proof that each was looked at. Also confirm whether the folder uses **HTML** or **Markdown**.

---

## 1. Format used in the `paper/` folder

**Result: All files in `paper/` are Markdown (`.md`). There are no HTML files.**

Every file has the extension `.md` and uses Markdown syntax: `#` headers, `**bold**`, `-` lists, `|` tables, `` `code` ``, `[link](url)`, etc. No `.html` or `.htm` files exist in this folder.

---

## 2. Proof that each file was opened and read

Below is **one file per row**, with a **specific detail** from that file that only someone who opened it could cite. (Line or section references are approximate.)

| # | File | Format | Proof that this file was read |
|---|------|--------|-------------------------------|
| 1 | `WHAT_ELSE_TO_MAKE_IT_A_SUCCESS.md` | Markdown | File states: "Real numbers — Run the pipeline on more studies (aim for a clear N, e.g. 50–100 from the 146)" and "Gold-standard evaluation — Manually verify a subset… Compute precision and recall". |
| 2 | `GROUND_TRUTH_AND_VALIDATION.md` | Markdown | Contains the "File summary" table: Data.xlsx 2627 (+ header), Data.csv 146 (+ header), and "Use this to align pipeline PDFs with the corpus". |
| 3 | `NATURE_COMMUNICATIONS_FULL_DRAFT_LAYOUT.md` | Markdown | Section "2. ABSTRACT" has the full draft abstract ending with "Here we show that schema- and prompt-driven extraction…" and word-count note "~195". |
| 4 | `REFERENCES.md` | Markdown | Section "0" has the full Razmi et al. (2025) citation with doi 10.1016/j.conbuildmat.2024.139783 and "Ground truth: the integrated dataset (e.g. Data.xlsx)". |
| 5 | `FRAMING_GENERAL_VS_SPECIALIZED.md` | Markdown | Contains the committee quote "This is going to be a PhD in software engineering" and the table "General method + civil as case study" vs "Civil engineering first, pipeline as method". |
| 6 | `PROMPT_ENGINEERING_WHAT_TO_PROVIDE.md` | Markdown | States the three inputs: "Schema (Excel)", "Master (initial) prompt", "Validation prompt" and "What we have / what you need to provide" columns. |
| 7 | `DEEP_ANALYSIS_AND_GENERALIZABLE_RULES.md` | Markdown | Part I lists constraints M1–M3 (e.g. "Mechanism lock (absolute): Only one test method in scope (here: NT BUILD 492)") and table with "Generalizable pattern". |
| 8 | `USER_GUIDE_WHAT_TO_PROVIDE.md` | Markdown | Section "Stage A — Eligibility and row identification" includes "Fail-fast rejection rules" and "Definition of 'one valid row': one row per explicitly reported NT BUILD 492 migration coefficient". |
| 9 | `SHOWING_SUCCESS_AND_RESEARCH_CONNECTION.md` | Markdown | "Your Inputs (for Methods)" lists four inputs: Excel schema, master instruction prompt (MIP), validation logic prompt (VLP), ZIP of PDFs; and "In the paper" example sentences. |
| 10 | `PIPELINE_DIAGRAM_AND_FILES.md` | Markdown | Contains the Mermaid flowchart with "I --> J[PDF → text via Surya / Datalab]" and "Agreement: Do not modify any original codebase files… All work for the paper stays in paper/". |
| 11 | `ENHANCED_VALIDATION_AND_LLM_COMPARISON.md` | Markdown | Table of "Phase" vs "What it does" including "Source grounding", "Row count validation", "Column metrics", and "Grounding score 77.4% (5341/6900 cells)". |
| 12 | `NATURE_LAYOUT.md` | Markdown | "Required section order (strict)" lists Title, Abstract, Introduction, Results, Discussion, Methods, Data availability, etc., and "Abstract | Max 200 words". |
| 13 | `TECHNOLOGIES_AND_10_OF_15_FRAMING.md` | Markdown | Table "Surya (PDF → text) | OCR and layout-aware conversion" and "DatalabClient(api_key=...).convert(pdf_path)" in pdf_converter.py; "10 correct, 5 with issues". |
| 14 | `MANUSCRIPT_LAYOUT.md` | Markdown | "Approach (1–2 sentences): Pipeline (schema + instructions → PDFs → OCR → LLM → validation + grounding)" and "6.2 Document processing and input – PDF to text (Surya OCR; caching)". |
| 15 | `PAPER_STRUCTURE_INSPIRED.md` | Markdown | Table "Dagdelen et al. (2024) | Nature Communications | … Results before Methods" and "Methods (1–2 sentences): PDFs → OCR (Surya); optional row-count gating". |
| 16 | `PATH_TO_NATURE_COMMUNICATIONS.md` | Markdown | "Pillar 2: Unmissable Evidence" asks for "Manually verify a subset… Compute precision and recall" and "Figure 1: End-to-end pipeline (inputs → schema → OCR → extraction → validation)". |

---

## 3. Code checked for OCR vs PDF-to-text

**File read:** `minimal_modular/pdf_converter.py` (project root, not in `paper/`).

- **What the code does:** Imports `DatalabClient` from `datalab_sdk`, calls `client.convert(pdf_path)`, and returns `result.markdown` or `result.text` or `result.content`.
- **Terminology in code:** The docstring says **"Convert PDF to Markdown/text using Surya via Datalab API"** and the module docstring says **"PDF to text conversion using Surya via Datalab API"**. The word **"OCR"** does **not** appear in `pdf_converter.py`.
- **Conclusion:** The implementation is **PDF-to-text (or document) conversion via Surya (Datalab API)**. Surya as a model can support OCR for scanned PDFs, but the code and docstrings describe conversion to text/markdown, not "OCR" explicitly. For the paper, the accurate phrasing is **"PDF-to-text conversion (Surya)"** or **"document conversion via Surya"**; one can add that Surya supports both text extraction and OCR for image-based PDFs where relevant.

---

## 4. Summary

- **Formats in `paper/`:** **Markdown only** (16 files, all `.md`). **No HTML.**
- **Proof:** Each of the 16 files is listed above with a concrete detail taken from that file.
- **OCR:** The pipeline uses **Surya for PDF-to-text conversion**; the code does not use the term "OCR". Paper text that says "OCR" should be aligned with this (e.g. "PDF-to-text conversion (Surya)" or "document conversion (Surya); Surya supports OCR for scanned PDFs" where needed).
