# Validation Workflow Guide — How to Use the Script

**Goal:** Clarify different ways to provide data and run validation

---

## 📋 What You Need to Provide

### Required:
1. **Ground Truth File:** `Validation_score.xlsx` (already shared)
   - Contains all 146 studies with manual collection data
   - Has a `reference` column (or similar) with study IDs (1-146)

### LLM Predictions (choose one option below):

---

## 🔄 Workflow Options

### **Option A: All Files Upfront (Recommended if you have all ready)**

**What you provide:**
- `Validation_score.xlsx` (ground truth)
- 146 separate LLM prediction files:
  - `llm_study_1.csv` (or .json, .xlsx)
  - `llm_study_2.csv`
  - ...
  - `llm_study_146.csv`

**How to use:**
```python
from validate_llm_results import LLMValidator
import pandas as pd

# 1. Initialize validator
validator = LLMValidator("Validation_score.xlsx")

# 2. Load all LLM predictions at once
llm_predictions = {}
for study_id in range(1, 147):
    try:
        llm_data = pd.read_csv(f"llm_study_{study_id}.csv")
        llm_predictions[study_id] = llm_data
    except FileNotFoundError:
        print(f"⚠️ Study {study_id} file not found")
        continue

# 3. Validate all studies
results = validator.validate_all_studies(llm_predictions)

# 4. Save results
validator.save_results("validation_results.xlsx")
```

**Pros:** Fast, automated, complete results  
**Cons:** Need all files ready

---

### **Option B: One Combined File**

**What you provide:**
- `Validation_score.xlsx` (ground truth)
- One combined file: `all_llm_predictions.csv` (or .xlsx)
  - Contains all 146 studies
  - Has a `reference` or `study_id` column to identify studies

**How to use:**
```python
from validate_llm_results import LLMValidator
import pandas as pd

# 1. Initialize validator
validator = LLMValidator("Validation_score.xlsx")

# 2. Load combined LLM predictions
all_llm_data = pd.read_csv("all_llm_predictions.csv")

# 3. Split by study_id
llm_predictions = {}
for study_id in range(1, 147):
    study_data = all_llm_data[all_llm_data['reference'] == study_id].copy()
    if len(study_data) > 0:
        llm_predictions[study_id] = study_data

# 4. Validate all studies
results = validator.validate_all_studies(llm_predictions)

# 5. Save results
validator.save_results("validation_results.xlsx")
```

**Pros:** Single file to manage  
**Cons:** Need to split by study_id

---

### **Option C: Study-by-Study (Interactive)**

**What you provide:**
- `Validation_score.xlsx` (ground truth)
- LLM predictions one study at a time (as we loop)

**How to use:**
```python
from validate_llm_results import LLMValidator
import pandas as pd

# 1. Initialize validator
validator = LLMValidator("Validation_score.xlsx")

# 2. Accumulate predictions as you provide them
llm_predictions = {}

# Study 1
study_id = 1
llm_data_study_1 = pd.read_csv("llm_study_1.csv")  # or you provide DataFrame
llm_predictions[1] = llm_data_study_1
result_1 = validator.validate_study(1, llm_data_study_1)
print(f"Study 1: Accuracy = {result_1.get('study_accuracy', 0):.1f}%")

# Study 2
study_id = 2
llm_data_study_2 = pd.read_csv("llm_study_2.csv")
llm_predictions[2] = llm_data_study_2
result_2 = validator.validate_study(2, llm_data_study_2)
print(f"Study 2: Accuracy = {result_2.get('study_accuracy', 0):.1f}%")

# ... continue for all 146 studies

# 3. After all studies loaded, get overall summary
results = validator.validate_all_studies(llm_predictions)
validator.save_results("validation_results.xlsx")
```

**Pros:** Flexible, can check results incrementally  
**Cons:** More manual steps

---

### **Option D: Batch Processing (Hybrid)**

**What you provide:**
- `Validation_score.xlsx` (ground truth)
- LLM predictions in batches (e.g., studies 1-50, then 51-100, then 101-146)

