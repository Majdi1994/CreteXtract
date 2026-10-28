"""Deterministic reconstruction of Cs and D from chloride concentration profiles."""

from __future__ import annotations

import json
import math
from typing import Any, Callable, Dict, List, Mapping, Optional, Sequence, Tuple

import numpy as np
from scipy.optimize import least_squares
from scipy.special import erfc


SYSTEM_PROMPT = """You digitize experimental chloride concentration profiles from scientific PDFs.
Use only the supplied PDF. Return plotted measurement points, axis units, series identity, age,
mixture, surface, and source locator. Do not fit, interpolate, smooth, or use external knowledge.
Exclude fitted curves when measured markers are distinguishable. Return JSON only."""

SECONDS_PER_YEAR = 365.0 * 24.0 * 60.0 * 60.0
SUPPORTED_METHODS = {"fick_1d_erfc", "fick1d_erfc", "fick_1d"}
PROFILE_DIGITIZATION_BATCH_SIZE = 4


def _target_role(field: str) -> Optional[str]:
    normalized = "".join(character for character in str(field).casefold() if character.isalnum())
    if normalized == "cs" or "surfacechloride" in normalized:
        return "cs"
    if normalized in {"d", "dapp"} or "diffusioncoefficient" in normalized or "diffusivity" in normalized:
        return "d"
    return None


def _parse_json_object(text: str) -> Dict[str, Any]:
    value = str(text or "").strip()
    if value.startswith("```"):
        value = value[value.find("\n") + 1 :]
        if value.rstrip().endswith("```"):
            value = value.rstrip()[:-3]
    start, end = value.find("{"), value.rfind("}") + 1
    if start < 0 or end <= start:
        raise ValueError("Profile digitization response contains no JSON object")
    parsed = json.loads(value[start:end])
    if not isinstance(parsed, dict):
        raise ValueError("Profile digitization response must be a JSON object")
    return parsed


def parse_reconstruction_method(method: Optional[str]) -> Dict[str, Any]:
    """Parse a reproducible method string without silently selecting assumptions.

    Required form:
      fick_1d_erfc; c0=0; convection_zone_mm=0; weighting=uniform; min_points=4; min_r2=0.90
    """
    parts = [item.strip() for item in str(method or "").split(";") if item.strip()]
    name = parts[0].casefold().replace("-", "_") if parts else ""
    if name not in SUPPORTED_METHODS:
        raise ValueError("Unsupported reconstruction method; use fick_1d_erfc")
    values: Dict[str, str] = {}
    for item in parts[1:]:
        if "=" not in item:
            raise ValueError(f"Invalid reconstruction option: {item}")
        key, value = item.split("=", 1)
        values[key.strip().casefold()] = value.strip()
    required = {"c0", "convection_zone_mm", "weighting", "min_points", "min_r2"}
    missing = sorted(required - set(values))
    if missing:
        raise ValueError("Missing reconstruction options: " + ", ".join(missing))
    weighting = values["weighting"].casefold()
    if weighting != "uniform":
        raise ValueError("Only uniform weighting is currently validated")
    config = {
        "method": "fick_1d_erfc",
        "c0": float(values["c0"]),
        "convection_zone_mm": float(values["convection_zone_mm"]),
        "weighting": weighting,
        "min_points": int(values["min_points"]),
        "min_r2": float(values["min_r2"]),
        "digitization": values.get("digitization", "reported_coordinates").casefold(),
        "coordinate_uncertainty": float(values.get("coordinate_uncertainty", "2")),
        "max_d_relative_span": float(values.get("max_d_relative_span", "1")),
        "max_panel_d_relative_difference": float(
            values.get("max_panel_d_relative_difference", "0.50")
        ),
        "prefer_reported_cs": values.get("prefer_reported_cs", "true").casefold() in {"1", "true", "yes"},
    }
    if config["convection_zone_mm"] < 0 or config["min_points"] < 4:
        raise ValueError("convection_zone_mm must be nonnegative and min_points must be at least 4")
    if not 0 <= config["min_r2"] <= 1:
        raise ValueError("min_r2 must be between 0 and 1")
    if config["digitization"] not in {"reported_coordinates", "calibrated_coordinates"}:
        raise ValueError("digitization must be reported_coordinates or calibrated_coordinates")
    if config["coordinate_uncertainty"] < 0:
        raise ValueError("coordinate_uncertainty must be nonnegative")
    if config["max_d_relative_span"] < 0:
        raise ValueError("max_d_relative_span must be nonnegative")
    if config["max_panel_d_relative_difference"] < 0:
        raise ValueError("max_panel_d_relative_difference must be nonnegative")
    return config


