"""
Row Counting Phase Module

Single-model multi-hypothesis row counting:
1. One LLM generates multiple candidate row count interpretations
2. The same LLM picks the best candidate based on extraction rules
3. The winning count constrains the extraction phase

Architecture:
    Single LLM → Multiple Candidates → Self-Pick Winner → Result
"""

import json
from dataclasses import dataclass, field
from typing import List, Dict, Optional, Any, Callable


@dataclass
class CounterResult:
    """Result from a row count candidate."""
    model: str
    count: int
    logic: str
    row_descriptions: List[Dict[str, str]]
    raw_response: Optional[str] = None
    error: Optional[str] = None
    controls: Dict[str, bool] = field(default_factory=dict)
    accounting: Dict[str, int] = field(default_factory=dict)


@dataclass 
class RowCountResult:
    """Result from the row counting phase."""
    status: str
    winner_id: str
    winner_count: int
    winner_logic: str
    judge_reasoning: str
    all_counts: Dict[str, int]
    all_candidates: Dict[str, CounterResult]
    raw_llm_response_text: Optional[str] = None
    raw_llm_parsed_json: Optional[Dict[str, Any]] = None
    rejection_reason: Optional[str] = None
    row_descriptions: List[Dict[str, Any]] = field(default_factory=list)
    manifest_status: Optional[str] = None
    manifest_count: Optional[int] = None
    manifest_issues: List[str] = field(default_factory=list)
    manifest_grounded_count: Optional[int] = None
    manifest_coverage_complete: Optional[bool] = None
    manifest_source_chars: Optional[int] = None
    manifest_chars_analyzed: Optional[int] = None
    manifest_response_truncated: Optional[bool] = None
    manifest_raw_observation_count: Optional[int] = None
    manifest_identity_aliases_collapsed: Optional[int] = None
    manifest_scope_excluded_count: Optional[int] = None
    manifest_scope_unresolved_count: Optional[int] = None
    manifest_target_excluded_count: Optional[int] = None
    manifest_excluded_observations: List[Dict[str, Any]] = field(default_factory=list)
    raw_manifest_response_text: Optional[str] = None
    raw_manifest_parsed_json: Optional[Dict[str, Any]] = None
    manifest_generation_mode: Optional[str] = None


@dataclass
class RowCountingConfig:
    """Configuration for row counting phase."""
    enabled: bool = True
    provider: str = "gemini"
    model: Optional[str] = None
    max_candidates: int = 5
    manifest_enabled: bool = True
    manifest_retries: int = 1
    manifest_enforce_expected_count: bool = False
    inline_manifest: bool = False
    inline_manifest_limit: int = 30


COUNTER_SYSTEM_PROMPT = """You are a scientific data structure analyst specialized in concrete research papers.

Your ONLY task is to COUNT how many data rows should be extracted from this paper.
Do NOT extract any actual values - just count and describe the expected rows.

Focus on identifying:
1. All experimental factors that create unique data points
2. The combinations of these factors
3. A brief description of each expected row"""


