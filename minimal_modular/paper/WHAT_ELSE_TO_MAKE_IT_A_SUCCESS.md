# What Else You Need to Make This Paper a Success

**Target:** Nature Communications. **Angle:** Civil engineering first (durability, sustainability). **Ground truth:** Razmi et al. (2025), Data.xlsx / Data.csv.

---

## What You Already Have

- **Full manuscript layout** — `NATURE_COMMUNICATIONS_FULL_DRAFT_LAYOUT.md`: title options, abstract draft, intro/results/discussion/methods, data & code availability, refs, word limits.
- **Ground truth defined** — Razmi et al. (2025) + Data.xlsx (2627 rows) + Data.csv (146 refs); documented in `GROUND_TRUTH_AND_VALIDATION.md` and `REFERENCES.md`.
- **Framing** — Civil-engineering first; no headline bad results; validation = row count → column → row → mix → study; placeholders for final N and metrics.
- **Supporting docs** — Pipeline diagram and files, technologies list, prompt-engineering guide, framing vs general vs specialized, references list.
- **Honest narrative** — Limitations stated; expansion from 15 toward ~100 studies; manual review for flagged sources.

---

## What You Still Need (in order of impact)

### 1. **Results with real numbers** (high impact)

- **Run the pipeline** on more studies (aim for a clear N, e.g. 50–100 from the 146).
- **Fill the placeholders** in the draft:
  - Total number of studies processed.
  - Total rows extracted.
  - Total pipeline time (e.g. hours).
  - Row-count match rate (or “X of Y sources with exact row count”).
  - Short validation summary (e.g. how many sources full match vs partial vs flagged).
- **Put these in Table 1 (per-source)** and **Table 2 (aggregate)** in the Results section.

*Without this, the Results section stays generic and reviewers will ask for concrete outcomes.*

---

### 2. **Gold-standard evaluation** (high impact for credibility)

- **Manually verify a subset** of extracted data (e.g. 50–100 rows from 3–5 papers, or 100–200 cells).
- **Compute precision and recall** (or agreement %) at row or cell level vs the ground truth (Data.xlsx) or vs your manual check.
- **Add one table** in Results: e.g. “Precision / Recall (or agreement) vs manual verification (n = X rows).”

This is what comparable papers (e.g. Polak & Morgan, Dagdelen et al.) do. It turns “we validate at multiple levels” into “we report X% precision, Y% recall,” which strongly increases trust.

---

### 3. **Figure 1: pipeline diagram** (medium impact)

- **One clear flowchart** for the main text: Schema + Prompts + PDFs → PDF-to-text (Surya) → (optional row count) → extraction → parse/normalize → validation → outputs.
- You can base it on the Mermaid/text in `PIPELINE_DIAGRAM_AND_FILES.md` and redraw in PowerPoint, draw.io, or similar.
- Legend ≤350 words (Nature Communications).

---

### 4. **Polished prose** (medium impact)

- The layout has **bullet points and draft paragraphs**. Turn them into **continuous, submission-ready text** for:
  - **Abstract** (≤200 words, last sentence “Here we show…”).
  - **Introduction** (five paragraphs, no subheadings).
  - **Results** (three subsections with clear subheadings).
  - **Discussion** (short, no subheadings).
- One pass for **consistency**: Razmi et al. (2025) cited where needed; no file names (Data.xlsx/Data.csv) in main text; word counts within limits.

---

### 5. **Data and code availability** (required by journal)

- **Decide and implement:**
  - **Code:** Will you deposit the pipeline code in a repository (e.g. Zenodo, GitHub)? If yes, add the URL in Code availability. If “on request,” say so clearly.
  - **Data:** Extracted dataset—available on request, or in a repository? Reference Razmi et al. (2025) and their Supplementary Material A for the ground truth; state how readers can access *your* extracted outputs if applicable.
- **Write the Data and Code availability sentences** in the manuscript so they are specific, not placeholders.

---

### 6. **Supplementary material** (optional but helpful)

- **Suggested content:**
  - List of source papers (e.g. the 146 from Data.csv, or the subset you ran).
  - Schema: column names and short descriptions (no need to expose full prompts if you prefer not to).
  - Optional: one example of “good extraction” vs “flagged extraction” (schematic or anonymized) to illustrate limitations.
- Check Nature Communications’ current **Supplementary Information** guidelines and length limits.

---

### 7. **Cover letter** (when submitting)

- **One short paragraph:** Why this matters for civil engineering and durability (data bottleneck, no scalable method in the literature, your pipeline + validation).
- **One short paragraph:** Main result in one sentence (e.g. “We show that schema- and prompt-driven extraction with multi-level validation yields structured NT BUILD 492 data suitable for synthesis, with [e.g. X% row-count match over N studies].”).
- **One short paragraph:** Fit for Nature Communications (broad interest, reproducibility, applicability to other test methods and sustainability).

---

## Suggested order of work

| Step | Action | Outcome |
|------|--------|--------|
| 1 | Run pipeline on more studies (e.g. 50–100); record N, rows, time, row-count match | Real numbers for Tables 1 & 2 and Results text |
| 2 | Manual verification on a subset; compute precision/recall (or agreement) | One gold-standard table in Results |
| 3 | Draw Figure 1 (pipeline flowchart) | Main visual for the paper |
| 4 | Turn draft layout into full prose (Abstract, Intro, Results, Discussion) | Submission-ready main text |
| 5 | Finalize Data and Code availability; add Razmi et al. everywhere | Meets journal requirements |
| 6 | Optional: Supplementary (source list, schema, one example) | Extra clarity and reproducibility |
| 7 | Draft cover letter | Strong first impression for editors |

---

## Summary

You have the **structure**, **story**, **ground truth**, and **framing**. To make the paper a success you mainly need:

1. **Real results** (N, rows, time, row-count match, validation summary).  
2. **One quantitative evaluation** (precision/recall or agreement on a manually checked subset).  
3. **One pipeline figure** and **polished prose** for Abstract, Intro, Results, Discussion.  
4. **Concrete Data and Code availability** and a short **cover letter**.

If you tell me your current N and whether you already have any manual verification, I can draft the Results subsection text and the two tables (with placeholders or your numbers) and tighten the Abstract and Introduction into final prose.
