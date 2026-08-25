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
from row_integrity import (
    parse_schema_role_directives,
    resolve_input_fields,
    resolve_target_fields,
    scan_rows,
    write_integrity_artifacts,
)
from observation_manifest import run_observation_manifest_phase, resolve_observation_plan
from cardinality_recovery import reconcile_manifest_rows, write_cardinality_artifacts
from evidence_graph import build_evidence_graph, write_evidence_graph
from durability_expert import DurabilityExpert, write_expert_report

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
    row_count_result.raw_manifest_response_text = manifest.raw_response_text
    row_count_result.raw_manifest_parsed_json = manifest.raw_parsed_json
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
DURABILITY_EXPERT_PROFILE_ENV = os.environ.get("DURABILITY_EXPERT_PROFILE", "").strip()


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
            accepted_df.to_json(clean_json, orient='records', indent=2)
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
        prompt_roles = parse_schema_role_directives(instructions, schema_fields)
        target_fields = resolve_target_fields(schema_fields, prompt_roles["target_fields"])
        input_fields = resolve_input_fields(schema_fields, prompt_roles["input_fields"])
        if target_fields:
            input_fields = [field for field in input_fields if field not in target_fields]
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
                                   input_fields=input_fields, target_fields=target_fields)
