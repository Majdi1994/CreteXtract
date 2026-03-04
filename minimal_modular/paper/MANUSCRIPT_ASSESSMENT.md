# Manuscript Assessment — Nature Communications Draft

**Manuscript:** A method for extracting chloride migration data from literature for durability and sustainability  
**Target journal:** Nature Communications  
**Assessment date:** [Current]  
**Assessor:** Internal review (pre-submission)

---

## Overall score (pre-submission draft)

| Criterion | Score (1–5) | Weight | Weighted |
|-----------|-------------|--------|----------|
| Significance / novelty | 4 | 1.2 | 4.8 |
| Clarity / structure | 4.5 | 1.0 | 4.5 |
| Methods | 4.5 | 1.0 | 4.5 |
| Results (design + completeness) | 2.5 | 1.2 | 3.0 |
| Discussion | 4 | 0.8 | 3.2 |
| Figures and tables | 4 | 0.6 | 2.4 |
| Completeness (refs, data, code) | 3 | 0.6 | 1.8 |

**Weighted average: ~3.6 / 5**  
**Rough equivalent:** Strong draft for submission once results are filled; currently **not submission-ready** because Results are placeholders.

---

## 1. Significance and novelty (4/5)

**Strengths**
- Clear gap: no established pipeline in civil engineering combining schema-driven PDF extraction, LLMs, and multi-level validation for a specific durability test method.
- Well-motivated application: NT BUILD 492, Razmi et al. (2025) ground truth, LCA/meta-analysis/sustainability.
- Method contributions are identifiable: row-count gating, constrained extraction, explainability (logic/reasoning/candidates), natural-language validation → executable rules, source grounding.
- Extensibility (other test methods, schemas) is stated and plausible.

**Weaknesses**
- Novelty would be stronger with explicit comparison to the Dagdelen et al. NERRE paper (e.g. fine-tuning vs prompt-only, domain difference).
- Quantified impact (e.g. time saved vs manual extraction) is missing until real numbers are in.

**Verdict:** Strong enough for a methods-focused Nature Communications submission if results and comparisons are solid.

---

## 2. Clarity and structure (4.5/5)

**Strengths**
- Order (Abstract → Introduction → Methods → Results → Discussion) is appropriate and easy to follow.
- Section and subsection headings are clear; flow from problem → gap → method → results → discussion is logical.
- Prose is continuous; no bullet-heavy “worksheet” feel in the main narrative.
- Figures and tables are embedded where they are first used.

**Weaknesses**
- Some long paragraphs (e.g. Methods overview) could be split for readability.
- Repetition between Introduction and Discussion (e.g. “schema- and prompt-driven”) could be trimmed.

**Verdict:** Structure and clarity are at a level suitable for submission.

---

## 3. Methods (4.5/5)

**Strengths**
- Pipeline is described in full: inputs, sequence (PDF→text, schema, row-count, extraction, validation), outputs.
- Schema (Table 3), prompt types (open vs constrained), row-count phase, validation (rules, grounding, levels) are all explained.
- Validation rules are illustrated with concrete examples (Table 5).
- Baselines (rule-based, BERT-NER) are defined; evaluation metrics are listed.
- Caching and reproducibility are addressed.
- LLM/inference details (temperature, max tokens, fine-tuning) are specified.

**Weaknesses**
- Exact evaluation protocol (train/val/test split, or which papers used for what) is not fully explicit.
- No statistical testing (e.g. confidence intervals, significance tests) mentioned for comparisons.
- BERT baseline implementation (data, training setup) is only briefly described.

**Verdict:** Methods are detailed and reproducible; minor additions (evaluation protocol, statistics) would strengthen.

---

## 4. Results (2.5/5) — critical gap

**Strengths**
- Results section is well designed: setup, extraction/validation performance, row-count gating, explainability, baseline comparison.
- Tables 1, 2, 4, 6, 7 and Figures 7, 8, 9 are appropriately planned.
- Narrative tells a coherent story (what was done, what was measured, what was compared).

**Weaknesses**
- **All quantitative results are placeholders** ([N], [MATCH_RATE], [LLM_PRECISION], etc.). No actual numbers.
- Table 1 has no rows; Tables 2, 4, 6, 7 only placeholder cells.
- Without real data, reviewers cannot judge performance, effect of row-count gating, or gain from explainability.
- Claims (“outperforming both baselines”, “reduced review time by approximately [TIME_REDUCTION]%”) are unsupported until filled.

**Verdict:** Results design is good, but the section is **not acceptable for submission** until placeholders are replaced with real run statistics and tables are populated. This is the main blocker.

---

