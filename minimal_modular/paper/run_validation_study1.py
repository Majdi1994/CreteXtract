"""
Run validation for Study 1 only.
Uses your ground truth Excel and LLM output 1.csv.

Ground truth (Validation_score.xlsx): Study 1 = 6 rows (user confirmed).
LLM output (1.csv): 6 rows.
Row count match expected: YES.
"""
import pandas as pd
import sys
import os

# Paths - set below or pass as: python run_validation_study1.py <ground_truth.xlsx> <1.csv>
GROUND_TRUTH_PATH = r"c:\Users\majdi\OneDrive\Bureau\Important\The ocean of PhD\1. Registration @ McMaster\6. Papers\2. From unstructured literature\2. CreteXtract LLM Manual\4. Results\2. Migration\Extraction Module\Feb 15, 2026\Validation_score.xlsx"
LLM_STUDY1_PATH = r"c:\Users\majdi\OneDrive\Bureau\Important\The ocean of PhD\1. Registration @ McMaster\6. Papers\2. From unstructured literature\2. CreteXtract LLM Manual\4. Results\2. Migration\Extraction Module\Feb 15, 2026\1-52\output\sources\1.csv"

def normalize_column_names(df):
    """Normalize column names: lowercase, spaces to underscores."""
    df = df.copy()
    df.columns = [str(c).strip().lower().replace(" ", "_") for c in df.columns]
    return df

def main(ground_truth_path=None, llm_path=None):
    gt_path = ground_truth_path or GROUND_TRUTH_PATH
    llm_path_in = llm_path or LLM_STUDY1_PATH
    print("Loading files...")
    
    if not os.path.exists(gt_path):
        print(f"ERROR: Ground truth file not found:\n{gt_path}")
        return
    if not os.path.exists(llm_path_in):
        print(f"ERROR: LLM file not found:\n{llm_path_in}")
        return
    
    gt_df = pd.read_excel(gt_path)
    llm_df = pd.read_csv(llm_path_in)
    
    # Normalize column names so GT and LLM can be compared
    gt_df = normalize_column_names(gt_df)
    llm_df = normalize_column_names(llm_df)
    
    # Find reference column in GT (study ID 1, 2, ... 146)
    ref_col = None
    for c in ["reference", "ref", "study_id", "study"]:
        if c in gt_df.columns:
            ref_col = c
            break
    if ref_col is None:
        ref_col = gt_df.columns[0]
        print(f"Using first column as reference: {ref_col}")
    
    # Ground truth for study 1
    gt_study1 = gt_df[gt_df[ref_col].astype(str).str.strip() == "1"].copy()
    if len(gt_study1) == 0:
        # Try numeric
        gt_study1 = gt_df[gt_df[ref_col] == 1].copy()
    if len(gt_study1) == 0:
        print("ERROR: No rows found for study 1 in ground truth. Check reference column and value.")
        print(f"Reference column: {ref_col}")
        print(f"Unique values in reference: {gt_df[ref_col].unique()[:20]}")
        return
    
    expected_rows = len(gt_study1)
    reconstructed_rows = len(llm_df)
    
    print(f"\n{'='*60}")
    print("STUDY 1 VALIDATION")
    print(f"{'='*60}")
    print(f"Ground truth rows (study 1): {expected_rows}")
    print(f"LLM reconstructed rows:       {reconstructed_rows}")
    print(f"Row count match: {'YES' if expected_rows == reconstructed_rows else 'NO'}")
    
    if expected_rows != reconstructed_rows:
        print("\nCannot compute cell-level metrics (row count mismatch).")
        return
    
    # Columns that exist in both (excluding reference and __source)
    skip_cols = {ref_col, "__source", "reference"}
    gt_cols = set(gt_study1.columns) - skip_cols
    llm_cols = set(llm_df.columns) - skip_cols
    common_cols = sorted(gt_cols & llm_cols)
    
    print(f"\nColumns compared: {len(common_cols)} (common between GT and LLM)")
    
    # Position-based row matching: row i <-> row i
    total_cells = 0
    correct_cells = 0
    mismatch_cells = 0
    missing_cells = 0
    hallucination_cells = 0
    
    def is_blank(v):
        if pd.isna(v): return True
        if isinstance(v, str) and v.strip().lower() in ("", "missing", "null", "nan"):
            return True
        return False
    
    def values_match(a, b):
        if is_blank(a) and is_blank(b): return True
        if is_blank(a) or is_blank(b): return False
        try:
            fa, fb = float(a), float(b)
            return abs(fa - fb) < 1e-6 or (abs(fa - fb) / max(abs(fb), 1e-10) < 0.01)
        except (ValueError, TypeError):
            return str(a).strip().lower() == str(b).strip().lower()
    
    for i in range(expected_rows):
        gt_row = gt_study1.iloc[i]
        llm_row = llm_df.iloc[i]
        for col in common_cols:
            gv = gt_row.get(col)
            lv = llm_row.get(col)
            total_cells += 1
            
            if is_blank(gv) and is_blank(lv):
                correct_cells += 1
            elif is_blank(lv) and not is_blank(gv):
                missing_cells += 1
            elif not is_blank(lv) and is_blank(gv):
                hallucination_cells += 1
            elif values_match(lv, gv):
                correct_cells += 1
            else:
                mismatch_cells += 1
    
    # Metrics
    accuracy = (correct_cells / total_cells * 100) if total_cells else 0
    total_reconstructed = correct_cells + mismatch_cells + hallucination_cells
    precision = (correct_cells / total_reconstructed * 100) if total_reconstructed else 0
    total_gt = correct_cells + mismatch_cells + missing_cells
    recall = (correct_cells / total_gt * 100) if total_gt else 0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) else 0
    
    print(f"\n{'='*60}")
    print("RESULTS")
    print(f"{'='*60}")
    print(f"  Accuracy:  {accuracy:.2f}%")
    print(f"  Precision: {precision:.2f}%")
    print(f"  Recall:    {recall:.2f}%")
    print(f"  F1 Score:  {f1:.2f}%")
    print(f"\n  Total cells:   {total_cells}")
    print(f"  Correct:       {correct_cells}")
    print(f"  Mismatch:      {mismatch_cells}")
    print(f"  Missing:       {missing_cells}")
    print(f"  Hallucination: {hallucination_cells}")
    print(f"{'='*60}\n")

if __name__ == "__main__":
    a, b = GROUND_TRUTH_PATH, LLM_STUDY1_PATH
    if len(sys.argv) >= 3:
        a, b = sys.argv[1], sys.argv[2]
    elif len(sys.argv) == 2:
        b = sys.argv[1]
    main(ground_truth_path=a, llm_path=b)
