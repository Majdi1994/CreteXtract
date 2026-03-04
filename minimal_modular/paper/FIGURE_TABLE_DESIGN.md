# Figure/Table Design Guide — Visualization Strategy for Results

**Goal:** Create clear, informative visualizations that support the scientific narrative

---

## 1. Figure Strategy Overview

### Core Principle

Every figure must:
- **Support the narrative:** Show why structural control matters
- **Demonstrate framework value:** Connect metrics to durability modeling
- **Be self-explanatory:** Captions should stand alone
- **Show transparency:** Include failures, not just successes

---

## 2. Required Figures (From Manuscript Structure)

### Figure 1: Pipeline Flowchart
**Purpose:** Overview of reconstruction framework workflow

**Elements:**
- Inputs: schema, prompts, PDFs, options
- Workflow steps: PDF-to-text (Surya) → schema load → row counting → reconstruction → parse/normalize → validation → outputs
- Decision points: row-count gating enabled/disabled, chunking required
- Outputs: dataset, reports, logic/reasoning

**Design:**
- Flowchart style (boxes and arrows)
- Color coding: inputs (blue), processes (green), outputs (orange)
- Clear labels for each step
- Optional: show where human review occurs

**Caption:**
> "Reconstruction framework workflow: inputs (schema, prompts, PDFs, options) → PDF-to-text (Surya) → schema load → optional row counting → reconstruction (constrained or chunked) → parse/normalize → validation → outputs (dataset, reports, logic/reasoning per source)."

---

### Figure 2: Human-in-the-Loop Workflow
**Purpose:** Show structured reconstruction + targeted human review

**Elements:**
- Step 1: Initial reconstruction with row-count gating
- Step 2: Review of results with logic/reasoning for mismatches
- Step 3: Manual correction or re-reconstruction
- Step 4: Validation and final dataset assembly

**Design:**
- Process diagram (circular or linear)
- Show where explainability enables targeted review
- Highlight "scientific quality control" positioning

**Caption:**
> "Human-in-the-loop workflow: (1) initial reconstruction with row-count gating; (2) review of results with logic/reasoning for mismatches; (3) manual correction or re-reconstruction; (4) validation and final dataset assembly."

---

### Figure 3: Schema Structure and Hierarchical Relationships
**Purpose:** Show how schema preserves mix-level vs. measurement-level structure

**Elements:**
- Mix design fields (shared across rows): water, cement, SCMs, aggregates
- Test conditions (vary by row): age, temperature, solution
- Migration coefficient (varies by row)
- Visual representation: mix-level grouping, row-level measurements

**Design:**
- Hierarchical tree or nested boxes
- Show mix-level grouping (Mix A, Mix B)
- Show row-level measurements (28d, 90d, 180d for each mix)
- Color coding: mix-level (blue), measurement-level (green)

**Caption:**
> "Schema structure and hierarchical relationships. Mix design fields (water, cement, SCMs) are shared across rows for the same mix, while test conditions (age, temperature) and migration coefficients vary by row. Each row represents one measurement."

---

### Figure 4: Open vs. Constrained Reconstruction Prompts
**Purpose:** Show how row-count gating constrains reconstruction

**Elements:**
- Open prompt: flexible row extraction
- Constrained prompt: exact row count, row descriptions, critical rules
- Side-by-side comparison

**Design:**
- Two-column layout
- Show key differences: row-count constraint, row descriptions, critical rules
- Highlight structural control in constrained prompt

**Caption:**
> "Comparison of open and constrained reconstruction prompts. The open prompt (left) allows flexible row extraction, while the constrained prompt (right) enforces exact row counts and includes row descriptions derived from the row-count phase."

---

### Figure 5: Row-Count Phase Workflow
**Purpose:** Show explainability generation process

**Elements:**
- Candidate generation: multiple proposed counts with logic
- Winner selection: reasoning for chosen count
- Storage: logic, reasoning, alternative candidates
- Use in explainability: mismatch explanation

**Design:**
- Process diagram
- Show candidate diversity
- Highlight explainability output

**Caption:**
> "Row-count phase workflow. The framework generates multiple candidates with proposed counts and logic, selects a winner based on reasoning, and stores all information for explainability. This process enables constrained reconstruction and provides transparency when mismatches occur."

---

### Figure 6: Multi-Level Validation Workflow
**Purpose:** Show staged validation (row count → column → row → mix → study)

**Elements:**
- Validation stages: row-count verification, column-level checks, row-level rules, mix-level consistency, study-level aggregation
- Flags/metrics at each stage
- Flow to manual review

**Design:**
- Staged process diagram
- Show what each stage checks
- Highlight flags/metrics produced

