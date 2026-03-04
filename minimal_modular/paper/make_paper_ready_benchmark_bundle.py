import argparse
import json
import os
from typing import Any, Dict, List, Tuple

import matplotlib.pyplot as plt
import pandas as pd


def _load_json(path: str) -> Dict[str, Any]:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def _ensure_dir(p: str) -> None:
    os.makedirs(p, exist_ok=True)


def _save_fig(path: str) -> None:
    plt.tight_layout()
    plt.savefig(path, dpi=300)
    plt.close()


def _sorted_field_metrics(per_col: Dict[str, Any]) -> pd.DataFrame:
    rows = []
    for field, m in per_col.items():
        rows.append(
            {
                "field": field,
                "precision": float(m.get("precision", 0.0)),
                "recall": float(m.get("recall", 0.0)),
                "f1": float(m.get("f1", 0.0)),
                "tp": float(m.get("tp", 0.0)),
                "pred_non_null": float(m.get("pred_non_null", 0.0)),
                "gt_non_null": float(m.get("gt_non_null", 0.0)),
            }
        )
    df = pd.DataFrame(rows)
    if df.empty:
        return df
    return df.sort_values(["f1", "field"], ascending=[False, True])


def _make_markdown_table(df: pd.DataFrame, max_rows: int = 20) -> str:
    if df.empty:
        return "_No column metrics available._\n"

    show = df.copy().head(max_rows)
    show["precision"] = show["precision"].map(lambda x: f"{x:.3f}")
    show["recall"] = show["recall"].map(lambda x: f"{x:.3f}")
    show["f1"] = show["f1"].map(lambda x: f"{x:.3f}")
    show["tp"] = show["tp"].astype(int)
    show["pred_non_null"] = show["pred_non_null"].astype(int)
    show["gt_non_null"] = show["gt_non_null"].astype(int)

    cols = ["field", "precision", "recall", "f1", "tp", "pred_non_null", "gt_non_null"]
    header = "| " + " | ".join(cols) + " |"
    sep = "| " + " | ".join(["---"] * len(cols)) + " |"
    lines = [header, sep]
    for _, r in show.iterrows():
        lines.append("| " + " | ".join(str(r[c]) for c in cols) + " |")
    return "\n".join(lines) + "\n"


def _plot_f1_bar(df_cols: pd.DataFrame, out_png: str) -> None:
    if df_cols.empty:
        return
    df = df_cols.sort_values("f1", ascending=True)
    plt.figure(figsize=(10, max(4.5, 0.35 * len(df))))
    plt.barh(df["field"], df["f1"], color="#2F6F8E")
    plt.xlim(0, 1.0)
    plt.xlabel("F1 score vs Razmi ground truth")
    plt.ylabel("Field")
    plt.title("Per-field F1 (linked, matched rows only)")
    _save_fig(out_png)


def _plot_row_count_diff_hist(row_count_csv: str, out_png: str) -> None:
    rc = pd.read_csv(row_count_csv)
    if rc.empty or "diff" not in rc.columns:
        return
    diffs = rc["diff"].astype(float)
    plt.figure(figsize=(7, 4.5))
    plt.hist(diffs, bins=30, edgecolor="black", color="#6A9F58", alpha=0.85)
    plt.xlabel("Row-count difference per paper (actual − expected)")
    plt.ylabel("Number of papers")
    plt.title("Row-count error distribution (linked papers)")
    _save_fig(out_png)


def _plot_top_failures(failure_modes: Dict[str, Any], out_png: str, top_n: int = 10) -> None:
    items: List[Tuple[str, int]] = []
    for k, v in failure_modes.items():
        try:
            items.append((k, int(v)))
        except Exception:
            continue
    items.sort(key=lambda kv: kv[1], reverse=True)
    items = items[:top_n]
    if not items:
        return
    labels = [k for k, _ in items][::-1]
    vals = [v for _, v in items][::-1]
    plt.figure(figsize=(10, max(4.5, 0.35 * len(labels))))
    plt.barh(labels, vals, color="#8E3B46")
    plt.xlabel("Count")
    plt.ylabel("Failure mode")
    plt.title("Top failure modes (counts)")
    _save_fig(out_png)


