# Readiness Score & Impact Assessment

**Manuscript:** A method for extracting chloride migration data from literature for durability and sustainability  
**Target:** Nature Communications (civil engineering / sustainability)

---

## 1. Readiness score (0–100)

| Category | Weight | Score (0–100) | Weighted | What’s done / missing |
|----------|--------|----------------|----------|------------------------|
| **Manuscript structure** | 20% | 90 | 18 | Abstract, Intro, Methods, Results, Discussion, Data/Code sections in place; figures/tables embedded. |
| **Methods completeness** | 15% | 85 | 12.75 | Pipeline, schema, prompts, validation, baselines described. Evaluation protocol could be slightly clearer. |
| **Results filled** | 25% | 15 | 3.75 | **Critical gap.** All metrics and Tables 1, 2, 4, 6, 7 are placeholders. No real numbers yet. |
| **Figures** | 10% | 20 | 2 | Captions written; no actual figures (flowcharts, charts) drawn yet. |
| **References** | 10% | 5 | 0.5 | Section says “To be populated.” No reference list. |
| **Data & code statements** | 5% | 70 | 3.5 | Data/code availability written; web tool URL and repository/upon-request need finalisation. |
| **Pipeline actually run** | 15% | 0–80* | * | *Depends on you: 0 if not run, up to 80 if run on full/representative corpus with validation. |

**Current overall readiness (assuming pipeline not yet run):**  
**≈ 40 / 100** — solid draft, not submission-ready.

**If you run the pipeline and fill Results + refs + figures:**  
**≈ 75–85 / 100** — submission-ready; remaining points are polish (figures quality, response to referees).

---

## 2. Readiness checklist — what to do, in order

### Must do (blocking submission)

| # | Task | Effort | Status |
|---|------|--------|--------|
| 1 | **Run the pipeline** on your NT BUILD 492 corpus (at least 10–20 papers to start). | Days–weeks | ☐ |
| 2 | **Fill all [PLACEHOLDER] values** in Results (and Methods where needed) with real numbers. | 1–2 days | ☐ |
| 3 | **Populate Tables 1, 2, 4, 6, 7** with actual data from your run(s). | 1 day | ☐ |
| 4 | **Write the reference list** (target ≤70). Include Razmi et al. 2025, Dagdelen et al., ChemDataExtractor, key durability/LCA papers. | 1–2 days | ☐ |
| 5 | **Create the 9 figures** (flowcharts, workflow diagrams, comparison chart, explainability example, per-column performance). | 2–5 days | ☐ |
| 6 | **Set the web tool URL** in Code Availability (or state “upon publication” if not live yet). | Minutes | ☐ |

### Should do (strengthens the paper)

| # | Task | Effort |
|---|------|--------|
| 7 | Run **baseline comparisons** (rule-based, BERT-NER if feasible) so Table 4 has real numbers. | 1–2 weeks |
| 8 | Add **confidence intervals or simple stats** when comparing methods (e.g. F1 ± interval). | Half day |
| 9 | **One short “key results” paragraph** in Discussion with headline numbers. | Half hour |
| 10 | **Proofread** and check word count (main text ≤8,000; total ≤12,000 with refs). | 1 day |

### Nice to have

| # | Task |
|---|------|
| 11 | Supplementary: example schema file, example prompts, sample validation report. |
| 12 | Short user guide or tutorial for the web tool. |
| 13 | Pre-registration or data/code DOI if required by journal. |

---

## 3. Will this be a “revolutionary success” in civil engineering?

Short answer: **it can be a high-impact, field-advancing contribution**, especially if you position it clearly and deliver the evidence. Whether it is called “revolutionary” depends on adoption and follow-up work; your paper can be the **foundation** for that.

### Why it has real impact potential

1. **First-mover in civil engineering durability**  
   There is no established, published pipeline that combines schema-driven PDF extraction + LLMs + multi-level validation + explainability for a specific durability test (e.g. NT BUILD 492). You are filling that gap.

2. **Solves a real bottleneck**  
   Manual extraction of durability data is slow and does not scale. A usable, validated route from PDFs to structured data supports:
   - systematic reviews and meta-analyses  
   - LCA and sustainability standards  
   - data-driven models and service-life research  

3. **Method is the contribution**  
   The value is the *approach* (schema + prompts + validation + human-in-the-loop), not only one dataset. That makes it reusable and extensible to other tests (RCPT, diffusion, etc.) and other domains.

4. **Accessibility**  
   A free web tool (no code download required) lowers the barrier for researchers and practitioners. That increases the chance of adoption.

5. **Explainability and human-in-the-loop**  
   Logic/reasoning for mismatches and targeted manual review support trust and auditability, which matter for engineering and standards.

### Why “revolutionary” is the wrong bar (and what to aim for instead)

- **“Revolutionary”** usually implies a sudden, field-wide change in how everyone works. That depends on:
  - adoption by many groups  
  - replication and extension by others  
  - time (years, not months)  

- Your paper **can**:
  - be **influential**: first clear, reproducible method in this niche.  
  - be **useful**: people use the web tool and the workflow for real projects.  
  - **enable** later “revolutionary” impact if the community builds on it (e.g. other test methods, other domains, integration into standards).

So: **frame it as an important, field-advancing contribution and a foundation for broader impact**, not as “revolutionary” in the abstract.

### What would maximise impact

| Action | Why it helps |
|--------|----------------|
| **Publish in a strong journal** (e.g. Nature Communications) | Visibility and credibility. |
| **Make the web tool robust and easy to use** | Adoption by researchers who will not read the code. |
| **Report clear, honest numbers** (precision, recall, row-count match, review time) | Trust and reproducibility. |
| **Release schema/prompts/templates** (e.g. via tool or SI) | Others can replicate and extend. |
| **Engage the durability/LCA community** (talks, workshops, social media) | Uptake and follow-up work. |
| **Extend to other test methods** (e.g. RCPT, diffusion) in a follow-up | Shows generality; more citations and use. |

---

## 4. Realistic impact summary

- **Likely:** A **high-quality, citable methods paper** that becomes a **go-to reference** for “LLM-based extraction of durability data from PDFs” and “human-in-the-loop extraction in civil engineering.”
- **Possible:** **Wide adoption** of the web tool and the workflow for systematic reviews, LCA, and meta-analysis in concrete durability.
- **If the community embraces it:** A **foundation for a larger shift** toward data-driven, literature-derived durability and sustainability assessment — that could later be described as transformative.

**Bottom line:**  
Treat it as a **strong, foundational contribution** with real potential to advance the field. Do not oversell it as “revolutionary” in the manuscript; let the results, the tool, and the community response speak. Focus on **readiness**: run the pipeline, fill the results, add references and figures, then submit. That is the single most important step toward impact.

---

## 5. One-page “what to do now”

1. **Run the pipeline** on at least 10–20 NT BUILD 492 papers (or your chosen subset).  
2. **Collect outputs** needed for Tables 1, 2, 4, 6, 7 and for all [PLACEHOLDER]s.  
3. **Replace every placeholder** in the manuscript with real numbers.  
4. **Write the reference list** and cite in text.  
5. **Draw the 9 figures** and insert them.  
6. **Set [website URL]** (or “upon publication”).  
7. **Proofread**, check word count, then **submit**.

**Current readiness: ~40/100. After steps 1–7: ~75–85/100 (submission-ready).**
