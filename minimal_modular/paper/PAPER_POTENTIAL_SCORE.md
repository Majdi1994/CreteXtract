# Paper Potential Score — Full Assessment

**Purpose:** A single score card covering all aspects of the paper’s potential for success (e.g. in Nature Communications). Scores are out of 10; **overall potential** is a weighted view, not a simple average.

---

## Why 7.5 is not “low”

**7.5/10 = strong potential, not a weak paper.** The number is pulled down mainly by two things that are **still to do**, not by the quality of your idea or framing:

1. **Evidence & results (5/10)** — You don’t yet have the final numbers (N studies, row-count match rate) or a gold-standard table (precision/recall or agreement). The *design* for validation is strong; the *reported evidence* is still placeholder. Once you add that, this aspect can move to 7–8.

2. **Actionability / completeness (6/10)** — Some pieces are still missing (figure, polished prose, data/code statements). That’s normal before submission. It doesn’t mean the paper is bad.

**What’s already strong (8–9/10):** problem, importance, novelty, civil-engineering angle, structure, honesty, PhD alignment. Those are the hard parts to get right, and they’re in good shape. The rest is execution: run the pipeline, fill the tables, add one evaluation table, draw the figure, tighten the text. So 7.5 = “**good idea, clear plan, strong framing; finish the evidence and presentation and you’re in the 8–8.5 range**.” It is not a verdict that the paper is low quality.

---

## 1. Problem & importance (9/10)

| Criterion | Score | Notes |
|-----------|--------|--------|
| Real problem | 9 | Durability data locked in PDFs; manual extraction doesn’t scale; industry doesn’t share data. Well articulated. |
| Stakeholder need | 9 | LCA, service-life, meta-analysis, ML all need structured durability data. Clear civil-engineering and sustainability relevance. |
| Scope | 9 | Focused on PDF extraction and one test method (NT BUILD 492); not overclaimed. |

**Aspect total: 9/10** — The “why this matters” is strong and fits a civil-engineering-led story.

---

## 2. Novelty & gap (8/10)

| Criterion | Score | Notes |
|-----------|--------|--------|
| Gap in civil engineering | 9 | No established pipeline in the literature for schema + LLM + multi-level validation for durability test methods. |
| Novel combination | 8 | Schema + prompts + Surya + LLM + row-count gating + natural-language validation rules + source grounding. Not a single new algorithm, but a new orchestration for this domain. |
| Prior work cited | 8 | ChemDataExtractor, Dagdelen, Polak, Moreira-Filho, etc. Positioned clearly. |

**Aspect total: 8/10** — Clear gap and novel combination; wording as “method”/“pipeline” is appropriate.

---

## 3. Rigor & methods (7/10)

| Criterion | Score | Notes |
|-----------|--------|--------|
| Method description | 8 | Pipeline (schema → PDF-to-text → row count → extraction → validation) is well defined; Methods layout exists. |
| Reproducibility | 7 | Caching, same inputs → same run; code/schema/prompts can be shared. Data availability and code deposit need to be finalised. |
| Validation design | 8 | Row count → column → row → mix → study; ground truth (Razmi et al.) defined. Logic is sound. |
| Statistical / quantitative depth | 5 | No precision/recall or formal agreement metrics yet; depends on gold-standard evaluation. |

**Aspect total: 7/10** — Methods and validation design are strong; adding a gold-standard evaluation would raise this.

---

## 4. Evidence & results (5/10)

| Criterion | Score | Notes |
|-----------|--------|--------|
| Current evidence | 5 | Initial N (e.g. 15 studies); processing time (~15 min/study); row-count match/mismatch. No final N or headline metrics yet. |
| Gold-standard evaluation | 3 | Not yet done (manual verification + precision/recall or agreement). This is the main missing piece for reviewers. |
| Tables & figures | 5 | Table 1 (per-source), Table 2 (aggregate), Figure 1 (pipeline) are planned; content still placeholder or partial. |
| Honesty / limitations | 9 | No headline bad scores; limitations (PDF-to-text, layout, figures) stated; partial/row-mismatch cases acknowledged. |

**Aspect total: 5/10** — Story and framing are good; evidence and gold-standard evaluation need to catch up.

---

## 5. Presentation & structure (8/10)

