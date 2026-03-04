# What You Get Per Study — Validation Output

**When you provide Study X, here's exactly what you'll receive:**

---

## 📊 For Each Study (e.g., Study 1)

### Primary Metrics (Study-Level)

**Computed directly from all cells in the study:**

```
✅ Study Accuracy: 83.33%
   = (550 correct cells / 660 total cells) × 100%

✅ Study Precision: 85.94%
   = (550 correct / 640 reconstructed) × 100%
   = Of what we reconstructed, 85.94% is correct

✅ Study Recall: 84.62%
   = (550 correct / 650 in ground truth) × 100%
   = Of what exists, we captured 84.62%

✅ Study F1 Score: 85.27%
   = Harmonic mean of Precision and Recall
   = 2 × (85.94 × 84.62) / (85.94 + 84.62)
```

**These are the PRIMARY metrics for the study.**

---

### Supporting Metrics

**Row Count:**
```
Expected rows: 10
Reconstructed rows: 10
Row count match: ✓ YES
```

**Cell Counts:**
```
Total cells: 660 (10 rows × 66 columns)
Correct cells: 550 (83.33%)
Mismatch cells: 80 (12.12%)
Missing cells: 20 (3.03%)
Hallucination cells: 10 (1.52%)
```

---

### Row-Level Metrics (For Insights)

**Shows quality of individual rows:**

```
Row 1: 60/66 correct = 90.91% accuracy
Row 2: 55/66 correct = 83.33% accuracy
Row 3: 58/66 correct = 87.88% accuracy
...
Row 10: 52/66 correct = 78.79% accuracy
```

**Purpose:** Identify problematic rows  
**NOT used for study-level aggregation** (study metrics computed directly from cells)

---

### Column-Level Metrics (For Insights)

**Shows performance per field (top 10 shown):**

```
🏆 TOP 10 COLUMNS (by F1):
  1. reference              | Precision:  98.5% | Recall:  99.2% | F1:  98.8%
  2. mix_id                 | Precision:  95.0% | Recall:  94.5% | F1:  94.7%
  3. curing_age             | Precision:  92.3% | Recall:  91.8% | F1:  92.0%
  4. water                  | Precision:  88.5% | Recall:  87.2% | F1:  87.8%
  5. cement                 | Precision:  87.0% | Recall:  86.5% | F1:  86.7%
  6. migration_coefficient  | Precision:  85.0% | Recall:  82.0% | F1:  83.5%
  7. w_b_ratio              | Precision:  84.0% | Recall:  81.5% | F1:  82.7%
  ...
```

**Purpose:** Identify problematic fields  
**NOT averaged to get study-level** (study metrics computed directly from cells)

---

## 🔢 How Study-Level Metrics Are Computed

### Step 1: Cell-Level Classification
```
For each cell (row i, column j):
    Compare LLM[i,j] vs GT[i,j]
    Classify: Match / Mismatch / Missing / Hallucination
```

### Step 2: Aggregate All Cells
```
Total cells = Sum of all cells across all rows and columns
Correct cells = Count of "Match" classifications
Mismatch cells = Count of "Mismatch" classifications
Missing cells = Count of "Missing" classifications
Hallucination cells = Count of "Hallucination" classifications
```

### Step 3: Compute Study Metrics
```
Study Accuracy = (Correct cells / Total cells) × 100%

Study Precision = (Correct cells / Total reconstructed) × 100%
                = Correct / (Correct + Mismatch + Hallucination)

Study Recall = (Correct cells / Total in ground truth) × 100%
             = Correct / (Correct + Mismatch + Missing)

Study F1 = 2 × (Precision × Recall) / (Precision + Recall)
```

**Key Point:** Study metrics are computed **directly from all cells**, not averaged from row/column metrics.

---

## 📋 Complete Output Example

When you provide Study 1, you'll see:

```
============================================================
VALIDATING STUDY 1
============================================================
LLM predictions shape: (10, 66)
Columns: ['reference', 'mix_id', 'water', 'cement', ...]

============================================================
STUDY 1 RESULTS
============================================================
Expected rows: 10
Reconstructed rows: 10
Row count match: ✓ YES

📊 METRICS:
  Accuracy: 83.33%
  Precision: 85.94%
  Recall: 84.62%
  F1 Score: 85.27%

📈 CELL COUNTS:
  Total cells: 660
  Correct: 550 (83.3%)
  Mismatches: 80
  Missing: 20
  Hallucinations: 10

🏆 TOP 10 COLUMNS (by F1):
  1. reference              | Precision:  98.5% | Recall:  99.2% | F1:  98.8%
  2. mix_id                 | Precision:  95.0% | Recall:  94.5% | F1:  94.7%
  3. curing_age             | Precision:  92.3% | Recall:  91.8% | F1:  92.0%
  4. water                  | Precision:  88.5% | Recall:  87.2% | F1:  87.8%
  5. cement                 | Precision:  87.0% | Recall:  86.5% | F1:  86.7%
  6. migration_coefficient  | Precision:  85.0% | Recall:  82.0% | F1:  83.5%
  7. w_b_ratio              | Precision:  84.0% | Recall:  81.5% | F1:  82.7%
  8. fly_ash                | Precision:  80.0% | Recall:  78.5% | F1:  79.2%
  9. slag                   | Precision:  78.0% | Recall:  76.0% | F1:  77.0%
 10. aggregates             | Precision:  75.0% | Recall:  73.5% | F1:  74.2%

📊 OVERALL PROGRESS (Studies validated: 1):
  Overall Accuracy: 83.33%
  Total cells validated: 660
  Correct cells: 550

✓ Results saved to: validation_results_accumulated.xlsx
✓ Progress: 1/146 studies validated

➡️  Ready for next study! Change study_id and run this cell again.
```

---

## 💾 What Gets Saved

After each study, the Excel file (`validation_results_accumulated.xlsx`) contains:

### Sheet 1: Study_Summary
```
Study_ID | Expected_Rows | Reconstructed_Rows | Row_Count_Match | Accuracy_% | Precision_% | Recall_% | F1_% | Total_Cells | Correct_Cells | ...
1        | 10            | 10                 | True            | 83.33      | 85.94       | 84.62    | 85.27| 660         | 550           | ...
```

### Sheet 2: Column_Metrics
```
Field                | Precision_% | Recall_% | F1_% | MAE | Matches | Mismatches | Missing | Hallucinations
reference            | 98.5        | 99.2     | 98.8 |     | 10      | 0          | 0       | 0
migration_coefficient | 85.0        | 82.0     | 83.5 | 0.5 | 8       | 1          | 1       | 0
...
```

### Sheet 3: Overall_Summary
```
Total_Studies_Validated | Row_Count_Match_Rate_% | Overall_Accuracy_% | Total_Cells | Correct_Cells | ...
1                      | 100.0                  | 83.33              | 660         | 550           | ...
```

---

## 🎯 Summary

**For each study, you get:**

1. ✅ **Primary Metrics:** Accuracy, Precision, Recall, F1 (computed directly from all cells)
2. ✅ **Row Count:** Match status and counts
3. ✅ **Cell Counts:** Total, Correct, Mismatch, Missing, Hallucination
4. ✅ **Row-Level Insights:** Per-row accuracy (for understanding row quality)
5. ✅ **Column-Level Insights:** Per-field precision/recall/F1 (for understanding field performance)
6. ✅ **Progress Tracking:** Overall progress across all studies validated so far

**All metrics are saved incrementally** to Excel file after each study.

**Study-level metrics are the PRIMARY metrics** — computed directly from all cells, not averaged.

---

**This gives you comprehensive validation at multiple levels while maintaining scientific accuracy!** 🎯