**Caption:**
> "Multi-level validation workflow. Validation proceeds through stages: row-count verification, column-level checks (coverage, typing, ranges), row-level rule evaluation, mix-level consistency, and study-level aggregation. Each stage produces flags and metrics that guide manual review."

---

### Figure 7: Performance Comparison (Baselines)
**Purpose:** Show framework vs. rule-based and BERT-NER baselines

**Elements:**
- Precision, recall, F1 for each method
- Training samples required
- Generalization capability
- Computational cost

**Design:**
- Bar chart (precision, recall, F1)
- Table inset: training samples, generalization, cost
- Emphasize structural preservation (not just performance)

**Caption:**
> "Performance comparison of reconstruction methods. Bar chart showing precision (blue), recall (orange), and F1 (green) for rule-based, BERT-NER, and controlled reconstruction framework. The framework achieves the highest F1 score while requiring fewer training examples than BERT-NER."

---

### Figure 8: Explainability Output Example
**Purpose:** Show how framework explains row-count mismatches

**Elements:**
- Expected count and logic (derived from tables)
- Reasoning (why that count was chosen)
- Alternative candidates (other plausible counts)
- Extracted rows summary

**Design:**
- Example output display
- Show logic, reasoning, alternatives
- Highlight transparency

**Caption:**
> "Example explainability output for a row-count mismatch. When reconstruction yields 8 rows instead of the expected 28, the framework displays: (a) the expected count and logic (derived from Table 3: 4 mixes × 7 ages = 28); (b) the reasoning (citing specific table references and experimental factors); (c) alternative candidates (18 rows if header rows excluded, 21 rows if certain conditions excluded); (d) reconstructed rows summary. This transparency enables informed manual review and correction."

---

### Figure 9: Per-Column Reconstruction Performance
**Purpose:** Show precision/recall by field type

**Elements:**
- Precision (blue bars) and recall (orange bars) for each schema field
- Field types: categorical (reference, mix_id), numerical (migration_coefficient, mix design)
- Error types annotated

**Design:**
- Grouped bar chart
- Color coding: categorical vs. numerical fields
- Annotations: common error types

**Caption:**
> "Per-column reconstruction performance visualization. Precision (blue) and recall (orange) are shown for each schema field. Categorical fields (reference, mix_id) show higher performance than numerical fields requiring unit conversion or calculation."

---

## 3. Additional Recommended Figures

### Figure 10: Row-Count Match Rate by Table Size
**Purpose:** Show how match rate varies with table complexity

**Elements:**
- X-axis: Table size categories (<10, 10–50, >50 rows)
- Y-axis: Match rate (%)
- Error bars: confidence intervals
- Annotations: common failure modes

**Design:**
- Bar chart with error bars
- Color gradient: small (green) → large (red)
- Annotations: chunking failures, timeouts

**Caption:**
> "Row-count match rate by table size. Match rate decreases with table size: [X]% for small tables (<10 rows), [Y]% for medium tables (10–50 rows), [Z]% for large tables (>50 rows). Large tables show lower match rates due to chunking failures and timeouts."

---

### Figure 11: Literature Quality Issues Distribution
**Purpose:** Visualize systematic literature quality problems

**Elements:**
- Missing components: [X]% of rows
- Inconsistent units: [Y]% of sources
- Invalid w/b ratios: [Z]% of rows
- Duplicate rows: [W]% of sources
- Conflicting values: [V]% of sources

**Design:**
- Stacked bar chart or pie chart
- Color coding by issue type
- Percentages labeled

**Caption:**
> "Distribution of literature quality issues revealed by automated reconstruction. [X]% of rows missing mix components, [Y]% of sources with inconsistent units, [Z]% of rows with invalid w/b ratios, [W]% of sources with duplicate rows, [V]% with conflicting values."

---

### Figure 12: Reconstruction Quality → Modeling Risk Mapping
**Purpose:** Connect reconstruction metrics to durability modeling implications

**Elements:**
- Reconstruction metrics: precision, recall, validation pass rate
- Modeling implications: ML bias, LCA distortion, service-life uncertainty
- Risk levels: low (green), medium (yellow), high (red)

**Design:**
- Flow diagram or heatmap
- Show metric → implication connections
- Color coding by risk level

**Caption:**
> "Mapping of reconstruction quality metrics to durability modeling implications. Low precision/recall introduces noise in ML training ([X]% bias), missing SCM data prevents LCA calculations ([Y]% of mixes), and invalid migration coefficients affect service-life predictions ([Z]% uncertainty)."

---

## 4. Table Strategy

### Table 1: Per-Source Reconstruction Outcome Summary
**Purpose:** Show transparent reporting of successes and failures

**Columns:**
- Source (identifier)
- Expected rows (from ground truth or row-count phase)
- Reconstructed rows
- Status (Full Match / Partial / Over-Reconstruction / Failed)
- Notes (failure causes, layout type, etc.)