def build_row_counting_prompt(
    instructions: str,
    pdf_text: str,
    max_candidates: int = 5,
    schema_fields: Optional[List[str]] = None,
    target_fields: Optional[List[str]] = None,
    inline_manifest: bool = False,
    inline_manifest_limit: int = 30,
) -> str:
    """Build the prompt for row counting with multiple hypothesis candidates."""
    counting_rules = extract_counting_rules(instructions)
    from observation_manifest import resolve_extraction_mode, resolve_scope_contract

    extraction_mode = resolve_extraction_mode(instructions)["mode"]
    scope_contract = resolve_scope_contract(instructions)
    if extraction_mode == "profile_reconstruction":
        target_counting_rule = """- PROFILE RECONSTRUCTION MODE: count every distinct source-reported experimental profile that is eligible for the declared reconstruction method. The row universe is defined by experimental identities (for example mixture x surface x exposure age), not by whether the paper already reports fitted target values.
- A profile shown only as a curve is source-supported evidence and must remain in the candidate universe even when digitization may later fail. Record that risk in extractability; do not remove the profile from the count.
- Do not prefer a smaller candidate merely because its target values are already tabulated or reported. Digitization, fitting, and acceptance thresholds are later per-profile stages."""
    elif extraction_mode == "evidence_routed":
        target_counting_rule = """- EVIDENCE-ROUTED MODE: count every distinct source-supported experimental observation for which each declared target is recoverable through a supplied supplement, table/text reporting, directly readable figure values, or the declared deterministic profile-reconstruction method.
- Classify target availability independently. Mixed reported, figure_only, and derived target routes are permitted for one observation when they refer to the same profile identity.
- Exclude observations whose target evidence remains missing or uncertain after the full-source search. Do not exclude a grounded reconstruction candidate merely because later digitization or fitting may fail."""
    else:
        target_counting_rule = """- When target fields are declared, count only observations for which every declared target is source-supported for the same observation identity.
- Exclude conditions that report ancillary measurements but do not report the complete declared target set."""

    inline_manifest_task = ""
    inline_manifest_output = ""
    if inline_manifest:
        fast_path_label = (
            "EVIDENCE-ROUTED FAST PATH"
            if extraction_mode == "evidence_routed"
            else "SOURCE-REPORTED FAST PATH"
        )
        allowed_statuses = (
            "reported, figure_only, derived, missing, or uncertain"
            if extraction_mode == "evidence_routed"
            else "reported, figure_only, missing, or uncertain"
        )
        output_statuses = (
            "reported|figure_only|derived|missing|uncertain"
            if extraction_mode == "evidence_routed"
            else "reported|figure_only|missing|uncertain"
        )
        inline_manifest_task = f"""

{fast_path_label}:
- After selecting the winning candidate, if its count is at most {int(inline_manifest_limit)},
  enumerate every winning observation in the SAME JSON response.
- Use exact, source-visible table/text locators.  For a table, copy the table label
  and the actual printed row content, including the experimental age and compact
  reported target pair when visible.
- Never invent ordinal row numbers.  Generic locators such as "row 1" or
  "observation 1" are invalid because they do not occur in the source.
- For a continuation row whose group label is printed only once, place the group
  label in dimensions and use the exact visible continuation-row text as locator.
- Include every locked schema identity dimension needed to distinguish rows.
- Populate a scope object containing EVERY field in the executable scope
  contract. Use the exact contract field names. Use a scalar for allowed rules,
  an array for allowed_subset rules, and one numeric scalar for min/max rules.
  Do not omit scope merely because the candidate controls say scope_applied=true.
- For every declared target field, state {allowed_statuses}.
- Set has_more=false only after all winning observations have been enumerated.
- If the winner exceeds {int(inline_manifest_limit)} observations, return an empty observations
  array and set has_more=true; the bounded manifest workflow will enumerate them later.
"""
        inline_manifest_output = """,
  "row_definition": "<copy the winning candidate's definition of one row>",
  "has_more": false,
  "observations": [
    {
      "id": "source label",
      "descriptor": "concise unique observation",
      "dimensions": {"dimension": "source-reported value"},
      "scope": {"scope field": "source-supported contract value"},
      "evidence": [{"kind": "table|text|supplement|figure", "label": "Table 1", "locator": "Table 1, row PC, age 1 year"}],
      "target_availability": {"target field": "__TARGET_STATUSES__"},
      "confidence": 0.9,
      "risks": []
    }
  ]""".replace("__TARGET_STATUSES__", output_statuses)

    prompt = f"""LOCKED SCHEMA FIELDS:
{json.dumps(list(schema_fields or []), ensure_ascii=False)}

DECLARED TARGET FIELDS:
{json.dumps(list(target_fields or []), ensure_ascii=False)}

EXECUTABLE SCOPE CONTRACT (APPLY BEFORE COUNTING):
{json.dumps(scope_contract, ensure_ascii=False, sort_keys=True)}

COUNTING RULES FROM EXTRACTION INSTRUCTIONS:
{counting_rules if counting_rules else "(No specific counting rules provided)"}

======================================================================

PAPER CONTENT:
{pdf_text[:150000]}

======================================================================

TASK:
You must propose MULTIPLE plausible row-count definitions for this paper.
Each candidate must correspond to a coherent definition of what counts as a row.
Then you must PICK the best candidate under the counting rules.

DEFINITION OF ONE ROW (be explicit):
- State clearly what one row represents (e.g. "one mix design × one test age × one exposure condition").
- Each candidate's "logic" must spell out this definition so the same paper structure yields the same interpretation every time.
- Prefer the candidate whose definition matches the extraction instructions and target domain exactly (e.g. only rows for the durability measure specified in the instructions).

IMPORTANT:
- Under-extraction is worse than slight over-extraction, but OUT-OF-SCOPE rows are forbidden.
- The candidate count is the number of UNIQUE, IN-SCOPE observations with a complete,
  same-identity declared target set. It is never the raw number of table rows, plotted
  series, ages, or experimental conditions before filtering.
- Apply every executable scope field before proposing a count. For example, when
  aggregate_class allows only normal_weight, every lightweight-aggregate condition is
  excluded even when the paper reports a complete target pair for it.
- When source_provenance allows only current_study, exclude observations explicitly
  attributed to a previous publication or external study even if they are replotted in
  the current PDF. They are contextual evidence, not new current-study rows.
- Repeated table, figure, caption, and narrative appearances of one scientific identity
  count once. A figure that repeats a complete table observation is corroboration, not a
  new row.
- Return explicit control and accounting fields for every candidate. A candidate without
  those fields, or whose count differs from eligible_unique_complete, is invalid.
{target_counting_rule}
- If the paper contains multiple tests, you must prefer the candidate aligned with the target durability mechanism/coefficient implied by the instructions.
- If values are only in figures, flag that clearly and reduce extractability.
- Be consistent: the same paper structure and instructions should lead to the same winning candidate across runs; prefer the candidate that best matches the counting rules verbatim.
{inline_manifest_task}

OUTPUT FORMAT (JSON only, no other text):
{{
  "status": "accepted",
  "candidates": [
    {{
      "id": "A",
      "count": 40,
      "logic": "<short explanation stating what one row is, e.g. one mix × one age>",
      "controls": {{
        "scope_applied": true,
        "target_completeness_applied": true,
        "identity_deduplication_applied": true
      }},
      "accounting": {{
        "eligible_unique_complete": 40,
        "scope_excluded": 0,
        "target_incomplete": 0,
        "identity_duplicates": 0
      }},
      "uses_figures": false,
      "extractability": {{
        "tables_only_supported": true,
        "confidence": 0.75,
        "risks": ["..."]
      }}
    }}
  ],
  "pick": {{
    "winner_id": "A",
    "reasoning": "<why this candidate's definition matches the counting rules best>"
  }}{inline_manifest_output}
}}

If the source is not eligible for extraction, return:
{{
  "status": "rejected",
  "reason": "Brief explanation why this source should be skipped"
}}

CONSTRAINTS:
- Provide at most {max_candidates} candidates.
- Every candidate count must equal its accounting.eligible_unique_complete value.
- Every controls value must be true.
- Keep 'logic' concise but explicit (what is one row?).
- Return ONLY valid JSON.
"""
    return prompt


