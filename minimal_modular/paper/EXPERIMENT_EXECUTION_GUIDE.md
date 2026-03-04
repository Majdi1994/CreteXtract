# Experiment Execution Guide — Master Index

**Purpose:** Quick reference to all guidance documents for medium-scale experiment execution and manuscript preparation

---

## 📋 Available Guidance Documents

### 1. **EXPERIMENT_DESIGN.md**
**Purpose:** Corpus selection, evaluation metrics, breakdown strategies

**Key Sections:**
- Corpus selection criteria (inclusion/exclusion, heterogeneity targets)
- Evaluation metrics (primary and secondary)
- Breakdown strategies (by table size, layout type, reporting format)
- Ground truth comparison strategy
- Reporting strategy (honest and transparent)
- Quality assurance checklist

**Use When:**
- Selecting papers for corpus
- Deciding which metrics to compute
- Planning breakdowns for transparent reporting
- Designing evaluation against ground truth

---

### 2. **RESULT_INTERPRETATION.md**
**Purpose:** Connecting reconstruction metrics to durability modeling implications

**Key Sections:**
- Metric-to-modeling connection framework
- Row-count match rate → dataset completeness
- Column-level precision → data reliability
- Column-level recall → dataset coverage
- Source grounding → hallucination risk
- Validation pass rate → physical plausibility
- Error type → modeling risk mapping
- Writing strategy for Results section

**Use When:**
- Interpreting reconstruction metrics
- Writing Results section
- Connecting metrics to ML/LCA/service-life implications
- Explaining what errors mean for modeling

---

### 3. **REVIEWER_SIMULATION.md**
**Purpose:** Stress-testing novelty claims and anticipating reviewer critiques

**Key Sections:**
- Novelty claims stress test
- Methodology critiques (LLMs, baselines, manual review)
- Results critiques (metrics, corpus size)
- Contribution critiques (novelty, scope)
- Positioning critiques (software vs. science)
- Response strategy (do's and don'ts)
- Key messages to reinforce

**Use When:**
- Preparing for submission
- Anticipating reviewer concerns
- Refining novelty claims
- Strengthening Discussion section

---

### 4. **FIGURE_TABLE_DESIGN.md**
**Purpose:** Visualization strategy for Results section

**Key Sections:**
- Required figures (9 figures: pipeline, workflow, schema, prompts, validation, baselines, explainability, performance, literature quality)
- Table strategy (8 tables: per-source outcomes, aggregate metrics, schema, comparison, validation examples, per-column performance, error analysis, literature quality)
- Design principles (clarity, transparency, scientific value)
- Tools and format requirements

**Use When:**
- Creating figures and tables
- Designing visualizations
- Writing figure/table captions
- Ensuring visualizations support scientific narrative

---

### 5. **FINAL_POLISH_CHECKLIST.md**
**Purpose:** Refining language and emphasis after real data is inserted

**Key Sections:**
- Language refinement (Abstract, Introduction, Methods, Results, Discussion, Conclusion)
- Emphasis refinement (what to emphasize, what to de-emphasize)
- Consistency checks (terminology, framing, numbers)
- Novelty claim refinement
- Limitation language refinement
- Data release language
- Figure/table caption refinement
- Cross-reference checks
- Word count optimization
- Pre-submission final check

**Use When:**
- Final manuscript polish
- Ensuring consistent language
- Refining emphasis
- Pre-submission review

---

## 🎯 Execution Workflow

### Phase 1: Experiment Design
1. **Read:** `EXPERIMENT_DESIGN.md`
2. **Select corpus** using inclusion/exclusion criteria
3. **Plan metrics** (primary and secondary)
4. **Design breakdowns** (by table size, layout, format, error type)
5. **Set up ground truth comparison** (Razmi et al. 2025)

### Phase 2: Run Experiment
1. **Run reconstruction** on all sources
2. **Compute metrics** (row-count match, precision/recall, grounding, validation)
3. **Generate breakdowns** (by table size, layout, format, error type)
4. **Compare to ground truth** (for overlapping sources)
5. **Analyze failures** (causes, frequencies, mitigation strategies)

### Phase 3: Result Interpretation
1. **Read:** `RESULT_INTERPRETATION.md`
2. **Connect metrics to modeling** (ML bias, LCA distortion, service-life uncertainty)
3. **Write Results section** with interpretive depth
4. **Quantify impact** (uncertainty, bias, error rates)
5. **Explain mitigation strategies** (validation, grounding, manual review)

### Phase 4: Create Visualizations
1. **Read:** `FIGURE_TABLE_DESIGN.md`
2. **Create required figures** (9 figures)
3. **Create required tables** (8 tables)
4. **Write captions** (self-explanatory, modeling connections)
5. **Ensure transparency** (show failures, not just successes)

