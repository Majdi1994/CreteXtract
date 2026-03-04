"""
Quick check: how many rows does Study 1 have in Validation_score.xlsx?
Run this with the Excel file CLOSED.
"""
import pandas as pd
import sys

PATH = r"c:\Users\majdi\OneDrive\Bureau\Important\The ocean of PhD\1. Registration @ McMaster\6. Papers\2. From unstructured literature\2. CreteXtract LLM Manual\4. Results\2. Migration\Extraction Module\Feb 15, 2026\Validation_score.xlsx"

if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else PATH
    try:
        df = pd.read_excel(path)
        # Try to find study 1
        ref_col = None
        for c in df.columns:
            if str(c).lower() in ("reference", "ref", "study_id", "study"):
                ref_col = c
                break
        if ref_col is None:
            ref_col = df.columns[0]
        study1 = df[df[ref_col] == 1]
        if len(study1) == 0:
            study1 = df[df[ref_col].astype(str).str.strip() == "1"]
        n = len(study1)
        print(f"Reference column: {ref_col}")
        print(f"Study 1 row count: {n}")
        print(f"Total rows in file: {len(df)}")
        if n == 6:
            print("OK: Study 1 has 6 rows (matches 1.csv).")
        else:
            print(f"Note: 1.csv has 6 rows; GT study 1 has {n}.")
    except Exception as e:
        print("Error:", e)
        print("Make sure Validation_score.xlsx is closed and the path is correct.")