def extract_counting_rules(instructions: str) -> str:
    """Extract counting-related rules from the master prompt/instructions."""
    if not instructions:
        return ""
    
    # Cardinality is often constrained by several separated sections, such as
    # scope, target completeness, exclusions, row identity, and duplication.
    # Preserve the full bounded instruction set so all constraints remain
    # jointly available to the counter.
    if len(instructions) <= 30000:
        return instructions
    return instructions[:30000]


def parse_row_counting_response(response_text: str) -> Dict[str, Any]:
    """Parse the row counting LLM response."""
    text = (response_text or "").strip()
    if text.startswith('```'):
        lines = text.split('\n')
        text = '\n'.join(lines[1:-1] if lines[-1].strip() == '```' else lines[1:])

    json_start = text.find('{')
    json_end = text.rfind('}') + 1
    if json_start >= 0 and json_end > json_start:
        text = text[json_start:json_end]

    return json.loads(text)


def _candidate_control_errors(candidate: Dict[str, Any], require_controls: bool) -> List[str]:
    """Validate executable accounting attached to one count hypothesis."""
    if not require_controls:
        return []
    errors: List[str] = []
    controls = candidate.get("controls")
    if not isinstance(controls, dict):
        return ["missing controls object"]
    for key in (
        "scope_applied",
        "target_completeness_applied",
        "identity_deduplication_applied",
    ):
        if controls.get(key) is not True:
            errors.append(f"{key} must be true")
    accounting = candidate.get("accounting")
    if not isinstance(accounting, dict):
        errors.append("missing accounting object")
        return errors
    try:
        declared_count = int(candidate.get("count") or 0)
        eligible_count = int(accounting.get("eligible_unique_complete"))
    except (TypeError, ValueError):
        errors.append("non-integer count accounting")
        return errors
    if declared_count != eligible_count:
        errors.append(
            "count does not equal accounting.eligible_unique_complete "
            f"({declared_count}!={eligible_count})"
        )
    for key in (
        "eligible_unique_complete",
        "scope_excluded",
        "target_incomplete",
        "identity_duplicates",
    ):
        try:
            value = int(accounting.get(key))
        except (TypeError, ValueError):
            errors.append(f"accounting.{key} must be an integer")
            continue
        if value < 0:
            errors.append(f"accounting.{key} must be non-negative")
    return errors


