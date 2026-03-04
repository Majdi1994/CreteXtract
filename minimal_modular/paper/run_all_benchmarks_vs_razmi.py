import argparse
import json
import os
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

import pandas as pd

from benchmark_vs_razmi import Tolerances, benchmark


@dataclass(frozen=True)
class ExportRun:
    run_dir: str
    global_csv: str
    schema_mapping: str
    has_row_counting: bool


def discover_exports(exports_dir: str) -> List[ExportRun]:
    runs: List[ExportRun] = []
    if not os.path.isdir(exports_dir):
        return runs

    for name in os.listdir(exports_dir):
        run_dir = os.path.join(exports_dir, name)
        if not os.path.isdir(run_dir):
            continue
        global_csv = os.path.join(run_dir, "global_data.csv")
        schema_mapping = os.path.join(run_dir, "schema_mapping.json")
        if not (os.path.isfile(global_csv) and os.path.isfile(schema_mapping)):
            continue

        sources_dir = os.path.join(run_dir, "sources")
        has_row_counting = False
        if os.path.isdir(sources_dir):
            for fn in os.listdir(sources_dir):
                if fn.endswith("_row_counting.json"):
                    has_row_counting = True
                    break

        runs.append(
            ExportRun(
                run_dir=run_dir,
                global_csv=global_csv,
                schema_mapping=schema_mapping,
                has_row_counting=has_row_counting,
            )
        )

    return sorted(runs, key=lambda r: r.run_dir.lower())


def _safe_get(d: Dict[str, Any], path: List[str], default: Any = None) -> Any:
    cur: Any = d
    for p in path:
        if not isinstance(cur, dict) or p not in cur:
            return default
        cur = cur[p]
    return cur


def main() -> None:
    ap = argparse.ArgumentParser(description="Run Razmi benchmarks over all export runs")
    ap.add_argument("--gt-xlsx", required=True, help="Path to Razmi Data.xlsx")
    ap.add_argument("--exports-dir", required=True, help="Path to minimal_modular/exports")
    ap.add_argument("--out-dir", required=True, help="Output directory for benchmark bundles")
    ap.add_argument("--ref-min-ratio", type=float, default=0.72)
    args = ap.parse_args()

    os.makedirs(args.out_dir, exist_ok=True)
    runs = discover_exports(args.exports_dir)
    if not runs:
        raise SystemExit(f"No export runs found under: {args.exports_dir}")

    tolerances = Tolerances(
        default_abs=0.0,
        per_field_abs={
            "Water_Binder_Ratio": 0.005,
            "Water_Content_kg_m3": 1.0,
            "Cement_Content_kg_m3": 1.0,
            "Slag_GGBS_Content_kg_m3": 1.0,
            "Fly_Ash_Content_kg_m3": 1.0,
            "Silica_Fume_Content_kg_m3": 1.0,
            "Metakaolin_Content_kg_m3": 1.0,
            "Limestone_Powder_Content_kg_m3": 1.0,
            "Migration_Test_Age_Days": 0.5,
            "Dnssm_10eNeg12_m2_s": 0.3,
        },
    )

    core_fields = [
        "Reference",
        "Mix_ID",
        "Migration_Test_Age_Days",
        "Dnssm_10eNeg12_m2_s",
        "Water_Binder_Ratio",
        "Water_Content_kg_m3",
        "Cement_Content_kg_m3",
        "Slag_GGBS_Content_kg_m3",
        "Fly_Ash_Content_kg_m3",
        "Silica_Fume_Content_kg_m3",
        "Metakaolin_Content_kg_m3",
        "Limestone_Powder_Content_kg_m3",
        "Compressive_Strength_MPa",
    ]

    summary_rows: List[Dict[str, Any]] = []

    for r in runs:
        run_id = os.path.basename(r.run_dir)
        run_out = os.path.join(args.out_dir, run_id)
        try:
            rep = benchmark(
                gt_xlsx_path=args.gt_xlsx,
                extracted_csv_path=r.global_csv,
                schema_mapping_path=r.schema_mapping,
                out_dir=run_out,
                ref_min_ratio=args.ref_min_ratio,
                tolerances=tolerances,
                core_fields=core_fields,
            )
        except Exception as e:
            summary_rows.append(
                {
                    "run_id": run_id,
                    "run_dir": r.run_dir,
                    "has_row_counting": r.has_row_counting,
                    "status": "error",
                    "error": str(e),
                }
            )
            continue

        per_col = rep.get("per_column", {})
        def f1(field: str) -> Optional[float]:
            v = per_col.get(field, {}).get("f1")
            return float(v) if v is not None else None

        # Aggregate F1 over numeric core fields (skip Reference; Mix_ID often incomparable)
        agg_fields = [
            "Dnssm_10eNeg12_m2_s",
            "Water_Binder_Ratio",
            "Water_Content_kg_m3",
            "Cement_Content_kg_m3",
            "Slag_GGBS_Content_kg_m3",
            "Fly_Ash_Content_kg_m3",
            "Silica_Fume_Content_kg_m3",
            "Metakaolin_Content_kg_m3",
            "Limestone_Powder_Content_kg_m3",
            "Migration_Test_Age_Days",
        ]
        f1s = [f1(x) for x in agg_fields]
        f1s = [x for x in f1s if x is not None]
        macro_f1 = float(sum(f1s) / len(f1s)) if f1s else None

        summary_rows.append(
            {
                "run_id": run_id,
                "run_dir": r.run_dir,
                "has_row_counting": r.has_row_counting,
                "status": "ok",
                "linked_row_fraction": _safe_get(rep, ["linking", "linked_row_fraction"]),
                "papers_compared": _safe_get(rep, ["row_count", "papers_compared"]),
                "row_count_exact_match_rate": _safe_get(rep, ["row_count", "exact_match_rate"]),
                "row_level_exact_match_rate": _safe_get(rep, ["row_matching", "row_level_exact_match_rate"]),
                "matched_row_pairs": _safe_get(rep, ["row_matching", "matched_row_pairs"]),
                "macro_f1_numeric_core": macro_f1,
                "f1_dnssm": f1("Dnssm_10eNeg12_m2_s"),
                "f1_strength": f1("Compressive_Strength_MPa"),
                "f1_reference": f1("Reference"),
                "f1_mix_id": f1("Mix_ID"),
                "report_json": rep.get("outputs", {}).get("benchmark_report_json"),
            }
        )

    out_csv = os.path.join(args.out_dir, "benchmark_summary.csv")
    df = pd.DataFrame(summary_rows)
    if not df.empty:
        df = df.sort_values(
            ["status", "macro_f1_numeric_core", "row_level_exact_match_rate"],
            ascending=[True, False, False],
        )
    df.to_csv(out_csv, index=False)

    out_json = os.path.join(args.out_dir, "benchmark_summary.json")
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(summary_rows, f, indent=2)

    print(out_csv)


if __name__ == "__main__":
    main()

