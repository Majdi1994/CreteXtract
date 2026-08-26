"""Prompt synthesis for schema-locked, manifest-constrained extraction."""

import json
import re
from typing import Any, List, Dict, Optional

SYSTEM_PROMPT = (
    "You are an expert scientific data extraction assistant specialized in concrete research. "
    "Extract data if the paper contains suitable experimental data. "
    "Return your response in the specified JSON format."
)

CONSTRAINED_SYSTEM_PROMPT = (
    "You are an expert scientific data extraction assistant specialized in concrete research. "
    "You MUST extract EXACTLY the specified number of rows - no more, no less. "
    "When observation identities are provided, populate each identity exactly once. "
    "Use 'Missing' for values not found in the paper. "
    "Return your response in the specified JSON format."
)


SOURCE_VALUE_PRECEDENCE_RULES = [
    "SOURCE-VALUE PRECEDENCE:",
    "  - Copy an explicitly reported value for a schema field exactly as printed in the source.",
    "  - An explicit field value has higher precedence than a value recalculated from component quantities.",
    "  - Do not recompute or replace a reported ratio, coefficient, concentration, duration, temperature, or target because its displayed operands imply a different rounded value.",
    "  - Perform a deterministic calculation only when the direct field value is absent and the extraction instructions explicitly authorize that calculation.",
]


def _append_source_value_precedence(lines: List[str]) -> None:
    """Add domain-independent literal-over-derived evidence precedence."""
    lines.append("")
    lines.extend(SOURCE_VALUE_PRECEDENCE_RULES)


def record_evidence_windowing_audit(
    audit: Dict[str, Any],
    audits: list,
    quality_flags: list,
    stage: str,
) -> None:
    """Persist prompt-window coverage and force incomplete windows to review."""
    if not audit:
        return
    record = dict(audit)
    record["stage"] = stage
    audits.append(record)
    if record.get("complete", True):
        return
    if record.get("unresolved_observation_ids"):
        flag = "SOURCE_EVIDENCE_WINDOWS_UNRESOLVED"
        if flag not in quality_flags:
            quality_flags.append(flag)
    if record.get("omitted_observation_ids"):
        flag = "SOURCE_EVIDENCE_WINDOWS_OMITTED"
        if flag not in quality_flags:
            quality_flags.append(flag)
    generic_flag = "SOURCE_EVIDENCE_WINDOWING_REVIEW_REQUIRED"
    if generic_flag not in quality_flags:
        quality_flags.append(generic_flag)


