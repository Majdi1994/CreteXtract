"""
Minimal Modular Extraction Script

Extract structured data from PDF sources using GPT-5 with caching.
Validation runs automatically as a post-processing step if --validation-config is provided.

Usage:
    python extract.py --pdfs ./pdf_folder --excel ./schema.xlsx --output-dir ./output
    python extract.py --pdfs ./pdf_folder --excel ./schema.xlsx --validation-config validation/configs/nt_build_492.json
    python extract.py --pdfs ./pdf_folder --excel ./schema.xlsx --instructions ./prompt.txt
    python extract.py --cache-stats   # Show cache statistics
    python extract.py --clear-cache   # Clear all caches

Arguments:
    --pdfs                Folder containing PDF files to process
    --excel               Excel file for schema inference (headers = field names)
    --output-dir          Output directory for results (default: output)
    --instructions        Extraction instructions text or path to .txt file
    --validation-config   Path to validation config JSON. If provided, validation runs automatically after extraction.
    --no-cache            Disable caching (force fresh API calls)
    --cache-stats         Show cache statistics and exit
    --clear-cache         Clear all cached data and exit
"""
import api_logger
api_logger.init_logger()

import argparse
import json
import os
import sys
from datetime import datetime

def tlog(message: str) -> None:
    """Print message with timestamp in [dd/mm/yyyy -- hh:mm:ss] format."""
    timestamp = datetime.now().strftime("[%d/%m/%Y -- %H:%M:%S]")
    print(f"{timestamp} {message}", flush=True)

from schema_inference import infer_schema_from_excel
from pdf_converter import convert_pdf_to_text
from prompt_builder import (
    synthesize_extraction_prompt,
    synthesize_constrained_extraction_prompt,
    record_evidence_windowing_audit,
    SYSTEM_PROMPT,
    CONSTRAINED_SYSTEM_PROMPT,
)
from llm_client import (
    call_openai,
    call_gemini_document_api,
    get_provider_for_model,
    get_default_model_for_provider,
    preflight_llm,
    LLMAPIError,
)
from row_counter import RowCountingConfig, run_row_counting_phase, save_row_counting_result, chunk_row_descriptions, get_chunk_size_for_row_count, make_fixed_row_count_result
from response_parser import parse_llm_response, parse_json_from_text
from normalizer import normalize_entries, prune_empty_rows
from cache_utils import get_cache_stats, clear_cache, set_cache_user, set_cache_flags
from csv_utils import ensure_output_dirs, write_csv_entries
from output_serialization import write_records_json
from row_integrity import (
    parse_integrity_policy,
    parse_schema_role_directives,
    resolve_input_fields,
    resolve_target_fields,
    scan_rows,
    write_integrity_artifacts,
)
from observation_manifest import (
    run_observation_manifest_phase,
    resolve_observation_plan,
    resolve_extraction_mode,
    manifest_incomplete_quality_flag,
    reconstruction_is_authorized,
    resolve_manifest_failure_policy,
)
from cardinality_recovery import reconcile_manifest_rows, write_cardinality_artifacts
from evidence_graph import build_evidence_graph, write_evidence_graph
from durability_expert import DurabilityExpert, write_expert_report
from figure_value_recovery import recover_figure_only_targets_batched
from profile_reconstruction import parse_reconstruction_method, reconstruct_profile_targets
from evidence_router import (
    build_evidence_routing_plan,
    enforce_primary_route_boundaries,
    select_routed_observations,
    write_evidence_routing_artifacts,
)

# Provider/model overrides for the two-call flow
ROWCOUNT_PROVIDER = os.environ.get("ROWCOUNT_PROVIDER", "gemini")
ROWCOUNT_MODEL = os.environ.get("ROWCOUNT_MODEL")
EXTRACT_PROVIDER = os.environ.get("EXTRACT_PROVIDER", os.environ.get("LLM_PROVIDER", "gemini"))
EXTRACT_MODEL = os.environ.get("EXTRACT_MODEL")


def _make_llm_call(provider: str, model_override: str = None):
    def _call(system_prompt: str, user_prompt: str, use_cache: bool = True, cache_write_only: bool = False, **kwargs):
        return call_openai(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            use_cache=use_cache,
            cache_write_only=cache_write_only,
            provider=provider,
            model_override=model_override,
            **kwargs
        )
    return _call


def _make_fallback_llm_call():
    """Create fallback LLM call function if truncation fallback is enabled."""
    if not ENABLE_TRUNCATION_FALLBACK_ENV:
        return None
    
    fallback_model = TRUNCATION_FALLBACK_MODEL_ENV
    fallback_provider = get_provider_for_model(fallback_model)
    
    if not fallback_provider:
        print(f"      → WARNING: Unknown fallback model '{fallback_model}', truncation fallback disabled")
        return None
    
    print(f"      → Truncation fallback enabled: {fallback_model} ({fallback_provider})")
    return _make_llm_call(fallback_provider, fallback_model)


def _attach_observation_manifest(
    row_count_result,
    content: str,
    instructions: str,
    schema_fields: list,
    target_fields: list,
    use_cache: bool,
    enforce_expected_count: bool = False,
):
    """Attach an evidence-grounded manifest to fixed-count benchmark runs."""
    if not row_count_result or row_count_result.status != "accepted":
        return row_count_result
    manifest = run_observation_manifest_phase(
        pdf_text=content,
        instructions=instructions,
        expected_count=row_count_result.winner_count,
        row_definition=row_count_result.winner_logic,
        llm_call_fn=_make_llm_call(ROWCOUNT_PROVIDER, ROWCOUNT_MODEL),
        schema_fields=schema_fields,
        target_fields=target_fields,
        use_cache=use_cache,
        max_retries=OBSERVATION_MANIFEST_RETRIES_ENV,
        enforce_expected_count=enforce_expected_count,
        row_count_reasoning=row_count_result.judge_reasoning,
    )
    row_count_result.row_descriptions = [item.to_dict() for item in manifest.observations]
    row_count_result.manifest_status = manifest.status
    row_count_result.manifest_count = manifest.manifest_count
    row_count_result.manifest_issues = list(manifest.issues)
    row_count_result.manifest_grounded_count = manifest.grounded_count
    row_count_result.manifest_coverage_complete = manifest.coverage_complete
    row_count_result.manifest_source_chars = manifest.source_chars
    row_count_result.manifest_chars_analyzed = manifest.chars_analyzed
    row_count_result.manifest_response_truncated = manifest.response_truncated
    row_count_result.manifest_raw_observation_count = manifest.raw_observation_count
    row_count_result.manifest_identity_aliases_collapsed = manifest.identity_aliases_collapsed
    row_count_result.manifest_scope_excluded_count = manifest.scope_excluded_count
    row_count_result.manifest_scope_unresolved_count = manifest.scope_unresolved_count
    row_count_result.manifest_target_excluded_count = manifest.target_excluded_count
    row_count_result.manifest_excluded_observations = list(manifest.excluded_observations)
    row_count_result.raw_manifest_response_text = manifest.raw_response_text
    row_count_result.raw_manifest_parsed_json = manifest.raw_parsed_json
    row_count_result.manifest_generation_mode = "separate_manifest"
    return row_count_result


def _enrich_manifest_metadata(rows: list, observation_specs: list) -> list:
    """Attach derived evidence metadata without modifying locked schema cells."""
    specs_by_id = {str(spec.get("id") or "").strip(): spec for spec in observation_specs}
    enriched = []
    for original in rows:
        row = dict(original)
        observation_id = str(row.get("__observation_id") or "").strip()
        spec = specs_by_id.get(observation_id)
        if spec:
            evidence = spec.get("evidence") or []
            row["__evidence_ids"] = [
                str(item.get("label") or item.get("locator") or "").strip()
                for item in evidence
                if isinstance(item, dict) and str(item.get("label") or item.get("locator") or "").strip()
            ]
            evidence_kinds = {
                str(item.get("kind") or "").strip().casefold()
                for item in evidence
                if isinstance(item, dict)
            }
            if "table" in evidence_kinds:
                row["__provenance_class"] = "direct_table"
            elif "text" in evidence_kinds:
                row["__provenance_class"] = "direct_text"
            elif "supplement" in evidence_kinds:
                row["__provenance_class"] = "external_supplement"
            elif "figure" in evidence_kinds:
                row["__provenance_class"] = "figure_reported"
            else:
                row["__provenance_class"] = "unresolved"
        enriched.append(row)
    return enriched


# Initialize cache user from environment (set by server for sandboxing)
_cache_user_id = os.environ.get("CACHE_USER_ID")
if _cache_user_id:
    set_cache_user(_cache_user_id)


CONSTRAINED_ROWCOUNT_RETRIES = int(os.environ.get("CONSTRAINED_ROWCOUNT_RETRIES", "0"))
# Chunking config from environment (can be overridden by CLI args)
ENABLE_CHUNKED_EXTRACTION_ENV = os.environ.get("ENABLE_CHUNKED_EXTRACTION", "1").strip().lower() in {"1", "true", "yes"}
EXTRACTION_CHUNK_SIZE_ENV = int(os.environ.get("EXTRACTION_CHUNK_SIZE", "0"))
# Truncation fallback config from environment
ENABLE_TRUNCATION_FALLBACK_ENV = os.environ.get("ENABLE_TRUNCATION_FALLBACK", "0").strip().lower() in {"1", "true", "yes"}
TRUNCATION_FALLBACK_MODEL_ENV = os.environ.get("TRUNCATION_FALLBACK_MODEL", "gemini-2.5-flash")
ENABLE_OBSERVATION_MANIFEST_ENV = os.environ.get("ENABLE_OBSERVATION_MANIFEST", "1").strip().lower() in {"1", "true", "yes"}
OBSERVATION_MANIFEST_RETRIES_ENV = int(os.environ.get("OBSERVATION_MANIFEST_RETRIES", "1"))
CARDINALITY_RECOVERY_RETRIES_ENV = int(os.environ.get("CARDINALITY_RECOVERY_RETRIES", "1"))
MANIFEST_FAILURE_POLICY_ENV = os.environ.get("MANIFEST_FAILURE_POLICY", "review").strip().lower()
if MANIFEST_FAILURE_POLICY_ENV not in {"review", "fail"}:
    MANIFEST_FAILURE_POLICY_ENV = "review"
