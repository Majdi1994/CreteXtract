# Validation Protocol — Manual Comparison Against Ground Truth

**Goal:** Systematic validation of LLM reconstruction against manual collection (146 studies)

**Ground Truth:** Manual collection from 146 studies (same as Razmi et al. 2025)

---

## 1. Validation Strategy Overview

### You DO Have Ground Truth!

The manual collection IS your ground truth. You can compute:
- **Precision:** Correctly reconstructed / Total reconstructed
- **Recall:** Correctly reconstructed / Total in ground truth
- **F1:** Harmonic mean of precision and recall
- **Accuracy:** Correct values / Total values

### Validation Flow

1. **Study-level validation:** Row-count match check
2. **Row-level validation:** Compare each reconstructed row to ground truth
3. **Column-level validation:** Per-field precision/recall
4. **Error quantification:** Absolute error, relative error, match/no-match

---

## 2. Step-by-Step Validation Protocol

### Step 1: Row-Count Validation (Per Study)

**For each study:**

1. **Expected rows:** Count from manual collection (ground truth)
2. **Reconstructed rows:** Count from LLM output
3. **Match check:** Expected == Reconstructed?

**Record:**
- Study ID
- Expected row count
- Reconstructed row count
- Match status (Yes/No)
- If mismatch: Under-reconstruction (reconstructed < expected) or Over-reconstruction (reconstructed > expected)

**Metrics:**
- Row-count match rate = (Studies with match / Total studies) × 100%

**Action:**
- If **match:** Proceed to Step 2 (row-level comparison)
- If **mismatch:** Flag for manual review, note reason (chunking failure, ambiguous rows, etc.)

---

### Step 2: Row-Level Validation (Per Study, If Row Count Matches)

**For each study with matching row count:**

**For each row (1 to N):**

1. **Match reconstructed row to ground truth row**
   - Use mix_id + curing_age + test_temperature (or similar unique identifier)
   - If no unique identifier, match by position (row 1 → row 1, etc.)

2. **Compare each column:**
   - For each field in schema (66 columns total)
   - Compare: LLM_value vs. Human_value

3. **Record per field:**
   - Field name
   - LLM value
   - Human value (ground truth)
   - Match status (Match/Mismatch/Missing)
   - Error type (if mismatch):
     - Absolute error = |LLM_value - Human_value|
     - Relative error = |LLM_value - Human_value| / Human_value × 100%
     - For text fields: Exact match (Yes/No)
     - For numeric fields: Within tolerance? (e.g., ±1% for migration coefficients, ±0.01 for w/b ratios)

**Record per row:**
- Row ID
- Fields matched: X / 66
- Fields mismatched: Y / 66
- Fields missing: Z / 66
- Row accuracy = (Fields matched / Total fields) × 100%

---

### Step 3: Column-Level Validation (Across All Studies)

**For each column (field) in schema:**

**Across all studies:**

1. **Count matches:**
   - Total cells where LLM_value == Human_value (within tolerance for numerics)

2. **Count mismatches:**
   - Total cells where LLM_value != Human_value

3. **Count missing:**
   - Total cells where LLM_value is "Missing" or NULL but Human_value exists
   - Total cells where Human_value is missing but LLM_value exists (hallucination)

**Compute metrics:**

- **Precision** = (Correctly reconstructed / Total reconstructed) × 100%
  - = (Matches / (Matches + Mismatches + Hallucinations)) × 100%

- **Recall** = (Correctly reconstructed / Total in ground truth) × 100%
  - = (Matches / (Matches + Mismatches + Missing)) × 100%

- **F1** = 2 × (Precision × Recall) / (Precision + Recall)

- **Accuracy** = (Matches / Total cells) × 100%

**For numeric fields, also compute:**
- **Mean Absolute Error (MAE)** = Average(|LLM_value - Human_value|)
- **Mean Relative Error (MRE)** = Average(|LLM_value - Human_value| / Human_value) × 100%
- **Root Mean Squared Error (RMSE)** = √(Average((LLM_value - Human_value)²))

**For text fields:**
- **Exact match rate** = (Exact matches / Total) × 100%
- **Normalized match rate** = (Matches after normalization / Total) × 100%

---

### Step 4: Study-Level Aggregation

**For each study:**

1. **Row-count match:** Yes/No
2. **Row-level accuracy:** Average accuracy across all rows in study
3. **Column-level performance:** Per-field precision/recall for this study
4. **Overall study accuracy:** (Total correct cells / Total cells) × 100%
5. **Error distribution:** Count of errors by type (missing, mismatch, hallucination)

