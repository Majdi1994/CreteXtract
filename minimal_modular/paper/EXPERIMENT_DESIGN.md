# Experiment Design Guide — Medium-Scale Validation

**Target:** 25–40+ papers for medium-scale validation  
**Goal:** Demonstrate framework robustness across heterogeneous corpus with honest, transparent reporting

---

## 1. Corpus Selection Criteria

### Primary Selection Criteria

**Inclusion:**
- Papers explicitly reporting NT BUILD 492 results (non-steady-state chloride migration)
- Papers with tables that can be converted to text (Surya PDF-to-text)
- Papers covering diverse mix designs: OPC, blended cements, SCMs (fly ash, slag, silica fume)
- Papers with varied test conditions: multiple ages (7d, 28d, 90d, 180d+), temperatures, solutions
- Papers with different reporting formats: single-page tables, multi-page tables, supplementary materials

**Exclusion:**
- Papers where data exists only in figures without accompanying tables (no machine-readable structure)
- Papers with severe OCR issues (scanned PDFs with unreadable text)
- Papers reporting only qualitative results (no numerical migration coefficients)
- Papers using different test methods (e.g., steady-state diffusion, RCPT) without NT BUILD 492

### Heterogeneity Targets (Critical for Credibility)

**Mix Design Diversity:**
- [X]% OPC-only mixes
- [X]% Blended cement mixes (fly ash, slag, silica fume)
- [X]% High-performance concrete (low w/b, SCMs)
- [X]% Standard mixes (w/b 0.4–0.6)

**Table Layout Diversity:**
- [X]% Single-page tables
- [X]% Multi-page tables (spanning 2+ pages)
- [X]% Tables in supplementary materials
- [X]% Tables with hierarchical structure (mix-level + measurement-level rows)

**Reporting Format Diversity:**
- [X]% Consistent units (all kg/m³, all 10^-12 m²/s)
- [X]% Mixed units (kg/m³ vs g/L, different coefficient formats)
- [X]% Complete mix design (all components reported)
- [X]% Incomplete mix design (missing SCMs, aggregates)

**Size Diversity:**
- [X]% Small tables (<10 rows)
- [X]% Medium tables (10–50 rows)
- [X]% Large tables (>50 rows, requiring chunking)

### Corpus Size Breakdown

**Minimum Viable:**
- 25 papers minimum
- Target: 30–35 papers
- Ideal: 40+ papers

**Distribution:**
- 60–70% from Razmi et al. (2025) integrated dataset (for ground truth comparison)
- 30–40% additional papers (to show generalization beyond ground truth)

---

## 2. Evaluation Metrics

### Primary Metrics (Report in Main Text)

**Row-Count Match Rate:**
- Definition: Fraction of sources where reconstructed row count = expected row count
- Expected range: 60–85% (honest reporting)
- Breakdown by: table size (<10, 10–50, >50 rows), layout type (single-page, multi-page, figures)

**Column-Level Precision/Recall:**
- Definition: Per-field precision (correctly reconstructed / total reconstructed) and recall (correctly reconstructed / ground truth)
- Critical fields: migration_coefficient, w_b_ratio, water, cement, SCMs
- Expected range: 70–90% precision, 65–85% recall (varies by field)
- Report: Per-field breakdown (Table 6), average across all fields

**Source Grounding Match Rate:**
- Definition: Fraction of reconstructed cell values that appear in source PDF text
- Expected range: 75–90% (some values may be normalized/calculated)
- Report: Overall rate, breakdown by field type

**Validation Pass Rate:**
- Definition: Fraction of reconstructed rows passing all validation rules
- Expected range: 70–85% (some violations are expected from source errors)
- Breakdown by: rule type (range violations, missing values, consistency checks)

### Secondary Metrics (Report in SI or Detailed Tables)

**Row-Level Accuracy:**
- Definition: Fraction of rows matching ground truth across all columns
- Expected range: 50–75% (strict matching)

**Mix-Level Consistency:**
- Definition: Fraction of mixes where all associated rows correctly grouped
- Expected range: 80–95%

**Processing Time:**
- Mean per paper: [X] minutes
- Total for corpus: [Y] hours
- Breakdown by: table size, chunking required

**Error Type Frequencies:**
- Missing values: [X]% of rows
- Unit conversion errors: [X]% of sources
- Format variations: [X]% of sources
- Range violations: [X]% of rows
- Row-count mismatches: [X]% of sources
- Hallucination (ungrounded values): [X]% of cells
- Parsing errors: [X]% of sources

---

## 3. Breakdown Strategies (Critical for Transparency)

### By Table Size

**Small Tables (<10 rows):**
- Expected match rate: 85–95%
- Common issues: Missing values, format variations
- Report: Match rate, common error types

**Medium Tables (10–50 rows):**
- Expected match rate: 70–85%
- Common issues: Unit conversions, hierarchical ambiguity
- Report: Match rate, chunking success rate

**Large Tables (>50 rows):**
- Expected match rate: 60–75%
- Common issues: Chunking failures, timeouts, partial reconstruction
- Report: Match rate, chunking success, batch-level failures

### By Layout Type

**Single-Page Tables:**
- Expected match rate: 80–90%
- Common issues: Format variations, missing values
- Report: Match rate, error distribution

