# How Validation Works — Line by Line, Column by Column

**Your setup:** 146 studies, each with N rows and 66 columns. Studies are identified by reference (1, 2, 3, … 146). Rows might have indices like [1], [2], [3], [4] within a study.

---

## 1. What We Compare

- **Ground truth:** One Excel with all 146 studies. Each row has a `reference` (study ID 1–146) and ~66 columns.
- **LLM predictions:** One table per study (same columns). You give Study 1’s table, then Study 2’s, etc.

For **each study** we do: row count check → row matching → then **line by line, column by column** comparison.

---

## 2. Step-by-Step (Per Study)

### Step 1: Filter by study

- **Ground truth:** Take only rows where `reference == study_id` (e.g. 1).  
  → You get **N rows** for that study (e.g. 10 rows for Study 1).
- **LLM:** You provide the table for that study.  
  → It has **M rows** (e.g. 10 rows).

So we have two tables for the same study:  
GT = N rows × 66 columns, LLM = M rows × 66 columns.

---

### Step 2: Row count check

- If **N ≠ M** → row count mismatch. We report that and **do not** compare cells (we can’t align rows).
- If **N = M** → we go to row matching, then cell-by-cell comparison.

---

### Step 3: Row matching (which line goes with which line)

We need to know: **GT row 1** ↔ **LLM row ?**, **GT row 2** ↔ **LLM row ?**, etc.

The script does **one** of two things:

**Option A – Match by content (if available)**  
If both tables have columns like `mix_id`, `curing_age`, `test_temperature` (or similar names), we match rows by these:

- For each **GT row**, we look for an **LLM row** with the same (or closest) mix_id, age, temperature.
- So GT “Mix_A, 28d” is compared to LLM “Mix_A, 28d”, even if their positions (e.g. row 2 vs row 5) differ.

**Option B – Match by position (fallback)**  
If we don’t have those columns (or they don’t match), we assume **same order**:

- GT row 1 ↔ LLM row 1  
- GT row 2 ↔ LLM row 2  
- GT row 3 ↔ LLM row 3  
- …

So “line by line” here means: **first line of GT with first line of LLM**, second with second, etc. Your “[1], [2], [3], [4]” style indices would typically align by this position (row 1 = [1], row 2 = [2], …).

After this we have a list of **matched pairs**:  
`(GT_row_index, LLM_row_index)` for each line.

---

### Step 4: Line by line, column by column (the 66 columns)

For **each matched pair** of rows (one GT row, one LLM row):

- We take **every column** that exists in either GT or LLM (except we skip the `reference` column for comparison).
- So we compare **all ~66 columns** (or whatever columns you have).

For **each column** in that row:

- We read:
  - **GT value** = value in that GT row for that column  
  - **LLM value** = value in that LLM row for that column  
- We classify the **cell**:
  - **Match** – same (or within tolerance for numbers)
  - **Mismatch** – different
  - **Missing** – LLM empty/missing, GT has a value
  - **Hallucination** – LLM has a value, GT empty/missing

So yes: we are looking **line by line** (each matched row pair) and **column by column** (each of the 66 columns) and comparing **cell by cell**.

---

## 3. Visual Summary (One Study)

```
Study 1 — Ground truth: 10 rows × 66 columns
Study 1 — LLM:          10 rows × 66 columns

Row count: 10 == 10 → OK, continue.

Row matching (e.g. by position):
  GT row 0  ↔ LLM row 0   → compare 66 cells
  GT row 1  ↔ LLM row 1   → compare 66 cells
  GT row 2  ↔ LLM row 2   → compare 66 cells
  …
  GT row 9  ↔ LLM row 9   → compare 66 cells

For each row pair, for each column (e.g. water, cement, migration_coefficient, …):
  cell_GT  vs  cell_LLM  → Match / Mismatch / Missing / Hallucination
```

So:

- **Line by line:** We compare the first line (row) of GT with the first line of LLM, then second with second, etc. (or by mix_id/age/temp if we use Option A).
- **Column by column:** For that line, we go through **each of the 66 columns** and compare the two values in that column.

---

## 4. How the “index” [1], [2], [3], [4] Fits

- If “[1], [2], [3], [4]” are **row positions** in your Excel/CSV (first data row, second data row, …), then **position matching** (Option B) does exactly that: row 1 with row 1, row 2 with row 2, etc.
- If “[1], [2], [3], [4]” are **values in a column** (e.g. mix_id or an index column), then:
  - If that column exists in both GT and LLM and we use it in matching (Option A), we pair rows by that (and the other id columns).
  - If we don’t use it and fall back to position, again row 1 with row 1, row 2 with row 2.

So we **are** looking line by line and at each of the 66 columns; the only choice is whether “line” is matched by **position** or by **identifier columns** (mix_id, age, etc.).

---

## 5. Short Answer to Your Question

- **Are we looking line by line?**  
  Yes. For each study we match one GT row to one LLM row (by position or by mix_id/age/temp), then process each such pair.

- **Are we looking at each and every column?**  
  Yes. For each matched row pair we loop over every column (all ~66) and compare the two values in that column (cell).

- **How we deal with “index [1], [2], [3], [4]”?**  
  Either by **row position** (first row = [1], second = [2], …) or by **matching on identifier columns** if present. So we are absolutely dealing with “this line vs this line” and “this column vs this column” for all 66 columns.

If you tell me the exact column names in your ground truth and LLM files (especially for study ID and row index/mix), I can say precisely which of the two matching options the script will use for you.
