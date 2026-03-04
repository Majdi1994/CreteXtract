# Ground truth and validation for the NT BUILD 492 case study

## Ground-truth source

- **Paper:** Razmi, A., Bennett, T., Xie, T., & Visintin, P. (2025). A phenomenological model for chloride diffusion coefficient in concretes with traditional and blended binders and alternative fillers. *Construction and Building Materials*, 461, 139783. https://doi.org/10.1016/j.conbuildmat.2024.139783  
- **Full dataset (ground-truth table):** The paper’s **Supplementary Material A** is an integrated Excel dataset. The same structure is available as **Data.xlsx** (path: `Physics-Informed ML models\NT Build 492\Data.xlsx`). It contains **2627 rows** (one per observation) and columns for mix design (binders, aggregates, water), test conditions, Dnssm, reference, etc.
- **Reference list (146 sources):** **Data.csv** (path: `Physics-Informed ML models\NT Build 492\Data.csv`) has **147 lines**: one header row (“References”) and **146 data rows**, each a full citation string for one of the 146 source papers. Use this to align pipeline PDFs with the corpus and to match extracted rows to the correct source.
- **Content of the full ground truth:** **2627 observations** of non-steady-state chloride migration coefficient (Dnssm) from **146 source papers**, all using NT Build 492. Covers NAC, RAC, LWAC; mix design, test conditions, and Dnssm.

## File summary

| File        | Rows   | Content |
|------------|--------|--------|
| **Data.xlsx** | 2627 (+ header) | Full ground-truth table: one row per observation; columns for reference, mix design, Dnssm, test conditions, etc. (Supplementary Material A). |
| **Data.csv**  | 146 (+ header) | Reference list only: one column “References”, one full citation per row for each of the 146 source papers. |

## How you use it for validation

1. **Razmi et al. (2025)** is the reference that “integrated all the Excel files and references” for NT BUILD 492—so it defines both the **corpus** (the 146 studies) and the **ground-truth table** (2627 rows in Data.xlsx / Supplementary Material A).
2. You run the pipeline on (a subset of) the **same source PDFs** that underlie Razmi et al.’s dataset.
3. You compare pipeline output to the **ground truth** (Data.xlsx):
   - **First:** row count per source (or per study)—exact match is the first-level validation.
   - **Then:** per-column, per-row, per-mix, per-study checks as you already do.
4. You do **not** show bad scores head-on in the paper; you report final metrics when the corpus is ready (e.g. expanding toward ~100 studies). Validation strategy is: row count first, then the rest, with manual review where needed.

## In the manuscript

- **Cite Razmi et al. (2025)** when you justify the NT BUILD 492 case study and when you describe the corpus and the validation reference.
- **Describe the process:** “We validate extraction against the integrated dataset of Razmi et al. (2025) (2627 observations from 146 papers). Validation is performed first at the level of row count, then per column, row, mix, and study.”
- **Do not** name “Data.xlsx” in the manuscript; refer to “the integrated dataset” or “Supplementary Material A” of Razmi et al.
