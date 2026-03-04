import argparse
import json
import math
import os
import re
from dataclasses import dataclass
from difflib import SequenceMatcher
from typing import Any, Dict, Iterable, List, Optional, Tuple

import pandas as pd


def _norm_space(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()


def _norm_text_for_match(s: str) -> str:
    s = s or ""
    s = s.lower()
    s = s.replace("’", "'").replace("“", "\"").replace("”", "\"")
    s = s.replace("–", "-").replace("—", "-")
    s = s.replace("°", " deg ").replace("º", " deg ")
    s = re.sub(r"\[[0-9]+\]", " ", s)  # drop Razmi ref indices like [12]
    s = re.sub(r"[^a-z0-9]+", " ", s)
    return _norm_space(s)


def _is_missing(x: Any) -> bool:
    if x is None:
        return True
    if isinstance(x, float) and math.isnan(x):
        return True
    if isinstance(x, str) and _norm_space(x) == "":
        return True
    return False


def _to_float(x: Any) -> Optional[float]:
    if _is_missing(x):
        return None
    if isinstance(x, (int, float)) and not (isinstance(x, float) and math.isnan(x)):
        return float(x)
    s = str(x)
    s = s.strip()
    if s == "":
        return None
    s = s.replace(",", "")
    try:
        return float(s)
    except Exception:
        return None


def _to_str(x: Any) -> Optional[str]:
    if _is_missing(x):
        return None
    return str(x).strip()


def _best_fuzzy_match(
    query: str,
    candidates: Iterable[str],
    *,
    min_ratio: float = 0.72,
) -> Tuple[Optional[str], float]:
    qn = _norm_text_for_match(query)
    if not qn:
        return None, 0.0
    best: Optional[str] = None
    best_ratio = 0.0
    for c in candidates:
        cn = _norm_text_for_match(c)
        if not cn:
            continue
        ratio = SequenceMatcher(a=qn, b=cn).ratio()
        if ratio > best_ratio:
            best_ratio = ratio
            best = c
    if best_ratio < min_ratio:
        return None, best_ratio
    return best, best_ratio


@dataclass(frozen=True)
class Tolerances:
    default_abs: float = 0.0
    per_field_abs: Dict[str, float] = None  # type: ignore[assignment]

    def abs_tol(self, field: str) -> float:
        if self.per_field_abs and field in self.per_field_abs:
            return float(self.per_field_abs[field])
        return float(self.default_abs)


def _values_match(field: str, gt: Any, pred: Any, tol: Tolerances) -> bool:
    if _is_missing(gt) and _is_missing(pred):
        return True
    if _is_missing(gt) or _is_missing(pred):
        return False

    if field == "Reference":
        gts = _to_str(gt)
        prs = _to_str(pred)
        if gts is None or prs is None:
            return False
        gn = _norm_text_for_match(gts)
        pn = _norm_text_for_match(prs)
        # Allow formatting differences like "Cheng, S." vs "S. Cheng"
        return SequenceMatcher(a=gn, b=pn).ratio() >= 0.85

    gtf = _to_float(gt)
    prf = _to_float(pred)
    if gtf is not None and prf is not None:
        return abs(gtf - prf) <= tol.abs_tol(field)

    gts = _to_str(gt)
    prs = _to_str(pred)
    if gts is None or prs is None:
        return False
    return _norm_text_for_match(gts) == _norm_text_for_match(prs)


def _parse_razmi_references_sheet(ref_df: pd.DataFrame) -> Dict[str, str]:
    if ref_df.shape[1] != 1:
        raise ValueError(f"Expected 1 column in References sheet, got {ref_df.shape[1]}")
    col = ref_df.columns[0]
    mapping: Dict[str, str] = {}
    for raw in ref_df[col].dropna().astype(str).tolist():
        m = re.match(r"^\s*(\[[0-9]+\])\s*(.*)\s*$", raw)
        if not m:
            continue
        key = m.group(1)
        rest = m.group(2)
        mapping[key] = rest
    return mapping


def _load_ground_truth(gt_xlsx_path: str) -> pd.DataFrame:
    db = pd.read_excel(gt_xlsx_path, sheet_name="Database")
    refs = pd.read_excel(gt_xlsx_path, sheet_name="References")
    ref_map = _parse_razmi_references_sheet(refs)

    # The Database sheet has a "Reference " column with values like "[1]".
    # Also, there is a second column whose header is the integer 0 (Excel artifact);
    # empirically this behaves like a mix/run identifier (1,2,3,...) and maps best to Mix_ID.
    if "Reference " in db.columns:
        db = db.rename(columns={"Reference ": "Reference"})
    elif "Reference" not in db.columns:
        # Fallback: first column
        db = db.rename(columns={db.columns[0]: "Reference"})

    if "Mix_ID" not in db.columns:
        if 0 in db.columns:
            db = db.rename(columns={0: "Mix_ID"})

    # Expand "[n]" to full reference text for matching
    db["Reference_code"] = db["Reference"].astype(str).map(lambda s: s.strip())
    db["Reference_full"] = db["Reference_code"].map(ref_map).fillna(db["Reference_code"])
    # For benchmarking against extracted outputs (which store full citation strings),
    # treat "Reference" as the full citation text.
    db["Reference"] = db["Reference_full"]
    return db


def _apply_schema_mapping_to_gt(gt: pd.DataFrame, schema_mapping_path: str) -> pd.DataFrame:
    with open(schema_mapping_path, "r", encoding="utf-8") as f:
        mapping = json.load(f)
    field_map: Dict[str, str] = mapping.get("fieldMapping", {})

    # Invert: display header -> internal field
    inv: Dict[str, str] = {}
    for internal, display in field_map.items():
        inv[_norm_text_for_match(display)] = internal

    # Build rename dict for columns present in GT
    rename: Dict[Any, str] = {}
    for col in gt.columns:
        if col in ("Reference", "Mix_ID", "Reference_code", "Reference_full"):
            continue
        col_key = _norm_text_for_match(str(col))
        internal = inv.get(col_key)
        if internal:
            rename[col] = internal

    out = gt.rename(columns=rename).copy()
    # Ensure core keys exist with expected names
    if "Reference" not in out.columns and "Reference_full" in out.columns:
        out["Reference"] = out["Reference_full"]
    if "Mix_ID" not in out.columns and "Mix_ID" in gt.columns:
        out["Mix_ID"] = gt["Mix_ID"]
    return out


def _canonicalize_internal_field_names(df: pd.DataFrame) -> pd.DataFrame:
    # Canonicalize a few known variants across runs (apply to both GT and extracted).
    aliases = {
        # w/b
        "Water_To_Binder_Ratio": "Water_Binder_Ratio",
        "Water_To_Binder": "Water_Binder_Ratio",
        "WaterToBinderRatio": "Water_Binder_Ratio",
        # Dnssm
        "Dnssm_10e_12_m2_s": "Dnssm_10eNeg12_m2_s",
        "Dnssm_10e12_m2_s": "Dnssm_10eNeg12_m2_s",
        "Dnssm_10e12_m2s": "Dnssm_10eNeg12_m2_s",
        "Dnssm_10e_12_m2s": "Dnssm_10eNeg12_m2_s",
        # strength conversion
        "Compressive_Strength_Conversion": "Strength_Conversion_Cube_to_Cylinder",
        "Cube_To_Cylinder_Conversion": "Strength_Conversion_Cube_to_Cylinder",
        # air-entraining naming drift
        "Air_Entraining_Agent_Content_kg_m3": "Air_Entraining_Agent_kg_m3",
    }
    out = df.copy()
    for src, dst in aliases.items():
        if src in out.columns and dst not in out.columns:
            out = out.rename(columns={src: dst})
    return out


def _normalize_pred_columns(pred: pd.DataFrame, schema_mapping_path: str) -> pd.DataFrame:
    """
    Normalizes extracted CSV columns to the internal field names used by benchmarking.

    Handles:
    - display headers (e.g. "w/b") -> internal (e.g. "Water_Binder_Ratio" or "Water_To_Binder_Ratio")
    - common historical/variant internal names -> canonical internal names
    """
    with open(schema_mapping_path, "r", encoding="utf-8") as f:
        mapping = json.load(f)
    field_map: Dict[str, str] = mapping.get("fieldMapping", {})

    # display header -> internal field
    inv_display: Dict[str, str] = {}
    for internal, display in field_map.items():
        inv_display[_norm_text_for_match(display)] = internal

    rename: Dict[Any, str] = {}
    for col in pred.columns:
        key = _norm_text_for_match(str(col))
        internal = inv_display.get(key)
        if internal:
            rename[col] = internal

    out = pred.rename(columns=rename).copy()
    return _canonicalize_internal_field_names(out)


def _normalize_reference_series(s: pd.Series) -> pd.Series:
    return s.fillna("").astype(str).map(_norm_text_for_match)


def _build_reference_linker(gt_ref_texts: List[str], *, min_ratio: float) -> Any:
    # Returns function that maps extracted "Reference" -> best GT ref string.
    def link(ref: str) -> Tuple[Optional[str], float]:
        return _best_fuzzy_match(ref, gt_ref_texts, min_ratio=min_ratio)

    return link


def _quantize_num(x: Any, abs_tol: float) -> str:
    xf = _to_float(x)
    if xf is None:
        return ""
    if abs_tol <= 0:
        return f"{xf:.8g}"
    return str(int(round(xf / abs_tol)))


def _signature_key(df: pd.DataFrame, fields: List[str], tol: Tolerances) -> pd.Series:
    parts: List[pd.Series] = []
    for f in fields:
        if f not in df.columns:
            continue
        abs_tol = tol.abs_tol(f)
        parts.append(df[f].map(lambda v, t=abs_tol: _quantize_num(v, t)))
    if not parts:
        return pd.Series([""] * len(df), index=df.index)
    out = parts[0].astype(str)
    for p in parts[1:]:
        out = out + "|" + p.astype(str)
    return out.astype(str)


def _match_rows_within_reference(
    gt_ref: pd.DataFrame,
    pred_ref: pd.DataFrame,
    tolerances: Tolerances,
) -> List[Tuple[int, int]]:
    # Greedy assignment by numeric similarity (tolerance-scaled distance).
    # This is robust to Mix_ID naming differences between GT and extracted.
    gt = gt_ref.copy()
    pr = pred_ref.copy()

    match_fields = [
        "Migration_Test_Age_Days",
        "Water_Binder_Ratio",
        "Water_Content_kg_m3",
        "Cement_Content_kg_m3",
        "Slag_GGBS_Content_kg_m3",
        "Fly_Ash_Content_kg_m3",
        "Silica_Fume_Content_kg_m3",
        "Metakaolin_Content_kg_m3",
        "Limestone_Powder_Content_kg_m3",
        "Dnssm_10eNeg12_m2_s",
    ]
    present = [f for f in match_fields if (f in gt.columns and f in pr.columns)]
    if not present:
        return []

    def pair_cost(gt_row: pd.Series, pr_row: pd.Series) -> float:
        cost = 0.0
        for f in present:
            g = _to_float(gt_row.get(f))
            p = _to_float(pr_row.get(f))
            if g is None and p is None:
                continue
            if g is None or p is None:
                cost += 2.0
                continue
            abs_tol = tolerances.abs_tol(f)
            scale = abs_tol if abs_tol and abs_tol > 0 else 1.0
            cost += abs(g - p) / scale
        return cost

    candidates: List[Tuple[float, int, int]] = []
    gt_idx = gt.index.tolist()
    pr_idx = pr.index.tolist()
    for gi in gt_idx:
        gsr = gt.loc[gi]
        for pj in pr_idx:
            psr = pr.loc[pj]
            candidates.append((pair_cost(gsr, psr), gi, pj))

    candidates.sort(key=lambda t: t[0])
    used_gt: set[int] = set()
    used_pr: set[int] = set()
    pairs: List[Tuple[int, int]] = []

    # Accept matches up to this tolerance-scaled threshold.
    # (Lower is stricter; raise if you have many close-but-not-exact values.)
    max_cost = 8.0
    for cost, gi, pj in candidates:
        if cost > max_cost:
            break
        if gi in used_gt or pj in used_pr:
            continue
        pairs.append((gi, pj))
        used_gt.add(gi)
        used_pr.add(pj)

    return pairs


def benchmark(
    *,
    gt_xlsx_path: str,
    extracted_csv_path: str,
    schema_mapping_path: str,
    out_dir: str,
    ref_min_ratio: float,
    tolerances: Tolerances,
    core_fields: List[str],
) -> Dict[str, Any]:
    os.makedirs(out_dir, exist_ok=True)

    gt_raw = _load_ground_truth(gt_xlsx_path)
    gt = _apply_schema_mapping_to_gt(gt_raw, schema_mapping_path)
    gt = _canonicalize_internal_field_names(gt)
    pred = pd.read_csv(extracted_csv_path)
    pred = _normalize_pred_columns(pred, schema_mapping_path)

    if "Reference" not in pred.columns:
        raise ValueError("Extracted CSV missing required column 'Reference'")

    # Build a list of GT reference strings to link to
    gt_ref_unique = (
        gt_raw["Reference_full"].dropna().astype(str).map(_norm_space).unique().tolist()
        if "Reference_full" in gt_raw.columns
        else gt["Reference"].dropna().astype(str).map(_norm_space).unique().tolist()
    )
    link_ref = _build_reference_linker(gt_ref_unique, min_ratio=ref_min_ratio)

    pred = pred.copy()
    linked: List[Optional[str]] = []
    ratios: List[float] = []
    for r in pred["Reference"].fillna("").astype(str).tolist():
        best, ratio = link_ref(r)
        linked.append(best)
        ratios.append(float(ratio))
    pred["__gt_reference_full_raw"] = linked
    pred["__gt_reference_ratio"] = ratios
    pred_linked = pred[~pred["__gt_reference_full_raw"].isna()].copy()

    # For GT, we use Reference_full as the paper identifier
    gt_paper = gt_raw.copy()
    gt_paper["__paper_key"] = gt_paper["Reference_full"].fillna(gt_paper["Reference_code"]).astype(str).map(_norm_text_for_match)
    pred_linked["__paper_key"] = pred_linked["__gt_reference_full_raw"].astype(str).map(_norm_text_for_match)

    # Row-count match rate per paper
    gt_counts = gt_paper.groupby("__paper_key").size().rename("expected").reset_index()
    pr_counts = pred_linked.groupby("__paper_key").size().rename("actual").reset_index()
    rc = gt_counts.merge(pr_counts, on="__paper_key", how="outer").fillna(0)
    rc["expected"] = rc["expected"].astype(int)
    rc["actual"] = rc["actual"].astype(int)
    rc["diff"] = rc["actual"] - rc["expected"]
    rc["match"] = rc["diff"] == 0
    rc_processed = rc[rc["actual"] > 0].copy()
    row_count_exact_match_rate = float(rc_processed["match"].mean()) if len(rc_processed) else 0.0
    under_rate = float((rc_processed["diff"] < 0).mean()) if len(rc_processed) else 0.0
    over_rate = float((rc_processed["diff"] > 0).mean()) if len(rc_processed) else 0.0

    rc_out_csv = os.path.join(out_dir, "row_count_per_paper.csv")
    rc.sort_values(["match", "diff", "__paper_key"], ascending=[False, True, True]).to_csv(rc_out_csv, index=False)

    # Row matching within each paper
    core_present = [c for c in core_fields if c in pred_linked.columns or c in gt.columns]
    per_field = {f: {"tp": 0, "pred_non_null": 0, "gt_non_null": 0} for f in core_present}

    row_exact = 0
    row_total = 0

    error_modes: Dict[str, int] = {}

    for paper, gt_rows_raw in gt_paper.groupby("__paper_key"):
        pr_rows = pred_linked[pred_linked["__paper_key"] == paper]
        if pr_rows.empty:
            continue

        # bring GT into internal-column space as much as possible
        gt_rows = _apply_schema_mapping_to_gt(gt_rows_raw, schema_mapping_path)
        gt_rows = _canonicalize_internal_field_names(gt_rows)
        pairs = _match_rows_within_reference(gt_rows, pr_rows, tolerances)

        gt_idx_set = set(i for i, _ in pairs)
        pr_idx_set = set(j for _, j in pairs)

        unmatched_gt = gt_rows.loc[~gt_rows.index.isin(gt_idx_set)]
        unmatched_pr = pr_rows.loc[~pr_rows.index.isin(pr_idx_set)]
        if len(unmatched_gt):
            error_modes["missing_rows (FN)"] = error_modes.get("missing_rows (FN)", 0) + int(len(unmatched_gt))
        if len(unmatched_pr):
            error_modes["extra_rows (FP)"] = error_modes.get("extra_rows (FP)", 0) + int(len(unmatched_pr))

        for gt_i, pr_i in pairs:
            row_total += 1
            all_match = True
            for f in core_present:
                gt_val = gt_rows.at[gt_i, f] if f in gt_rows.columns else None
                pr_val = pr_rows.at[pr_i, f] if f in pr_rows.columns else None

                if not _is_missing(pr_val):
                    per_field[f]["pred_non_null"] += 1
                if not _is_missing(gt_val):
                    per_field[f]["gt_non_null"] += 1

                ok = _values_match(f, gt_val, pr_val, tolerances)
                if ok and (not _is_missing(gt_val) or not _is_missing(pr_val)):
                    per_field[f]["tp"] += 1
                if not ok:
                    all_match = False

                    # error modes for a few key fields
                    if _is_missing(pr_val):
                        error_modes[f"missing:{f}"] = error_modes.get(f"missing:{f}", 0) + 1
                    elif _is_missing(gt_val):
                        error_modes[f"extra_value:{f}"] = error_modes.get(f"extra_value:{f}", 0) + 1
                    else:
                        error_modes[f"mismatch:{f}"] = error_modes.get(f"mismatch:{f}", 0) + 1

                    if f == "Dnssm_10eNeg12_m2_s":
                        g = _to_float(gt_val)
                        p = _to_float(pr_val)
                        if g is not None and p is not None:
                            diff = abs(g - p)
                            if diff > tolerances.abs_tol(f):
                                error_modes["Dnssm_out_of_tolerance"] = error_modes.get("Dnssm_out_of_tolerance", 0) + 1
                            if g != 0:
                                ratio = p / g
                                if ratio >= 2.0 or ratio <= 0.5:
                                    error_modes["Dnssm_large_ratio_error"] = error_modes.get("Dnssm_large_ratio_error", 0) + 1
                    if f == "Compressive_Strength_MPa":
                        error_modes["strength_mismatch"] = error_modes.get("strength_mismatch", 0) + 1

            if all_match:
                row_exact += 1

    # Per-column precision/recall/F1
    col_metrics: Dict[str, Dict[str, float]] = {}
    for f, counts in per_field.items():
        tp = float(counts["tp"])
        pred_non_null = float(counts["pred_non_null"])
        gt_non_null = float(counts["gt_non_null"])
        precision = tp / pred_non_null if pred_non_null > 0 else 0.0
        recall = tp / gt_non_null if gt_non_null > 0 else 0.0
        f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0.0
        col_metrics[f] = {
            "tp": tp,
            "pred_non_null": pred_non_null,
            "gt_non_null": gt_non_null,
            "precision": precision,
            "recall": recall,
            "f1": f1,
        }

    row_level_exact_match_rate = float(row_exact / row_total) if row_total > 0 else 0.0

    # Top failure modes
    top_failures = sorted(error_modes.items(), key=lambda kv: kv[1], reverse=True)[:10]

    report: Dict[str, Any] = {
        "inputs": {
            "gt_xlsx_path": gt_xlsx_path,
            "extracted_csv_path": extracted_csv_path,
            "schema_mapping_path": schema_mapping_path,
            "ref_min_ratio": ref_min_ratio,
            "core_fields": core_fields,
            "tolerances_abs": {
                "default": tolerances.default_abs,
                "per_field": tolerances.per_field_abs or {},
            },
        },
        "linking": {
            "linked_rows": int(len(pred_linked)),
            "total_rows": int(len(pred)),
            "linked_row_fraction": float(len(pred_linked) / len(pred)) if len(pred) else 0.0,
            "reference_ratio_summary": {
                "min": float(pd.Series(pred_linked["__gt_reference_ratio"]).min()) if len(pred_linked) else None,
                "median": float(pd.Series(pred_linked["__gt_reference_ratio"]).median()) if len(pred_linked) else None,
                "max": float(pd.Series(pred_linked["__gt_reference_ratio"]).max()) if len(pred_linked) else None,
            },
        },
        "row_count": {
            "papers_compared": int(len(rc)),
            "exact_match_rate": row_count_exact_match_rate,
            "under_rate": under_rate,
            "over_rate": over_rate,
            "row_count_table_csv": rc_out_csv,
        },
        "row_matching": {
            "matched_row_pairs": int(row_total),
            "row_level_exact_match_rate": row_level_exact_match_rate,
        },
        "per_column": col_metrics,
        "error_analysis": {
            "failure_modes": error_modes,
            "top_failures": top_failures,
        },
    }

    out_json = os.path.join(out_dir, "benchmark_report.json")
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)

    out_cols = os.path.join(out_dir, "per_column_metrics.csv")
    pd.DataFrame(
        [{"field": k, **v} for k, v in sorted(col_metrics.items(), key=lambda kv: kv[0])]
    ).to_csv(out_cols, index=False)

    out_linked = os.path.join(out_dir, "extracted_with_gt_reference.csv")
    pred.to_csv(out_linked, index=False)

    report["outputs"] = {
        "benchmark_report_json": out_json,
        "per_column_metrics_csv": out_cols,
        "extracted_with_gt_reference_csv": out_linked,
    }
    return report


