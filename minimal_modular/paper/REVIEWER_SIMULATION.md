# Reviewer Simulation — Stress-Testing Novelty Claims and Potential Critiques

**Goal:** Anticipate reviewer concerns and prepare strong responses

---

## 1. Novelty Claims — Stress Test

### Claim: "To our knowledge, the framework is the first to combine..."

**Potential Critique:**
- "This is just combining existing techniques (LLMs, validation, grounding). What's actually novel?"
- "Materials science has done similar work. How is this different?"

**Strong Response:**
- **Novelty is in the combination for durability-specific challenges:** Method-locked extraction (NT BUILD 492 only), row-count cardinality control for hierarchical tables, schema-based reconstruction preserving mix-level relationships, physical validation rules (w/b ratios, binder totals), and explainable failure logic—no prior work combines all five for durability datasets.
- **Durability-specific challenges:** Hierarchical ambiguity (mix-level vs. measurement-level rows), unit chaos (kg/m³ vs. g/L), method lock (NT BUILD 492 only), physical constraints (w/b ratios, binder sums)—these are durability-specific, not generic PDF extraction.
- **Structural scientific inference:** This is not text extraction but structural reconstruction preserving physical relationships—a scientific methodology, not an NLP tool.

**Weakened Response (Avoid):**
- "We use LLMs better" (not novelty)
- "We have better metrics" (not novelty)
- "We apply it to durability" (application, not contribution)

---

### Claim: "Durability data reconstruction is not a text extraction problem but a structural scientific inference problem"

**Potential Critique:**
- "This is semantic wordplay. You're still extracting text."
- "How is this different from structured information extraction?"

**Strong Response:**
- **Preserving physical relationships:** Text extraction yields entities; structural inference preserves cardinality (row counts), hierarchy (mix-level grouping), and physical constraints (w/b ratios, binder sums). These relationships are essential for downstream modeling—ML models need correct mix groupings, LCA needs accurate binder totals, service-life models need complete experimental coverage.
- **Failure modes differ:** Text extraction fails on parsing; structural inference fails on cardinality errors, hierarchical ambiguity, physical violations—these are scientific failures, not NLP failures.
- **Validation is structural:** Rules enforce physical plausibility (w/b ratios, binder sums), not just format correctness—this is scientific validation, not text validation.

**Weakened Response (Avoid):**
- "We use better prompts" (not conceptual difference)
- "We validate more" (not structural difference)

---

### Claim: "To our knowledge, this provides the first scalable route to reliable durability datasets"

**Potential Critique:**
- "Manual compilation is scalable—just hire more people."
- "Other fields have automated extraction. Why is durability special?"

**Strong Response:**
- **Scalability = reproducibility + validation:** Manual compilation doesn't scale because it's not reproducible (different extractors yield different results), not validated (no systematic quality checks), and not traceable (no source grounding). The framework provides reproducible, validated, traceable reconstruction—that's scalable scientific data curation.
- **Durability-specific challenges:** Unit chaos, hierarchical ambiguity, method lock, physical constraints—these require durability-specific solutions. Generic extraction tools fail on these challenges.
- **Reliability = structural integrity:** Reliable datasets preserve physical relationships and structural constraints—not just extracted values, but scientifically valid data suitable for modeling.

**Weakened Response (Avoid):**
- "We're faster" (convenience, not scalability)
- "We automate it" (automation ≠ scalability)

---

## 2. Methodology Critiques

### Critique: "LLMs are unreliable. Why use them?"

**Strong Response:**
- **Framework mitigates risks:** We don't claim LLMs are reliable—we claim the framework makes them reliable through structural constraints (row-count gating, schema locking, validation rules, source grounding). The contribution is risk mitigation, not LLM reliability.
- **Transparent limitations:** We explicitly state LLMs miscount rows, mix hierarchies, violate constraints, hallucinate—and show how the framework addresses each failure mode.
- **Language models as tools:** LLMs are tools within a controlled scientific workflow, not standalone extraction engines. The framework enforces structural integrity regardless of LLM reliability.