def make_fixed_row_count_result(count: int, source_id: str = "fixed") -> RowCountResult:
    """Build a RowCountResult from a fixed expected count (no LLM call). Used when ground truth is provided."""
    return RowCountResult(
        status="accepted",
        winner_id=source_id,
        winner_count=count,
        winner_logic="Fixed expected count (override)",
        judge_reasoning="Using provided expected row count; row counting LLM was skipped.",
        all_counts={source_id: count},
        all_candidates={
            source_id: CounterResult(
                model=source_id,
                count=count,
                logic="Fixed expected count",
                row_descriptions=[],
                raw_response=None,
            )
        },
        raw_llm_response_text=None,
        raw_llm_parsed_json=None,
    )


def run_row_counting_phase(
    pdf_text: str,
    instructions: str,
    llm_call_fn: Callable,
    config: Optional[RowCountingConfig] = None,
    use_cache: bool = True,
    schema_fields: Optional[List[str]] = None,
    target_fields: Optional[List[str]] = None,
) -> Optional[RowCountResult]:
    """
    Run the row counting phase using single-model multi-hypothesis approach.
    
    Args:
        pdf_text: Extracted text from the PDF
        instructions: Master prompt / extraction instructions
        llm_call_fn: Function to call LLMs (from llm_client)
        config: Row counting configuration
        use_cache: Whether to use caching
        
    Returns:
        RowCountResult with the winning count, or None if counting failed
    """
    if config is None:
        config = RowCountingConfig()
    
    if not config.enabled:
        return None
    
    print(f"\n      [ROW COUNTING PHASE]")
    provider = config.provider
    max_candidates = config.max_candidates
    print(f"      → Provider: {provider}, max candidates: {max_candidates}")

    user_prompt = build_row_counting_prompt(
        instructions,
        pdf_text,
        max_candidates=max_candidates,
        schema_fields=schema_fields,
        target_fields=target_fields,
        inline_manifest=config.inline_manifest,
        inline_manifest_limit=config.inline_manifest_limit,
    )

    try:
        response = llm_call_fn(
            system_prompt=COUNTER_SYSTEM_PROMPT,
            user_prompt=user_prompt,
            use_cache=use_cache,
            temperature=0
        )
    except Exception as e:
        print(f"      → RowCount [{provider}] failed: {str(e)}")
        return None

    response_text = response.get('choices', [{}])[0].get('message', {}).get('content', '')
    try:
        parsed = parse_row_counting_response(response_text)
    except Exception as e:
        print(f"      → RowCount parse error: {str(e)}")
        return None

    status = str(parsed.get('status') or 'accepted').strip().lower()
    rejection_reason = str(parsed.get('reason') or '').strip() or None
    if status == 'rejected':
        return RowCountResult(
            status='rejected',
            winner_id='',
            winner_count=0,
            winner_logic='',
            judge_reasoning='',
            all_counts={},
            all_candidates={},
            raw_llm_response_text=response_text,
            raw_llm_parsed_json=parsed,
            rejection_reason=rejection_reason
        )

    candidates = parsed.get('candidates') or []
    pick = parsed.get('pick') or {}
    winner_id = (pick.get('winner_id') or '').strip() or (candidates[0].get('id') if candidates else '')

    winner_candidate = None
    all_counts: Dict[str, int] = {}
    all_candidates: Dict[str, CounterResult] = {}
    from observation_manifest import resolve_scope_contract
    require_controls = bool(resolve_scope_contract(instructions))
    valid_candidate_ids: List[str] = []

    for c in candidates:
        cid = str(c.get('id') or '').strip()
        if not cid:
            continue
        count_val = int(c.get('count') or 0)
        logic = str(c.get('logic') or '')
        control_errors = _candidate_control_errors(c, require_controls)
        controls = c.get("controls") if isinstance(c.get("controls"), dict) else {}
        accounting = c.get("accounting") if isinstance(c.get("accounting"), dict) else {}

        all_counts[cid] = count_val
        all_candidates[cid] = CounterResult(
            model=cid,
            count=count_val,
            logic=logic,
            row_descriptions=[],
            raw_response=response_text,
            error="; ".join(control_errors) if control_errors else None,
            controls=dict(controls),
            accounting={
                str(key): int(value)
                for key, value in accounting.items()
                if isinstance(value, (int, float)) and not isinstance(value, bool)
            },
        )

        if control_errors:
            continue
        valid_candidate_ids.append(cid)

        if cid == winner_id:
            winner_candidate = all_candidates[cid]

    if winner_candidate is None and valid_candidate_ids:
        first_key = valid_candidate_ids[0]
        winner_id = first_key
        winner_candidate = all_candidates[first_key]

    if winner_candidate is None or winner_candidate.count <= 0:
        reason = (
            "ROW_COUNT_CONTROL_FAILURE: no candidate satisfied executable scope, "
            "target-completeness, and identity-accounting controls"
            if require_controls
            else "ROW_COUNT_CONTROL_FAILURE: no positive candidate count"
        )
        print(f"      → {reason}")
        return RowCountResult(
            status='failed',
            winner_id='',
            winner_count=0,
            winner_logic='',
            judge_reasoning='',
            all_counts=all_counts,
            all_candidates=all_candidates,
            raw_llm_response_text=response_text,
            raw_llm_parsed_json=parsed,
            rejection_reason=reason,
        )

    judge_reasoning = str(pick.get('reasoning') or '')

    result = RowCountResult(
        status='accepted',
        winner_id=winner_id,
        winner_count=winner_candidate.count,
        winner_logic=winner_candidate.logic,
        judge_reasoning=judge_reasoning,
        all_counts=all_counts,
        all_candidates=all_candidates,
        raw_llm_response_text=response_text,
        raw_llm_parsed_json=parsed
    )

    inline_manifest = None
    if (
        config.manifest_enabled
        and config.inline_manifest
        and result.winner_count <= max(1, int(config.inline_manifest_limit))
        and len(pdf_text) <= 150000
        and parsed.get("has_more") is False
        and isinstance(parsed.get("observations"), list)
    ):
        from observation_manifest import (
            parse_observation_manifest,
            resolve_extraction_mode,
            resolve_scope_contract,
        )

        finish_reason = response.get("_finish_reason")
        if not finish_reason:
            choices = response.get("choices") or []
            if choices:
                finish_reason = choices[0].get("finish_reason")
        response_truncated = str(finish_reason or "") in {
            "length", "max_tokens", "MAX_TOKENS", "FINISH_REASON_MAX_TOKENS"
        }
        mode = resolve_extraction_mode(instructions)
        try:
            inline_manifest = parse_observation_manifest(
                json.dumps(parsed, ensure_ascii=False),
                expected_count=result.winner_count,
                source_text=pdf_text,
                require_verified_evidence=True,
                coverage_complete=True,
                source_chars=len(pdf_text),
                chars_analyzed=len(pdf_text),
                response_truncated=response_truncated,
                target_fields=target_fields,
                extraction_mode=mode["mode"],
                reconstruction_method=mode["reconstruction_method"],
                scope_contract=resolve_scope_contract(instructions),
            )
        except Exception as exc:
            print(f"      → Inline manifest rejected during parsing: {exc}")
            inline_manifest = None

    if inline_manifest is not None and inline_manifest.complete:
        manifest = inline_manifest
        result.manifest_generation_mode = "counter_inline"
        print(
            f"      → Accepted inline observation manifest: "
            f"{manifest.manifest_count}/{result.winner_count}"
        )
    elif config.manifest_enabled:
        from observation_manifest import run_observation_manifest_phase

        print(f"      → Enumerating {result.winner_count} source-grounded observations")
        manifest = run_observation_manifest_phase(
            pdf_text=pdf_text,
            instructions=instructions,
            expected_count=result.winner_count,
            row_definition=result.winner_logic,
            llm_call_fn=llm_call_fn,
            schema_fields=schema_fields,
            target_fields=target_fields,
            use_cache=use_cache,
            max_retries=config.manifest_retries,
            enforce_expected_count=config.manifest_enforce_expected_count,
            row_count_reasoning=result.judge_reasoning,
        )
        result.manifest_generation_mode = "separate_manifest"

    if config.manifest_enabled:
        result.row_descriptions = [observation.to_dict() for observation in manifest.observations]
        result.manifest_status = manifest.status
        result.manifest_count = manifest.manifest_count
        result.manifest_issues = list(manifest.issues)
        result.manifest_grounded_count = manifest.grounded_count
        result.manifest_coverage_complete = manifest.coverage_complete
        result.manifest_source_chars = manifest.source_chars
        result.manifest_chars_analyzed = manifest.chars_analyzed
        result.manifest_response_truncated = manifest.response_truncated
        result.manifest_raw_observation_count = manifest.raw_observation_count
        result.manifest_identity_aliases_collapsed = manifest.identity_aliases_collapsed
        result.manifest_scope_excluded_count = manifest.scope_excluded_count
        result.manifest_scope_unresolved_count = manifest.scope_unresolved_count
        result.manifest_target_excluded_count = manifest.target_excluded_count
        result.manifest_excluded_observations = list(manifest.excluded_observations)
        result.raw_manifest_response_text = manifest.raw_response_text
        result.raw_manifest_parsed_json = manifest.raw_parsed_json
        print(
            f"      → Observation manifest: {manifest.manifest_count}/{result.winner_count} "
            f"({manifest.status})"
        )

    print(f"      → Final row count: {result.winner_count} (candidate: {result.winner_id})")
    return result