def main() -> None:
    p = argparse.ArgumentParser(description="Benchmark extraction output vs Razmi (Data.xlsx)")
    p.add_argument("--gt-xlsx", required=True, help="Path to Razmi Data.xlsx")
    p.add_argument("--extracted-csv", required=True, help="Path to extracted global_data.csv (or validated_data.csv)")
    p.add_argument("--schema-mapping", required=True, help="Path to schema_mapping.json for this run")
    p.add_argument("--out-dir", required=True, help="Output directory for reports")
    p.add_argument("--ref-min-ratio", type=float, default=0.72, help="Min fuzzy ratio for reference linking")
    p.add_argument(
        "--default-abs-tol",
        type=float,
        default=0.0,
        help="Default absolute tolerance for numeric matches",
    )
    args = p.parse_args()

    tolerances = Tolerances(
        default_abs=args.default_abs_tol,
        per_field_abs={
            # reasonable starting tolerances; tweak per reporting precision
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

    report = benchmark(
        gt_xlsx_path=args.gt_xlsx,
        extracted_csv_path=args.extracted_csv,
        schema_mapping_path=args.schema_mapping,
        out_dir=args.out_dir,
        ref_min_ratio=args.ref_min_ratio,
        tolerances=tolerances,
        core_fields=core_fields,
    )
    print(json.dumps(report["row_count"], indent=2))
    print(json.dumps(report["row_matching"], indent=2))


if __name__ == "__main__":
    main()