def main() -> None:
    ap = argparse.ArgumentParser(description="Create paper-ready benchmark tables/figures from benchmark_report.json")
    ap.add_argument("--report-json", required=True, help="Path to benchmark_report.json")
    ap.add_argument("--out-dir", required=True, help="Output directory for paper-ready bundle")
    ap.add_argument("--label", default="CSR run", help="Label used in outputs")
    args = ap.parse_args()

    _ensure_dir(args.out_dir)
    rep = _load_json(args.report_json)

    # Summary numbers for manuscript
    linking = rep.get("linking", {})
    row_count = rep.get("row_count", {})
    row_matching = rep.get("row_matching", {})
    per_col = rep.get("per_column", {})

    df_cols = _sorted_field_metrics(per_col)
    cols_csv = os.path.join(args.out_dir, "per_field_metrics.csv")
    df_cols.to_csv(cols_csv, index=False)

    # Figures
    f1_png = os.path.join(args.out_dir, "fig_f1_by_field.png")
    _plot_f1_bar(df_cols, f1_png)

    row_count_csv = row_count.get("row_count_table_csv")
    if isinstance(row_count_csv, str) and os.path.isfile(row_count_csv):
        rc_png = os.path.join(args.out_dir, "fig_row_count_diff_hist.png")
        _plot_row_count_diff_hist(row_count_csv, rc_png)

    failures = rep.get("error_analysis", {}).get("failure_modes", {})
    if isinstance(failures, dict):
        fail_png = os.path.join(args.out_dir, "fig_top_failure_modes.png")
        _plot_top_failures(failures, fail_png, top_n=10)

    # Manuscript-ready Markdown
    md_path = os.path.join(args.out_dir, "MANUSCRIPT_READY_BENCHMARK.md")
    with open(md_path, "w", encoding="utf-8") as f:
        f.write(f"## Benchmark vs Razmi ground truth ({args.label})\n\n")
        f.write("### Linking\n")
        f.write(f"- **linked_rows / total_rows**: {linking.get('linked_rows')} / {linking.get('total_rows')} ")
        f.write(f"(**{float(linking.get('linked_row_fraction', 0.0)):.3f}**)\n")
        rr = linking.get("reference_ratio_summary", {}) if isinstance(linking.get("reference_ratio_summary", {}), dict) else {}
        if rr:
            f.write(
                f"- **reference-link ratio** (min/median/max): {rr.get('min')}, {rr.get('median')}, {rr.get('max')}\n"
            )
        f.write("\n### Row-count agreement (per paper)\n")
        f.write(f"- **papers_compared**: {row_count.get('papers_compared')}\n")
        f.write(f"- **exact_match_rate**: **{float(row_count.get('exact_match_rate', 0.0)):.3f}**\n")
        f.write(f"- **under_rate**: {float(row_count.get('under_rate', 0.0)):.3f}\n")
        f.write(f"- **over_rate**: {float(row_count.get('over_rate', 0.0)):.3f}\n")
        f.write("\n### Row-level exact match\n")
        f.write(f"- **matched_row_pairs**: {row_matching.get('matched_row_pairs')}\n")
        f.write(f"- **row_level_exact_match_rate**: **{float(row_matching.get('row_level_exact_match_rate', 0.0)):.3f}**\n")
        f.write("\n### Per-field precision/recall/F1 (top fields)\n\n")
        f.write(_make_markdown_table(df_cols, max_rows=20))
        f.write("\n### Figures\n")
        f.write("- `fig_f1_by_field.png`\n")
        f.write("- `fig_row_count_diff_hist.png`\n")
        f.write("- `fig_top_failure_modes.png`\n")

    print(md_path)


if __name__ == "__main__":
    main()