## 5. Discussion (4/5)

**Strengths**
- Strengths (interpretability, human-in-the-loop, extensibility) are clearly stated.
- Limitations are addressed: parsing/formatting, hallucination, token limits, API vs self-hosted tradeoffs, PDF/layout variability.
- Comparison to prior work (ChemDataExtractor, LLM NERRE) is present.
- Future work (larger corpus, other test methods, zero/few-shot) is mentioned.
- Conclusion ties back to LCA, sustainability, and community reuse.

**Weaknesses**
- Discussion would be stronger with a short paragraph summarizing **actual** headline numbers (once available).
- Some paragraphs are long; one or two could be split.

**Verdict:** Discussion is solid; it will improve once key results are in and briefly summarized.

---

## 6. Figures and tables (4/5)

**Strengths**
- 9 figures and 7 tables meet and exceed the requested minimum.
- Figures are placed in the main text where they are first referenced.
- Captions describe content and purpose.
- Tables 3 and 5 (schema, validation examples) are filled; they add clarity.

**Weaknesses**
- Figures 1–9 are described in captions only; no actual artwork (diagrams/charts) yet.
- Tables 1, 2, 4, 6, 7 are empty or placeholder-only.
- Table order in Results (6, 7, then 1, 2) is slightly unintuitive; consider ordering 1 → 2 → 6 → 7 → 4 for narrative flow.

**Verdict:** Structure and number of figures/tables are good; content for Results tables and all figures must be produced.

---

## 7. Completeness (3/5)

**Strengths**
- Data availability and code availability statements are present.
- Author notes at the end list what to fill (placeholders, tables, figures).
- Word limit (8k main, 12k with refs) is stated.

**Weaknesses**
- **References:** “[To be populated]” — no reference list. Essential before submission.
- **Data/code:** Repository URL is placeholder; needs a real link or “upon request” clarity.
- **Results:** As above, all metrics and result tables are placeholders.

**Verdict:** Manuscript is incomplete for submission; references, data/code statements, and full Results are required.

---

## Summary scores (1–5 scale)

| Area | Score | Comment |
|------|--------|--------|
| Significance / novelty | 4.0 | Clear gap and method contribution; link to prior LLM-NERRE work could be sharper. |
| Clarity / structure | 4.5 | Clear flow and structure; minor trimming possible. |
| Methods | 4.5 | Detailed and reproducible; evaluation protocol and stats could be added. |
| Results | 2.5 | Design is good; **all numbers and result tables are placeholders**. |
| Discussion | 4.0 | Strong; will benefit from a short results summary once data exist. |
| Figures and tables | 4.0 | Good number and placement; figures need to be drawn, result tables filled. |
| Completeness | 3.0 | Refs missing; data/code placeholders; Results not filled. |

---

## Recommended actions (priority order)

1. **Run the pipeline** on the chosen corpus and collect:
   - Per-source outcomes (Table 1)
   - Aggregate metrics (Table 2)
   - Per-column precision/recall (Table 6)
   - Error-type counts (Table 7)
   - Baseline and LLM metrics (Table 4)
   - Row-count gating and explainability metrics (narrative placeholders)

2. **Replace all [PLACEHOLDER] values** in Results and, where needed, in Methods (e.g. [N] studies) with real numbers.

3. **Populate REFERENCES** (target ≤70); cite Razmi et al. (2025), Dagdelen et al. (LLM NERRE), ChemDataExtractor, and other cited work.

4. **Create figures:** Draw Figure 1 (pipeline), 2 (human-in-the-loop), 3 (schema), 4 (prompts), 5 (row-count phase), 6 (validation workflow), 7 (performance comparison), 8 (explainability example), 9 (per-column performance).

5. **Finalize Data and Code availability:** Add repository URL or clear “upon request” wording.

6. **Optional:** Add one short “Key results” paragraph in Discussion summarizing headline numbers; add confidence intervals or significance tests if comparing methods.

---

## Bottom line

- **As a draft:** The manuscript is **well structured**, with strong Methods and Discussion and a clear, ambitious design for Results. Figures and tables are well planned and embedded.
- **As a submission:** It is **not yet ready**. The main gap is **missing results**: all quantitative claims and result tables are placeholders. References are also missing.
- **Estimated readiness:** After filling Results with real data, populating references, and adding figures: **submission-ready** from a structure-and-content perspective. Overall score would then likely sit in the **4–4.5 / 5** range, assuming the observed performance and comparisons are strong.

**Current overall score: ~3.6 / 5 (strong draft, results and refs missing).**  
**Potential score after completion: ~4.2–4.5 / 5.**