ENABLE_EVIDENCE_GRAPH_ENV = os.environ.get("ENABLE_EVIDENCE_GRAPH", "1").strip().lower() in {"1", "true", "yes"}
ENABLE_DURABILITY_EXPERT_ENV = os.environ.get("ENABLE_DURABILITY_EXPERT", "1").strip().lower() in {"1", "true", "yes"}
ENABLE_FIGURE_VALUE_RECOVERY_ENV = os.environ.get("ENABLE_FIGURE_VALUE_RECOVERY", "1").strip().lower() in {"1", "true", "yes"}
FIGURE_RECOVERY_BATCH_SIZE_ENV = max(1, int(os.environ.get("FIGURE_RECOVERY_BATCH_SIZE", "50")))
ALLOW_GROUNDED_MANIFEST_COUNT_REVISION_ENV = os.environ.get(
    "ALLOW_GROUNDED_MANIFEST_COUNT_REVISION", "0"
).strip().lower() in {"1", "true", "yes"}
DURABILITY_EXPERT_PROFILE_ENV = os.environ.get("DURABILITY_EXPERT_PROFILE", "").strip()
# The v2 router is opt-in until shadow/canary equivalence gates pass.  With the
# flag off, the legacy manifest-status candidate selection below is preserved.
EVIDENCE_ROUTER_V2_ENV = os.environ.get("EVIDENCE_ROUTER_V2", "0").strip().lower() in {"1", "true", "yes"}
EVIDENCE_ROUTER_V2_ENFORCE_ENV = os.environ.get("EVIDENCE_ROUTER_V2_ENFORCE", "0").strip().lower() in {"1", "true", "yes"}
SOURCE_REPORTED_FAST_PATH_ENV = os.environ.get("SOURCE_REPORTED_FAST_PATH", "1").strip().lower() in {"1", "true", "yes"}
SOURCE_REPORTED_FAST_PATH_LIMIT_ENV = int(os.environ.get("SOURCE_REPORTED_FAST_PATH_LIMIT", "30"))


def _source_reported_fast_path_enabled(instructions: str) -> bool:
    """Use one verified count/manifest call under enforced router control."""
    mode = resolve_extraction_mode(instructions)["mode"]
    return bool(
        SOURCE_REPORTED_FAST_PATH_ENV
        and EVIDENCE_ROUTER_V2_ENV
        and EVIDENCE_ROUTER_V2_ENFORCE_ENV
        and mode in {"source_reported", "evidence_routed"}
    )


def _load_durability_expert_profile() -> dict:
    """Load an optional versioned review profile without assuming a domain."""
    if not DURABILITY_EXPERT_PROFILE_ENV:
        return {}
    try:
        with open(DURABILITY_EXPERT_PROFILE_ENV, "r", encoding="utf-8") as handle:
            profile = json.load(handle)
        if not isinstance(profile, dict):
            raise ValueError("review profile must be a JSON object")
        return profile
    except Exception as exc:
        print(f"      → WARNING: Durability Expert profile could not be loaded: {exc}")
        return {
            "name": "invalid-profile-fallback",
            "version": None,
            "load_error": str(exc),
        }


def show_cache_stats():
    """Display cache statistics."""
    stats = get_cache_stats()
    print("\n=== Cache Statistics ===")
    total_count = 0
    total_size = 0
    for name, data in stats.items():
        print(f"  {name:8}: {data['count']:4} files, {data['size_mb']:.2f} MB")
        total_count += data['count']
        total_size += data['size_mb']
    print(f"  {'TOTAL':8}: {total_count:4} files, {total_size:.2f} MB")
    print()


def do_clear_cache():
    """Clear all caches."""
    print("\n=== Clearing Caches ===")
    for subdir in ["surya", "gpt", "schema"]:
        count = clear_cache(subdir)
        print(f"  {subdir}: {count} files deleted")
    print("Done!")


def run_validation_postprocess(
    all_entries: list,
    validation_config_path: str,
    output_dir: str,
    schema_fields: list,
    pdfs_dir: str = None,
    run_id: str = None,
    input_fields: list = None,
    target_fields: list = None,
    remove_exact_duplicates: bool = False,
):
    """Run validation post-processing on extracted data.
    
    Single source of truth for validation logic, used by both:
    - Normal extraction flow (after extraction completes)
    - Validation-only mode (--validation-only flag)
    
    If validation_config_path is None or doesn't exist, skips rule-based validation
    but still runs enhanced validation (source grounding, AI report, etc.)
    
    Returns True if validation succeeded, False otherwise.
    """
    if not all_entries:
        tlog(f"[VALIDATION] Skipping validation (no data to validate)")
        return False
    
    import pandas as pd
    df = pd.DataFrame(all_entries)
    report = None
    
    # Run rule-based validation if config exists
    if validation_config_path and os.path.isfile(validation_config_path):
        try:
            from validation import load_validation_config, merge_validation_flags, create_composite_flags
            from validation.rule_engine import RuleEngine
            from validation.validation_utils import format_summary
            
            config = load_validation_config(validation_config_path)
            tlog(f"✓ Loaded '{config.name}' ({len(config.rules)} rules)")
            
            engine = RuleEngine(config)
            report = engine.validate(df)
            tlog(f"✓ Rule-based validation complete")
            
            validation_dir = os.path.join(output_dir, "validation")
            os.makedirs(validation_dir, exist_ok=True)
            
            with open(os.path.join(validation_dir, 'validation_report.json'), 'w', encoding='utf-8') as f:
                json.dump(report.to_dict(), f, indent=2)
            
            if report.row_results:
                pd.DataFrame(report.row_results).to_csv(os.path.join(validation_dir, 'row_flags.csv'), index=False)
            if report.paper_results:
                pd.DataFrame(report.paper_results).to_csv(os.path.join(validation_dir, 'paper_metrics.csv'), index=False)
            with open(os.path.join(validation_dir, 'validation_summary.txt'), 'w', encoding='utf-8') as f:
                f.write(format_summary(report))
            
            df_validated = merge_validation_flags(df, report)
            df_validated = create_composite_flags(df_validated, config)
            accepted_df = df_validated[df_validated.get('row_accept_candidate', True)]

            # Run a second deterministic integrity scan after validation.  This
            # catches duplicates introduced by extraction retries or validation
            # correction while preserving same-input rows with different target
            # values for explicit scientific review.
            accepted_integrity = scan_rows(
                accepted_df.to_dict('records'),
                schema_fields,
                input_fields=input_fields,
                target_fields=target_fields,
                require_complete_targets=True,
                remove_exact_duplicates=remove_exact_duplicates,
            )
            accepted_df = pd.DataFrame(
                accepted_integrity.rows,
                columns=accepted_df.columns,
            )
            write_integrity_artifacts(
                accepted_integrity,
                validation_dir,
                stem="validated_row_integrity",
            )
            
            clean_json = os.path.join(output_dir, "validated_data.json")
            clean_csv = os.path.join(output_dir, "validated_data.csv")
            write_records_json(accepted_df, clean_json)
            write_csv_entries(clean_csv, accepted_df.to_dict('records'), schema_fields, mode='w')
            
            tlog(f"Validation Results:")
            tlog(f"  Pass Rate: {report.summary.get('overall_pass_rate', 0):.1%}")
            tlog(f"  Accepted: {len(accepted_df)}/{len(df)} rows")
            tlog(f"  Outputs: {validation_dir}/")
            tlog(f"  Clean Data: {clean_json}")
            
        except Exception as e:
            print(f"WARNING: Rule-based validation failed: {e}", file=sys.stderr)
            import traceback
            traceback.print_exc()
    else:
        tlog(f"[VALIDATION] No validation config - skipping rule-based validation")
    
    # Always run enhanced validation (source grounding, row count, column metrics, AI report)
    try:
        from validation.enhanced_validation import run_enhanced_validation
        
        effective_run_id = run_id or os.path.basename(output_dir)
        
        tlog(f"[ENHANCED VALIDATION] Running additional validation phases...")
        enhanced_report = run_enhanced_validation(
            run_id=effective_run_id,
            output_dir=output_dir,
            pdfs_dir=pdfs_dir,
            schema_fields=schema_fields,
            extracted_data=all_entries,
            validation_report=report,
            verbose=True
        )
        tlog(f"✓ Enhanced validation complete (AI Score: {enhanced_report.ai_quality_score}/100)")
    except Exception as enhanced_err:
        print(f"WARNING: Enhanced validation failed: {enhanced_err}", file=sys.stderr)
        import traceback
        traceback.print_exc()
    
    return True


