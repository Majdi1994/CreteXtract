# Validation Scoring Methodology — Scientific Approach

**Goal:** Define how scores are computed at cell → row → column → study levels

---

## 📊 Validation Hierarchy

```
Cell Level (Individual Field)
    ↓
Row Level (All fields in one row)
    ↓
Column Level (All rows for one field)
    ↓
Study Level (All rows × all columns)
```

---

## 1. Cell-Level Validation (Foundation)

**For each cell (field value):**

**Comparison:**
- LLM value vs. Ground Truth value
- Check match within tolerance (for numerics) or exact/normalized (for text)

**Outcome:**
- ✅ **Match**: Values match (within tolerance)
- ❌ **Mismatch**: Values differ
- ⚠️ **Missing**: LLM has "Missing"/NULL, GT has value
- 🔴 **Hallucination**: LLM has value, GT has "Missing"/NULL

**No score at cell level** — just classification

---

## 2. Row-Level Metrics

**For each row:**

**Computation:**
```
Row Accuracy = (Number of matching cells / Total cells in row) × 100%
```

**Example:**
- Row has 66 columns
- 55 cells match
- 8 cells mismatch
- 2 cells missing
- 1 cell hallucination
- **Row Accuracy = (55 / 66) × 100% = 83.33%**

**Purpose:**
- Shows completeness/quality of individual rows
- Identifies problematic rows
- Useful for understanding row-level reconstruction quality

**NOT used for study-level aggregation** (we use cell-level directly)

---

## 3. Column-Level Metrics (Per Field)

**For each column (field) across all rows in study:**

**Computation:**

```
Precision = (Matches / Total Reconstructed) × 100%
          = (Matches / (Matches + Mismatches + Hallucinations)) × 100%

Recall = (Matches / Total in Ground Truth) × 100%
       = (Matches / (Matches + Mismatches + Missing)) × 100%

F1 Score = 2 × (Precision × Recall) / (Precision + Recall)
```

**Example for "migration_coefficient" field:**
- Study has 10 rows
- Matches: 8
- Mismatches: 1
- Missing: 1
- Hallucinations: 0

**Precision = 8 / (8 + 1 + 0) × 100% = 88.89%**
- Of 9 values we reconstructed, 8 are correct

**Recall = 8 / (8 + 1 + 1) × 100% = 80.00%**
- Of 10 values in ground truth, we captured 8

**F1 = 2 × (88.89 × 80.00) / (88.89 + 80.00) = 84.21%**

**For numeric fields, also compute:**
```
MAE (Mean Absolute Error) = Average(|LLM_value - GT_value|)
MRE (Mean Relative Error) = Average(|LLM_value - GT_value| / GT_value) × 100%
```

**Purpose:**
- Shows field-specific performance
- Identifies problematic fields (low precision/recall)
- Useful for understanding which fields are harder to reconstruct

**NOT averaged to get study-level** (study-level computed directly)

---

## 4. Study-Level Metrics (Aggregate)

**For entire study (all rows × all columns):**

**Computation (Direct from all cells, NOT averaged):**

```
Study Accuracy = (Total Correct Cells / Total Cells) × 100%

Study Precision = (Total Correct Cells / Total Reconstructed Cells) × 100%
                = (Correct / (Correct + Mismatch + Hallucination)) × 100%

Study Recall = (Total Correct Cells / Total in Ground Truth) × 100%
             = (Correct / (Correct + Mismatch + Missing)) × 100%

Study F1 = 2 × (Study Precision × Study Recall) / (Study Precision + Study Recall)
```

**Example:**
- Study has 10 rows × 66 columns = 660 total cells
- Correct: 550
- Mismatch: 80
- Missing: 20
- Hallucination: 10

**Study Accuracy = (550 / 660) × 100% = 83.33%**

**Study Precision = 550 / (550 + 80 + 10) × 100% = 85.94%**
- Of 640 cells we reconstructed, 550 are correct

**Study Recall = 550 / (550 + 80 + 20) × 100% = 84.62%**
- Of 650 cells in ground truth, we captured 550

**Study F1 = 2 × (85.94 × 84.62) / (85.94 + 84.62) = 85.27%**

---

## 5. Why NOT Average Row/Column Metrics?

### ❌ Wrong Approach (Averaging):

```
Study Accuracy ≠ Average of Row Accuracies
Study Accuracy ≠ Average of Column F1 Scores
```

**Why?**
- Different rows have different numbers of cells
- Different columns have different numbers of rows
- Averaging would give equal weight to rows/columns with different sizes
- Not scientifically accurate

### ✅ Correct Approach (Direct Aggregation):

```
Study Metrics = Computed directly from all cells
```

**Why?**
- Each cell contributes equally
- Mathematically correct
- Standard in information retrieval/metrics
- Reflects true reconstruction quality

---

## 6. Complete Validation Flow

### Step 1: Cell-Level Classification
```
For each cell (row i, column j):
    Compare LLM[i,j] vs GT[i,j]
    Classify: Match / Mismatch / Missing / Hallucination
```

### Step 2: Row-Level Metrics
```
For each row i:
    Row Accuracy[i] = (Matches in row i / Total cells in row i) × 100%
```

### Step 3: Column-Level Metrics
```
For each column j:
    Precision[j] = (Matches in column j / Total reconstructed in column j) × 100%
    Recall[j] = (Matches in column j / Total in GT column j) × 100%
    F1[j] = 2 × (Precision[j] × Recall[j]) / (Precision[j] + Recall[j])
```