**How to use:**
```python
from validate_llm_results import LLMValidator
import pandas as pd

# 1. Initialize validator
validator = LLMValidator("Validation_score.xlsx")

# 2. Load and validate in batches
llm_predictions = {}

# Batch 1: Studies 1-50
print("Loading Batch 1 (studies 1-50)...")
for study_id in range(1, 51):
    llm_data = pd.read_csv(f"llm_study_{study_id}.csv")
    llm_predictions[study_id] = llm_data

results_batch1 = validator.validate_all_studies(llm_predictions)
print(f"Batch 1 complete: {results_batch1['overall']['overall_accuracy']:.1f}% accuracy")

# Batch 2: Studies 51-100
print("Loading Batch 2 (studies 51-100)...")
for study_id in range(51, 101):
    llm_data = pd.read_csv(f"llm_study_{study_id}.csv")
    llm_predictions[study_id] = llm_data

results_batch2 = validator.validate_all_studies(llm_predictions)
print(f"Batch 2 complete: {results_batch2['overall']['overall_accuracy']:.1f}% accuracy")

# Batch 3: Studies 101-146
print("Loading Batch 3 (studies 101-146)...")
for study_id in range(101, 147):
    llm_data = pd.read_csv(f"llm_study_{study_id}.csv")
    llm_predictions[study_id] = llm_data

# Final validation
final_results = validator.validate_all_studies(llm_predictions)
validator.save_results("validation_results.xlsx")
```

**Pros:** Flexible, can process as files become available  
**Cons:** Need to manage batches

---

## 🎯 Recommended Workflow

**I recommend Option A (All Files Upfront)** if you have all 146 LLM prediction files ready.

**If not, use Option D (Batch Processing)** to validate in chunks as you generate them.

---

## 📝 File Format Requirements

### Ground Truth File (`Validation_score.xlsx`):
- Excel file with all 146 studies
- Must have a column identifying studies (e.g., `reference`, `study_id`)
- Script will auto-detect the reference column

### LLM Prediction Files:

**Format 1: Separate CSV files**
```
llm_study_1.csv
llm_study_2.csv
...
llm_study_146.csv
```

**Format 2: Separate JSON files**
```
llm_study_1.json
llm_study_2.json
...
llm_study_146.json
```

**Format 3: Separate Excel files**
```
llm_study_1.xlsx
llm_study_2.xlsx
...
llm_study_146.xlsx
```

**Format 4: One combined file**
```
all_llm_predictions.csv  (or .xlsx)
- Must have a column to identify studies (e.g., 'reference', 'study_id')
```

---

## 🔍 What the Script Does

1. **Loads ground truth** from `Validation_score.xlsx`
2. **For each study (1-146):**
   - Checks row count match (expected vs. reconstructed)
   - If match: compares rows column-by-column (all 66 fields)
   - Computes: accuracy, precision, recall, F1 per study
3. **Aggregates results:**
   - Overall metrics across all studies
   - Per-field metrics (precision/recall/F1 for each of 66 columns)
   - Error analysis (missing, mismatch, hallucination)
4. **Saves results** to Excel with 3 sheets:
   - Study_Summary: Per-study metrics
   - Column_Metrics: Per-field metrics
   - Overall_Summary: Aggregate metrics

---

## ❓ Questions to Clarify

**Please tell me:**

1. **Do you have all 146 LLM prediction files ready?**
   - Yes → Use Option A (all files upfront)
   - No → Use Option D (batch processing)

2. **What format are your LLM predictions in?**
   - Separate CSV files per study?
   - One combined CSV/Excel file?
   - JSON files?
   - Something else?

3. **What column names do your LLM predictions use?**
   - Same as ground truth?
   - Different names? (I can map them)

4. **Do you want to validate all at once or study-by-study?**
   - All at once → Faster, complete results
   - Study-by-study → More control, incremental results

---

## 🚀 Quick Start (Once You Provide Format)

Once you tell me your format, I'll give you the exact code to run:

```python
# Example (will customize based on your format):
from validate_llm_results import LLMValidator
import pandas as pd

validator = LLMValidator("Validation_score.xlsx")

# Load your LLM predictions (format TBD)
llm_predictions = load_your_llm_predictions()  # Will customize this

# Validate
results = validator.validate_all_studies(llm_predictions)

# Save
validator.save_results("validation_results.xlsx")
```

---

**Let me know:**
1. Do you have all 146 files ready, or will you provide them one-by-one?
2. What format are your LLM predictions in?
3. What column names do they use?

Then I'll give you the exact code to run! 🎯