def save_row_counting_result(
    result: RowCountResult,
    output_path: str
) -> None:
    """Save the row counting result to a JSON file."""
    
    output_data = {
        "raw_llm_response_text": result.raw_llm_response_text,
        "raw_llm_parsed_json": result.raw_llm_parsed_json,
        "status": result.status,
        "reason": result.rejection_reason,
        "winner_id": result.winner_id,
        "count": result.winner_count,
        "logic": result.winner_logic,
        "reasoning": result.judge_reasoning,
        "manifest_status": result.manifest_status,
        "manifest_count": result.manifest_count,
        "manifest_issues": result.manifest_issues,
        "manifest_grounded_count": result.manifest_grounded_count,
        "manifest_coverage_complete": result.manifest_coverage_complete,
        "manifest_source_chars": result.manifest_source_chars,
        "manifest_chars_analyzed": result.manifest_chars_analyzed,
        "manifest_response_truncated": result.manifest_response_truncated,
        "manifest_generation_mode": result.manifest_generation_mode,
        "manifest_raw_observation_count": result.manifest_raw_observation_count,
        "manifest_identity_aliases_collapsed": result.manifest_identity_aliases_collapsed,
        "manifest_scope_excluded_count": result.manifest_scope_excluded_count,
        "manifest_scope_unresolved_count": result.manifest_scope_unresolved_count,
        "manifest_target_excluded_count": result.manifest_target_excluded_count,
        "manifest_excluded_observations": result.manifest_excluded_observations,
        "observations": result.row_descriptions,
        "all_counts": result.all_counts,
        "candidates": {
            cid: {
                "count": c.count,
                "logic": c.logic,
                "error": c.error,
                "controls": c.controls,
                "accounting": c.accounting,
            }
            for cid, c in result.all_candidates.items()
        }
    }
    if result.raw_manifest_response_text is not None:
        output_data["raw_manifest_response_text"] = result.raw_manifest_response_text
    if result.raw_manifest_parsed_json is not None:
        output_data["raw_manifest_parsed_json"] = result.raw_manifest_parsed_json
    
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(output_data, f, indent=2, ensure_ascii=False)


def chunk_row_descriptions(
    row_descriptions: List[Dict[str, str]],
    chunk_size: int = 20
) -> List[List[Dict[str, str]]]:
    """Split row descriptions into chunks for batched extraction."""
    chunks = []
    for i in range(0, len(row_descriptions), chunk_size):
        chunks.append(row_descriptions[i:i + chunk_size])
    return chunks


def get_chunk_size_for_row_count(row_count: int, field_count: int) -> int:
    """Determine optimal chunk size based on row and field counts."""
    estimated_tokens_per_row = field_count * 15
    max_output_tokens = 8000
    safe_rows_per_chunk = max(5, max_output_tokens // estimated_tokens_per_row)
    return min(safe_rows_per_chunk, 25)