def _calibrated_segment_points(segment: Mapping[str, Any]) -> Tuple[List[float], List[float]]:
    calibration = segment.get("axis_calibration") or {}
    plot = calibration.get("plot_bounds") or {}
    x_axis = calibration.get("x_axis") or {}
    y_axis = calibration.get("y_axis") or {}
    required_plot = ("left", "right", "top", "bottom")
    if any(key not in plot for key in required_plot):
        raise ValueError("Calibrated digitization requires complete plot bounds")
    if any(key not in x_axis for key in ("min", "max")) or any(
        key not in y_axis for key in ("min", "max")
    ):
        raise ValueError("Calibrated digitization requires x and y axis bounds")
    left, right = float(plot["left"]), float(plot["right"])
    top, bottom = float(plot["top"]), float(plot["bottom"])
    if not right > left or not bottom > top:
        raise ValueError("Invalid calibrated plot bounds")
    if str(x_axis.get("scale") or "linear").casefold() != "linear" or str(
        y_axis.get("scale") or "linear"
    ).casefold() != "linear":
        raise ValueError("Only linear calibrated axes are currently validated")
    x_min, x_max = float(x_axis["min"]), float(x_axis["max"])
    y_min, y_max = float(y_axis["min"]), float(y_axis["max"])
    if not x_max > x_min or not y_max > y_min:
        raise ValueError("Invalid calibrated axis limits")
    points = segment.get("coordinate_points") or []
    depths, chlorides = [], []
    for point in points:
        u, v = float(point["u"]), float(point["v"])
        if not left <= u <= right or not top <= v <= bottom:
            raise ValueError("Digitized coordinate lies outside calibrated plot bounds")
        x_value = x_min + ((u - left) / (right - left)) * (x_max - x_min)
        y_value = y_max - ((v - top) / (bottom - top)) * (y_max - y_min)
        depths.append(x_value * float(x_axis.get("to_mm") or 1.0))
        chlorides.append(y_value)
    return depths, chlorides


def calibrated_profile_points(profile: Mapping[str, Any]) -> Tuple[List[float], List[float]]:
    """Convert one or more calibrated figure panels to physical axis values."""
    segments = profile.get("calibrated_segments")
    if not isinstance(segments, list) or not segments:
        segments = [profile]
    combined: List[Tuple[float, float]] = []
    for segment in segments:
        if not isinstance(segment, Mapping):
            continue
        depths, chlorides = _calibrated_segment_points(segment)
        combined.extend(zip(depths, chlorides))
    if not combined:
        return [], []
    # Panels may overlap because each panel is fitted independently before any
    # combined fit. Retain the zoomed-panel coordinate at duplicated depths.
    unique: Dict[float, Tuple[float, float]] = {}
    for depth, chloride in combined:
        unique.setdefault(round(depth, 6), (depth, chloride))
    ordered = [unique[key] for key in sorted(unique)]
    return [item[0] for item in ordered], [item[1] for item in ordered]