**Record:**
- Study ID
- Row-count match status
- Number of rows
- Number of columns
- Total cells
- Correct cells
- Study accuracy
- Common error types
- Notes (layout issues, unit problems, etc.)

---

## 3. Error Classification

### Error Types

**1. Missing Value:**
- LLM: "Missing" or NULL
- Human: Has value
- Impact: Reduces recall

**2. Mismatch:**
- LLM: Value exists but differs from human
- Human: Value exists
- Impact: Reduces precision and recall
- Subtypes:
  - Unit conversion error (e.g., kg/m³ vs. g/L)
  - Calculation error (e.g., w/b ratio calculation)
  - Format variation (e.g., "0.45" vs. "0.450")
  - Precision difference (e.g., 8.5 vs. 8.52)

**3. Hallucination:**
- LLM: Value exists
- Human: Missing or NULL
- Impact: Reduces precision

**4. Row-Count Mismatch:**
- Under-reconstruction: LLM rows < Human rows
- Over-reconstruction: LLM rows > Human rows
- Impact: Affects dataset completeness

---

## 4. Validation Spreadsheet Structure

### Sheet 1: Study-Level Summary

| Study ID | Expected Rows | Reconstructed Rows | Match Status | Study Accuracy | Notes |
|----------|---------------|---------------------|--------------|----------------|-------|
| Study_001 | 10 | 10 | Match | 85% | - |
| Study_002 | 25 | 23 | Under | N/A | Chunking failure |
| ... | ... | ... | ... | ... | ... |

### Sheet 2: Row-Level Comparison (Per Study)

**For each study, create a sheet:**

| Row ID | Mix ID | Age | Field_1 | Field_2 | ... | Field_66 | Row Accuracy |
|--------|--------|-----|---------|---------|-----|-----------|--------------|
| | LLM | | value | value | ... | value | |
| | Human | | value | value | ... | value | |
| | Match | | Y/N | Y/N | ... | Y/N | 85% |

### Sheet 3: Column-Level Metrics

| Field Name | Type | Total Cells | Matches | Mismatches | Missing | Hallucinations | Precision | Recall | F1 | MAE | MRE |
|------------|------|-------------|---------|------------|---------|----------------|-----------|--------|----|----|----|
| reference | Text | 1460 | 1400 | 50 | 10 | 0 | 96.6% | 99.3% | 97.9% | - | - |
| migration_coefficient | Numeric | 1460 | 1200 | 200 | 50 | 10 | 85.1% | 96.0% | 90.2% | 0.5 | 5.2% |
| ... | ... | ... | ... | ... | ... | ... | ... | ... | ... | ... | ... |

### Sheet 4: Error Analysis

| Study ID | Error Type | Field | Count | Percentage | Notes |
|----------|------------|-------|-------|------------|-------|
| Study_001 | Missing | fly_ash | 5 | 50% | SCM not reported |
| Study_002 | Mismatch | migration_coefficient | 2 | 8% | Unit conversion |
| ... | ... | ... | ... | ... | ... |

---

## 5. Validation Metrics Computation

### Python Pseudocode for Metrics

```python
# Row-count match rate
row_count_match_rate = (studies_with_matching_rows / total_studies) * 100

# Per-field precision
for field in schema_fields:
    matches = count_matches(field)
    mismatches = count_mismatches(field)
    hallucinations = count_hallucinations(field)
    
    precision = (matches / (matches + mismatches + hallucinations)) * 100
    recall = (matches / (matches + mismatches + missing)) * 100
    f1 = 2 * (precision * recall) / (precision + recall)

# Per-row accuracy
for row in rows:
    correct_fields = count_matches_in_row(row)
    total_fields = len(schema_fields)
    row_accuracy = (correct_fields / total_fields) * 100

# Per-study accuracy
for study in studies:
    correct_cells = count_matches_in_study(study)
    total_cells = count_total_cells(study)
    study_accuracy = (correct_cells / total_cells) * 100

# Mean Absolute Error (for numeric fields)
for field in numeric_fields:
    errors = [abs(llm_value - human_value) for llm_value, human_value in zip(llm_values, human_values)]
    mae = mean(errors)
    mre = mean([abs(llm_value - human_value) / human_value * 100 for llm_value, human_value in zip(llm_values, human_values)])
```