def main():
    parser = argparse.ArgumentParser(
        description="Extract structured data from PDF sources using GPT-5"
    )
    parser.add_argument(
        "--pdfs",
        help="Folder containing PDF files to process"
    )
    parser.add_argument(
        "--excel",
        help="Excel file for schema inference (headers = field names)"
    )
    parser.add_argument(
        "--output-dir", default="output",
        help="Output directory (default: output)"
    )
    parser.add_argument(
        "--instructions", default="",
        help="Extraction instructions text or path to .txt file"
    )
    parser.add_argument(
        "--no-cache", action="store_true",
        help="Disable caching (force fresh API calls, no read or write)"
    )
    parser.add_argument(
        "--no-cache-read", action="store_true",
        help="Disable cache reads but still write to cache (fresh calls, cached for future)"
    )
    # Granular cache control per API class (read/write flags)
    parser.add_argument(
        "--cache-surya-read", type=lambda x: x.lower() == 'true', default=True,
        help="Enable reading from Surya (PDF conversion) cache (default: true)"
    )
    parser.add_argument(
        "--cache-surya-write", type=lambda x: x.lower() == 'true', default=True,
        help="Enable writing to Surya (PDF conversion) cache (default: true)"
    )
    parser.add_argument(
        "--cache-llm-read", type=lambda x: x.lower() == 'true', default=True,
        help="Enable reading from LLM (extraction) cache (default: true)"
    )
    parser.add_argument(
        "--cache-llm-write", type=lambda x: x.lower() == 'true', default=True,
        help="Enable writing to LLM (extraction) cache (default: true)"
    )
    parser.add_argument(
        "--cache-schema-read", type=lambda x: x.lower() == 'true', default=True,
        help="Enable reading from schema inference cache (default: true)"
    )
    parser.add_argument(
        "--cache-schema-write", type=lambda x: x.lower() == 'true', default=True,
        help="Enable writing to schema inference cache (default: true)"
    )
    parser.add_argument(
        "--cache-validation-read", type=lambda x: x.lower() == 'true', default=True,
        help="Enable reading from validation config cache (default: true)"
    )
    parser.add_argument(
        "--cache-validation-write", type=lambda x: x.lower() == 'true', default=True,
        help="Enable writing to validation config cache (default: true)"
    )
    parser.add_argument(
        "--validation-config",
        help="Path to validation config JSON. If provided, validation runs automatically after extraction."
    )
    parser.add_argument(
        "--validation-text",
        help="Path to validation requirements text file. Auto-generates config and validates."
    )
    parser.add_argument(
        "--retries", type=int, default=0,
        help="Number of retry attempts if validation fails (default: 0)"
    )
    parser.add_argument(
        "--no-rejection-comment", action="store_true",
        help="Disable LLM rejection comment generation when validation fails (enabled by default)"
    )
    parser.add_argument(
        "--validation-only", action="store_true",
        help="Skip extraction, only run validation on existing global_data.json"
    )
    parser.add_argument(
        "--log-file-path",
        help="Path to log file for execution details (enables logging)"
    )
    parser.add_argument(
        "--cache-stats", action="store_true",
        help="Show cache statistics and exit"
    )
    parser.add_argument(
        "--clear-cache", action="store_true",
        help="Clear all cached data and exit"
    )
    parser.add_argument(
        "--enable-row-counting", action="store_true",
        help="Enable row counting pre-analysis phase to constrain extraction"
    )
    parser.add_argument(
        "--retry-for-cached-empty-list", type=lambda x: x.lower() == 'true', default=True,
        help="Retry extraction when cached LLM response returns empty list (default: true)"
    )
    parser.add_argument(
        "--source-filter",
        help="Comma-separated list of PDF filenames to process (filters which PDFs to extract)"
    )
    parser.add_argument(
        "--merge-output", action="store_true",
        help="Merge new extraction results with existing global_data.json (replaces rows by __source)"
    )
    parser.add_argument(
        "--execution-id",
        help="Execution ID for API call tracking (passed from server)"
    )
    parser.add_argument(
        "--enable-chunked-extraction", type=lambda x: x.lower() in ('true', '1', 'yes'), default=None,
        help="Enable chunked extraction for large row counts (default: from env ENABLE_CHUNKED_EXTRACTION)"
    )
    parser.add_argument(
        "--chunk-size", type=int, default=None,
        help="Rows per extraction chunk (0 = auto-calculate, default: from env EXTRACTION_CHUNK_SIZE)"
    )
    parser.add_argument(
        "--expected-row-counts-file",
        help="JSON file mapping source filename to expected row count (e.g. {\"94.pdf\": 24}). Overrides LLM row counting when provided. Can also be set via env EXPECTED_ROW_COUNTS_PATH."
    )
    args = parser.parse_args()

    tlog(f"[INFO] Retries configured: {args.retries}")

    # Setup logging if log file path provided
    log_file = None
    if args.log_file_path:
        import logging
        from datetime import datetime
        
        # Create log directory if needed
        log_dir = os.path.dirname(args.log_file_path)
        if log_dir:
            os.makedirs(log_dir, exist_ok=True)
        
        # Setup logging to both file and console
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s | %(levelname)s | %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S',
            handlers=[
                logging.FileHandler(args.log_file_path, encoding='utf-8', mode='w'),
                logging.StreamHandler(sys.stdout)
            ]
        )
        logger = logging.getLogger('CreteXtract')
        
        # Log header
        logger.info("=" * 80)
        logger.info("CreteXtract Execution Log")
        logger.info(f"Started: {datetime.now().isoformat()}")
        logger.info(f"Log file: {args.log_file_path}")
        logger.info("=" * 80)
        logger.info(f"Arguments: {vars(args)}")
        
        # Redirect print statements to logger
        class LoggerWriter:
            def __init__(self, logger, level):
                self.logger = logger
                self.level = level
                self.buffer = ''
            
            def write(self, message):
                if message and message.strip():
                    self.logger.log(self.level, message.strip())
            
            def flush(self):
                pass
        
        # Tee print to both console and log
        import io
        log_file = open(args.log_file_path, 'a', encoding='utf-8')
        
        class TeeOutput:
            def __init__(self, *files):
                self.files = files
            def write(self, data):
                for f in self.files:
                    f.write(data)
                    f.flush()
            def flush(self):
                for f in self.files:
                    f.flush()
        
        sys.stdout = TeeOutput(sys.__stdout__, log_file)
        sys.stderr = TeeOutput(sys.__stderr__, log_file)
        
        tlog(f"[LOG] Logging to: {args.log_file_path}")

    # Handle cache commands
    if args.cache_stats:
        show_cache_stats()
        if log_file:
            log_file.close()
        return
    
    if args.clear_cache:
        do_clear_cache()
        if log_file:
            log_file.close()
        return

    # Validate required inputs for extraction
    if not args.pdfs or not args.excel:
        parser.error("--pdfs and --excel are required for extraction")
    
    if not os.path.isdir(args.pdfs):
        print(f"ERROR: PDF folder not found: {args.pdfs}", file=sys.stderr)
        sys.exit(1)
    if not os.path.isfile(args.excel):
        print(f"ERROR: Excel file not found: {args.excel}", file=sys.stderr)
        sys.exit(1)

    use_cache = not args.no_cache
    cache_write_only = getattr(args, 'no_cache_read', False)
    if not use_cache:
        tlog(f"[INFO] Caching disabled - all API calls will be fresh, no cache writes")
    elif cache_write_only:
        tlog(f"[INFO] Cache write-only mode - fresh API calls, results will be cached")
    
    # Initialize granular cache flags
    # If --no-cache is set, disable all; if --no-cache-read is set, disable reads only
    if not use_cache:
        set_cache_flags(
            surya_read=False, surya_write=False,
            llm_read=False, llm_write=False,
            schema_read=False, schema_write=False,
            validation_read=False, validation_write=False
        )
    elif cache_write_only:
        set_cache_flags(
            surya_read=False, surya_write=True,
            llm_read=False, llm_write=True,
            schema_read=False, schema_write=True,
            validation_read=False, validation_write=True
        )
    else:
        # Use granular flags from command line
        set_cache_flags(
            surya_read=getattr(args, 'cache_surya_read', True),
            surya_write=getattr(args, 'cache_surya_write', True),
            llm_read=getattr(args, 'cache_llm_read', True),
            llm_write=getattr(args, 'cache_llm_write', True),
            schema_read=getattr(args, 'cache_schema_read', True),
            schema_write=getattr(args, 'cache_schema_write', True),
            validation_read=getattr(args, 'cache_validation_read', True),
            validation_write=getattr(args, 'cache_validation_write', True)
        )

    # Setup output directories
    ensure_output_dirs(args.output_dir)
    
    # Execution association for outward call capture (handled by api_logger via OUTWARD_CALLS_PATH)
    if args.execution_id:
        os.environ["EXECUTION_ID"] = args.execution_id

    global_csv_path = os.path.join(args.output_dir, "global_data.csv")
    global_json_path = os.path.join(args.output_dir, "global_data.json")

    # 1. Load instructions (needed for schema descriptions)
    instructions = args.instructions
    if instructions and os.path.isfile(instructions):
        tlog(f"      → Loading instructions from {instructions}")
        with open(instructions, "r", encoding="utf-8") as f:
            instructions = f.read()

    # Fail before schema enrichment or paid Datalab conversion when any model
    # that this run can actually call is unavailable. Extraction, row-count /
    # manifest, and optional truncation fallback may use different providers.
    if os.environ.get("SKIP_LLM_PREFLIGHT", "0").lower() not in ("1", "true", "yes"):
        preflight_targets = [
            (
                "extraction",
                EXTRACT_PROVIDER,
                EXTRACT_MODEL or get_default_model_for_provider(EXTRACT_PROVIDER),
            )
        ]
        if args.enable_row_counting:
            preflight_targets.append(
                (
                    "row-count/manifest",
                    ROWCOUNT_PROVIDER,
                    ROWCOUNT_MODEL or get_default_model_for_provider(ROWCOUNT_PROVIDER),
                )
            )
        if ENABLE_TRUNCATION_FALLBACK_ENV:
            fallback_provider = get_provider_for_model(TRUNCATION_FALLBACK_MODEL_ENV)
            if not fallback_provider:
                print(
                    f"FATAL: truncation fallback model is not provider-routable: "
                    f"{TRUNCATION_FALLBACK_MODEL_ENV}",
                    file=sys.stderr,
                )
                sys.exit(2)
            preflight_targets.append(
                ("truncation fallback", fallback_provider, TRUNCATION_FALLBACK_MODEL_ENV)
            )

        # Preserve order while avoiding duplicate paid test calls.
        unique_targets = []
        seen_targets = set()
        for role, provider, model in preflight_targets:
            key = (provider, model)
            if key in seen_targets:
                continue
            seen_targets.add(key)
            unique_targets.append((role, provider, model))

        try:
            for role, provider, model in unique_targets:
                tlog(f"[0/4] Verifying {role}: {provider} model access ({model})...")
                preflight_llm(provider, model)
            tlog(f"      → LLM preflight passed for {len(unique_targets)} distinct model route(s)")
        except Exception as e:
            print(f"FATAL: LLM preflight failed: {e}", file=sys.stderr)
            sys.exit(2)

    # 2. Infer schema from Excel FIRST (needed for validation config generation)
    tlog(f"[1/4] Loading schema from {args.excel}...")
    try:
        schema = infer_schema_from_excel(args.excel, instructions=instructions or "", use_cache=use_cache)
        schema_fields = [f["name"] for f in schema.get("fields", [])]
        prompt_roles = parse_schema_role_directives(
            instructions,
            schema_fields,
            field_aliases=schema.get("fieldMapping", {}),
        )
        target_fields = resolve_target_fields(schema_fields, prompt_roles["target_fields"])
        input_fields = resolve_input_fields(schema_fields, prompt_roles["input_fields"])
        if target_fields:
            input_fields = [field for field in input_fields if field not in target_fields]
        extraction_mode = resolve_extraction_mode(instructions)
        integrity_policy = parse_integrity_policy(instructions)
        manifest_failure_policy = resolve_manifest_failure_policy(
            instructions, default=MANIFEST_FAILURE_POLICY_ENV
        )
        if reconstruction_is_authorized(
            str(extraction_mode["mode"]), extraction_mode["reconstruction_method"]
        ):
            parse_reconstruction_method(extraction_mode["reconstruction_method"])
        preview = schema_fields[:5]
        suffix = "..." if len(schema_fields) > 5 else ""
        tlog(f"      → {len(schema_fields)} fields: {preview}{suffix}")
        if target_fields:
            tlog(f"      → Declared target fields: {target_fields}")
    except Exception as e:
        print(f"ERROR: Failed to load schema: {e}", file=sys.stderr)
        sys.exit(1)

    schema_mapping_path = os.path.join(args.output_dir, "schema_mapping.json")
    try:
        with open(schema_mapping_path, "w", encoding="utf-8") as f:
            json.dump(
                {
                    "title": schema.get("title"),
                    "canonicalized": bool(schema.get("canonicalized")),
                    "schemaVersion": schema.get("schemaVersion"),
                    "fieldMapping": schema.get("fieldMapping", {}),
                    "fields": schema_fields,
                    "fieldDefs": schema.get("fields", []),
                    "inputFields": input_fields,
                    "targetFields": target_fields,
                    "extractionMode": extraction_mode["mode"],
                    "reconstructionMethod": extraction_mode["reconstruction_method"],
                    "integrityPolicy": integrity_policy,
                    "manifestFailurePolicy": manifest_failure_policy,
                },
                f,
                ensure_ascii=False,
                indent=2,
            )
    except Exception as e:
        print(f"ERROR: Failed to write schema mapping: {e}", file=sys.stderr)
        sys.exit(1)
    
    # VALIDATION CONFIG GENERATION from --validation-text (after schema loaded)
    # Generate config with column names so LLM knows the available columns
    if args.validation_text:
        if not os.path.isfile(args.validation_text):
            print(f"ERROR: Validation text file not found: {args.validation_text}", file=sys.stderr)
            sys.exit(1)
        
        tlog(f"[0/5] Generating validation config from: {args.validation_text}")
        
        from generate_validation_config import generate_validation_config
        
        validation_config_path = os.path.join(args.output_dir, "validation_config.json")
        
        try:
            with open(args.validation_text, 'r', encoding='utf-8') as f:
                validation_description = f.read()
            
            # Pass schema column names to LLM for better rule generation
            config = generate_validation_config(
                validation_description, 
                validation_config_path,
                column_names=schema_fields,
                max_retries=3,
                use_cache=use_cache,
                cache_write_only=cache_write_only
            )
            
            if config:
                tlog(f"      → Generated {len(config.get('rules', []))} validation rules")
                tlog(f"      → Saved to: {validation_config_path}")
                args.validation_config = validation_config_path
            else:
                tlog(f"      → WARNING: Failed to generate validation config")
        except Exception as e:
            print(f"FATAL: Validation configuration generation failed: {e}", file=sys.stderr)
            sys.exit(2)

    # VALIDATION-ONLY MODE: Skip extraction, load existing data, jump to validation
    if getattr(args, 'validation_only', False):
        tlog(f"{'='*80}")
        tlog(f"VALIDATION-ONLY MODE: Skipping extraction, running validation on existing data")
        tlog(f"{'='*80}")
        
        if not os.path.isfile(global_json_path):
            print(f"ERROR: No extracted data found at {global_json_path}", file=sys.stderr)
            print(f"       Run extraction first before using --validation-only", file=sys.stderr)
            sys.exit(1)
        
        with open(global_json_path, 'r', encoding='utf-8') as f:
            all_entries = json.load(f)
        
        tlog(f"✓ Loaded {len(all_entries)} existing entries from {global_json_path}")
        
        # Check for existing validation config if no prompt provided
        existing_config_path = os.path.join(args.output_dir, "validation_config.json")
        if not args.validation_config and not args.validation_text:
            if os.path.isfile(existing_config_path):
                tlog(f"✓ Using existing validation config: {existing_config_path}")
                args.validation_config = existing_config_path
            else:
                tlog(f"INFO: No validation prompt or config - running enhanced validation only")
        
        # Run validation using shared function
        tlog(f"[VALIDATION] Running validation on {len(all_entries)} entries")
        tlog("="*80)
        run_validation_postprocess(all_entries, args.validation_config, args.output_dir, schema_fields,
                                   pdfs_dir=args.pdfs, run_id=os.path.basename(args.output_dir),
                                   input_fields=input_fields, target_fields=target_fields,
                                   remove_exact_duplicates=integrity_policy["remove_exact_duplicates"])
        tlog("="*80)
        
        show_cache_stats()
        tlog("Done! (validation-only mode)")
        
        if log_file:
            from datetime import datetime
            print(f"\n[LOG] Execution completed at {datetime.now().isoformat()}")
            log_file.close()
            sys.stdout = sys.__stdout__
            sys.stderr = sys.__stderr__
        
        return  # Exit early, skip normal extraction flow

    # Load existing data if merge mode is enabled
    existing_entries = []
    if args.merge_output and os.path.exists(global_json_path):
        try:
            with open(global_json_path, 'r', encoding='utf-8') as f:
                existing_entries = json.load(f)
            tlog(f"[MERGE] Loaded {len(existing_entries)} existing entries for merge")
        except Exception as e:
            tlog(f"[MERGE] Warning: Could not load existing data: {e}")
            existing_entries = []

    # Initialize global CSV with headers (overwrite if exists to start fresh run)
    with open(global_csv_path, 'w', newline='', encoding='utf-8') as f:
        import csv
        writer = csv.writer(f)
        writer.writerow(schema_fields + ["__source"])

    # 3. Find PDF files
    pdf_files = [f for f in os.listdir(args.pdfs) if f.lower().endswith(".pdf")]
    if not pdf_files:
        print(f"ERROR: No PDF files found in {args.pdfs}", file=sys.stderr)
        sys.exit(1)
    
    # Apply source filter if provided
    if args.source_filter:
        allowed_files = set(f.strip() for f in args.source_filter.split(",") if f.strip())
        original_count = len(pdf_files)
        pdf_files = [f for f in pdf_files if f in allowed_files]
        tlog(f"[FILTER] Filtered from {original_count} to {len(pdf_files)} PDFs based on --source-filter")
        if not pdf_files:
            print(f"ERROR: No PDF files match the source filter", file=sys.stderr)
            sys.exit(1)
    
    print(f"\n[2/4] Found {len(pdf_files)} PDF files to process")

    # Load optional expected row counts override (filename -> count)
    expected_row_counts = None
    counts_path = getattr(args, "expected_row_counts_file", None) or os.environ.get("EXPECTED_ROW_COUNTS_PATH")
    if counts_path and os.path.isfile(counts_path):
        try:
            with open(counts_path, "r", encoding="utf-8") as f:
                raw = json.load(f)
            # Support both "94.pdf" and "94" as keys; normalize to str keys and int values
            expected_row_counts = {}
            for k, v in raw.items():
                key = str(k).strip()
                try:
                    expected_row_counts[key] = int(v)
                except (TypeError, ValueError):
                    pass
            if expected_row_counts:
                tlog(f"[INFO] Loaded expected row counts for {len(expected_row_counts)} sources from {counts_path}")
        except Exception as e:
            tlog(f"[WARN] Could not load expected row counts file {counts_path}: {e}")

    # Progress tracking file path
    progress_json_path = os.path.join(args.output_dir, "progress.json")
    
    def update_progress(current, total, current_file, status="running", entries_so_far=0):
        """Write progress to JSON file for API consumption."""
        progress = {
            "processed": current,
            "total": total,
            "currentFile": current_file,
            "status": status,
            "entriesExtracted": entries_so_far,
            "percentComplete": round((current / total) * 100, 1) if total > 0 else 0,
            "updatedAt": datetime.now().isoformat()
        }
        with open(progress_json_path, "w", encoding="utf-8") as f:
            json.dump(progress, f, indent=2)
    
    # Initialize progress
    update_progress(0, len(pdf_files), "", "starting", 0)

    # 4. Process each PDF
    all_entries = []
    for i, filename in enumerate(pdf_files, 1):
        filepath = os.path.join(args.pdfs, filename)
        oracle_override_used = False
        print(f"\n[3/4] Processing ({i}/{len(pdf_files)}): {filename}")
        
        # Update progress at start of each PDF
        update_progress(i - 1, len(pdf_files), filename, "running", len(all_entries))

        # Convert PDF to text via Surya
        print("      → Converting PDF to text via Surya API...")
        try:
            content = convert_pdf_to_text(filepath, use_cache=use_cache)
            print(f"      → Got {len(content):,} characters")
        except Exception as e:
            print(f"      PDF to text conversion failed: {e}")
            update_progress(i - 1, len(pdf_files), filename, "failed", len(all_entries))
            sys.exit(1)

        if not content or len(content.strip()) < 100:
            print("      → WARNING: Very little content extracted, skipping")
            continue

        # ROW COUNTING PHASE (if enabled)
        row_count_result = None
        if args.enable_row_counting:
            # Fixed expected count override (skip LLM when ground truth is provided)
            fixed_count = None
            if expected_row_counts is not None:
                fixed_count = expected_row_counts.get(filename) or expected_row_counts.get(os.path.splitext(filename)[0])
            if fixed_count is not None:
                oracle_override_used = True
                row_count_result = make_fixed_row_count_result(fixed_count, source_id="fixed")
                print(f"      → Using fixed expected row count: {fixed_count} (override file)")
                if ENABLE_OBSERVATION_MANIFEST_ENV:
                    row_count_result = _attach_observation_manifest(
                        row_count_result,
                        content=content,
                        instructions=instructions,
                        schema_fields=schema_fields,
                        target_fields=target_fields,
                        use_cache=use_cache,
                        enforce_expected_count=True,
                    )
            else:
                row_counting_config = RowCountingConfig(
                    enabled=True,
                    provider=ROWCOUNT_PROVIDER,
                    model=ROWCOUNT_MODEL,
                    max_candidates=5,
                    manifest_enabled=ENABLE_OBSERVATION_MANIFEST_ENV,
                    manifest_retries=OBSERVATION_MANIFEST_RETRIES_ENV,
                    manifest_enforce_expected_count=False,
                    inline_manifest=_source_reported_fast_path_enabled(instructions),
                    inline_manifest_limit=SOURCE_REPORTED_FAST_PATH_LIMIT_ENV,
                )
                
                row_count_result = run_row_counting_phase(
                    pdf_text=content,
                    instructions=instructions,
                    llm_call_fn=_make_llm_call(ROWCOUNT_PROVIDER, ROWCOUNT_MODEL),
                    config=row_counting_config,
                    use_cache=use_cache,
                    schema_fields=schema_fields,
                    target_fields=target_fields,
                )
            
            if row_count_result:
                row_counting_output_path = os.path.join(
                    args.output_dir, "sources", 
                    f"{os.path.splitext(filename)[0]}_row_counting.json"
                )
                save_row_counting_result(row_count_result, row_counting_output_path)
                print(f"      → Row counting result saved: {row_counting_output_path}")

            if (
                manifest_failure_policy == "fail"
                and (
                    row_count_result is None
                    or row_count_result.status == "failed"
                )
            ):
                failure_reason = (
                    row_count_result.rejection_reason
                    if row_count_result is not None
                    else "ROW_COUNT_CONTROL_FAILURE: counter call or response parsing failed"
                )
                print(f"      → ✗ Source FAILED controlled row counting: {failure_reason}")
                source_metadata = {
                    "filename": filename,
                    "status": "cardinality_control_failed",
                    "row_count": 0,
                    "row_count_logic": None,
                    "row_count_reasoning": None,
                    "all_candidates": (
                        {
                            cid: {
                                "count": candidate.count,
                                "logic": candidate.logic,
                                "error": candidate.error,
                                "controls": candidate.controls,
                                "accounting": candidate.accounting,
                            }
                            for cid, candidate in row_count_result.all_candidates.items()
                        }
                        if row_count_result is not None
                        else {}
                    ),
                    "rejection_reason": failure_reason,
                    "validation_summary": None,
                    "quality_flags": ["ROW_COUNT_CONTROL_FAILURE"],
                    "extracted_rows": 0,
                    "row_count_mismatch": False,
                    "expected_row_count": None,
                    "policy": "fail closed; unconstrained extraction is prohibited",
                }
                metadata_path = os.path.join(
                    args.output_dir,
                    "sources",
                    f"{os.path.splitext(filename)[0]}_metadata.json",
                )
                with open(metadata_path, 'w', encoding='utf-8') as f:
                    json.dump(source_metadata, f, indent=2, ensure_ascii=False)
                update_progress(i, len(pdf_files), filename, "running", len(all_entries))
                continue

            if row_count_result and row_count_result.status == "rejected":
                rejection_reason = row_count_result.rejection_reason
                rejection_path = os.path.join(
                    args.output_dir, "sources", f"{os.path.splitext(filename)[0]}_rejection.txt"
                )
                with open(rejection_path, 'w', encoding='utf-8') as f:
                    f.write(f"REJECTION FOR: {filename}\n")
                    f.write("="*60 + "\n\n")
                    f.write("Status: REJECTED (row count gating)\n\n")
                    f.write(rejection_reason or "Rejected during row count gating")
                print(f"      → ✗ Source REJECTED by row count: {rejection_reason or 'no reason provided'}")

                source_metadata = {
                    "filename": filename,
                    "status": "rejected",
                    "row_count": None,
                    "row_count_logic": None,
                    "row_count_reasoning": None,
                    "all_candidates": None,
                    "rejection_reason": rejection_reason,
                    "validation_summary": None,
                    "quality_flags": [],
                    "extracted_rows": 0,
                    "row_count_mismatch": False,
                    "expected_row_count": None,
                }
                metadata_path = os.path.join(args.output_dir, "sources", f"{os.path.splitext(filename)[0]}_metadata.json")
                with open(metadata_path, 'w', encoding='utf-8') as f:
                    json.dump(source_metadata, f, indent=2, ensure_ascii=False)
                print(f"      → Source metadata saved: {metadata_path}")
                update_progress(i, len(pdf_files), filename, "running", len(all_entries))
                continue

        # Build prompt - use constrained version if row counting succeeded
        print("      → Calling LLM for extraction...")
        
        # Use retry_orchestrator for extraction with validation feedback
        from retry_orchestrator import extract_with_retries, ExtractionResult
        
        entries = []
        extraction_result = None  # Will hold ExtractionResult
        rejection_reason = None  # Row count rejection only
        validation_summary = None  # Quality issues (data kept but flagged)
        quality_flags = []
        row_count_mismatch = False
        expected_row_count = None
        source_cardinality_summaries = []
        source_windowing_audits = []
        observation_specs = []
        evidence_routing_summary = None
        manifest_ready = False
        counter_revised_by_manifest = False
        cardinality_revision_direction = "none"
        cardinality_revision_accounting = {}
        manifest_incomplete = False
        
        if row_count_result and row_count_result.winner_count > 0:
            total_rows = row_count_result.winner_count
            observation_plan = resolve_observation_plan(
                row_count_result,
                allow_grounded_count_revision=(
                    ALLOW_GROUNDED_MANIFEST_COUNT_REVISION_ENV
                    and not oracle_override_used
                ),
                allow_figure_recovery=ENABLE_FIGURE_VALUE_RECOVERY_ENV,
            )
            candidate_observation_specs = observation_plan["candidate_specs"]
            manifest_ready = observation_plan["manifest_ready"]
            observation_specs = observation_plan["controlled_specs"]
            planned_rows = observation_plan["planned_rows"]
            counter_revised_by_manifest = observation_plan["counter_revised"]
            cardinality_revision_direction = observation_plan.get("revision_direction", "none")
            cardinality_revision_accounting = observation_plan.get("revision_accounting", {})
            expected_row_count = planned_rows
            manifest_incomplete = bool(
                ENABLE_OBSERVATION_MANIFEST_ENV
                and row_count_result.manifest_status is not None
                and not manifest_ready
            )
            if counter_revised_by_manifest:
                quality_flags.append("ROW_COUNT_REVISED_BY_GROUNDED_MANIFEST")
                print(
                    "      [REVIEW] Full-source grounded manifest revised the preliminary "
                    f"row-count hypothesis from {total_rows} to {planned_rows}"
                )
            if (candidate_observation_specs or manifest_incomplete) and not manifest_ready:
                quality_flags.append(manifest_incomplete_quality_flag(
                    row_count_result.manifest_count,
                    total_rows,
                ))
                row_count_mismatch = True
                print(
                    "      [WARNING] Observation manifest is incomplete "
                    f"({row_count_result.manifest_count}/{total_rows}, status="
                    f"{row_count_result.manifest_status}); it will NOT shrink the extraction plan"
                )
                if manifest_failure_policy == "fail":
                    quality_flags.append("CARDINALITY_INCOMPLETE_FAIL_CLOSED")
                    blocked_metadata = {
                        "filename": filename,
                        "status": "cardinality_incomplete",
                        "quality_flags": quality_flags,
                        "expected_row_count": expected_row_count,
                        "preliminary_row_count": total_rows,
                        "manifest_status": row_count_result.manifest_status,
                        "manifest_count": row_count_result.manifest_count,
                        "manifest_grounded_count": row_count_result.manifest_grounded_count,
                        "manifest_coverage_complete": row_count_result.manifest_coverage_complete,
                        "manifest_issues": row_count_result.manifest_issues,
                        "extracted_rows": 0,
                        "policy": "fail closed; no clean extraction produced from an incomplete manifest",
                    }
                    blocked_path = os.path.join(
                        args.output_dir,
                        "sources",
                        f"{os.path.splitext(filename)[0]}_metadata.json",
                    )
                    with open(blocked_path, "w", encoding="utf-8") as handle:
                        json.dump(blocked_metadata, handle, indent=2, ensure_ascii=False)
                    update_progress(
                        i, len(pdf_files), filename, "cardinality_incomplete", len(all_entries)
                    )
                    continue
                quality_flags.append("MANIFEST_INCOMPLETE_COUNT_ONLY_FALLBACK")
            elif not candidate_observation_specs and ENABLE_OBSERVATION_MANIFEST_ENV:
                quality_flags.append("MANIFEST_UNAVAILABLE_COUNT_ONLY_FALLBACK")
            
            # Determine chunking settings (CLI args override env vars)
            enable_chunking = args.enable_chunked_extraction if args.enable_chunked_extraction is not None else ENABLE_CHUNKED_EXTRACTION_ENV
            chunk_size_override = args.chunk_size if args.chunk_size is not None else EXTRACTION_CHUNK_SIZE_ENV
            
            # Calculate chunk size (0 = auto-calculate)
            if chunk_size_override > 0:
                chunk_size = chunk_size_override
            else:
                chunk_size = get_chunk_size_for_row_count(total_rows, len(schema_fields))
            
            if enable_chunking and planned_rows > chunk_size:
                if observation_specs:
                    observation_batches = [
                        observation_specs[start:start + chunk_size]
                        for start in range(0, planned_rows, chunk_size)
                    ]
                    batch_sizes = [len(batch) for batch in observation_batches]
                else:
                    full_batches = planned_rows // chunk_size
                    remainder = planned_rows % chunk_size
                    batch_sizes = [chunk_size] * full_batches + ([remainder] if remainder else [])
                    observation_batches = [None] * len(batch_sizes)
                total_chunks = len(batch_sizes)
                print(f"      → Using CHUNKED extraction: {planned_rows} rows in {total_chunks} batches of ~{chunk_size}")
                
                for chunk_idx, chunk_row_count in enumerate(batch_sizes, 1):
                    chunk_specs = observation_batches[chunk_idx - 1]
                    chunk_entries = []
                    print(f"      → Extracting batch {chunk_idx}/{total_chunks} ({chunk_row_count} rows)...")

                    # Update progress while still processing this PDF so the API doesn't show 0 entries
                    update_progress(i - 1, len(pdf_files), filename, "running", len(all_entries) + len(entries))
                    
                    windowing_audit = {}
                    user_prompt = synthesize_constrained_extraction_prompt(
                        schema, instructions, content,
                        row_count=chunk_row_count,
                        row_descriptions=chunk_specs,
                        chunk_index=chunk_idx,
                        total_chunks=total_chunks,
                        windowing_audit=windowing_audit,
                    )
                    record_evidence_windowing_audit(
                        windowing_audit,
                        source_windowing_audits,
                        quality_flags,
                        stage=f"chunk_{chunk_idx}",
                    )
                    
                    last_count = None
                    for attempt in range(CONSTRAINED_ROWCOUNT_RETRIES + 1):
                        try:
                            attempt_prompt = user_prompt
                            if last_count is not None:
                                attempt_prompt = (
                                    attempt_prompt
                                    + "\n\nNote: Your previous response had "
                                    + str(last_count)
                                    + " rows, but you MUST return EXACTLY "
                                    + str(chunk_row_count)
                                    + " rows. Fix the output and return ONLY valid JSON."
                                )

                            chunk_result = extract_with_retries(
                                llm_call_fn=_make_llm_call(EXTRACT_PROVIDER, EXTRACT_MODEL),
                                parse_fn=parse_llm_response,
                                normalize_fn=normalize_entries,
                                validation_config_path=None,
                                max_retries=0,
                                initial_prompt=attempt_prompt,
                                system_prompt=CONSTRAINED_SYSTEM_PROMPT,
                                schema_fields=schema_fields,
                                filename=filename,
                                use_cache=use_cache,
                                cache_write_only=cache_write_only,
                                generate_rejection=False,
                                pdf_text=content,
                                retry_for_cached_empty_list=getattr(args, 'retry_for_cached_empty_list', True),
                                fallback_llm_call_fn=_make_fallback_llm_call()
                            )
                            chunk_entries = chunk_result.entries
                            if chunk_specs:
                                reconciliation = reconcile_manifest_rows(chunk_entries, chunk_specs)

                                # A targeted recovery call receives only missing
                                # observations. Every previously returned row is
                                # carried into the next reconciliation unchanged.
                                for recovery_attempt in range(CARDINALITY_RECOVERY_RETRIES_ENV):
                                    if not reconciliation.missing_observation_ids:
                                        break
                                    missing_set = set(reconciliation.missing_observation_ids)
                                    missing_specs = [
                                        spec for spec in chunk_specs
                                        if str(spec.get("id") or "").strip() in missing_set
                                    ]
                                    print(
                                        f"      → Batch {chunk_idx} recovery {recovery_attempt + 1}: "
                                        f"{len(missing_specs)} missing observations"
                                    )
                                    recovery_windowing_audit = {}
                                    recovery_prompt = synthesize_constrained_extraction_prompt(
                                        schema,
                                        instructions,
                                        content,
                                        row_count=len(missing_specs),
                                        row_descriptions=missing_specs,
                                        chunk_index=chunk_idx,
                                        total_chunks=total_chunks,
                                        windowing_audit=recovery_windowing_audit,
                                    )
                                    record_evidence_windowing_audit(
                                        recovery_windowing_audit,
                                        source_windowing_audits,
                                        quality_flags,
                                        stage=f"chunk_{chunk_idx}_recovery_{recovery_attempt + 1}",
                                    )
                                    recovery_result = extract_with_retries(
                                        llm_call_fn=_make_llm_call(EXTRACT_PROVIDER, EXTRACT_MODEL),
                                        parse_fn=parse_llm_response,
                                        normalize_fn=normalize_entries,
                                        validation_config_path=None,
                                        max_retries=0,
                                        initial_prompt=recovery_prompt,
                                        system_prompt=CONSTRAINED_SYSTEM_PROMPT,
                                        schema_fields=schema_fields,
                                        filename=filename,
                                        use_cache=use_cache,
                                        cache_write_only=cache_write_only,
                                        generate_rejection=False,
                                        pdf_text=content,
                                        retry_for_cached_empty_list=True,
                                        fallback_llm_call_fn=_make_fallback_llm_call(),
                                    )
                                    recovery_candidates = reconciliation.all_rows + recovery_result.entries
                                    reconciliation = reconcile_manifest_rows(recovery_candidates, chunk_specs)

                                chunk_entries = _enrich_manifest_metadata(
                                    reconciliation.rows,
                                    chunk_specs,
                                )
                                source_cardinality_summaries.append(reconciliation.summary)
                                write_cardinality_artifacts(
                                    reconciliation,
                                    os.path.join(args.output_dir, "sources"),
                                    stem=f"{os.path.splitext(filename)[0]}_chunk_{chunk_idx}",
                                )
                            last_count = len(chunk_entries)
                            cardinality_complete = (
                                reconciliation.summary["cardinality_complete"]
                                if chunk_specs else len(chunk_entries) == chunk_row_count
                            )
                            if cardinality_complete:
                                entries.extend(chunk_entries)
                                print(f"      → Batch {chunk_idx}: extracted {len(chunk_entries)} entries (total: {len(entries)})")

                                # Persist incremental progress per batch
                                update_progress(i - 1, len(pdf_files), filename, "running", len(all_entries) + len(entries))
                                break
                        except LLMAPIError:
                            raise
                        except Exception as e:
                            print(f"      → Batch {chunk_idx} attempt {attempt + 1} failed: {e}")
                            last_count = -1

                        if attempt == CONSTRAINED_ROWCOUNT_RETRIES:
                            print(
                                f"      [WARNING] Batch {chunk_idx} row count mismatch after retries: "
                                f"expected {chunk_row_count}, got {last_count} - accepting partial results"
                            )
                            # Accept partial results instead of failing
                            entries.extend(chunk_entries)
                            update_progress(i - 1, len(pdf_files), filename, "running", len(all_entries) + len(entries))
                            break

                row_count_mismatch = row_count_mismatch or len(entries) != expected_row_count
                if row_count_mismatch:
                    print(
                        f"      [WARNING] Chunked extraction total mismatch: "
                        f"expected {expected_row_count}, got {len(entries)} - continuing with extracted data"
                    )
            else:
                print(f"      → Using constrained extraction (target: {planned_rows} identified rows)")
                windowing_audit = {}
                user_prompt = synthesize_constrained_extraction_prompt(
                    schema, instructions, content,
                    row_count=planned_rows,
                    row_descriptions=observation_specs or None,
                    windowing_audit=windowing_audit,
                )
                record_evidence_windowing_audit(
                    windowing_audit,
                    source_windowing_audits,
                    quality_flags,
                    stage="primary",
                )
                try:
                    last_count = None
                    for attempt in range(CONSTRAINED_ROWCOUNT_RETRIES + 1):
                        attempt_prompt = user_prompt
                        if last_count is not None:
                            attempt_prompt = (
                                attempt_prompt
                                + "\n\nCRITICAL: Your previous response had "
                                    + str(last_count)
                                    + " rows, but you MUST return EXACTLY "
                                    + str(planned_rows)
                                    + " rows. Fix the output and return ONLY valid JSON."
                            )

                        extraction_result = extract_with_retries(
                            llm_call_fn=_make_llm_call(EXTRACT_PROVIDER, EXTRACT_MODEL),
                            parse_fn=parse_llm_response,
                            normalize_fn=normalize_entries,
                            validation_config_path=args.validation_config if args.retries > 0 else None,
                            max_retries=args.retries,
                            initial_prompt=attempt_prompt,
                            system_prompt=CONSTRAINED_SYSTEM_PROMPT,
                            schema_fields=schema_fields,
                            filename=filename,
                            use_cache=use_cache,
                            cache_write_only=cache_write_only,
                            generate_rejection=False,
                            pdf_text=content,
                            retry_for_cached_empty_list=getattr(args, 'retry_for_cached_empty_list', True),
                            fallback_llm_call_fn=_make_fallback_llm_call()
                        )
                        entries = extraction_result.entries
                        validation_summary = extraction_result.validation_summary
                        for flag in extraction_result.quality_flags:
                            if flag not in quality_flags:
                                quality_flags.append(flag)

                        if observation_specs:
                            reconciliation = reconcile_manifest_rows(entries, observation_specs)
                            for recovery_attempt in range(CARDINALITY_RECOVERY_RETRIES_ENV):
                                if not reconciliation.missing_observation_ids:
                                    break
                                missing_set = set(reconciliation.missing_observation_ids)
                                missing_specs = [
                                    spec for spec in observation_specs
                                    if str(spec.get("id") or "").strip() in missing_set
                                ]
                                print(
                                    f"      → Cardinality recovery {recovery_attempt + 1}: "
                                    f"{len(missing_specs)} missing observations"
                                )
                                recovery_windowing_audit = {}
                                recovery_prompt = synthesize_constrained_extraction_prompt(
                                    schema,
                                    instructions,
                                    content,
                                    row_count=len(missing_specs),
                                    row_descriptions=missing_specs,
                                    windowing_audit=recovery_windowing_audit,
                                )
                                record_evidence_windowing_audit(
                                    recovery_windowing_audit,
                                    source_windowing_audits,
                                    quality_flags,
                                    stage=f"primary_recovery_{recovery_attempt + 1}",
                                )
                                recovery_result = extract_with_retries(
                                    llm_call_fn=_make_llm_call(EXTRACT_PROVIDER, EXTRACT_MODEL),
                                    parse_fn=parse_llm_response,
                                    normalize_fn=normalize_entries,
                                    validation_config_path=None,
                                    max_retries=0,
                                    initial_prompt=recovery_prompt,
                                    system_prompt=CONSTRAINED_SYSTEM_PROMPT,
                                    schema_fields=schema_fields,
                                    filename=filename,
                                    use_cache=use_cache,
                                    cache_write_only=cache_write_only,
                                    generate_rejection=False,
                                    pdf_text=content,
                                    retry_for_cached_empty_list=True,
                                    fallback_llm_call_fn=_make_fallback_llm_call(),
                                )
                                recovery_candidates = reconciliation.all_rows + recovery_result.entries
                                reconciliation = reconcile_manifest_rows(recovery_candidates, observation_specs)

                            entries = _enrich_manifest_metadata(reconciliation.rows, observation_specs)
                            source_cardinality_summaries.append(reconciliation.summary)
                            write_cardinality_artifacts(
                                reconciliation,
                                os.path.join(args.output_dir, "sources"),
                                stem=f"{os.path.splitext(filename)[0]}_manifest",
                            )
                        
                        last_count = len(entries)
                        cardinality_complete = (
                            reconciliation.summary["cardinality_complete"]
                            if observation_specs else len(entries) == planned_rows
                        )
                        if cardinality_complete:
                            update_progress(i - 1, len(pdf_files), filename, "running", len(all_entries) + len(entries))
                            break
                        if attempt == CONSTRAINED_ROWCOUNT_RETRIES:
                            print(
                                f"      [WARNING] Row count mismatch after retries: "
                                f"expected {expected_row_count}, got {len(entries)} - continuing with extracted data"
                            )
                            row_count_mismatch = True
                            break
                    row_count_mismatch = row_count_mismatch or len(entries) != expected_row_count
                except LLMAPIError:
                    raise
                except Exception as e:
                    print(f"      → Extraction failed for this source: {e}")
                    print(f"      → Skipping {filename}, continuing with other sources...")
                    # Save error metadata for this source
                    error_metadata = {
                        "filename": filename,
                        "error": str(e),
                        "skipped": True,
                        "extracted_rows": 0
                    }
                    error_metadata_path = os.path.join(args.output_dir, "sources", f"{os.path.splitext(filename)[0]}_metadata.json")
                    with open(error_metadata_path, 'w', encoding='utf-8') as f:
                        json.dump(error_metadata, f, indent=2, ensure_ascii=False)
                    continue
        else:
            user_prompt = synthesize_extraction_prompt(schema, instructions, content)
            try:
                extraction_result = extract_with_retries(
                    llm_call_fn=_make_llm_call(EXTRACT_PROVIDER, EXTRACT_MODEL),
                    parse_fn=parse_llm_response,
                    normalize_fn=normalize_entries,
                    validation_config_path=args.validation_config if args.retries > 0 else None,
                    max_retries=args.retries,
                    initial_prompt=synthesize_extraction_prompt(schema, instructions, content),
                    system_prompt=SYSTEM_PROMPT,
                    schema_fields=schema_fields,
                    filename=filename,
                    use_cache=use_cache,
                    cache_write_only=cache_write_only,
                    generate_rejection=False,
                    pdf_text=content,
                    retry_for_cached_empty_list=getattr(args, 'retry_for_cached_empty_list', True),
                    fallback_llm_call_fn=_make_fallback_llm_call()
                )
                entries = extraction_result.entries
                validation_summary = extraction_result.validation_summary
                for flag in extraction_result.quality_flags:
                    if flag not in quality_flags:
                        quality_flags.append(flag)
            except LLMAPIError:
                raise
            except Exception as e:
                print(f"      → Extraction failed for this source: {e}")
                print(f"      → Skipping {filename}, continuing with other sources...")
                # Save error metadata for this source
                error_metadata = {
                    "filename": filename,
                    "error": str(e),
                    "skipped": True,
                    "extracted_rows": 0
                }
                error_metadata_path = os.path.join(args.output_dir, "sources", f"{os.path.splitext(filename)[0]}_metadata.json")
                with open(error_metadata_path, 'w', encoding='utf-8') as f:
                    json.dump(error_metadata, f, indent=2, ensure_ascii=False)
                continue
        
        # Add row count mismatch to quality flags if applicable
        if row_count_mismatch:
            quality_flags.append("ROW_COUNT_MISMATCH")
        if any(summary.get("review_rows", 0) for summary in source_cardinality_summaries):
            quality_flags.append("CARDINALITY_AMBIGUITY_REVIEW")
        if any(summary.get("missing_observation_ids", 0) for summary in source_cardinality_summaries):
            quality_flags.append("MANIFEST_OBSERVATIONS_MISSING")

        legacy_figure_candidates = [
            spec for spec in observation_specs
            if any(
                str(value).strip().casefold() == "figure_only"
                for value in (spec.get("target_availability") or {}).values()
            )
        ]
        legacy_reconstruction_candidates = [
            spec for spec in observation_specs
            if any(
                str(value).strip().casefold() == "derived"
                for value in (spec.get("target_availability") or {}).values()
            )
        ]
        routing_plan = None
        primary_route_boundary_audit = None
        if EVIDENCE_ROUTER_V2_ENV and observation_specs and target_fields:
            if EVIDENCE_ROUTER_V2_ENFORCE_ENV:
                entries, primary_route_boundary_audit = enforce_primary_route_boundaries(
                    rows=entries,
                    observation_specs=observation_specs,
                    target_fields=target_fields,
                    extraction_mode=extraction_mode["mode"],
                )
                if primary_route_boundary_audit["rejected_cell_count"]:
                    quality_flags.append("PRIMARY_ROUTE_BOUNDARY_REJECTED_TARGET")
            routing_plan = build_evidence_routing_plan(
                source_name=filename,
                source_text=content,
                observation_specs=observation_specs,
                rows=entries,
                target_fields=target_fields,
                extraction_mode=extraction_mode["mode"],
                phase="pre_recovery",
            )
            if primary_route_boundary_audit is not None:
                routing_plan["primary_route_boundary"] = primary_route_boundary_audit
            routed_figure_candidates = select_routed_observations(
                observation_specs,
                routing_plan,
                "direct_figure_observation_ids",
            )
            routed_reconstruction_candidates = select_routed_observations(
                observation_specs,
                routing_plan,
                "profile_reconstruction_observation_ids",
            )
            if EVIDENCE_ROUTER_V2_ENFORCE_ENV:
                figure_candidates = routed_figure_candidates
                reconstruction_candidates = routed_reconstruction_candidates
                router_mode = "enforce"
            else:
                # Shadow mode computes and records the new decisions while the
                # legacy stage selection remains the execution authority.
                figure_candidates = legacy_figure_candidates
                reconstruction_candidates = legacy_reconstruction_candidates
                router_mode = "shadow"
            source_stem = os.path.splitext(filename)[0]
            write_evidence_routing_artifacts(
                routing_plan,
                os.path.join(args.output_dir, "sources"),
                stem=f"{source_stem}_pre_recovery",
            )
            routing_summary = routing_plan["summary"]
            if EVIDENCE_ROUTER_V2_ENFORCE_ENV:
                if routing_summary["awaiting_supplementary_observations"]:
                    quality_flags.append("SUPPLEMENTARY_FILE_REQUIRED")
                if routing_summary["unresolved_observations"]:
                    quality_flags.append("EVIDENCE_ROUTE_UNRESOLVED")
            if routing_summary["figure_processing_skipped"]:
                skip_reason = routing_summary["figure_processing_skip_reason"]
                print(
                    f"      → Evidence router ({router_mode}): no missing target requires "
                    f"figure processing (reason: {skip_reason})"
                )
            else:
                print(
                    f"      → Evidence router ({router_mode}): "
                    f"{len(routed_figure_candidates)} direct-figure and "
                    f"{len(routed_reconstruction_candidates)} profile-reconstruction candidates"
                )
        else:
            # Backward-compatible path retained verbatim while the v2 router is
            # disabled or a controlled manifest/target declaration is absent.
            figure_candidates = legacy_figure_candidates
            reconstruction_candidates = legacy_reconstruction_candidates
        if reconstruction_is_authorized(
            str(extraction_mode["mode"]), extraction_mode["reconstruction_method"]
        ) and reconstruction_candidates:
            try:
                reconstruction_model = ROWCOUNT_MODEL or get_default_model_for_provider("gemini")

                def _reconstruction_document_call(**kwargs):
                    return call_gemini_document_api(
                        model=reconstruction_model,
                        timeout=int(os.environ.get("PROFILE_RECONSTRUCTION_TIMEOUT_SECONDS", "600")),
                        temperature=0,
                        **kwargs,
                    )

                entries, reconstruction_audit = reconstruct_profile_targets(
                    pdf_path=filepath,
                    rows=entries,
                    observations=reconstruction_candidates,
                    target_fields=target_fields,
                    reconstruction_method=extraction_mode["reconstruction_method"],
                    document_call_fn=_reconstruction_document_call,
                )
                reconstruction_audit_path = os.path.join(
                    args.output_dir,
                    "sources",
                    f"{os.path.splitext(filename)[0]}_profile_reconstruction.json",
                )
                with open(reconstruction_audit_path, "w", encoding="utf-8") as handle:
                    json.dump(reconstruction_audit, handle, indent=2, ensure_ascii=False)
                if reconstruction_audit["successful_profiles"]:
                    quality_flags.append("PROFILE_TARGETS_RECONSTRUCTED_REVIEW")
                if reconstruction_audit["successful_profiles"] < reconstruction_audit["candidate_observations"]:
                    quality_flags.append("PROFILE_RECONSTRUCTION_INCOMPLETE")
            except Exception as exc:
                quality_flags.append("PROFILE_RECONSTRUCTION_FAILED")
                print(f"      [REVIEW] Profile reconstruction failed: {exc}")

        if ENABLE_FIGURE_VALUE_RECOVERY_ENV and figure_candidates and target_fields:
            try:
                figure_model = ROWCOUNT_MODEL or get_default_model_for_provider("gemini")

                def _document_call(**kwargs):
                    return call_gemini_document_api(
                        model=figure_model,
                        timeout=int(os.environ.get("FIGURE_RECOVERY_TIMEOUT_SECONDS", "300")),
                        temperature=0,
                        **kwargs,
                    )

                entries, figure_audit = recover_figure_only_targets_batched(
                    pdf_path=filepath,
                    rows=entries,
                    observations=figure_candidates,
                    target_fields=target_fields,
                    document_call_fn=_document_call,
                    batch_size=FIGURE_RECOVERY_BATCH_SIZE_ENV,
                )
                figure_audit_path = os.path.join(
                    args.output_dir,
                    "sources",
                    f"{os.path.splitext(filename)[0]}_figure_value_recovery.json",
                )
                with open(figure_audit_path, "w", encoding="utf-8") as handle:
                    json.dump(figure_audit, handle, indent=2, ensure_ascii=False)
                if figure_audit["recovered_cells"]:
                    quality_flags.append("FIGURE_VALUES_RECOVERED_REVIEW")
                else:
                    quality_flags.append("FIGURE_VALUE_RECOVERY_UNRESOLVED")
            except Exception as exc:
                quality_flags.append("FIGURE_VALUE_RECOVERY_FAILED")
                print(f"      [REVIEW] Figure-value recovery failed: {exc}")

        if routing_plan is not None:
            final_routing_plan = build_evidence_routing_plan(
                source_name=filename,
                source_text=content,
                observation_specs=observation_specs,
                rows=entries,
                target_fields=target_fields,
                extraction_mode=extraction_mode["mode"],
                phase="post_recovery",
            )
            if primary_route_boundary_audit is not None:
                final_routing_plan["primary_route_boundary"] = primary_route_boundary_audit
            write_evidence_routing_artifacts(
                final_routing_plan,
                os.path.join(args.output_dir, "sources"),
                stem=os.path.splitext(filename)[0],
            )
            evidence_routing_summary = {
                "enabled": True,
                "mode": "enforce" if EVIDENCE_ROUTER_V2_ENFORCE_ENV else "shadow",
                "pre_recovery": routing_plan["summary"],
                "post_recovery": final_routing_plan["summary"],
                "supplementary_sources": final_routing_plan["supplementary_sources"],
            }

        # First integrity scan operates at source level before metadata and
        # warning files are written, so all corrective actions are traceable in
        # the same source record.
        source_integrity = scan_rows(
            entries,
            schema_fields,
            source_hint=filename,
            input_fields=input_fields,
            target_fields=target_fields,
            remove_exact_duplicates=integrity_policy["remove_exact_duplicates"],
        )
        entries = source_integrity.rows
        write_integrity_artifacts(
            source_integrity,
            os.path.join(args.output_dir, "sources"),
            stem=f"{os.path.splitext(filename)[0]}_row_integrity",
        )
        duplicates_detected = source_integrity.summary["exact_duplicates_detected"]
        duplicates_removed = source_integrity.summary["exact_duplicates_removed"]
        duplicates_preserved = source_integrity.summary[
            "exact_duplicates_preserved_for_review"
        ]
        repeated_input_groups = source_integrity.summary["repeated_input_groups_for_review"]
        missing_target_rows = source_integrity.summary.get("rows_missing_required_targets") or 0
        if duplicates_removed:
            quality_flags.append("EXACT_DUPLICATES_REMOVED")
            print(f"      → Removed {duplicates_removed} canonical exact duplicate rows")
        if duplicates_preserved:
            quality_flags.append("EXACT_DUPLICATES_PRESERVED_FOR_REVIEW")
            print(
                f"      → Preserved {duplicates_preserved} exact-looking rows for scientific review"
            )
        if repeated_input_groups:
            quality_flags.append("REPEATED_CANONICAL_INPUTS_REVIEW")
            print(
                f"      → Preserved {repeated_input_groups} same-input groups with different values for review"
            )
        if missing_target_rows:
            quality_flags.append("INCOMPLETE_TARGET_SET_REVIEW")
            print(
                f"      → Preserved {missing_target_rows} raw rows missing configured targets; validated output will quarantine them"
            )
        if expected_row_count is not None and len(entries) != expected_row_count:
            row_count_mismatch = True
            if "ROW_COUNT_MISMATCH" not in quality_flags:
                quality_flags.append("ROW_COUNT_MISMATCH")

        evidence_graph_summary = None
        if ENABLE_EVIDENCE_GRAPH_ENV and observation_specs:
            graph = build_evidence_graph(filename, observation_specs, entries)
            evidence_graph_path = os.path.join(
                args.output_dir,
                "sources",
                f"{os.path.splitext(filename)[0]}_evidence_graph.json",
            )
            write_evidence_graph(graph, evidence_graph_path)
            evidence_graph_summary = graph["summary"]

        expert_review_summary = None
        if ENABLE_DURABILITY_EXPERT_ENV and observation_specs:
            expert = DurabilityExpert(_load_durability_expert_profile())
            expert_report = expert.review(
                source_name=filename,
                rows=entries,
                observation_specs=observation_specs,
                target_fields=target_fields,
            )
            expert_report_path = os.path.join(
                args.output_dir,
                "sources",
                f"{os.path.splitext(filename)[0]}_durability_expert.json",
            )
            write_expert_report(expert_report, expert_report_path)
            expert_review_summary = expert_report["summary"]
            if expert_review_summary.get("review_required"):
                quality_flags.append("DURABILITY_EXPERT_REVIEW_REQUIRED")
        
        # Handle validation warnings (data kept but has quality issues)
        if validation_summary:
            warning_path = os.path.join(args.output_dir, "sources", f"{os.path.splitext(filename)[0]}_validation_warning.txt")
            with open(warning_path, 'w', encoding='utf-8') as f:
                f.write(f"VALIDATION WARNING FOR: {filename}\n")
                f.write("="*60 + "\n\n")
                f.write("Status: PARTIAL (data extracted but has quality issues)\n\n")
                f.write(f"Quality Flags: {', '.join(quality_flags) if quality_flags else 'None'}\n\n")
                f.write("Validation Issues:\n")
                f.write(validation_summary)
            print(f"      → ⚠ Validation warning saved")
        
        # Determine source status. Cardinality uncertainty is a first-class
        # state and must not be collapsed into a generic successful run.
        cardinality_incomplete = bool(
            manifest_incomplete
            or row_count_mismatch
            or any(
                not summary.get("cardinality_complete", False)
                for summary in source_cardinality_summaries
            )
        )
        if cardinality_incomplete:
            source_status = "cardinality_incomplete"
        elif len(entries) == 0:
            source_status = "empty"  # No data extracted (but not rejected)
        elif quality_flags:
            source_status = "partial"  # Data extracted but has issues
        else:
            source_status = "done"  # Clean extraction
        
        # Save source metadata with clear separation of rejection vs validation
        source_metadata = {
            "filename": filename,
            "status": source_status,
            "row_count": row_count_result.winner_count if row_count_result else None,
            "planned_row_count": expected_row_count,
            "row_count_revised_by_manifest": counter_revised_by_manifest,
            "row_count_revision_direction": cardinality_revision_direction,
            "row_count_revision_accounting": cardinality_revision_accounting,
            "row_count_logic": row_count_result.winner_logic if row_count_result else None,
            "row_count_reasoning": row_count_result.judge_reasoning if row_count_result else None,
            "all_candidates": {
                cid: {"count": c.count, "logic": c.logic}
                for cid, c in (row_count_result.all_candidates.items() if row_count_result else {})
            } if row_count_result else None,
            "rejection_reason": rejection_reason,
            "validation_summary": validation_summary,  # Quality issues (data kept)
            "quality_flags": quality_flags,
            "extracted_rows": len(entries),
            "row_count_mismatch": row_count_mismatch,
            "expected_row_count": expected_row_count,
            "cardinality_mode": (
                "oracle_override"
                if oracle_override_used
                else "blind_manifest"
                if observation_specs
                else "blind_count_only"
                if row_count_result
                else "unconstrained"
            ),
            "manifest_status": row_count_result.manifest_status if row_count_result else None,
            "manifest_count": row_count_result.manifest_count if row_count_result else None,
            "manifest_issues": row_count_result.manifest_issues if row_count_result else [],
            "manifest_grounded_count": row_count_result.manifest_grounded_count if row_count_result else None,
            "manifest_coverage_complete": row_count_result.manifest_coverage_complete if row_count_result else None,
            "manifest_source_chars": row_count_result.manifest_source_chars if row_count_result else None,
            "manifest_chars_analyzed": row_count_result.manifest_chars_analyzed if row_count_result else None,
            "manifest_response_truncated": row_count_result.manifest_response_truncated if row_count_result else None,
            "manifest_raw_observation_count": row_count_result.manifest_raw_observation_count if row_count_result else None,
            "manifest_identity_aliases_collapsed": row_count_result.manifest_identity_aliases_collapsed if row_count_result else None,
            "manifest_scope_excluded_count": row_count_result.manifest_scope_excluded_count if row_count_result else None,
            "manifest_scope_unresolved_count": row_count_result.manifest_scope_unresolved_count if row_count_result else None,
            "manifest_target_excluded_count": row_count_result.manifest_target_excluded_count if row_count_result else None,
            "candidate_rows_returned": sum(
                int(summary.get("raw_rows_preserved", 0))
                for summary in source_cardinality_summaries
            ),
            "identity_resolved_rows": sum(
                int(summary.get("resolved_rows", 0))
                for summary in source_cardinality_summaries
            ),
            "identity_review_rows": sum(
                int(summary.get("review_rows", 0))
                for summary in source_cardinality_summaries
            ),
            "cardinality_reconciliation": source_cardinality_summaries,
            "evidence_windowing": source_windowing_audits,
            "row_integrity": source_integrity.summary,
            "evidence_graph": evidence_graph_summary,
            "durability_expert": expert_review_summary,
        }
        if evidence_routing_summary is not None:
            source_metadata["evidence_routing"] = evidence_routing_summary
        metadata_path = os.path.join(args.output_dir, "sources", f"{os.path.splitext(filename)[0]}_metadata.json")
        with open(metadata_path, 'w', encoding='utf-8') as f:
            json.dump(source_metadata, f, indent=2, ensure_ascii=False)
        print(f"      → Source metadata saved: {metadata_path}")
        
        print(f"      → Extracted {len(entries)} entries")
        
        # === Real-time CSV Writing ===
        if entries:
            # 1. Write per-source CSV
            source_csv_name = f"{os.path.splitext(filename)[0]}.csv"
            source_csv_path = os.path.join(args.output_dir, "sources", source_csv_name)
            write_csv_entries(source_csv_path, entries, schema_fields, mode='w')
            print(f"      → Saved source CSV: {source_csv_path}")

            # 2. Append to global CSV
            write_csv_entries(global_csv_path, entries, schema_fields, mode='a')
            print(f"      → Appended to global CSV")

        all_entries.extend(entries)
        
        # === PROGRESSIVE JSON Writing - update after each PDF ===
        with open(global_json_path, "w", encoding="utf-8") as f:
            json.dump(all_entries, f, indent=2, ensure_ascii=False)
        print(f"      → Updated global JSON ({len(all_entries)} total entries)")
        
        # Update progress after completing this PDF
        update_progress(i, len(pdf_files), filename, "running", len(all_entries))

    # 5. Final save with merge logic if enabled
    final_entries = all_entries
    if args.merge_output and existing_entries:
        # Get set of sources that were just re-extracted
        reparsed_sources = set()
        for entry in all_entries:
            src = entry.get("__source")
            if src:
                reparsed_sources.add(src)
        
        # Filter out old entries from reparsed sources, keep others
        kept_entries = [e for e in existing_entries if e.get("__source") not in reparsed_sources]
        final_entries = kept_entries + all_entries
        tlog(f"[MERGE] Merged: kept {len(kept_entries)} existing + {len(all_entries)} new = {len(final_entries)} total")

    # Final run-level scan protects merged and progressively written outputs.
    # Canonical IDs remain in the separate ledger, so the locked user schema is
    # unchanged.
    final_integrity = scan_rows(
        final_entries,
        schema_fields,
        input_fields=input_fields,
        target_fields=target_fields,
        remove_exact_duplicates=integrity_policy["remove_exact_duplicates"],
    )
    final_entries = final_integrity.rows
    write_integrity_artifacts(final_integrity, args.output_dir, stem="row_integrity")
    if final_integrity.summary["exact_duplicates_removed"]:
        tlog(
            "[ROW INTEGRITY] Removed "
            f"{final_integrity.summary['exact_duplicates_removed']} final exact duplicates"
        )
    if final_integrity.summary["exact_duplicates_preserved_for_review"]:
        tlog(
            "[ROW INTEGRITY] Preserved and flagged "
            f"{final_integrity.summary['exact_duplicates_preserved_for_review']} "
            "final exact-looking rows"
        )
    
    if len(final_entries) == 0:
        update_progress(len(pdf_files), len(pdf_files), "", "failed", 0)
        print(
            "FATAL: Extraction produced zero rows. The run is marked failed so provider, schema, or prompt errors cannot be mistaken for success.",
            file=sys.stderr,
        )
        sys.exit(3)

    print(f"\n[4/5] Final: {len(final_entries)} total entries in {global_json_path}")
    update_progress(len(pdf_files), len(pdf_files), "", "completed", len(final_entries))
    with open(global_json_path, "w", encoding="utf-8") as f:
        json.dump(final_entries, f, indent=2, ensure_ascii=False)
    # Replace the progressively appended CSV with the same canonical final
    # records stored in global_data.json.
    write_csv_entries(global_csv_path, final_entries, schema_fields, mode='w')
    
    # Update all_entries for validation
    all_entries = final_entries
    
    # 6. VALIDATION POST-PROCESSING (using shared function)
    if args.validation_config and len(all_entries) > 0:
        print(f"\n[5/5] POST-PROCESSING: Data Validation")
        print("="*80)
        run_validation_postprocess(all_entries, args.validation_config, args.output_dir, schema_fields,
                                   pdfs_dir=args.pdfs, run_id=os.path.basename(args.output_dir),
                                   input_fields=input_fields, target_fields=target_fields,
                                   remove_exact_duplicates=integrity_policy["remove_exact_duplicates"])
        print("="*80)
    elif args.validation_config and len(all_entries) == 0:
        print(f"\n[5/5] Skipping validation (no data extracted)")
    else:
        print(f"\n[5/5] Skipping validation (no --validation-config provided)")
    
    # Show cache stats
    show_cache_stats()
    print("Done!")
    
    # Close log file if opened
    if log_file:
        from datetime import datetime
        print(f"\n[LOG] Execution completed at {datetime.now().isoformat()}")
        log_file.close()
        sys.stdout = sys.__stdout__
        sys.stderr = sys.__stderr__


if __name__ == "__main__":
    main()
