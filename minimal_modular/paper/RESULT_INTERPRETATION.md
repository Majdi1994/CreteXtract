# Result Interpretation Guide — Connecting Metrics to Durability Modeling

**Goal:** Connect reconstruction quality metrics directly to ML, LCA, and service-life modeling implications

---

## 1. Core Principle

Every reconstruction metric must be interpreted in terms of:

- **ML modeling risk:** How do errors affect model training and prediction?
- **LCA distortion:** How do missing/inconsistent data affect carbon footprint calculations?
- **Service-life uncertainty:** How do reconstruction errors propagate to durability predictions?

---

## 2. Metric-to-Modeling Connection Framework

### Row-Count Match Rate → Dataset Completeness

**Interpretation:**
- **High match rate (80%+):** Dataset captures most reported measurements → suitable for ML training
- **Low match rate (<70%):** Significant data loss → potential bias in ML models trained on incomplete data

**Durability Modeling Implications:**
- **Service-life models:** Missing rows = missing experimental conditions → incomplete degradation curves
- **ML models:** Incomplete data = biased training sets → poor generalization
- **Meta-analysis:** Missing rows = incomplete cross-study comparison

**Example Language:**
> "Row-count match rate of [X]% indicates that [Y]% of reported measurements are successfully reconstructed. For ML models trained on this dataset, missing [Z]% of data points may introduce bias toward certain mix designs or test conditions, affecting model generalization to underrepresented experimental conditions."

---

### Column-Level Precision → Data Reliability

**Interpretation:**
- **High precision (85%+):** Reconstructed values are reliable → low noise in ML training
- **Low precision (<75%):** Many incorrect values → high noise, model learns spurious patterns

**Durability Modeling Implications:**
- **Migration coefficient precision:** Directly affects degradation model calibration accuracy
- **Mix design precision:** Affects ML model's ability to learn mix-property relationships
- **w/b ratio precision:** Critical for LCA calculations (binder content drives carbon footprint)

**Example Language:**
> "Migration coefficient precision of [X]% means [Y]% of reconstructed values are incorrect, introducing noise in degradation model calibration. For service-life predictions, this translates to [Z]% uncertainty in chloride ingress rates, affecting reliability of durability assessments."

---

### Column-Level Recall → Dataset Coverage

**Interpretation:**
- **High recall (80%+):** Most ground-truth values captured → comprehensive dataset
- **Low recall (<70%):** Significant values missed → incomplete dataset, potential selection bias

**Durability Modeling Implications:**
- **Missing SCM data:** Cannot train ML models on SCM effects → limited model scope
- **Missing test conditions:** Cannot capture age/temperature effects → incomplete degradation understanding
- **Missing migration coefficients:** Cannot calibrate service-life models → gaps in durability assessment

**Example Language:**
> "Recall of [X]% for SCM fields means [Y]% of reported SCM contents are missed. ML models trained on this dataset will have limited ability to predict SCM effects on durability, restricting applicability to OPC-only mixes or requiring manual data supplementation."

---

### Source Grounding Match Rate → Hallucination Risk

**Interpretation:**
- **High grounding (85%+):** Most values verifiable → low hallucination risk
- **Low grounding (<75%):** Many unverifiable values → potential hallucination, data integrity risk

**Durability Modeling Implications:**
- **Hallucinated migration coefficients:** Corrupt degradation model training → systematic prediction errors
- **Hallucinated mix designs:** Distort ML model's understanding of mix-property relationships → unreliable predictions
- **Hallucinated w/b ratios:** Incorrect LCA calculations → wrong carbon footprint estimates

**Example Language:**
> "Source grounding match rate of [X]% indicates [Y]% of reconstructed values are unverifiable in source text. For ML models, ungrounded values introduce systematic errors that propagate through training, potentially causing models to learn spurious relationships between mix design and durability properties."

---

### Validation Pass Rate → Physical Plausibility

**Interpretation:**
- **High pass rate (85%+):** Most data physically plausible → suitable for modeling
- **Low pass rate (<75%):** Many violations → data quality issues, modeling risk

**Durability Modeling Implications:**
- **Invalid w/b ratios:** Cannot use for LCA (binder content incorrect) → carbon footprint errors
- **Invalid water content:** Affects ML model's understanding of mix design → prediction errors
- **Invalid migration coefficients:** Negative or extreme values → degradation model calibration failures

**Example Language:**
> "Validation pass rate of [X]% means [Y]% of reconstructed rows violate physical constraints. For LCA calculations, invalid w/b ratios ([Z]% of rows) prevent accurate binder content determination, introducing systematic errors in carbon footprint assessments."

---

### Missing Component Frequency → LCA Distortion

**Interpretation:**
- **High missing rate (30%+):** Significant data incompleteness → LCA calculations unreliable
- **Low missing rate (<15%):** Most data complete → LCA calculations feasible

**Durability Modeling Implications:**
- **Missing SCM content:** Cannot calculate accurate binder totals → incorrect carbon footprint
- **Missing aggregates:** Cannot verify mix design completeness → potential LCA errors
- **Missing binder totals:** Cannot compute w/b ratios → LCA calculations impossible

**Example Language:**
> "[X]% of rows missing SCM content prevents accurate binder total calculation for [Y]% of mixes. For LCA, this means carbon footprint estimates are unreliable for [Z]% of the dataset, requiring manual data supplementation or exclusion from LCA studies."