**Design:**
- Clean table format
- Color coding: green (full match), yellow (partial), red (failed)
- Sortable columns

---

### Table 2: Aggregate Reconstruction and Validation Metrics
**Purpose:** Summary of overall performance

**Rows:**
- Total sources processed
- Total rows reconstructed
- Total run time
- Row-count match rate
- Overall validation pass rate
- Column-level precision (average)
- Column-level recall (average)
- Source grounding match rate

**Design:**
- Simple two-column table
- Values with appropriate precision
- Units clearly labeled

---

### Table 3: NT BUILD 492 Schema Fields
**Purpose:** Show schema structure

**Columns:**
- Field name
- Type (String/Numeric)
- Description
- Units/Format
- Example

**Design:**
- Clean table format
- Grouped by: reference, mix design, test conditions, migration coefficient

---

### Table 4: Comparison of Reconstruction Methods
**Purpose:** Framework vs. baselines

**Columns:**
- Method (Rule-based / BERT-NER / Framework)
- Precision (%)
- Recall (%)
- F1 (%)
- Training samples
- Generalization (Low/Medium/High)
- Computational cost (Low/Medium/High)

**Design:**
- Three-row comparison table
- Highlight framework advantages
- Emphasize structural preservation

---

### Table 5: Validation Prompt Examples
**Purpose:** Show natural-language → executable rules

**Columns:**
- Natural language prompt
- Generated rule (Python expression)
- Rule type (Row-level / Paper-level / Column-level)
- Severity (Error / Warning)

**Design:**
- Example-based table
- Show prompt → rule translation

---

### Table 6: Per-Column Reconstruction Performance Metrics
**Purpose:** Detailed field-level performance

**Columns:**
- Field name
- Precision (%)
- Recall (%)
- F1 (%)
- Common error types

**Design:**
- One row per field
- Sortable by performance
- Annotations for error types

---

### Table 7: Error Analysis
**Purpose:** Transparent reporting of failure modes

**Columns:**
- Error type
- Count
- Percentage
- Primary fields affected
- Mitigation strategy

**Design:**
- Comprehensive error breakdown
- Sortable by frequency
- Color coding by severity

---

### Table 8: Literature Quality Metrics
**Purpose:** Show meta-knowledge about durability literature

**Columns:**
- Quality issue
- Frequency (%)
- Impact (on ML/LCA/service-life)

**Design:**
- Issue-focused table
- Highlight scientific implications

---

## 5. Design Principles

### Clarity

- **Simple layouts:** Avoid clutter
- **Clear labels:** Axis labels, legends, annotations
- **Consistent formatting:** Same style across all figures/tables

### Transparency

- **Show failures:** Don't hide mismatches
- **Breakdowns:** Show variation (by table size, layout, etc.)
- **Error bars:** Include confidence intervals where appropriate

### Scientific Value

- **Connect to modeling:** Every figure/table should support durability science narrative
- **Quantify impact:** Show what metrics mean for ML/LCA/service-life
- **Demonstrate framework value:** Show how structural control enables reliable datasets

---

## 6. Figure/Table Checklist

- [ ] Figure 1: Pipeline flowchart (overview)
- [ ] Figure 2: Human-in-the-loop workflow
- [ ] Figure 3: Schema structure (hierarchical relationships)
- [ ] Figure 4: Open vs. constrained prompts
- [ ] Figure 5: Row-count phase workflow
- [ ] Figure 6: Multi-level validation workflow
- [ ] Figure 7: Baseline comparison
- [ ] Figure 8: Explainability example
- [ ] Figure 9: Per-column performance
- [ ] Table 1: Per-source outcomes
- [ ] Table 2: Aggregate metrics
- [ ] Table 3: Schema fields
- [ ] Table 4: Method comparison
- [ ] Table 5: Validation examples
- [ ] Table 6: Per-column performance
- [ ] Table 7: Error analysis
- [ ] Table 8: Literature quality metrics

---

## 7. Tools and Format

### Recommended Tools

- **Figures:** Python (matplotlib, seaborn), R (ggplot2), or specialized tools (Inkscape, Adobe Illustrator)
- **Tables:** LaTeX, Markdown tables, or Excel → PDF

### Format Requirements

- **Resolution:** 300 DPI minimum for figures
- **File formats:** PDF (vector) or PNG (raster, high resolution)
- **Fonts:** Sans-serif, readable at small sizes (Arial, Helvetica)
- **Colors:** Colorblind-friendly palettes (avoid red-green combinations)

---

**Remember:** Every figure/table must support the scientific narrative—structural control enables reliable durability datasets for ML, LCA, and service-life modeling.
