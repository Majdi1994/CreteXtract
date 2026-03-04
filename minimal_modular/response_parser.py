"""LLM response parsing utilities for extraction outputs."""
import json
import re
from typing import Tuple, List, Dict, Optional


def parse_llm_response(response: dict) -> str:
    """Extract content from OpenAI API response.
    
    Args:
        response: OpenAI API response dict
        
    Returns:
        Text content from the response
    """
    choices = response.get("choices") or []
    if not choices:
        return ""
    return (choices[0].get("message", {}).get("content", "") or "").strip()


def parse_extraction_response(text: str) -> Tuple[str, List[Dict], Optional[str]]:
    """Parse extraction response.
    
    Handles two response formats:
    1. {"status": "accepted", "data": [...]} 
    2. Legacy format: plain JSON array [...]
    
    Args:
        text: LLM response text
        
    Returns:
        Tuple of (status, data, rejection_reason)
        - status: "accepted" or "legacy"
        - data: List of extracted entries
        - rejection_reason: Always None (rejection not supported here)
    """
    # Strip markdown code fences if present (handles ```json or ``` variants)
    text = text.strip()
    if text.startswith("```"):
        # Remove opening fence (```json or ```)
        first_newline = text.find("\n")
        if first_newline != -1:
            text = text[first_newline + 1:]
        # Remove closing fence
        if text.rstrip().endswith("```"):
            text = text.rstrip()[:-3].rstrip()
    
    # Try to parse as structured response with status
    try:
        # First try direct parse
        parsed = json.loads(text.strip())
        
        if isinstance(parsed, dict) and "status" in parsed:
            data = parsed.get("data", [])
            if not isinstance(data, list):
                data = [data] if data else []
            return "accepted", data, None
        
        # If it's just a dict, wrap in list
        if isinstance(parsed, dict):
            return "legacy", [parsed], None
        
        # If it's already a list (legacy format)
        if isinstance(parsed, list):
            return "legacy", parsed, None
            
    except json.JSONDecodeError:
        pass
    
    # Try to extract JSON object with status
    obj_match = re.search(r'\{[^{}]*"status"[^{}]*\}', text, re.DOTALL)
    if obj_match:
        try:
            parsed = json.loads(obj_match.group(0))
            data = parsed.get("data", [])
            return "accepted", data if isinstance(data, list) else [], None
        except json.JSONDecodeError:
            pass
    
    # Fallback: extract JSON array using regex (legacy)
    m = re.search(r"\[.*\]", text, re.DOTALL)
    if m:
        try:
            data = json.loads(m.group(0))
            if isinstance(data, list):
                return "legacy", data, None
        except json.JSONDecodeError:
            pass
    
    # Last resort: return empty with unknown status
    return "error", [], "Failed to parse LLM response"


def parse_json_from_text(text: str) -> list:
    """Parse JSON array from text with fallback regex extraction.
    
    Args:
        text: Text containing JSON (possibly with surrounding text)
        
    Returns:
        Parsed list of objects
        
    Raises:
        ValueError: If no valid JSON array found
    """
    # Try using the new structured parser first
    status, data, reason = parse_extraction_response(text)
    
    if data:
        return data
    
    # Legacy fallback
    try:
        parsed = json.loads(text)
        if isinstance(parsed, list):
            return parsed
        return [parsed]
    except json.JSONDecodeError:
        pass
    
    # Fallback: extract JSON array using regex
    m = re.search(r"\[.*\]", text, re.DOTALL)
    if m:
        try:
            data = json.loads(m.group(0))
            if isinstance(data, list):
                return data
            return [data]
        except json.JSONDecodeError:
            pass
    
    raise ValueError("No valid JSON array found in LLM response")