---

## 6. Tolerance Definitions

### For Numeric Fields

**Migration Coefficient (10^-12 m²/s):**
- Tolerance: ±1% relative error OR ±0.1 absolute error
- Match if: |LLM - Human| / Human ≤ 0.01 OR |LLM - Human| ≤ 0.1

**Water-to-Binder Ratio (dimensionless):**
- Tolerance: ±0.01 absolute error
- Match if: |LLM - Human| ≤ 0.01

**Mix Design (kg/m³):**
- Tolerance: ±1% relative error OR ±5 kg/m³ absolute error
- Match if: |LLM - Human| / Human ≤ 0.01 OR |LLM - Human| ≤ 5

**Curing Age (days):**
- Tolerance: Exact match (or ±1 day if rounding differences)
- Match if: |LLM - Human| ≤ 1

**Test Temperature (°C):**
- Tolerance: Exact match (or ±1°C if rounding differences)
- Match if: |LLM - Human| ≤ 1

### For Text Fields

**Reference, Mix ID:**
- Tolerance: Exact match OR normalized match (whitespace, case-insensitive)
- Match if: normalize(LLM) == normalize(Human)

**Test Solution:**
- Tolerance: Exact match OR semantic match (e.g., "0.3M NaOH" == "0.3 M NaOH")
- Match if: normalize(LLM) == normalize(Human)

---

## 7. Validation Checklist

### Per Study

- [ ] Expected row count recorded
- [ ] Reconstructed row count recorded
- [ ] Row-count match status determined
- [ ] If match: All rows compared column-by-column
- [ ] Per-row accuracy computed
- [ ] Per-field matches/mismatches recorded
- [ ] Error types classified
- [ ] Study accuracy computed
- [ ] Notes recorded (layout issues, unit problems, etc.)

### Across All Studies

- [ ] Row-count match rate computed
- [ ] Per-field precision/recall/F1 computed
- [ ] Per-field MAE/MRE computed (for numerics)
- [ ] Overall accuracy computed
- [ ] Error distribution analyzed
- [ ] Breakdowns generated (by table size, layout type, etc.)

---

## 8. Reporting Strategy

### What to Report

**Aggregate Metrics:**
- Row-count match rate: X%
- Overall precision: Y%
- Overall recall: Z%
- Overall F1: W%
- Overall accuracy: V%

**Per-Field Breakdown:**
- Precision/recall/F1 for each of 66 columns
- MAE/MRE for numeric fields
- Common error types per field

**Per-Study Breakdown:**
- Study-level accuracy distribution
- Studies with perfect match
- Studies with high error rates (and reasons)

**Error Analysis:**
- Error type frequencies
- Error distribution by field type
- Common failure modes

### What NOT to Report

- Don't hide studies with low accuracy
- Don't report only averages without breakdowns
- Don't ignore failure modes

---

## 9. Expected Outcomes (Realistic Targets)

### Row-Count Match Rate
- **Target:** 70–80% (honest reporting)
- **Breakdown:** Small tables 85–95%, Medium 70–85%, Large 60–75%

### Column-Level Performance
- **Categorical fields (reference, mix_id):** 85–95% precision/recall
- **Numerical fields (migration_coefficient):** 75–85% precision/recall
- **Mix design fields (water, cement, SCMs):** 70–85% precision/recall

### Study-Level Accuracy
- **Target:** 70–85% average
- **Distribution:** Some studies 90%+, some 60–70% (transparent reporting)

---

## 10. Next Steps

1. **Set up validation spreadsheet** (4 sheets: study-level, row-level, column-level, error analysis)
2. **Define tolerances** for each field type
3. **Start validation study-by-study:**
   - Check row-count match first
   - If match, compare rows column-by-column
   - Record matches/mismatches/missing/hallucinations
4. **Compute metrics** after each study (running totals)
5. **Generate breakdowns** (by table size, layout type, field type)
6. **Analyze error patterns** (common failure modes)
7. **Report transparently** (successes and failures)

---

## 11. Validation Script Template

If you want to automate part of the comparison, here's a template:

```python
import pandas as pd
import numpy as np

def validate_study(llm_data, ground_truth_data, study_id, tolerances):
    """
    Validate LLM reconstruction against ground truth for one study.
    
    Returns: validation_results dictionary
    """
    results = {
        'study_id': study_id,
        'expected_rows': len(ground_truth_data),
        'reconstructed_rows': len(llm_data),
        'row_count_match': len(llm_data) == len(ground_truth_data),
        'row_level_results': [],
        'column_level_results': {},
        'study_accuracy': 0.0
    }
    
    # Row-count check
    if results['row_count_match']:
        # Row-level comparison
        total_cells = 0
        correct_cells = 0
        
        for idx, (llm_row, gt_row) in enumerate(zip(llm_data, ground_truth_data)):
            row_results = compare_row(llm_row, gt_row, tolerances)
            results['row_level_results'].append(row_results)
            total_cells += row_results['total_fields']
            correct_cells += row_results['correct_fields']
        
        results['study_accuracy'] = (correct_cells / total_cells) * 100 if total_cells > 0 else 0.0
        
        # Column-level metrics
        results['column_level_results'] = compute_column_metrics(llm_data, ground_truth_data, tolerances)
    
    return results

def compare_row(llm_row, gt_row, tolerances):
    """Compare one row field-by-field."""
    row_results = {
        'row_id': llm_row.get('row_id', 'unknown'),
        'total_fields': 0,
        'correct_fields': 0,
        'field_results': {}
    }
    
    for field_name in llm_row.keys():
        if field_name in gt_row:
            row_results['total_fields'] += 1
            llm_value = llm_row[field_name]
            gt_value = gt_row[field_name]
            
            # Check match based on field type and tolerance
            is_match = check_match(llm_value, gt_value, field_name, tolerances)
            
            row_results['field_results'][field_name] = {
                'llm_value': llm_value,
                'gt_value': gt_value,
                'match': is_match,
                'error': compute_error(llm_value, gt_value, field_name) if not is_match else 0
            }
            
            if is_match:
                row_results['correct_fields'] += 1
    
    return row_results

def check_match(llm_value, gt_value, field_name, tolerances):
    """Check if values match within tolerance."""
    # Handle missing values
    if pd.isna(llm_value) and pd.isna(gt_value):
        return True
    if pd.isna(llm_value) or pd.isna(gt_value):
        return False
    
    # Get tolerance for this field
    tolerance = tolerances.get(field_name, {'type': 'exact'})
    
    if tolerance['type'] == 'exact':
        return llm_value == gt_value
    elif tolerance['type'] == 'absolute':
        return abs(llm_value - gt_value) <= tolerance['value']
    elif tolerance['type'] == 'relative':
        if gt_value == 0:
            return llm_value == 0
        return abs(llm_value - gt_value) / abs(gt_value) <= tolerance['value']
    elif tolerance['type'] == 'normalized_text':
        return normalize_text(str(llm_value)) == normalize_text(str(gt_value))
    
    return False

def compute_column_metrics(llm_data, gt_data, tolerances):
    """Compute precision/recall/F1 for each column."""
    column_metrics = {}
    
    # Get all field names
    all_fields = set()
    for row in llm_data:
        all_fields.update(row.keys())
    for row in gt_data:
        all_fields.update(row.keys())
    
    for field in all_fields:
        matches = 0
        mismatches = 0
        missing = 0
        hallucinations = 0
        
        # Compare across all rows
        for llm_row, gt_row in zip(llm_data, gt_data):
            llm_val = llm_row.get(field)
            gt_val = gt_row.get(field)
            
            if pd.isna(llm_val) and pd.isna(gt_val):
                matches += 1
            elif pd.isna(llm_val) and not pd.isna(gt_val):
                missing += 1
            elif not pd.isna(llm_val) and pd.isna(gt_val):
                hallucinations += 1
            elif check_match(llm_val, gt_val, field, tolerances):
                matches += 1
            else:
                mismatches += 1
        
        # Compute metrics
        total_reconstructed = matches + mismatches + hallucinations
        total_ground_truth = matches + mismatches + missing
        
        precision = (matches / total_reconstructed * 100) if total_reconstructed > 0 else 0
        recall = (matches / total_ground_truth * 100) if total_ground_truth > 0 else 0
        f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0
        
        column_metrics[field] = {
            'matches': matches,
            'mismatches': mismatches,
            'missing': missing,
            'hallucinations': hallucinations,
            'precision': precision,
            'recall': recall,
            'f1': f1
        }
    
    return column_metrics
```

---

**Remember:** You DO have ground truth (manual collection), so you can compute precision, recall, F1, and accuracy. The key is systematic comparison study-by-study, row-by-row, column-by-column, with proper tolerance definitions for each field type.