### Step 4: Study-Level Metrics
```
Study Accuracy = (Total matches across all cells / Total cells) × 100%
Study Precision = (Total matches / Total reconstructed) × 100%
Study Recall = (Total matches / Total in GT) × 100%
Study F1 = 2 × (Study Precision × Study Recall) / (Study Precision + Study Recall)
```

---

## 7. What Gets Reported

### For Each Study:

**Primary Metrics:**
- ✅ Study Accuracy (%)
- ✅ Study Precision (%)
- ✅ Study Recall (%)
- ✅ Study F1 (%)

**Supporting Metrics:**
- Row count match (Yes/No)
- Total cells, Correct cells, Mismatch cells, Missing cells, Hallucination cells
- Row-level accuracies (for understanding row quality distribution)
- Column-level metrics (for understanding field-specific performance)

### For Overall (All Studies):

**Aggregate Metrics:**
- Overall Accuracy = (Total correct across all studies / Total cells across all studies) × 100%
- Overall Precision = (Total correct / Total reconstructed) × 100%
- Overall Recall = (Total correct / Total in GT) × 100%
- Overall F1 = Harmonic mean

**Breakdowns:**
- Per-field metrics (aggregated across all studies)
- Per-study metrics (study-by-study summary)
- Error distribution (missing, mismatch, hallucination frequencies)

---

## 8. Scientific Validation Rules

### Rule 1: Cell-Level Foundation
- Every metric starts from cell-level comparison
- No averaging of row/column metrics for study-level

### Rule 2: Standard Metrics
- **Precision**: Of what we reconstructed, how much is correct?
- **Recall**: Of what exists, how much did we capture?
- **F1**: Balances precision and recall (harmonic mean)

### Rule 3: Multiple Levels
- Report metrics at row, column, and study levels
- Each level provides different insights
- Study-level is primary (for overall assessment)

### Rule 4: Error Classification
- Classify errors: Missing, Mismatch, Hallucination
- Track error frequencies
- Understand failure modes

### Rule 5: Tolerance Handling
- Numeric fields: Use relative/absolute tolerance
- Text fields: Use exact/normalized matching
- Document tolerances clearly

---

## 9. Example: Complete Validation for Study 1

**Study 1 has:**
- 10 rows
- 66 columns
- Total: 660 cells

**Cell-Level Results:**
- Matches: 550 cells
- Mismatches: 80 cells
- Missing: 20 cells
- Hallucinations: 10 cells

**Row-Level Metrics:**
```
Row 1: 60/66 correct = 90.91% accuracy
Row 2: 55/66 correct = 83.33% accuracy
Row 3: 58/66 correct = 87.88% accuracy
...
Row 10: 52/66 correct = 78.79% accuracy
```

**Column-Level Metrics:**
```
reference: Precision=98%, Recall=99%, F1=98.5%
migration_coefficient: Precision=85%, Recall=82%, F1=83.5%
water: Precision=88%, Recall=85%, F1=86.5%
...
```

**Study-Level Metrics:**
```
Study Accuracy = 550/660 × 100% = 83.33%
Study Precision = 550/640 × 100% = 85.94%
Study Recall = 550/650 × 100% = 84.62%
Study F1 = 2 × (85.94 × 84.62) / (85.94 + 84.62) = 85.27%
```

**Reported:**
- ✅ Study Accuracy: 83.33%
- ✅ Study Precision: 85.94%
- ✅ Study Recall: 84.62%
- ✅ Study F1: 85.27%
- ✅ Row count match: Yes (10 expected, 10 reconstructed)
- ✅ Total cells: 660, Correct: 550, Mismatch: 80, Missing: 20, Hallucination: 10

---

## 10. Summary: Scoring Approach

### ✅ What We Do:

1. **Cell-level**: Classify each cell (Match/Mismatch/Missing/Hallucination)
2. **Row-level**: Compute row accuracy (for insights, NOT aggregation)
3. **Column-level**: Compute precision/recall/F1 per field (for insights, NOT aggregation)
4. **Study-level**: Compute metrics directly from all cells (PRIMARY METRIC)

### ❌ What We DON'T Do:

1. ❌ Average row accuracies to get study accuracy
2. ❌ Average column F1s to get study F1
3. ❌ Weight rows/columns differently

### ✅ Scientific Approach:

- **Study-level metrics computed directly from all cells**
- **Row/column metrics provide insights but don't aggregate**
- **Standard information retrieval metrics (Precision, Recall, F1)**
- **Multiple levels of analysis for comprehensive understanding**

---

## 11. Implementation in Script

The script computes:

1. **For each study:**
   - Cell-level classification (Match/Mismatch/Missing/Hallucination)
   - Row-level accuracy (for each row)
   - Column-level precision/recall/F1 (for each field)
   - **Study-level accuracy/precision/recall/F1 (computed directly from all cells)**

2. **For overall (all studies):**
   - Aggregate all cells across all studies
   - Compute overall metrics directly from aggregated cells
   - Per-field metrics aggregated across all studies
   - Per-study summary

**This ensures scientifically accurate, standard metrics that reflect true reconstruction quality.**

---

**Key Takeaway:** Study-level metrics are computed **directly from all cells**, not averaged from row/column metrics. This is the scientifically correct approach for validation.