### Phase 5: Prepare for Submission
1. **Read:** `REVIEWER_SIMULATION.md`
2. **Stress-test novelty claims** (can you defend "To our knowledge..."?)
3. **Anticipate critiques** (methodology, results, contribution, positioning)
4. **Strengthen Discussion** (address potential concerns)
5. **Refine language** (remove defensive tone, emphasize contribution)

### Phase 6: Final Polish
1. **Read:** `FINAL_POLISH_CHECKLIST.md`
2. **Refine language** (Abstract through Conclusion)
3. **Check consistency** (terminology, framing, numbers)
4. **Verify limitations** (explicitly stated, boundaries clear)
5. **Confirm data release** (explicit commitment, comprehensive)
6. **Final read-through** (catch typos, awkward phrasing)

---

## ✅ Key Principles (Throughout All Phases)

### 1. Honest Reporting
- **Don't:** Cherry-pick clean sources, hide failures, report only averages
- **Do:** Include heterogeneous corpus, transparently report failures, provide detailed breakdowns

### 2. Scientific Value
- **Don't:** Focus on extraction metrics, emphasize "beating baselines"
- **Do:** Connect metrics to modeling implications, emphasize structural preservation

### 3. Durability Anchoring
- **Don't:** Generic "AI for science" language, software engineering framing
- **Do:** ML/LCA/service-life modeling, durability-specific challenges, scientific methodology

### 4. Structural Control
- **Don't:** "LLMs are powerful", "AI extraction"
- **Do:** "Language models require structural control", "controlled reconstruction"

### 5. Transparency
- **Don't:** Hide limitations, overclaim novelty, defensive language
- **Do:** Explicitly state limitations, soften novelty claims ("To our knowledge..."), honest reporting

---

## 📊 Expected Timeline

### Experiment Execution
- **Corpus selection:** 1–2 days
- **Reconstruction run:** 1–2 weeks (depending on corpus size)
- **Metric computation:** 2–3 days
- **Breakdown analysis:** 2–3 days
- **Total:** 2–3 weeks

### Manuscript Preparation
- **Result interpretation:** 3–5 days
- **Figure/table creation:** 1–2 weeks
- **Reviewer simulation prep:** 2–3 days
- **Final polish:** 3–5 days
- **Total:** 3–4 weeks

### Total Timeline
- **Experiment + Manuscript:** 5–7 weeks

---

## 🎯 Success Criteria

### Experiment Success
- [ ] Corpus: 25–40+ papers, heterogeneous (mix designs, layouts, formats)
- [ ] Metrics: Row-count match 70–80%, precision/recall 70–90%, grounding 80–90%
- [ ] Breakdowns: By table size, layout type, reporting format, error type
- [ ] Failures: Transparently reported with causes explained
- [ ] Ground truth: 60–70% overlap with Razmi et al. (2025) for validation

### Manuscript Success
- [ ] Positioning: Durability science methodology (not AI tool, not software)
- [ ] Contribution: Structural scientific inference (not text extraction)
- [ ] Results: Metrics connected to ML/LCA/service-life implications
- [ ] Visualizations: 9 figures, 8 tables, all support scientific narrative
- [ ] Language: Consistent, durability-first, structural control emphasized
- [ ] Limitations: Explicitly stated, boundaries clear, mitigation mentioned
- [ ] Data release: Explicit commitment, comprehensive (dataset, schemas, prompts, configs, scripts)

---

## 📝 Quick Reference: Key Messages

1. **Structural scientific inference, not text extraction**
2. **Durability-specific challenges require durability-specific solutions**
3. **Framework enables ML/LCA/service-life modeling**
4. **Transparent reporting increases credibility**
5. **Novelty is in combination for durability datasets**

---

## 🚀 Next Steps

1. **Start with:** `EXPERIMENT_DESIGN.md` — select corpus, plan metrics
2. **Run experiment:** Execute reconstruction, compute metrics, generate breakdowns
3. **Interpret results:** Use `RESULT_INTERPRETATION.md` to connect metrics to modeling
4. **Create visualizations:** Use `FIGURE_TABLE_DESIGN.md` for figures/tables
5. **Prepare for review:** Use `REVIEWER_SIMULATION.md` to anticipate critiques
6. **Final polish:** Use `FINAL_POLISH_CHECKLIST.md` for submission readiness

---

**Remember:** The goal is honest, transparent reporting that demonstrates framework robustness across heterogeneous corpus, connecting reconstruction quality to durability modeling implications. Every step should support the scientific narrative—structural control enables reliable datasets for ML, LCA, and service-life research.
