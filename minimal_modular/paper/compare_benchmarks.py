import argparse
import json
import os
from typing import Any, Dict, List, Tuple

import pandas as pd


def _load_json(path: str) -> Dict[str, Any]:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def _get(d: Dict[str, Any], path: List[str], default: Any = None) -> Any:
    cur: Any = d
    for p in path:
        if not isinstance(cur, dict) or p not in cur:
            return default
        cur = cur[p]
    return cur


def _fmt(x: Any, digits: int = 3) -> str:
    if x is None:
        return "NA"
    try:
        return f"{float(x):.{digits}f}"
    except Exception:
        return str(x)


def _per_field_df(rep: Dict[str, Any]) -> pd.DataFrame:
    rows = []
    per_col = rep.get("per_column", {})
    if not isinstance(per_col, dict):
        return pd.DataFrame()
    for field, m in per_col.items():
        if not isinstance(m, dict):
            continue
        rows.append(
            {
                "field": field,
                "precision": float(m.get("precision", 0.0)),
                "recall": float(m.get("recall", 0.0)),
                "f1": float(m.get("f1", 0.0)),
                "pred_non_null": float(m.get("pred_non_null", 0.0)),
                "gt_non_null": float(m.get("gt_non_null", 0.0)),
                "tp": float(m.get("tp", 0.0)),
            }
        )
    df = pd.DataFrame(rows)
    if df.empty:
        return df
    return df.sort_values(["f1", "field"], ascending=[False, True])


def main() -> None:
    ap = argparse.ArgumentParser(description="Compare two benchmark_report.json files (CSR vs baseline)")
    ap.add_argument("--csr-report", required=True)
    ap.add_argument("--baseline-report", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--csr-label", default="CSR")
    ap.add_argument("--baseline-label", default="Baseline")
    args = ap.parse_args()

    os.makedirs(args.out_dir, exist_ok=True)
    csr = _load_json(args.csr_report)
    base = _load_json(args.baseline_report)

    # Summary table
    summary_rows: List[Tuple[str, Dict[str, Any]]] = [
        (
            args.csr_label,
            {
                "linked_row_fraction": _get(csr, ["linking", "linked_row_fraction"]),
                "linked_rows": _get(csr, ["linking", "linked_rows"]),
                "total_rows": _get(csr, ["linking", "total_rows"]),
                "row_count_exact_match_rate": _get(csr, ["row_count", "exact_match_rate"]),
                "row_count_under_rate": _get(csr, ["row_count", "under_rate"]),
                "row_count_over_rate": _get(csr, ["row_count", "over_rate"]),
                "matched_row_pairs": _get(csr, ["row_matching", "matched_row_pairs"]),
                "row_level_exact_match_rate": _get(csr, ["row_matching", "row_level_exact_match_rate"]),
            },
        ),
        (
            args.baseline_label,
            {
                "linked_row_fraction": _get(base, ["linking", "linked_row_fraction"]),
                "linked_rows": _get(base, ["linking", "linked_rows"]),
                "total_rows": _get(base, ["linking", "total_rows"]),
                "row_count_exact_match_rate": _get(base, ["row_count", "exact_match_rate"]),
                "row_count_under_rate": _get(base, ["row_count", "under_rate"]),
                "row_count_over_rate": _get(base, ["row_count", "over_rate"]),
                "matched_row_pairs": _get(base, ["row_matching", "matched_row_pairs"]),
                "row_level_exact_match_rate": _get(base, ["row_matching", "row_level_exact_match_rate"]),
            },
        ),
    ]

    df_summary = pd.DataFrame([{"run": k, **v} for k, v in summary_rows])
    summary_csv = os.path.join(args.out_dir, "csr_vs_baseline_summary.csv")
    df_summary.to_csv(summary_csv, index=False)

    # Per-field comparison (inner join on field)
    df_c = _per_field_df(csr).rename(
        columns={c: f"{c}_csr" for c in ["precision", "recall", "f1", "tp", "pred_non_null", "gt_non_null"] if c in _per_field_df(csr).columns}
    )
    df_b = _per_field_df(base).rename(
        columns={c: f"{c}_baseline" for c in ["precision", "recall", "f1", "tp", "pred_non_null", "gt_non_null"] if c in _per_field_df(base).columns}
    )
    if not df_c.empty and not df_b.empty:
        df_comp = df_c.merge(df_b, on="field", how="outer").fillna(0.0)
    else:
        df_comp = pd.DataFrame()
    per_field_csv = os.path.join(args.out_dir, "csr_vs_baseline_per_field.csv")
    df_comp.to_csv(per_field_csv, index=False)

    md = os.path.join(args.out_dir, "CSR_VS_BASELINE.md")
    with open(md, "w", encoding="utf-8") as f:
        f.write("## CSR vs baseline (Razmi ground truth)\n\n")
        f.write("### Summary\n\n")
        f.write("| run | linked_row_fraction | row_count_exact_match_rate | matched_row_pairs | row_level_exact_match_rate |\n")
        f.write("| --- | ---: | ---: | ---: | ---: |\n")
        for _, r in df_summary.iterrows():
            f.write(
                "| "
                + str(r["run"])
                + " | "
                + _fmt(r["linked_row_fraction"])
                + " | "
                + _fmt(r["row_count_exact_match_rate"])
                + " | "
                + str(int(r["matched_row_pairs"] or 0))
                + " | "
                + _fmt(r["row_level_exact_match_rate"])
                + " |\n"
            )
        f.write("\n### Per-field F1 (top 15 CSR fields)\n\n")
        df_top = _per_field_df(csr).head(15)
        if df_top.empty:
            f.write("_No per-field metrics available._\n")
        else:
            f.write("| field | F1 (CSR) | F1 (baseline) |\n")
            f.write("| --- | ---: | ---: |\n")
            base_map = {row["field"]: float(row["f1"]) for _, row in _per_field_df(base).iterrows()} if not _per_field_df(base).empty else {}
            for _, row in df_top.iterrows():
                field = str(row["field"])
                f1c = float(row["f1"])
                f1b = float(base_map.get(field, 0.0))
                f.write(f"| {field} | {_fmt(f1c)} | {_fmt(f1b)} |\n")

        f.write("\n### Files\n")
        f.write(f"- `csr_vs_baseline_summary.csv`\n")
        f.write(f"- `csr_vs_baseline_per_field.csv`\n")

    print(md)


if __name__ == "__main__":
    main()

