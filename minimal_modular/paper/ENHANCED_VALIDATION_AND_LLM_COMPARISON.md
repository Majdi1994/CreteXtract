# Enhanced Validation Approach + Multi-LLM Comparison

Short doc for the paper: your "other validation approach" (the one in the screenshots and logs) and how to frame multi-LLM comparison and manual validation.

---

## Two layers of validation

1. **Manual validation** — You still believe it is needed. The paper can state that automated checks are **complemented** by expert review for publication-ready datasets.
2. **Automated enhanced validation** — The pipeline shown in your screenshots and extraction log. It runs *after* extraction and rule-based validation.

---

## What the Enhanced Validation Pipeline does (from your log and UI)

| Phase | What it does | Example from your run |
|-------|----------------|------------------------|
| **1. Source grounding** | Checks whether each extracted cell value appears in the source PDF text. | Grounding score 77.4% (5341/6900 cells); 1559 NOT_FOUND_IN_SOURCE. |
| **2. Row count validation** | Compares expected vs actual row count per source. | Row count accuracy 53.3%; 7 sources with mismatch (e.g. 10.pdf: expected 105, got 25). |
| **3. Column metrics** | Coverage, numeric rate, outlier rate per column. | Avg coverage 47.5%; low-coverage columns (e.g. Plasticizer_Content, Compressive_Strength_Type); high-outlier (e.g. Slump_mm 14.5%). |
| **4. Error classification** | Classifies failures by type. | Total errors 6764: NOT_FOUND_IN_SOURCE 1559, OUTLIER 5198, ROW_COUNT_MISMATCH 7. |
| **5. AI validation report** | LLM summarizes metrics → quality score (0–100), issues, recommendations. | Used internally to flag issues and recommendations (do not headline low scores in the paper). |
| **6. Objective data assessment** | LLM grades scientific consistency (w/b ratios, durability trends). | Key findings, issues, recommendations. |
| **7. Cell scoring** | Per-cell, per-row, and table-level scores. | Used to prioritize which rows/columns to review manually. |

**Important for the paper:** Do **not** show low numeric scores (e.g. 35/100) as headline results from early runs. Use these metrics to describe the *pipeline*; **report the final score when all papers for the case study are ready.** Corpus size is constrained by processing time: each study takes on the order of ~15 min for full processing, so running all 142 NT BUILD 492 references would require many hours; the paper can report on a feasible subset (e.g. stratified sample or as many as time/resources allow) and give the quality/grounding/table score for that final N.

Schema **extraction rates** (e.g. "Reference 100%, Water_Binder_Ratio 82%") and the **Validated Data** view with row/column highlighting are part of the same idea: **automated, multi-metric quality signals** to guide where manual review is most useful.

---

## How to describe it in the paper

**Methods (one paragraph):**  
"In addition to rule-based validation, we run an enhanced validation pipeline: source grounding (cell-level presence in PDF text), row-count verification per source, column-level coverage and outlier metrics, error classification, an LLM-generated quality report with score and recommendations, an LLM-based objective data assessment (scientific consistency), and cell-level scoring. This pipeline does not replace manual validation; it identifies high-risk sources and columns for expert review."

**Discussion (one sentence):**  
"We combine automated checks (grounding, row count, rules, AI report) with manual validation for critical datasets; the former reduces the burden on experts by flagging specific papers and fields."

---

## Chunked extraction and the "orange bullets" (feedback loop)

**When chunked extraction is used:** Only for papers where **simple row counting** indicates a **large number of rows** (so a single extraction call is not used). The pipeline splits the requested rows into batches (e.g. ~40 rows per batch) and extracts in chunks.

**What the orange bullets mean (from your screenshot):** Sources marked **Partial** or **Row Mismatch** (and optionally **Empty**) are the ones where the extracted row count did *not* match the expected count from row counting. They act as a **feedback loop**: they show where extraction was only partially successful (or failed). Those sources are the ones to target for manual review, re-run with different settings, or schema refinement.

**For the paper — Methods:** "We use chunked extraction only when row-counting indicates a large number of rows; a single-call extraction is used otherwise. Sources where the extracted count still does not match the expected count (flagged in the pipeline as Partial or Row Mismatch) are identified for manual review or re-extraction."

---

## Multi-LLM comparison and computation time

- Your run used **Gemini only**: 41 API calls, ~151.6 min total, avg ~222 s per call, max ~600 s.
- The **Read timed out** errors on chunked batches (10, 11, 12, 17, 2, 3) explain part of the row count shortfalls: when the LLM times out, those batches return 0 rows.
- You have **four LLM providers** configured (API keys in settings): OpenAI, Gemini, Anthropic, DeepSeek. Comparing multiple LLMs on the same 15-PDF run will let you report:
  - **Computation time** (total wall-clock, avg/max per call) per provider/model.
  - **Robustness** (e.g. timeout rate, row-count match rate) per provider/model.

That gives you a clear "LLM comparison" subsection in Results and a practical recommendation (e.g. which model is faster or more stable for chunked extraction).

---

## Summary

- **Manual validation:** Still needed; frame as complement to automated checks.
- **Enhanced validation:** Source grounding + row count + column metrics + error classification + AI report + objective assessment + cell scoring; document in Methods. Do **not** headline low scores (e.g. 35/100); use metrics to describe the pipeline and to target manual review.
- **Corpus and score:** 15 papers were a start; you are including more papers per NT BUILD 492. Report the **final score when all papers for the case study are ready**. Each study is ~15 min full processing, so 142 studies ≈ 35 h; use a feasible N (subset/sample) and report the score on that N.

- **Impact angle (defensible):** The **pipeline time is quantifiable** (e.g. 142 studies in ~35 h, ~15 min per study); report that. The **human comparison is subjective** (4–6 months depends on who, how many hours/week, what exactly is counted) and can be attacked by reviewers. **Options:** (1) **Lead with pipeline time only:** "We process N studies in approximately X hours." (2) **Conservative lower bound:** "Even under a conservative estimate of 1 hour per study for manual extraction, 142 studies would require 142+ hours; the pipeline completes in ~35 hours." No subjective "months" claim. (3) **Cite a source:** If you find a paper that reports person-time for manual extraction in a similar domain, cite it. (4) **Soften:** "The pipeline substantially reduces the time required compared to manual extraction and enables rapid assembly of durability datasets for LCA and meta-analysis" — without giving a specific human number.
- **Chunked extraction:** Used only when simple row counting indicates many rows; orange bullets (Partial / Row Mismatch) = feedback that extraction didn't match → target those for manual review or re-run.
- **Multi-LLM:** Use your existing API keys and same run setup to compare time and robustness across providers for the paper.
