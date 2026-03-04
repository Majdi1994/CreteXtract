# Final submission package — definitive checklist

This is the **finalized set of detail** for submission: what files form the package, what remains to be done, and where everything lives.

---

## 1. Final package contents

| Item | File | Description |
|------|------|-------------|
| **Main manuscript** | `paper/MANUSCRIPT_FINAL.md` | Full main text (Title → References) with SI cross-references. Word target: ≤8,000. |
| **Supplementary Information** | `paper/SUPPLEMENTARY_INFORMATION.md` | Appendix: Notes 1–5, Tables S1–S4 (prompts, full schema, per-source list, corpus list, caching, baselines, tolerances). |
| **This checklist** | `paper/FINAL_SUBMISSION_PACKAGE.md` | Master list of files and to-dos. |

**Supporting docs (for you, not for submission):**
- `paper/FINAL_STRUCTURE.md` — Section and figure/table order.
- `paper/MAIN_VS_APPENDIX.md` — What stays in main vs SI.
- `paper/READINESS_AND_IMPACT.md` — Readiness score and impact discussion.
- `paper/ELITE_EVALUATION_RESPONSE_AND_REVISION_PLAN.md` — Elite evaluation action map.
- `paper/MANUSCRIPT_CODE_ALIGNMENT.md` — Manuscript vs code alignment.
- `paper/REFERENCES.md`, `paper/CANDIDATE_REFERENCES_*.md` — For populating References.

---

## 2. Supplementary Information — quick map

| SI item | Content |
|---------|---------|
| **Note 1** | Full extraction prompt (NT BUILD 492) — copy-paste ready. |
| **Note 2** | Full validation prompt (NT BUILD 492) — copy-paste ready. |
| **Note 3** | Caching and reproducibility (cache keys, invalidation, determinism, model versions). |
| **Note 4** | Baseline implementation details (rule-based, BERT-NER conceptual). |
| **Note 5** | Evaluation tolerances and matching definitions (numeric, string, grounding, row-level). |
| **Table S1** | Full NT BUILD 492 schema (extended fields). |
| **Table S2** | Per-source extraction outcomes (full listing) — fill from pipeline. |
| **Table S3** | Extended validation rules (optional). |
| **Table S4** | Corpus document list / paper IDs — fill from corpus. |

---

## 3. What you must do before submission (finalized to-do)

### Blocking (must have)

| # | Task | Where |
|---|------|--------|
| 1 | **Run the pipeline** on NT BUILD 492 corpus (e.g. 10–30+ papers). | Your environment |
| 2 | **Replace all placeholders** in main manuscript: [N], [X], [Y], [MATCH_RATE], [T], [delta], etc. | `MANUSCRIPT_FINAL.md` |
| 3 | **Fill result tables:** Table 1 (summary), Table 2, Table 4, Table 6, Table 7. | `MANUSCRIPT_FINAL.md` |
| 4 | **Fill Supplementary Table S2** (per-source outcomes) and **Table S4** (corpus list). | `SUPPLEMENTARY_INFORMATION.md` |
| 5 | **Populate References** (≤70) and cite in text. | `MANUSCRIPT_FINAL.md` + REFERENCES.md |
| 6 | **Create and insert Figures 1–9** at cited locations. | `MANUSCRIPT_FINAL.md` (or separate figure files) |
| 7 | **Set [website URL]** in Code availability to live tool or “upon publication”. | `MANUSCRIPT_FINAL.md` |

### Recommended

| # | Task |
|---|------|
| 8 | Add confidence intervals or simple statistics for method comparison (Table 4). |
| 9 | One short “key results” sentence in Discussion with headline numbers. |
| 10 | Proofread; check word count (main ≤8,000; total ≤12,000 with refs). |
| 11 | Export main manuscript to target format (e.g. DOCX/PDF) and SI to separate file(s) per journal instructions. |

### Optional

| # | Task |
|---|------|
| 12 | Ablation: with/without gating, with/without grounding → add to Results or SI. |
| 13 | Supplementary: example schema Excel, example validation config JSON. |
| 14 | Pre-registration or data/code DOI if required. |

---

## 4. File locations (finalized)

```
paper/
├── MANUSCRIPT_FINAL.md          ← Main manuscript (submit this as main text)
├── SUPPLEMENTARY_INFORMATION.md ← Appendix (submit as SI)
├── FINAL_SUBMISSION_PACKAGE.md  ← This checklist
├── FINAL_STRUCTURE.md           ← Section/figure/table order
├── MAIN_VS_APPENDIX.md          ← What goes where
├── REFERENCES.md                ← Build reference list here
├── MANUSCRIPT_DRAFT.md          ← Working draft (can sync with FINAL)
├── MANUSCRIPT_FOR_LLM_REVIEW.md ← Copy for LLM evaluation
└── ... (other paper docs)
```

---

## 5. One-sentence summary

**Main manuscript:** `paper/MANUSCRIPT_FINAL.md` — complete main text with SI refs; placeholders to be replaced after pipeline run.  
**Appendix:** `paper/SUPPLEMENTARY_INFORMATION.md` — Notes 1–5 and Tables S1–S4 (prompts, schema, per-source, corpus, caching, baselines, tolerances).  
**Finalized detail:** This file (`FINAL_SUBMISSION_PACKAGE.md`) — package contents, SI map, and submission checklist in one place.

Once placeholders are filled, figures and references are in place, and the word count is within limit, the package is ready to submit.