---

### Unit Inconsistency Frequency → Normalization Errors

**Interpretation:**
- **High inconsistency (25%+):** Significant unit chaos → normalization errors likely
- **Low inconsistency (<10%):** Most units consistent → normalization reliable

**Durability Modeling Implications:**
- **Unit conversion errors:** Systematic bias in migration coefficients → degradation model calibration errors
- **Mix design unit errors:** Incorrect material quantities → ML model learns wrong mix-property relationships
- **Normalization failures:** Inconsistent data → cannot combine sources for meta-analysis

**Example Language:**
> "[X]% of sources report inconsistent units, requiring normalization that introduces [Y]% conversion errors. For meta-analysis combining multiple sources, unit inconsistency creates systematic bias that affects cross-study durability benchmarking."

---

### Row-Count Mismatch by Table Size → Scalability Limits

**Interpretation:**
- **Small tables (high match):** Framework handles simple cases well
- **Large tables (low match):** Chunking limitations affect scalability

**Durability Modeling Implications:**
- **Large-table failures:** Cannot reconstruct comprehensive datasets from papers with many measurements → limits dataset size
- **Chunking issues:** Partial reconstruction → incomplete experimental coverage

**Example Language:**
> "Row-count match rate drops from [X]% for small tables to [Y]% for large tables, indicating chunking limitations affect scalability. For papers reporting extensive experimental programs (>50 measurements), partial reconstruction limits dataset completeness, affecting ML model training on comprehensive experimental data."

---

## 3. Error Type → Modeling Risk Mapping

### Missing Values → Incomplete Training Data

**ML Risk:**
- Cannot train on missing features → reduced model capacity
- Missing SCM data → cannot learn SCM effects

**LCA Risk:**
- Missing binder components → incorrect carbon footprint

**Service-Life Risk:**
- Missing test conditions → incomplete degradation understanding

---

### Unit Conversion Errors → Systematic Bias

**ML Risk:**
- Systematic errors in features → model learns biased relationships

**LCA Risk:**
- Incorrect material quantities → wrong carbon footprint

**Service-Life Risk:**
- Biased migration coefficients → incorrect degradation rates

---

### Range Violations → Physical Implausibility

**ML Risk:**
- Invalid training examples → model learns spurious patterns

**LCA Risk:**
- Invalid w/b ratios → cannot compute binder content

**Service-Life Risk:**
- Invalid migration coefficients → degradation model calibration fails

---

### Hallucination → Data Integrity Risk

**ML Risk:**
- Fabricated values → model learns false relationships

**LCA Risk:**
- Incorrect mix designs → wrong carbon footprint

**Service-Life Risk:**
- False migration coefficients → unreliable durability predictions

---

### Row-Count Mismatches → Dataset Incompleteness

**ML Risk:**
- Missing measurements → biased training sets

**LCA Risk:**
- Incomplete mix coverage → gaps in carbon footprint database

**Service-Life Risk:**
- Missing experimental conditions → incomplete degradation curves

---

## 4. Writing Strategy for Results Section

### Structure

1. **Report metric** (e.g., "Migration coefficient precision: 82%")
2. **Interpret meaning** (e.g., "18% of reconstructed values are incorrect")
3. **Connect to modeling** (e.g., "This introduces noise in degradation model calibration")
4. **Quantify impact** (e.g., "For service-life predictions, this translates to ±X% uncertainty in chloride ingress rates")
5. **Mitigation** (e.g., "Validation rules flag Y% of incorrect values, reducing modeling risk")

### Example Paragraph

> "Migration coefficient precision of 82% indicates that 18% of reconstructed values are incorrect, introducing noise in degradation model calibration. For service-life predictions, this translates to ±15% uncertainty in chloride ingress rates, affecting reliability of durability assessments. Validation rules flag 12% of incorrect values (range violations, ungrounded values), reducing modeling risk. Source grounding identifies 8% of values as unverifiable, requiring manual verification before use in high-stakes modeling."

---

## 5. Key Messages to Emphasize

### For ML Modeling

- **Data quality = model quality:** Reconstruction errors directly affect ML model training
- **Missing data = biased models:** Incomplete datasets lead to poor generalization
- **Validation = risk mitigation:** Framework flags errors before model training

### For LCA

- **Complete mix design = accurate carbon footprint:** Missing SCM data prevents LCA calculations
- **Unit consistency = reliable normalization:** Unit chaos introduces systematic errors
- **Validation = physical plausibility:** Invalid w/b ratios prevent LCA use

### For Service-Life Modeling

- **Migration coefficient accuracy = prediction reliability:** Reconstruction errors propagate to durability predictions
- **Complete experimental coverage = comprehensive understanding:** Missing rows limit degradation curve completeness
- **Source grounding = data integrity:** Unverifiable values risk systematic prediction errors

---

## 6. Checklist for Results Interpretation

- [ ] Every metric connected to ML/LCA/service-life implications
- [ ] Quantified impact (uncertainty, bias, error rates)
- [ ] Mitigation strategies mentioned (validation, grounding, manual review)
- [ ] Failure modes explained (what errors mean for modeling)
- [ ] Framework value emphasized (enables reliable datasets for modeling)

---

**Remember:** Results interpretation is what elevates this from "extraction metrics" to "modeling-enabling infrastructure." Every number must answer: "What does this mean for durability science?"