**Weakened Response (Avoid):**
- "LLMs are powerful" (doesn't address unreliability)
- "We fine-tune them" (doesn't solve structural failures)

---

### Critique: "Why not use rule-based extraction? It's more reliable."

**Strong Response:**
- **Different problem class:** Rule-based extraction solves text pattern matching; structural reconstruction requires preserving cardinality, hierarchy, and physical relationships. Rules cannot enforce row-count cardinality or mix-level grouping without extensive manual tuning per source.
- **Scalability:** Rule-based approaches require manual tuning for each new source format—not scalable. The framework generalizes across sources through schema and prompts.
- **Structural preservation:** Rules extract entities; the framework reconstructs scientific structure—cardinality, hierarchy, physical constraints.

**Weakened Response (Avoid):**
- "We beat baselines" (performance comparison, not conceptual difference)
- "Rules are brittle" (doesn't address structural difference)

---

### Critique: "Why not use BERT-NER? It's more accurate."

**Strong Response:**
- **Entity extraction vs. structural reconstruction:** BERT-NER extracts entities (materials, properties) but cannot preserve row-count cardinality, mix-level hierarchy, or physical relationships. It treats reconstruction as entity extraction, not structural inference.
- **Relation extraction limitations:** BERT-NER struggles with linking mix design fields to migration coefficients across hierarchical rows—it doesn't understand structural relationships.
- **Training data requirements:** BERT-NER requires annotated training data; the framework requires only schema and prompts—more accessible for domain specialists.

**Weakened Response (Avoid):**
- "We have better metrics" (performance, not conceptual difference)
- "We require less training" (convenience, not structural difference)

---

### Critique: "The framework still requires manual review. How is this better than manual extraction?"

**Strong Response:**
- **Structured review vs. blind extraction:** Manual extraction is unstructured (no validation, no grounding, no explainability). The framework provides structured reconstruction + targeted human review = reproducible dataset curation. Review is scientific quality control, not blind error correction.
- **Time savings:** Manual extraction: months for modest datasets. Framework: hours for same datasets. Review time reduced by [X]% through explainability (logic, reasoning, alternative candidates).
- **Reproducibility:** Manual extraction is not reproducible (different extractors yield different results). Framework reconstruction is reproducible (same inputs → same outputs, cached, traceable).

**Weakened Response (Avoid):**
- "We're faster" (convenience, not scientific value)
- "We automate it" (automation ≠ scientific contribution)

---

## 3. Results Critiques

### Critique: "Row-count match rate of [X]% is not impressive."

**Strong Response:**
- **Honest reporting:** We report failures transparently—this increases credibility. Perfect metrics would be suspicious. Real-world data is messy; framework handles heterogeneous corpus honestly.
- **Breakdowns show robustness:** Match rate varies by table size, layout type—we report breakdowns transparently, showing where framework succeeds and where it requires manual intervention.
- **Failure modes explained:** We explain why mismatches occur (chunking limits, OCR quality, layout complexity) and how framework flags them for targeted review—this is scientific transparency, not weakness.

**Weakened Response (Avoid):**
- "It's better than baselines" (comparison, not absolute value)
- "We'll improve it" (future work, not current contribution)

---

### Critique: "Precision/recall of [X]% is not high enough for scientific use."

**Strong Response:**
- **Validation mitigates risk:** Framework flags errors through validation rules and source grounding—[Y]% of incorrect values are caught before downstream use. This is risk mitigation, not perfect extraction.
- **Modeling implications quantified:** We connect reconstruction errors to modeling risk (e.g., "[X]% precision → ±[Y]% uncertainty in service-life predictions")—showing framework value despite imperfect metrics.
- **Transparent reporting:** We report errors honestly and explain mitigation strategies—this is scientific rigor, not weakness.

**Weakened Response (Avoid):**
- "It's acceptable" (subjective)
- "We'll improve it" (future work)

---

### Critique: "The corpus is too small ([N] papers)."

**Strong Response:**
- **Medium-scale validation:** [N] papers (25–40+) is medium-scale validation—sufficient to demonstrate framework robustness across heterogeneous corpus. Larger corpus (100+ papers) is future work.
- **Heterogeneity over size:** Corpus includes diverse mix designs, table layouts, reporting formats—demonstrates framework generalization. Heterogeneity is more important than size for methodology validation.
- **Ground truth comparison:** [X]% overlap with Razmi et al. (2025) enables quantitative validation—this is rigorous evaluation, not limited scope.

**Weakened Response (Avoid):**
- "It's enough" (subjective)
- "We'll expand it" (future work)

---

## 4. Contribution Critiques

### Critique: "This is just applying existing techniques to durability."

**Strong Response:**
- **Novel combination:** No prior work combines method-locked extraction, row-count cardinality control, schema-based hierarchical reconstruction, executable physical validation, source grounding, and explainable failure logic for durability datasets.
- **Durability-specific challenges:** Hierarchical ambiguity, unit chaos, method lock, physical constraints—these require durability-specific solutions. Generic techniques fail on these challenges.
- **Scientific methodology:** This is not application of techniques but development of scientific methodology for durability data curation—structural reconstruction preserving physical relationships.

**Weakened Response (Avoid):**
- "We're first in durability" (application, not contribution)
- "We combine techniques" (combination without novelty)

---

### Critique: "The framework doesn't solve all extraction problems."

**Strong Response:**
- **Clear boundaries:** We explicitly state framework limitations (tables in figures, OCR quality, chunking limits)—this is scientific transparency, not weakness.
- **Targeted scope:** Framework targets documents where tables are present in text and row-count/schema can be stated—this is appropriate scope for methodology paper.
- **Mitigation strategies:** Framework flags failures for targeted manual review—this is scientific quality control, not claiming to solve everything.

**Weakened Response (Avoid):**
- "We'll improve it" (future work)
- "It's good enough" (subjective)

---

## 5. Positioning Critiques

### Critique: "This reads like a software engineering paper, not a scientific contribution."

**Strong Response:**
- **Scientific methodology:** Framework enforces structural integrity, physical validity, reproducible curation—this is scientific methodology, not software engineering.
- **Durability science contribution:** Framework enables ML, LCA, service-life modeling—this is durability science infrastructure, not software tool.
- **Modeling implications:** Results connect reconstruction quality to modeling risk—this is scientific contribution, not technical implementation.

**Weakened Response (Avoid):**
- "We use scientific methods" (vague)
- "It's for scientists" (doesn't address positioning)

---

### Critique: "This is incremental—not novel enough for Nature Communications."

**Strong Response:**
- **First scalable route:** To our knowledge, this provides the first scalable route to reliable durability datasets—this is field-enabling infrastructure, not incremental improvement.
- **Meta-scientific contribution:** Framework reveals systematic literature quality issues—this is meta-scientific insight, not just extraction.
- **Modeling-enabling:** Framework enables ML, LCA, service-life research that was previously impractical—this is research acceleration, not incremental convenience.

**Weakened Response (Avoid):**
- "We're first" (absolute claim without evidence)
- "It's important" (subjective)

---

## 6. Response Strategy

### Do:

- **Acknowledge limitations:** "Yes, framework has boundaries—we explicitly state them."
- **Emphasize contribution:** "Novelty is in combination for durability-specific challenges."
- **Connect to science:** "This enables ML/LCA/service-life modeling—scientific contribution."
- **Quantify impact:** "Reconstruction errors → ±X% uncertainty in predictions."
- **Show transparency:** "We report failures honestly—scientific rigor."

### Don't:

- **Defensive:** "No, you're wrong."
- **Overclaim:** "We solve everything."
- **Future work:** "We'll improve it."
- **Subjective:** "It's good enough."

---

## 7. Key Messages to Reinforce

1. **Structural scientific inference, not text extraction**
2. **Durability-specific challenges require durability-specific solutions**
3. **Framework enables ML/LCA/service-life modeling**
4. **Transparent reporting increases credibility**
5. **Novelty is in combination for durability datasets**

---

## 8. Preparation Checklist

- [ ] Novelty claims backed by specific combination of techniques
- [ ] Limitations explicitly stated and explained
- [ ] Results connected to modeling implications
- [ ] Failures transparently reported
- [ ] Contribution clearly distinguished from application
- [ ] Positioning as scientific methodology, not software tool

---

**Remember:** Strong responses acknowledge limitations, emphasize contribution, connect to science, and quantify impact. Weak responses are defensive, overclaim, or rely on future work.