**Multi-Page Tables:**
- Expected match rate: 65–80%
- Common issues: Merging errors, row-count ambiguity
- Report: Match rate, merging success rate

**Tables in Figures:**
- Expected match rate: 40–60% (if any succeed)
- Common issues: OCR quality, structure loss
- Report: Success rate, failure reasons

### By Reporting Format

**Consistent Units:**
- Expected precision: 85–95%
- Expected recall: 80–90%

**Mixed Units:**
- Expected precision: 70–85%
- Expected recall: 65–80%
- Report: Unit conversion error frequency

**Complete Mix Design:**
- Expected validation pass rate: 85–95%

**Incomplete Mix Design:**
- Expected validation pass rate: 60–75%
- Report: Missing component frequency

### By Failure Mode

**Row-Count Mismatches:**
- Under-reconstruction (< expected): [X]% of sources
- Over-reconstruction (> expected): [X]% of sources
- Common causes: Chunking failures, ambiguous row identity, multi-table papers

**Validation Violations:**
- Range violations: [X]% of rows
- Missing values: [X]% of rows
- Consistency violations: [X]% of mixes

**Source Grounding Failures:**
- Ungrounded values: [X]% of cells
- Common fields: Calculated values (w/b ratios), normalized values

---

## 4. Ground Truth Comparison Strategy

### Using Razmi et al. (2025) Dataset

**Expected Row Counts:**
- Compare reconstructed row count vs. expected row count per source
- Report: Match rate, distribution of mismatches

**Value-Level Comparison (for overlapping sources):**
- Compare reconstructed values vs. ground truth values
- Tolerance: ±1% for migration coefficients, ±0.01 for w/b ratios
- Report: Per-field precision/recall, row-level accuracy

**Mix-Level Comparison:**
- Compare reconstructed mix groupings vs. ground truth
- Report: Mix-level consistency, hierarchical accuracy

### Handling Non-Overlapping Sources

**For sources not in Razmi et al. (2025):**
- Use row-count estimation phase as "expected" count
- Report: Row-count match rate (reconstructed vs. estimated)
- Use validation rules and source grounding as quality checks
- Note: Cannot compute precision/recall without ground truth

---

## 5. Reporting Strategy (Honest and Transparent)

### What to Report

**Success Cases:**
- Sources with full row-count agreement
- Sources with high precision/recall
- Sources with complete validation pass

**Failure Cases (Critical for Credibility):**
- Sources with row-count mismatches (report breakdown by cause)
- Sources with low precision/recall (report which fields fail)
- Sources with validation violations (report rule types)
- Sources requiring manual intervention

**Breakdowns:**
- By table size, layout type, reporting format
- By error type, failure mode
- By field type (categorical vs. numerical)

### What NOT to Do

**Don't:**
- Cherry-pick only clean sources
- Hide failure modes
- Report only averages without breakdowns
- Claim unrealistic performance

**Do:**
- Report heterogeneous corpus (include messy sources)
- Transparently report failures
- Provide detailed breakdowns
- Explain failure causes

---

## 6. Quality Assurance Checklist

Before finalizing results:

- [ ] Corpus includes heterogeneous mix designs (OPC, blended, SCMs)
- [ ] Corpus includes diverse table layouts (single-page, multi-page, figures)
- [ ] Corpus includes varied reporting formats (consistent/mixed units, complete/incomplete)
- [ ] Corpus size: 25+ papers (target: 30–40+)
- [ ] Ground truth comparison: 60–70% overlap with Razmi et al. (2025)
- [ ] Metrics computed: row-count match, precision/recall, grounding, validation pass rate
- [ ] Breakdowns provided: by table size, layout type, reporting format, error type
- [ ] Failure modes transparently reported
- [ ] Processing time reported (mean per paper, total)
- [ ] Error analysis complete (types, frequencies, causes)

---

## 7. Expected Outcomes (Realistic Targets)

**Row-Count Match Rate:**
- Overall: 70–80% (honest target)
- Small tables: 85–95%
- Medium tables: 70–85%
- Large tables: 60–75%

**Column-Level Performance:**
- Categorical fields (reference, mix_id): 85–95% precision/recall
- Numerical fields (migration_coefficient): 75–85% precision/recall
- Mix design fields (water, cement, SCMs): 70–85% precision/recall

**Validation Pass Rate:**
- Overall: 75–85%
- Complete mix design: 85–95%
- Incomplete mix design: 60–75%

**Source Grounding:**
- Overall: 80–90%
- Text fields: 85–95%
- Numerical fields: 75–85% (some normalization expected)

**Processing Time:**
- Mean per paper: 5–15 minutes (varies by size)
- Total for 30 papers: 2.5–7.5 hours

---

## 8. Next Steps

1. **Select corpus** using inclusion/exclusion criteria
2. **Run reconstruction** on all sources
3. **Compute metrics** (row-count match, precision/recall, grounding, validation)
4. **Generate breakdowns** (by table size, layout, format, error type)
5. **Compare to ground truth** (for overlapping sources)
6. **Analyze failures** (causes, frequencies, mitigation strategies)
7. **Report transparently** (successes and failures, breakdowns, honest metrics)

---

**Remember:** Honest reporting of failures increases credibility. Don't optimize for perfect metrics—optimize for realistic, transparent reporting that demonstrates framework robustness across heterogeneous corpus.