def _evidence_focused_content(
    content: str,
    row_descriptions: Optional[List[Dict[str, str]]],
    max_chars: int = 200_000,
    context_chars: int = 2_500,
    audit_out: Optional[Dict[str, Any]] = None,
) -> str:
    """Select auditable source windows around manifest evidence locators.

    A manifest-controlled extraction should not blindly send only the first
    N characters of a long paper.  This selector retains the complete source
    when it fits; otherwise it builds labelled source ranges around evidence
    referenced by the observations in the current extraction batch.
    """
    text = content or ""
    if len(text) <= max_chars:
        if audit_out is not None:
            audit_out.clear()
            audit_out.update({
                "source_chars": len(text),
                "max_prompt_chars": max_chars,
                "full_source_included": True,
                "controlled_observation_count": len(row_descriptions or []),
                "resolved_observation_ids": [
                    str(spec.get("id") or f"observation-{index}")
                    for index, spec in enumerate(row_descriptions or [], 1)
                ],
                "emitted_observation_ids": [
                    str(spec.get("id") or f"observation-{index}")
                    for index, spec in enumerate(row_descriptions or [], 1)
                ],
                "unresolved_observation_ids": [],
                "omitted_observation_ids": [],
                "complete": True,
            })
        return text
    if not row_descriptions:
        if audit_out is not None:
            audit_out.clear()
            audit_out.update({
                "source_chars": len(text),
                "max_prompt_chars": max_chars,
                "full_source_included": False,
                "controlled_observation_count": 0,
                "resolved_observation_ids": [],
                "emitted_observation_ids": [],
                "unresolved_observation_ids": [],
                "omitted_observation_ids": [],
                "complete": False,
                "reason": "no_verified_observation_manifest",
            })
        return (
            "[SOURCE COVERAGE WARNING: no verified observation manifest was available; "
            f"showing characters 0:{max_chars} of {len(text)} for review-only extraction.]\n\n"
            + text[:max_chars]
        )

    lowered = text.casefold()
    stopwords = {
        "the", "and", "for", "from", "with", "into", "row", "rows", "column",
        "columns", "page", "pages", "table", "figure", "fig", "section",
        "paragraph", "supplement", "supplementary", "series", "value", "values",
    }

    def phrase_positions(phrase: str) -> List[int]:
        positions: List[int] = []
        start = 0
        while phrase and start < len(lowered):
            position = lowered.find(phrase, start)
            if position < 0:
                break
            positions.append(position)
            start = position + max(1, len(phrase))
        return positions

    def ranked_evidence_position(item: Dict[str, object]) -> tuple:
        """Rank exact locators above term matches and labels across all items."""
        locator = " ".join(str(item.get("locator") or "").split()).casefold()
        label = " ".join(str(item.get("label") or "").split()).casefold()
        if len(locator) >= 3:
            exact = phrase_positions(locator)
            if exact:
                return (3, len(locator), exact[0])

            # Converted tables often insert whitespace or punctuation inside a
            # locator. In that case require its informative terms to co-occur
            # locally rather than falling back to an unrelated early label.
            tokens = list(dict.fromkeys(
                token
                for token in re.findall(r"[a-z0-9]+", locator)
                if len(token) >= 2 and token not in stopwords
            ))
            if len(tokens) >= 2:
                anchor = min(tokens, key=lambda token: lowered.count(token))
                for position in phrase_positions(anchor):
                    nearby = lowered[max(0, position - 600) : position + 601]
                    if sum(token in nearby for token in tokens) >= min(3, len(tokens)):
                        return (2, len(tokens), position)

        # A label is deliberately last-resort. It may be generic (for example
        # "Table 2") and therefore must never outrank a specific late locator.
        if len(label) >= 3:
            exact = phrase_positions(label)
            if exact:
                return (1, len(label), exact[0])
        return (0, 0, -1)

    located = []
    unresolved_ids = []
    for spec_index, spec in enumerate(row_descriptions, 1):
        observation_id = str(spec.get("id") or f"observation-{spec_index}")
        evidence_items = spec.get("evidence") or []
        candidates = []
        for item in evidence_items:
            if not isinstance(item, dict) or not item.get("source_verified"):
                continue
            rank, specificity, position = ranked_evidence_position(item)
            if position >= 0:
                candidates.append((rank, specificity, position))
        if candidates:
            # Rank globally across all evidence objects for this observation.
            # For equal evidence strength prefer greater specificity, then the
            # earliest source occurrence for deterministic output.
            _, _, position = max(candidates, key=lambda item: (item[0], item[1], -item[2]))
            located.append((observation_id, position))
        else:
            unresolved_ids.append(observation_id)

    if not located:
        if audit_out is not None:
            audit_out.clear()
            audit_out.update({
                "source_chars": len(text),
                "max_prompt_chars": max_chars,
                "full_source_included": False,
                "controlled_observation_count": len(row_descriptions),
                "resolved_observation_ids": [],
                "emitted_observation_ids": [],
                "unresolved_observation_ids": unresolved_ids,
                "omitted_observation_ids": unresolved_ids,
                "complete": False,
                "reason": "manifest_locators_unresolved",
            })
        return (
            "[SOURCE COVERAGE WARNING: manifest locators could not be resolved for prompt "
            f"windowing; showing characters 0:{max_chars} of {len(text)} for review.]\n\n"
            + text[:max_chars]
        )

    # Collapse only identical anchors. This keeps one window per distinct
    # evidence neighbourhood and records every observation it is intended to
    # support.
    anchors: Dict[int, List[str]] = {}
    for observation_id, position in located:
        anchors.setdefault(position, []).append(observation_id)
    anchor_items = list(anchors.items())

    audit = (
        f"[SOURCE WINDOWING AUDIT: resolved={len(located)}/{len(row_descriptions)}; "
        f"distinct_ranges={len(anchor_items)}; source_chars={len(text)}.]"
    )
    if unresolved_ids:
        audit += "\n[SOURCE COVERAGE WARNING: unresolved observation locators: " + ", ".join(
            unresolved_ids
        ) + "]"

    # Allocate the finite prompt budget across evidence ranges instead of
    # spending it on the first ranges and silently dropping later ones.
    header_allowance = sum(
        len(f"\n\n[SOURCE RANGE 0:0 OF {len(text)}; OBSERVATIONS {','.join(ids)}]\n")
        for _, ids in anchor_items
    )
    usable = max(0, max_chars - len(audit) - header_allowance)
    minimum_snippet = 160
    capacity = min(len(anchor_items), usable // minimum_snippet if minimum_snippet else 0)
    emitted = anchor_items[:capacity]
    omitted = anchor_items[capacity:]
    if omitted:
        omitted_ids = [observation_id for _, ids in omitted for observation_id in ids]
        audit += (
            "\n[SOURCE COVERAGE WARNING: evidence range budget exhausted; omitted "
            f"observation windows: {', '.join(omitted_ids)}]"
        )
    else:
        omitted_ids = []

    if audit_out is not None:
        audit_out.clear()
        audit_out.update({
            "source_chars": len(text),
            "max_prompt_chars": max_chars,
            "full_source_included": False,
            "controlled_observation_count": len(row_descriptions),
            "resolved_observation_ids": [observation_id for observation_id, _ in located],
            "emitted_observation_ids": [
                observation_id for _, ids in emitted for observation_id in ids
            ],
            "unresolved_observation_ids": unresolved_ids,
            "omitted_observation_ids": omitted_ids,
            "complete": not unresolved_ids and not omitted_ids,
        })

    if not emitted:
        return audit + "\n\n" + text[:max(0, max_chars - len(audit) - 2)]

    per_range = max(
        minimum_snippet,
        min(context_chars * 2, usable // len(emitted)),
    )
    parts = [audit]
    for position, observation_ids in emitted:
        half = per_range // 2
        start = max(0, position - half)
        end = min(len(text), start + per_range)
        start = max(0, end - per_range)
        header = (
            f"\n\n[SOURCE RANGE {start}:{end} OF {len(text)}; OBSERVATIONS "
            f"{','.join(observation_ids)}]\n"
        )
        parts.append(header + text[start:end])
    return "".join(parts)


def synthesize_extraction_prompt(
    schema: dict, 
    instructions: str, 
    content: str
) -> str:
    """Build user prompt with schema, instructions, and source content.
    
    Args:
        schema: Schema dict with 'fields' array
        instructions: Domain-specific extraction instructions
        content: Source content to extract from
        
    Returns:
        Formatted user prompt string
    """
    lines = ["Here is the schema you must populate:", ""]
    
    # Add schema fields
    for i, field in enumerate(schema.get("fields", []), 1):
        name = field.get("name", "")
        ftype = field.get("type", "string")
        desc = field.get("description", "")
        
        lines.append(f"Field {i}: {name} ({ftype})")
        if desc:
            lines.append(f"  Description: {desc}")
        lines.append("")
    
    lines.append("=" * 70)
    lines.append("")
    
    # Add instructions
    lines.append("Here are your extraction instructions:")
    lines.append("")
    if instructions and instructions.strip():
        lines.append(instructions.strip())
    else:
        lines.append("(No specific instructions provided - extract all relevant data)")
    _append_source_value_precedence(lines)
    lines.append("")
    lines.append("=" * 70)
    lines.append("")
    
    # Unconstrained mode has no evidence manifest for targeted windowing. Make
    # any source limit explicit so this output cannot be mistaken for a full
    # controlled scan.
    lines.append("Here is the source content to extract from:")
    lines.append("")
    source_content = _evidence_focused_content(content, None)
    lines.append(source_content)
    lines.append("")
    lines.append("-" * 70)
    lines.append("")
    
    lines.append("Return ONLY a JSON array of objects. Each object must contain ALL schema fields.")
    lines.append('Use null for missing numeric/boolean values, "" for missing strings.')
    
    lines.append("")
    lines.append("No explanatory text before or after the JSON response.")
    
    return "\n".join(lines)


def synthesize_constrained_extraction_prompt(
    schema: dict,
    instructions: str,
    content: str,
    row_count: int,
    row_descriptions: Optional[List[Dict[str, str]]],
    chunk_index: Optional[int] = None,
    total_chunks: Optional[int] = None,
    windowing_audit: Optional[Dict[str, Any]] = None,
) -> str:
    """
    Build user prompt with row count constraint from pre-analysis phase.
    
    Args:
        schema: Schema dict with 'fields' array
        instructions: Domain-specific extraction instructions
        content: Source content to extract from
        row_count: Expected number of rows for THIS chunk (not total)
        row_descriptions: List of dicts with 'id' and 'desc' for rows in THIS chunk
        chunk_index: Current chunk number (1-indexed) if chunked extraction
        total_chunks: Total number of chunks if chunked extraction
        
    Returns:
        Formatted user prompt string with row count constraint
    """
    lines = ["Here is the schema you must populate:", ""]
    
    for i, field in enumerate(schema.get("fields", []), 1):
        name = field.get("name", "")
        ftype = field.get("type", "string")
        desc = field.get("description", "")
        
        lines.append(f"Field {i}: {name} ({ftype})")
        if desc:
            lines.append(f"  Description: {desc}")
        lines.append("")
    
    lines.append("=" * 70)
    lines.append("")
    
    lines.append("ROW COUNT CONSTRAINT (from pre-analysis):")
    lines.append("=" * 70)
    lines.append("")
    
    if chunk_index is not None and total_chunks is not None:
        lines.append(f"CHUNKED EXTRACTION: Batch {chunk_index} of {total_chunks}")
        lines.append(f"You MUST extract EXACTLY {row_count} rows in this batch.")
    else:
        lines.append(f"You MUST extract EXACTLY {row_count} rows.")
    
    lines.append("")
    if row_descriptions:
        lines.append("SOURCE-GROUNDED OBSERVATIONS TO POPULATE:")
        lines.append("")
        for row_desc in row_descriptions[:row_count]:
            row_id = row_desc.get('id', '?')
            desc = row_desc.get('desc') or row_desc.get('descriptor') or 'Unknown'
            lines.append(f"  Observation {row_id}: {desc}")
            dimensions = row_desc.get("dimensions") or {}
            evidence = row_desc.get("evidence") or []
            target_availability = row_desc.get("target_availability") or {}
            if dimensions:
                lines.append("    Dimensions: " + json.dumps(dimensions, ensure_ascii=False, default=str))
            if evidence:
                lines.append("    Evidence: " + json.dumps(evidence, ensure_ascii=False, default=str))
            if target_availability:
                lines.append(
                    "    Target availability: "
                    + json.dumps(target_availability, ensure_ascii=False, default=str)
                )
        lines.append("")
    
    lines.append("")
    lines.append("CRITICAL RULES:")
    lines.append("  - Extract EXACTLY {0} rows, no more, no less".format(row_count))
    lines.append("  - If a value is not found in the paper, use 'Missing'")
    lines.append("  - Do NOT skip rows even if data is incomplete")
    lines.append("  - Do NOT add extra rows beyond the specified count")
    lines.append("  - Each row corresponds to one unique experimental condition")
    if row_descriptions:
        lines.append("  - Return every listed __observation_id exactly once")
        lines.append("  - Copy each observation ID exactly; do not create or renumber IDs")
        lines.append("  - Do not reuse values from one observation for another observation")
        lines.append("  - Evidence locators guide extraction; they do not authorize interpolation")
    _append_source_value_precedence(lines)
    lines.append("")
    lines.append("=" * 70)
    lines.append("")
    
    lines.append("Here are your extraction instructions:")
    lines.append("")
    if instructions and instructions.strip():
        lines.append(instructions.strip())
    else:
        lines.append("(No specific instructions provided - extract all relevant data)")
    lines.append("")
    lines.append("=" * 70)
    lines.append("")
    
    lines.append("Here is the source content to extract from:")
    lines.append("")
    lines.append(
        _evidence_focused_content(
            content,
            row_descriptions,
            audit_out=windowing_audit,
        )
    )
    lines.append("")
    lines.append("-" * 70)
    lines.append("")
    
    lines.append("RESPONSE FORMAT:")
    lines.append("")
    lines.append('[...array of EXACTLY ' + str(row_count) + ' objects...]')
    lines.append("")
    lines.append("Each object must contain ALL schema fields.")
    if row_descriptions:
        lines.append("Each object must also contain the reserved metadata key '__observation_id'.")
        lines.append("The reserved key is internal and does not modify the user's Excel schema.")
    lines.append("CRITICAL: The JSON keys MUST be the EXACT schema field names shown above (e.g., 'Reference', 'Mix ID', etc.).")
    lines.append("DO NOT use keys like 'Field 1', 'Field 2', etc.")
    lines.append('Use "Missing" for values not found in the paper.')
    lines.append("")
    lines.append("No explanatory text before or after the JSON response.")
    
    return "\n".join(lines)
