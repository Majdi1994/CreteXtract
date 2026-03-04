# Elite Evaluation Response & Revision Plan

This document captures the **MASTER ELITE PAPER EVALUATION** applied to the manuscript and maps each finding to concrete actions: what to change in the manuscript now (no pipeline run) vs after results exist, and what to add to code/docs for reproducibility.

**Status:** Section A (manuscript fixes that do not require pipeline runs) has been applied to both `MANUSCRIPT_DRAFT.md` and `MANUSCRIPT_FOR_LLM_REVIEW.md`. Sections B–D remain to be done when you have results and release plans.

---

## Summary of evaluation

| Stage | Main message |
|-------|----------------|
| **Structural (1–10)** | Title/abstract/contribution need sharpening; Results/figures/tables are placeholders → unpublishable as-is. Methodology strong but needs reproducibility locks. |
| **Mechanistic (2)** | Pipeline is procedural, not causal; add error taxonomy + interventions + ablations. |
| **Novelty (3)** | Pick one core mechanism (gating vs validation/grounding); prove it. |
| **Citation (4)** | Low–solid now; 150+ needs open artifacts + multi-method generalization. |
| **Gaps (5)** | Critical: placeholders, no figures, weak data availability, unclear novelty, underspecified grounding, risky “no prior” claims. Strategic: ablations, error taxonomy, release package. |
| **Final (6)** | Leadership 52/100; top Q1: No (currently). With results + artifacts: Borderline → Yes. |

**Blunt truth:** Manuscript is in proposal state. Path to elite = lock one novelty claim → run evaluation → publish artifacts → prove generalization.

---

## Action map: what to do when

### A. Now (manuscript + docs only — no pipeline run)

| Evaluator fix | Action | File(s) |
|---------------|--------|---------|
| **Title** — encode schema-lock + multi-level validation + auditable gating; NT 492 as case study | Reword title to signal mechanism + domain. | MANUSCRIPT_DRAFT.md, MANUSCRIPT_FOR_LLM_REVIEW.md |
| **Abstract** — add 2–3 quantitative *slots* (row-count %, F1 range, grounding %, time/paper, baseline delta) | Keep structure; add explicit “We report: row-count match X%, column F1 Y–Z%, grounding W%, time T min/paper; vs baselines …” with [PLACEHOLDER] where numbers go. | Both manuscripts |
| **Introduction** — precise failure taxonomy (table hierarchy, mixed units, method-lock, row identity, SCM, multi-table, grounding/hallucination) + map pipeline to it | Add short subsection or paragraph: “Prior work fails on: (1) … (2) … Our pipeline addresses these via …” | Both manuscripts |
| **Contribution** — one primary claim (A: row-count gating; B: NL rules + grounding). Rest = supporting | Add one sentence stating the primary mechanism; reframe rest as “supporting” or “enabling”. | Intro + Discussion (both) |
| **Methods** — lock model versions, deterministic settings, token/chunk policy, *grounding metric definition*, rule-execution safety | Add subsection or bullet list: model IDs, temperature/max_tokens, chunk policy; define grounding (substring match? fuzzy? numeric tolerance?); one sentence on rule execution safety. | Methods in both manuscripts |
| **Metrics** — define matching formally; tolerances for units/rounding | Add “Evaluation criteria” sub-subsection or extend existing: row-level match (exact vs within-tolerance); column-level; tolerances for numeric and string. | Both manuscripts |
| **Discussion** — reframe: where LLMs fail; where our mechanism reduces risk; what guarantees we can/cannot make | Replace vague hope with: (1) fundamental limits, (2) where gating/grounding/rules help, (3) what we do not guarantee. | Both manuscripts |
| **Conclusion** — state what changed in the world, backed by numbers (placeholders OK for now) | Add short “Conclusion” with one sentence: “We showed that [mechanism] yields [X], [Y], [Z] [with placeholders]; this enables …” | Both manuscripts |
| **Data/Code availability** — move off “reasonable request”; commit to dataset + prompts + schema + rules + evaluation scripts (or manifest + snippets) | Reword to: we will publish [list]; or “upon acceptance we will release …”; remove “on reasonable request” as sole option. | Both manuscripts |
| **“No prior approach”** — soften to avoid reviewer pushback | Replace “no established pipeline” / “no prior approach” with “no published pipeline that combines X, Y, Z in civil engineering durability” and cite closest work. | Intro, Discussion (both) |

### B. After pipeline run (with real numbers)

| Evaluator fix | Action |
|---------------|--------|
| **Results** — fill all placeholders and tables | Replace every [N], [X], [MATCH_RATE], etc.; fill Tables 1, 2, 4, 6, 7. |
| **Abstract** — insert actual numbers | Replace quantitative slots with real row-count %, F1, grounding %, time, baseline delta. |
| **Figures** — render and insert | At least: (1) end-to-end performance, (2) gating ablation, (3) error taxonomy + mitigation. Reduce to 5–7 figures if too many workflows. |
| **Conclusion** — back with real numbers | Replace placeholders in conclusion with reported values. |

### C. Strategic (strengthen paper)

| Evaluator upgrade | Action |
|-------------------|--------|
| Ablation suite | With/without gating, with/without grounding, with/without rule compilation; chunk-size sensitivity. Run and add subsection + figure. |
| Error taxonomy | Quantify failure modes (conversion, row identity, hallucination, truncation) and how each module reduces them; one table + one figure. |
| Generalization | Run on 2–3 test methods (e.g. NT 492 + one other); add subsection or companion results. |
| Release package | Publish: schema templates, prompts, rule configs, evaluation scripts; reproducible subset of PDFs or document IDs + extracted snippets. |
| Baseline comparisons | Implement or source rule-based and BERT-NER baselines; report Table 4 with real numbers. |

### D. Reproducibility (code + config)

| Item | Where |
|------|--------|
| Exact model versions and provider IDs | config.py or README; manuscript Methods. |
| Deterministic settings + seeds | Document in Methods; ensure temperature=0 and seed where applicable. |
| Grounding metric definition | validation/source_grounding.py + manuscript: exact substring vs fuzzy vs numeric tolerance. |
| Rule execution safety | generate_validation_config.py + manuscript: “zero tolerance” + threat model (no arbitrary code execution). |

---

## Target journal after revision

Evaluator’s view:

- **With placeholders only:** Unpublishable at any serious journal.
- **With full results + open artifacts:** Borderline → Yes for top Q1; Nature Comms still a stretch unless broad/generalizable impact is shown.
- **With benchmark + open release + multi-method:** High citation potential (70% for 150+).

Recommendation: Complete A (manuscript fixes now) → run pipeline → complete B → then decide between **Nature Communications** (aim high, accept risk) vs **Automation in Construction** / **Science of the Total Environment** (strong fit, faster track) vs **Data in Brief + companion method paper** (data + method split). Use the evaluator’s “give me 20–30 papers’ outputs” offer to calibrate once you have real numbers.

---

## Next step

Apply **Section A** edits to both manuscript files so the structure, contribution, methodology precision, and data availability align with the elite evaluation. Placeholders remain where numbers are needed; no fake data.