| Criterion | Score | Notes |
|-----------|--------|--------|
| Title | 8 | Options exist; ≤15 words; civil-engineering / durability led. |
| Abstract | 8 | ~195 words; “Here we show”; method + case study + validation; fits Nature. |
| Section order | 9 | Title → Abstract → Introduction → Results → Discussion → Methods → Data/Code → Refs. Matches Nature Communications. |
| Word limits | 8 | Aware of limits (abstract 200, main text 5000, methods 3000, refs 70). |
| One clear message | 8 | “Method (pipeline) for structured durability data from PDFs; case study NT BUILD 492; multi-level validation.” |

**Aspect total: 8/10** — Structure and presentation are in good shape; prose still needs polishing.

---

## 6. Fit for Nature Communications (7/10)

| Criterion | Score | Notes |
|-----------|--------|--------|
| Scope | 8 | Domain-led (civil/durability) with a clear method; fits “important advances within a discipline.” |
| Broad interest | 6 | Strong for durability/LCA/sustainability; moderate for general materials/data science. |
| Reproducibility | 7 | Design supports it; data/code statements need to be concrete. |
| Impact narrative | 8 | “Foundation for data aggregation in civil engineering”; extensible to other test methods. |

**Aspect total: 7/10** — Good fit; impact and reproducibility can be strengthened with results and availability.

---

## 7. PhD & committee alignment (9/10)

| Criterion | Score | Notes |
|-----------|--------|--------|
| Civil engineering first | 9 | Problem = durability data; method = pipeline; contribution = to civil engineering. |
| Thesis coherence | 9 | Directly supports thesis (durability, sustainability, data for LCA/ML). |
| Committee / defense | 9 | Framing chosen to avoid “PhD in software”; examiners see a civil-engineering contribution. |

**Aspect total: 9/10** — Very well aligned with PhD and committee expectations.

---

## 8. Actionability & completeness (6/10)

| Criterion | Score | Notes |
|-----------|--------|--------|
| What’s done | 8 | Full layout, abstract draft, intro/result/discussion/methods outlines, refs, ground truth, framing, proof docs. |
| What’s missing | 4 | Real N and metrics; gold-standard evaluation; Figure 1 (final); polished prose; data/code availability text; optional supplementary. |
| Roadmap clarity | 9 | WHAT_ELSE_TO_MAKE_IT_A_SUCCESS.md and NATURE_SUCCESS_FRAMING.md give a clear next steps. |

**Aspect total: 6/10** — Plan and structure are strong; execution (numbers, evaluation, figures, prose) is still to do.

---

## Overall potential score

| Aspect | Score ( /10) | Weight | Weighted |
|--------|--------------|--------|----------|
| 1. Problem & importance | 9 | 1.2 | 10.8 |
| 2. Novelty & gap | 8 | 1.1 | 8.8 |
| 3. Rigor & methods | 7 | 1.0 | 7.0 |
| 4. Evidence & results | 5 | 1.3 | 6.5 |
| 5. Presentation & structure | 8 | 0.9 | 7.2 |
| 6. Fit for Nature Communications | 7 | 1.0 | 7.0 |
| 7. PhD & committee alignment | 9 | 0.9 | 8.1 |
| 8. Actionability & completeness | 6 | 0.7 | 4.2 |

**Weighted total (max 10):** (10.8 + 8.8 + 7.0 + 6.5 + 7.2 + 7.0 + 8.1 + 4.2) / 8 ≈ **7.5 / 10**

**Simple average:** (9+8+7+5+8+7+9+6) / 8 = **7.4 / 10**

---

## Summary

- **Strengths:** Problem, importance, novelty, civil-engineering framing, structure, and honesty are all strong (roughly 8–9/10). The paper has clear potential.
- **Main gaps:** Evidence and results (5/10): need real N, processing time, row-count match rate, and especially a **gold-standard evaluation** (precision/recall or agreement). Completeness (6/10): figure, final prose, data/code statements.
- **Overall potential:** **~7.5 / 10** — Good chance of success **if** you add the missing evidence (numbers + gold-standard table) and finish presentation (figure, prose, availability). Without that, reviewers will ask for more; with it, the score would likely sit in the 8–8.5 range.

**One sentence:** The paper has strong potential (problem, novelty, framing, structure); realising it depends on completing the results and evaluation and tightening the presentation.