def fit_digitization_sensitivity(
    profile: Mapping[str, Any],
    age_years: float,
    config: Mapping[str, Any],
    fixed_cs: Optional[float] = None,
) -> Dict[str, Any]:
    """Quantify parameter stability under deterministic coordinate perturbations."""
    uncertainty = float(profile.get("coordinate_uncertainty") or config["coordinate_uncertainty"])
    fits = []
    # Alternating offsets probe point-location sensitivity without changing the axis calibration.
    patterns = ((0, 0), (-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (1, 1))
    for x_sign, y_sign in patterns:
        perturbed = dict(profile)
        source_segments = profile.get("calibrated_segments")
        if not isinstance(source_segments, list) or not source_segments:
            source_segments = [profile]
        perturbed_segments = []
        point_index = 0
        for source_segment in source_segments:
            segment = dict(source_segment)
            plot = (segment.get("axis_calibration") or {}).get("plot_bounds") or {}
            coordinates = []
            for point in segment.get("coordinate_points") or []:
                alternating = -1 if point_index % 2 else 1
                point_index += 1
                u = float(point["u"]) + x_sign * uncertainty * alternating
                v = float(point["v"]) + y_sign * uncertainty * alternating
                u = min(float(plot["right"]), max(float(plot["left"]), u))
                v = min(float(plot["bottom"]), max(float(plot["top"]), v))
                coordinates.append({**point, "u": u, "v": v})
            segment["coordinate_points"] = coordinates
            perturbed_segments.append(segment)
        perturbed["calibrated_segments"] = perturbed_segments
        depths, chlorides = calibrated_profile_points(perturbed)
        try:
            fit_function = fit_fick_profile_fixed_cs if fixed_cs is not None else fit_fick_profile
            fit_kwargs = {
                "c0": config["c0"],
                "convection_zone_mm": config["convection_zone_mm"],
                "min_points": config["min_points"],
            }
            if fixed_cs is not None:
                fit_kwargs["fixed_cs"] = fixed_cs
            fits.append(fit_function(depths, chlorides, age_years, **fit_kwargs))
        except ValueError:
            continue
    if not fits:
        raise ValueError("No digitization-uncertainty perturbation produced a valid fit")
    d_values = [fit["d"] for fit in fits]
    cs_values = [fit["cs"] for fit in fits]
    base = fits[0]
    d_relative_span = (max(d_values) - min(d_values)) / base["d"] if base["d"] else math.inf
    return {
        **base,
        "digitization_sensitivity": {
            "coordinate_uncertainty": uncertainty,
            "successful_perturbations": len(fits),
            "d_min": min(d_values),
            "d_max": max(d_values),
            "d_relative_span": d_relative_span,
            "cs_min": min(cs_values),
            "cs_max": max(cs_values),
        },
    }


def fit_calibrated_panels(
    profile: Mapping[str, Any],
    age_years: float,
    config: Mapping[str, Any],
    fixed_cs: Optional[float] = None,
) -> Dict[str, Any]:
    """Fit calibrated panels independently and combine only concordant estimates."""
    source_segments = profile.get("calibrated_segments")
    if not isinstance(source_segments, list) or len(source_segments) <= 1:
        fit = fit_digitization_sensitivity(profile, age_years, config, fixed_cs=fixed_cs)
        fit["panel_fit_strategy"] = "single_panel"
        fit["panel_fits"] = []
        return fit

    panel_records: List[Dict[str, Any]] = []
    valid: List[Tuple[int, Dict[str, Any]]] = []
    for index, source_segment in enumerate(source_segments):
        descriptor = {
            "panel_index": index,
            "figure": source_segment.get("figure"),
            "page": source_segment.get("page"),
            "depth_selection": source_segment.get("depth_selection"),
        }
        segment_profile = {**dict(profile), "calibrated_segments": [dict(source_segment)]}
        try:
            panel_fit = fit_digitization_sensitivity(
                segment_profile, age_years, config, fixed_cs=fixed_cs,
            )
            span = panel_fit["digitization_sensitivity"]["d_relative_span"]
            if panel_fit["r2"] is None or panel_fit["r2"] < config["min_r2"]:
                raise ValueError(f"Panel fit R2 {panel_fit['r2']} is below {config['min_r2']}")
            if span > config["max_d_relative_span"]:
                raise ValueError(
                    f"Panel D sensitivity span {span:.3f} exceeds "
                    f"{config['max_d_relative_span']:.3f}"
                )
            panel_records.append({**descriptor, **panel_fit, "status": "valid"})
            valid.append((index, panel_fit))
        except Exception as exc:
            panel_records.append({**descriptor, "status": "rejected", "reason": str(exc)})

    if not valid:
        raise ValueError("No calibrated panel produced a valid independent fit")

    panel_d = [fit["d"] for _, fit in valid]
    median_d = float(np.median(panel_d))
    relative_difference = (
        (max(panel_d) - min(panel_d)) / median_d if len(panel_d) > 1 and median_d else 0.0
    )
    tolerance = float(config["max_panel_d_relative_difference"])
    if len(valid) > 1 and relative_difference <= tolerance:
        selected = fit_digitization_sensitivity(profile, age_years, config, fixed_cs=fixed_cs)
        selected["panel_fit_strategy"] = "panel_consensus_combined"
        selected_indexes = [index for index, _ in valid]
    else:
        selected_index, selected_fit = max(
            valid,
            key=lambda item: (
                float(item[1].get("r2") or -math.inf),
                -float(item[1]["digitization_sensitivity"]["d_relative_span"]),
                int(item[1].get("n_points") or 0),
            ),
        )
        selected = dict(selected_fit)
        selected["panel_fit_strategy"] = (
            "single_valid_panel" if len(valid) == 1 else "panel_disagreement_selected"
        )
        selected_indexes = [selected_index]

    selected["panel_fits"] = panel_records
    selected["panel_d_relative_difference"] = relative_difference
    selected["max_panel_d_relative_difference"] = tolerance
    selected["selected_panel_indexes"] = selected_indexes
    return selected


def fit_fick_profile(
    depths_mm: Sequence[float],
    chlorides: Sequence[float],
    age_years: float,
    *,
    c0: float,
    convection_zone_mm: float,
    min_points: int,
) -> Dict[str, Any]:
    """Fit C(x,t)=C0+(Cs-C0)erfc(x/(2 sqrt(Dt))) using uniform residuals."""
    x = np.asarray(depths_mm, dtype=float)
    y = np.asarray(chlorides, dtype=float)
    valid = np.isfinite(x) & np.isfinite(y) & (x >= float(convection_zone_mm))
    x, y = x[valid], y[valid]
    if x.size < int(min_points) or np.unique(x).size < int(min_points):
        raise ValueError("Insufficient distinct profile points after convection-zone exclusion")
    if not math.isfinite(float(age_years)) or float(age_years) <= 0:
        raise ValueError("Exposure age must be positive")
    order = np.argsort(x)
    x_m, y = x[order] / 1000.0, y[order]
    t_s = float(age_years) * SECONDS_PER_YEAR
    cs0 = max(float(np.max(y)), float(c0) + 1e-9)

    def residual(parameters: np.ndarray) -> np.ndarray:
        cs, log10_d = parameters
        d_value = 10.0 ** log10_d
        predicted = float(c0) + (cs - float(c0)) * erfc(x_m / (2.0 * np.sqrt(d_value * t_s)))
        return predicted - y

    result = least_squares(
        residual,
        x0=np.array([cs0, -12.0]),
        bounds=(np.array([float(c0), -16.0]), np.array([max(20.0, cs0 * 10.0), -8.0])),
        method="trf",
    )
    if not result.success:
        raise ValueError(f"Profile fit failed: {result.message}")
    cs, log10_d = (float(result.x[0]), float(result.x[1]))
    d_value = 10.0 ** log10_d
    errors = residual(result.x)
    sse = float(np.sum(errors ** 2))
    centered = y - float(np.mean(y))
    sst = float(np.sum(centered ** 2))
    r2 = None if sst <= 0 else 1.0 - sse / sst
    dof = int(x.size) - 2
    cs_se = d_se = None
    cs_ci95 = d_ci95 = None
    if dof > 0 and result.jac.shape[0] >= result.jac.shape[1]:
        try:
            covariance = np.linalg.inv(result.jac.T @ result.jac) * (sse / dof)
            cs_se = math.sqrt(max(0.0, float(covariance[0, 0])))
            log10_d_se = math.sqrt(max(0.0, float(covariance[1, 1])))
            d_se = math.log(10.0) * d_value * log10_d_se
            cs_ci95 = [cs - 1.96 * cs_se, cs + 1.96 * cs_se]
            d_ci95 = [max(0.0, d_value - 1.96 * d_se), d_value + 1.96 * d_se]
        except np.linalg.LinAlgError:
            pass
    return {
        "cs": cs,
        "d": d_value,
        "n_points": int(x.size),
        "rmse": math.sqrt(sse / x.size),
        "r2": r2,
        "cs_standard_error": cs_se,
        "d_standard_error": d_se,
        "cs_ci95": cs_ci95,
        "d_ci95": d_ci95,
        "depth_min_mm": float(np.min(x)),
        "depth_max_mm": float(np.max(x)),
        "converged": True,
    }


def fit_fick_profile_fixed_cs(
    depths_mm: Sequence[float],
    chlorides: Sequence[float],
    age_years: float,
    *,
    fixed_cs: float,
    c0: float,
    convection_zone_mm: float,
    min_points: int,
) -> Dict[str, Any]:
    """Fit only D when an independent same-profile Cs value is available."""
    x = np.asarray(depths_mm, dtype=float)
    y = np.asarray(chlorides, dtype=float)
    valid = np.isfinite(x) & np.isfinite(y) & (x >= float(convection_zone_mm))
    x, y = x[valid], y[valid]
    if x.size < int(min_points) or np.unique(x).size < int(min_points):
        raise ValueError("Insufficient distinct profile points after convection-zone exclusion")
    if not math.isfinite(float(age_years)) or float(age_years) <= 0:
        raise ValueError("Exposure age must be positive")
    if not math.isfinite(float(fixed_cs)) or float(fixed_cs) <= float(c0):
        raise ValueError("Reported Cs must be numeric and greater than C0")
    order = np.argsort(x)
    x_m, y = x[order] / 1000.0, y[order]
    t_s = float(age_years) * SECONDS_PER_YEAR

    def residual(parameters: np.ndarray) -> np.ndarray:
        d_value = 10.0 ** float(parameters[0])
        predicted = float(c0) + (float(fixed_cs) - float(c0)) * erfc(
            x_m / (2.0 * np.sqrt(d_value * t_s))
        )
        return predicted - y

    result = least_squares(residual, x0=np.array([-12.0]), bounds=(-16.0, -8.0), method="trf")
    if not result.success:
        raise ValueError(f"Profile fit failed: {result.message}")
    d_value = 10.0 ** float(result.x[0])
    errors = residual(result.x)
    sse = float(np.sum(errors ** 2))
    sst = float(np.sum((y - float(np.mean(y))) ** 2))
    r2 = None if sst <= 0 else 1.0 - sse / sst
    dof = int(x.size) - 1
    d_se = d_ci95 = None
    if dof > 0:
        try:
            variance = float(np.linalg.inv(result.jac.T @ result.jac)[0, 0]) * (sse / dof)
            log10_d_se = math.sqrt(max(0.0, variance))
            d_se = math.log(10.0) * d_value * log10_d_se
            d_ci95 = [max(0.0, d_value - 1.96 * d_se), d_value + 1.96 * d_se]
        except np.linalg.LinAlgError:
            pass
    return {
        "cs": float(fixed_cs),
        "d": d_value,
        "n_points": int(x.size),
        "rmse": math.sqrt(sse / x.size),
        "r2": r2,
        "cs_standard_error": None,
        "d_standard_error": d_se,
        "cs_ci95": None,
        "d_ci95": d_ci95,
        "depth_min_mm": float(np.min(x)),
        "depth_max_mm": float(np.max(x)),
        "converged": True,
        "fit_strategy": "conditional_d_fixed_reported_cs",
        "cs_source": "same_profile_reported",
    }


def build_profile_digitization_prompt(
    observations: Sequence[Mapping[str, Any]],
    rows: Sequence[Mapping[str, Any]],
    target_fields: Sequence[str],
    method_config: Mapping[str, Any],
) -> str:
    row_by_id = {str(row.get("__observation_id") or ""): dict(row) for row in rows}
    candidates = []
    for observation in observations:
        availability = {str(k).casefold(): str(v).casefold() for k, v in (observation.get("target_availability") or {}).items()}
        if not any(availability.get(str(field).casefold()) == "derived" for field in target_fields):
            continue
        observation_id = str(observation.get("id") or "")
        candidates.append({
            "observation_id": observation_id,
            "descriptor": observation.get("desc") or observation.get("descriptor"),
            "dimensions": observation.get("dimensions") or {},
            "evidence": observation.get("evidence") or [],
            "current_row": row_by_id.get(observation_id, {}),
        })
    if method_config.get("digitization") == "calibrated_coordinates":
        digitization_contract = """"calibrated_segments":[{"figure":"Figure label","page":number_or_null,
"depth_selection":"explicit physical depth interval represented by this panel",
"axis_calibration":{"coordinate_system":"normalized_0_1000",
"plot_bounds":{"left":number,"right":number,"top":number,"bottom":number},
"x_axis":{"min":number,"max":number,"scale":"linear","unit":"cm|mm","to_mm":number},
"y_axis":{"min":number,"max":number,"scale":"linear","unit":"chloride unit"}},
"coordinate_points":[{"u":number,"v":number,"marker":"visible marker description"}]}]"""
        digitization_rules = """2. Use a normalized 0 to 1000 coordinate system over the complete rendered page.
3. Calibrate each panel from the visible plot rectangle and labelled axis limits.
4. Return measured marker centres as u,v coordinates. Exclude fitted curves and error-bar caps.
5. State the exact marker, colour, line style, mixture, surface, and age used to identify the series.
6. Return unreadable when plot bounds, axes, units, series identity, or marker centres are ambiguous.
7. When the same profile appears in a zoomed near-surface panel and a full-depth panel, return both panels as separate calibrated_segments. For the zoomed panel, return every visible measured marker through 10 mm. For the full-depth panel, return every visible measured marker from the declared convection_zone_mm to the maximum plotted depth. Panel intervals may overlap because the reconstruction engine fits panels independently before any combined fit.
8. Do not copy a marker from one panel into another panel. Include only markers visibly plotted in that panel.
9. Do not return estimated physical point values. Do not fit Cs or D and do not interpolate points."""
    else:
        digitization_contract = '"points":[{"depth":number,"chloride":number}]'
        digitization_rules = """2. Return measured markers only and preserve the plotted precision.
3. Convert depth to mm only when the source unit is explicit.
4. Preserve the chloride numerical basis; declare its unit.
5. Return unreadable when series identity, axes, units, or markers are ambiguous.
6. Do not fit Cs or D and do not interpolate points."""
    return f"""TARGET FIELDS:\n{json.dumps(list(target_fields), ensure_ascii=False)}

AUTHORIZED METHOD:\n{json.dumps(dict(method_config), ensure_ascii=False)}

PROFILE OBSERVATIONS:\n{json.dumps(candidates, ensure_ascii=False, default=str)}

Return JSON only:
{{"profiles":[{{"observation_id":"exact supplied ID","age_years":number,
"depth_unit":"mm","chloride_unit":"same numeric basis required for Cs",
{digitization_contract},
"figure":"Figure label",
"page":number_or_null,"series":"series label","confidence":0_to_1,
"status":"digitized|unreadable","reason":"source-based reason"}}]}}

Rules:
1. Return every supplied observation_id exactly once.
{digitization_rules}
"""


def reconstruct_profile_targets(
    pdf_path: str,
    rows: Sequence[Dict[str, Any]],
    observations: Sequence[Dict[str, Any]],
    target_fields: Sequence[str],
    reconstruction_method: str,
    document_call_fn: Callable[..., Dict[str, Any]],
) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    config = parse_reconstruction_method(reconstruction_method)
    requested = [
        observation for observation in observations
        if any(
            str(value).casefold() == "derived"
            for value in (observation.get("target_availability") or {}).values()
        )
    ]
    profiles: List[Dict[str, Any]] = []
    response_records: List[Dict[str, Any]] = []

    def digitize_batch(batch: Sequence[Dict[str, Any]]) -> None:
        """Split malformed model responses until each profile has an audit outcome."""
        prompt = build_profile_digitization_prompt(batch, rows, target_fields, config)
        response_text = ""
        try:
            response = document_call_fn(
                system_prompt=SYSTEM_PROMPT,
                user_prompt=prompt,
                pdf_path=pdf_path,
            )
            response_text = response.get("choices", [{}])[0].get("message", {}).get("content", "")
            parsed = _parse_json_object(response_text)
            returned = parsed.get("profiles") if isinstance(parsed.get("profiles"), list) else []
            profiles.extend(item for item in returned if isinstance(item, dict))
            response_records.append({
                "observation_ids": [str(item.get("id") or "") for item in batch],
                "status": "parsed",
                "raw_response_text": response_text,
            })
        except Exception as exc:
            response_records.append({
                "observation_ids": [str(item.get("id") or "") for item in batch],
                "status": "parse_failed",
                "reason": str(exc),
                "raw_response_text": response_text,
            })
            if len(batch) > 1:
                midpoint = len(batch) // 2
                digitize_batch(batch[:midpoint])
                digitize_batch(batch[midpoint:])
                return
            observation_id = str(batch[0].get("id") or "")
            profiles.append({
                "observation_id": observation_id,
                "status": "unreadable",
                "reason": f"digitization_response_parse_failed: {exc}",
            })

    for start in range(0, len(requested), PROFILE_DIGITIZATION_BATCH_SIZE):
        digitize_batch(requested[start : start + PROFILE_DIGITIZATION_BATCH_SIZE])

    by_id = {str(item.get("observation_id") or ""): item for item in profiles if isinstance(item, dict)}
    target_lookup = {_target_role(field): field for field in target_fields if _target_role(field)}
    cs_field, d_field = target_lookup.get("cs"), target_lookup.get("d")
    if not cs_field or not d_field:
        raise ValueError("Profile reconstruction requires canonical Cs and D target fields")
    output, fits, reconstructed_cells = [], [], 0
    for original in rows:
        row = dict(original)
        observation_id = str(row.get("__observation_id") or "")
        profile = by_id.get(observation_id)
        fit_record: Dict[str, Any] = {"observation_id": observation_id, "status": "not_requested"}
        if profile and str(profile.get("status") or "").casefold() == "digitized":
            try:
                if config["digitization"] == "calibrated_coordinates":
                    reported_cs = None
                    if config["prefer_reported_cs"] and row.get(cs_field) not in (None, "", "Missing"):
                        try:
                            reported_cs = float(row[cs_field])
                        except (TypeError, ValueError):
                            reported_cs = None
                    fit = fit_calibrated_panels(
                        profile, float(profile.get("age_years")), config, fixed_cs=reported_cs,
                    )
                    fit.setdefault("fit_strategy", "joint_cs_d")
                    fit.setdefault("cs_source", "profile_fit")
                    calibrated_depths, calibrated_chlorides = calibrated_profile_points(profile)
                    fit["calibrated_points"] = [
                        {
                            "depth_mm": depth,
                            "chloride": chloride,
                            "retained_for_fit": depth >= config["convection_zone_mm"],
                        }
                        for depth, chloride in zip(calibrated_depths, calibrated_chlorides)
                    ]
                    if fit["digitization_sensitivity"]["d_relative_span"] > config["max_d_relative_span"]:
                        raise ValueError(
                            "Diffusion coefficient is unstable under the declared digitization "
                            f"uncertainty: relative span {fit['digitization_sensitivity']['d_relative_span']:.3f} "
                            f"> {config['max_d_relative_span']:.3f}"
                        )
                else:
                    points = profile.get("points") or []
                    fit = fit_fick_profile(
                        [point.get("depth") for point in points],
                        [point.get("chloride") for point in points],
                        float(profile.get("age_years")),
                        c0=config["c0"],
                        convection_zone_mm=config["convection_zone_mm"],
                        min_points=config["min_points"],
                    )
                if fit["r2"] is None or fit["r2"] < config["min_r2"]:
                    raise ValueError(
                        f"Profile fit R2 {fit['r2']} is below the declared minimum {config['min_r2']}"
                    )
                for field, key in ((cs_field, "cs"), (d_field, "d")):
                    if row.get(field) in (None, "", "Missing"):
                        row[field] = fit[key]
                        target_provenance = row.setdefault("__target_provenance", {})
                        target_provenance[field] = "profile_reconstructed"
                        reconstructed_cells += 1
                fit_record = {**fit, "observation_id": observation_id, "status": "reconstructed", "figure": profile.get("figure"), "page": profile.get("page"), "series": profile.get("series"), "digitization_confidence": profile.get("confidence")}
                row["__profile_reconstruction"] = fit_record
            except Exception as exc:
                fit_record = {"observation_id": observation_id, "status": "failed", "reason": str(exc)}
        elif profile:
            fit_record = {"observation_id": observation_id, "status": "unreadable", "reason": profile.get("reason")}
        if profile:
            fits.append(fit_record)
        output.append(row)
    audit = {
        "mode": "profile_reconstruction",
        "method": config,
        "ground_truth_used": False,
        "candidate_observations": len(requested),
        "reconstructed_cells": reconstructed_cells,
        "successful_profiles": sum(item.get("status") == "reconstructed" for item in fits),
        "fits": fits,
        "digitized_profiles": profiles,
        "digitization_responses": response_records,
    }
    return output, audit
