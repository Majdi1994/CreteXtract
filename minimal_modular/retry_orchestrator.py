"""
Retry loop orchestrator for extraction with validation feedback

This module wraps the extraction logic with a retry loop that:
    1. Calls LLM for extraction
    2. Validates the results (optional, if validation config provided)
    3. If validation fails, generates feedback and retries
    4. Returns best result after max retries with validation summary

Key distinction:
    - VALIDATION WARNING = Data extracted but has quality issues (data kept)
"""
import os
import pandas as pd
from typing import List, Dict, Optional, Any, Tuple, Callable
from llm_client import is_truncated, get_provider_for_model, LLMAPIError


class ExtractionResult:
    """Result of extraction with clear separation of rejection vs validation issues."""
    
    def __init__(
        self,
        entries: List[Dict],
        status: str,  # "accepted", "partial"
        rejection_reason: Optional[str] = None,
        validation_summary: Optional[str] = None,  # Quality issues summary
        validation_pass_rate: Optional[float] = None,
        quality_flags: Optional[List[str]] = None
    ):
        self.entries = entries
        self.status = status
        self.rejection_reason = rejection_reason
        self.validation_summary = validation_summary
        self.validation_pass_rate = validation_pass_rate
        self.quality_flags = quality_flags or []


def extract_with_retries(
    llm_call_fn,
    parse_fn,
    normalize_fn,
    validation_config_path: Optional[str],
    max_retries: int,
    initial_prompt: str,
    system_prompt: str,
    schema_fields: List[str],
    filename: str,
    use_cache: bool = True,
    cache_write_only: bool = False,
    generate_rejection: bool = True,
    pdf_text: str = "",
    retry_for_cached_empty_list: bool = True,
    fallback_llm_call_fn: Optional[Callable] = None
) -> ExtractionResult:
    """
    Execute extraction with retry loop and validation feedback.
    
    Returns ExtractionResult with clear separation:
    - status="accepted": Clean extraction (with or without validation)
    - status="partial" + validation_summary: Data extracted but has quality issues
    
    Args:
        llm_call_fn: Function to call LLM (args: system_prompt, user_prompt, use_cache)
        parse_fn: Function to parse LLM response
        normalize_fn: Function to normalize entries
        validation_config_path: Path to validation config (None = no validation)
        max_retries: Number of retry attempts
        initial_prompt: Initial extraction prompt
        system_prompt: System prompt for LLM
        schema_fields: List of schema field names
        filename: Source PDF filename
        use_cache: Whether to use caching
        generate_rejection: Deprecated, kept for compatibility
        pdf_text: Raw PDF text (unused, kept for compatibility)
        retry_for_cached_empty_list: Whether to retry when cached response returns empty list
        fallback_llm_call_fn: Optional fallback LLM function for truncation recovery
    
    Returns:
        ExtractionResult with entries, status, and optional rejection_reason or validation_summary
    """
    from validation_feedback import generate_validation_feedback, build_retry_prompt
    from validation.rule_engine import RuleEngine
    from validation.validation_utils import load_validation_config
    
    user_prompt = initial_prompt
    entries = []
    best_entries = []
    best_pass_rate = 0.0
    last_validation_summary = ""
    quality_flags = []
    consecutive_failures = 0
    consecutive_empty = 0
    
    for attempt in range(max_retries + 1):
        if attempt > 0:
            print(f"      → Retry attempt {attempt}/{max_retries} with validation feedback...")
        
        # Call LLM
        response = None
        used_fallback = False
        try:
            response = llm_call_fn(
                system_prompt, 
                user_prompt, 
                use_cache=use_cache,
                cache_write_only=cache_write_only
            )
            
            # Check for truncation and try fallback if available
            if is_truncated(response) and fallback_llm_call_fn is not None:
                print(f"      → Response truncated (max_tokens reached), trying fallback model...")
                try:
                    response = fallback_llm_call_fn(
                        system_prompt,
                        user_prompt,
                        use_cache=use_cache,
                        cache_write_only=cache_write_only
                    )
                    used_fallback = True
                    if is_truncated(response):
                        print(f"      → WARNING: Fallback model also truncated response")
                except Exception as fallback_e:
                    print(f"      → Fallback model failed: {fallback_e}, using truncated primary response")
                    
        except LLMAPIError:
            # Authentication, model access, retired-model, and provider HTTP
            # failures are run-level failures. Never convert them into an
            # empty-but-successful extraction.
            raise
        except Exception as e:
            # Check for Rate Limit errors (429) and abort if found
            error_msg = str(e).lower()
            if "429" in error_msg or "rate limit" in error_msg or "too many requests" in error_msg:
                print(f"\n      Rate limit detected (429). Aborting retry sequence.")
                raise e  # Re-raise to abort execution
                
            print(f"      → ERROR calling LLM: {e}")
            break
        
        # Parse response
        try:
            text = parse_fn(response)
            
            # Use parser for extraction output
            from response_parser import parse_extraction_response
            status, entries, early_rejection_reason = parse_extraction_response(text)
            
        except Exception as e:
            print(f"      → ERROR parsing response: {e}")
            break
        
        # Normalize
        try:
            entries = normalize_fn(entries, schema_fields, filename)
            
            # Prune empty rows
            from normalizer import prune_empty_rows
            entries = prune_empty_rows(entries, schema_fields)
        except Exception as e:
            print(f"      → ERROR normalizing: {e}")
            break
        
        print(f"      → Extracted {len(entries)} entries")

        if len(entries) == 0 and retry_for_cached_empty_list and attempt < max_retries:
            consecutive_empty += 1
            consecutive_failures += 1
            print(f"      → Empty result from cached response, retrying with cache bypass...")
            user_prompt = (
                initial_prompt
                + "\n\nNote: Your previous response produced 0 entries. "
                + "You MUST extract at least one complete row if any relevant data exists. "
                + "Do not return empty arrays. Return ONLY valid JSON." 
            )
            continue
        
        if (not validation_config_path) and max_retries > 0 and attempt < max_retries:
            if len(entries) == 0:
                consecutive_empty += 1
                consecutive_failures += 1
                user_prompt = (
                    initial_prompt
                    + "\n\nNote: Your previous response produced 0 entries. "
                    + "You MUST extract at least one complete row if any relevant data exists. "
                    + "Do not return empty arrays. Return ONLY valid JSON." 
                )
                continue
            # No validation configured, return as accepted
            return ExtractionResult(entries=entries, status="accepted")
        
        # Validate if config provided and retries enabled
        if validation_config_path and max_retries > 0 and attempt < max_retries:
            temp_df = pd.DataFrame(entries) if entries else pd.DataFrame()
            config = load_validation_config(validation_config_path)
            engine = RuleEngine(config)
            temp_report = engine.validate(temp_df)
            
            pass_rate = temp_report.summary.get('overall_pass_rate', 0)
            
            # Track best result
            if pass_rate > best_pass_rate:
                best_pass_rate = pass_rate
                best_entries = entries
            
            if pass_rate >= 0.90:  # 90% threshold
                print(f"      → ✓ Validation PASSED ({pass_rate:.1%})")
                return ExtractionResult(
                    entries=entries,
                    status="accepted",
                    validation_pass_rate=pass_rate
                )
            else:
                consecutive_failures += 1
                print(f"      → ✗ Validation FAILED ({pass_rate:.1%}) - Failure #{consecutive_failures}")
                
                # Build validation summary (NOT rejection - data will be kept)
                failed_rules = [r for r in temp_report.all_results if not r.passed]
                last_validation_summary = "\n".join([
                    f"- {r.rule_id}: {r.message}" for r in failed_rules[:10]
                ])
                
                # Generate feedback for retry
                feedback = generate_validation_feedback(temp_report, entries, failed_rules)
                user_prompt = build_retry_prompt(initial_prompt, feedback, attempt + 1, max_retries)
        else:
            # No validation or last attempt
            break
    
    # Determine final status based on what happened
    final_entries = best_entries if best_entries else entries
    
    if len(final_entries) == 0:
        # No data extracted after all attempts - but NOT a rejection (LLM didn't reject)
        # This is an extraction failure, not a paper rejection
        quality_flags.append("EXTRACTION_EMPTY")
        return ExtractionResult(
            entries=[],
            status="partial",
            validation_summary="Extraction produced no data after all attempts",
            quality_flags=quality_flags
        )
    
    # Data was extracted but validation failed
    if consecutive_failures > 0 and last_validation_summary:
        quality_flags.append("VALIDATION_INCOMPLETE")
        print(f"      → Using best attempt (pass rate: {best_pass_rate:.1%})")
        return ExtractionResult(
            entries=final_entries,
            status="partial",
            validation_summary=last_validation_summary,
            validation_pass_rate=best_pass_rate,
            quality_flags=quality_flags
        )
    
    # Clean extraction (no validation or validation passed)
    return ExtractionResult(entries=final_entries, status="accepted")

