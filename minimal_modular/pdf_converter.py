"""Resilient PDF-to-text conversion with source-quality arbitration."""
import os
import re
import subprocess
from collections import Counter
from typing import Dict, List, Tuple

from config import DATALAB_API_KEY
from cache_utils import get_surya_cache, set_surya_cache


def _content_from_result(result) -> str:
    if hasattr(result, 'markdown') and result.markdown:
        return result.markdown
    if hasattr(result, 'text') and result.text:
        return result.text
    if hasattr(result, 'content') and result.content:
        return result.content
    if isinstance(result, dict):
        return result.get('markdown') or result.get('text') or result.get('content') or str(result)
    return str(result)


def _convert_with_pdftotext(pdf_path: str, timeout_seconds: int = 120) -> str:
    """Extract the embedded text layer locally while retaining page layout."""
    completed = subprocess.run(
        ["pdftotext", "-layout", "-enc", "UTF-8", pdf_path, "-"],
        check=True,
        capture_output=True,
        text=True,
        timeout=int(timeout_seconds),
    )
    return completed.stdout


def _convert_with_pymupdf(pdf_path: str) -> str:
    """Extract page text through the application's supported PyMuPDF backend."""
    import fitz

    with fitz.open(pdf_path) as document:
        pages = [page.get_text("text", sort=True) for page in document]
    return "\n\f\n".join(pages)


def _convert_with_pypdf(pdf_path: str) -> str:
    """Provide a final pure-Python text-layer fallback."""
    from pypdf import PdfReader

    reader = PdfReader(pdf_path)
    return "\n\f\n".join((page.extract_text() or "") for page in reader.pages)


def _convert_with_surya(pdf_path: str):
    """Load the optional network client only when the Surya route is attempted."""
    from datalab_sdk import DatalabClient

    client = DatalabClient(api_key=DATALAB_API_KEY)
    return client.convert(pdf_path)


def _markdown_table_blocks(content: str) -> List[List[str]]:
    """Return contiguous pipe-table blocks from converted markdown."""
    blocks: List[List[str]] = []
    current: List[str] = []
    for raw_line in (content or "").splitlines():
        line = raw_line.strip()
        if line.startswith("|"):
            current.append(line)
        elif current:
            blocks.append(current)
            current = []
    if current:
        blocks.append(current)
    return blocks


def _normalized_markdown_data_row(line: str) -> str:
    cells = [" ".join(cell.split()).casefold() for cell in line.strip().strip("|").split("|")]
    if not cells or all(re.fullmatch(r"[-: ]*", cell or "") for cell in cells):
        return ""
    nonempty = sum(bool(cell) for cell in cells)
    numeric_cells = sum(bool(re.search(r"\d", cell)) for cell in cells)
    if nonempty < 4 or numeric_cells < 2:
        return ""
    return " | ".join(cells)


def markdown_table_duplicate_audit(content: str) -> Dict[str, int]:
    """Measure exact repeated numeric rows inside individual markdown tables.

    Exact repetition in a large converted numeric table is a high-specificity
    signal of row duplication by the document converter.  The threshold used
    by the selector deliberately requires at least two repeated rows in the
    same table so an isolated legitimate repetition cannot switch sources.
    """
    worst_duplicate_rows = 0
    worst_data_rows = 0
    suspicious_blocks = 0
    for block in _markdown_table_blocks(content):
        rows = [
            normalized
            for normalized in (_normalized_markdown_data_row(line) for line in block)
            if normalized
        ]
        counts = Counter(rows)
        duplicate_rows = sum(count - 1 for count in counts.values() if count > 1)
        if duplicate_rows >= 2 and len(rows) >= 10:
            suspicious_blocks += 1
        if duplicate_rows > worst_duplicate_rows:
            worst_duplicate_rows = duplicate_rows
            worst_data_rows = len(rows)
    return {
        "duplicate_rows": worst_duplicate_rows,
        "data_rows": worst_data_rows,
        "suspicious_blocks": suspicious_blocks,
    }


def _informative_word_tokens(content: str) -> set:
    stopwords = {
        "this", "that", "with", "from", "were", "have", "been", "which",
        "their", "table", "figure", "figures", "using", "used", "between",
    }
    return {
        token
        for token in re.findall(r"[a-z]{4,}", (content or "").casefold())
        if token not in stopwords
    }


def _local_source_is_compatible(network_content: str, local_content: str) -> bool:
    """Confirm that a local representation is complete enough to arbitrate."""
    if not local_content or len(local_content.strip()) < 100:
        return False
    if len(local_content) < max(100, int(len(network_content or "") * 0.25)):
        return False
    network_tokens = _informative_word_tokens(network_content)
    local_tokens = _informative_word_tokens(local_content)
    if not network_tokens or not local_tokens:
        return False
    overlap = len(network_tokens & local_tokens) / float(min(len(network_tokens), len(local_tokens)))
    return overlap >= 0.60


def _arbitrate_conversion_content(
    pdf_path: str,
    network_content: str,
    timeout_seconds: int = 120,
) -> Tuple[str, Dict[str, object]]:
    """Select a trustworthy source representation without benchmark knowledge.

    Most Surya conversions remain untouched.  A local layout extraction is
    consulted only when one converted numeric table contains at least two
    exact duplicated rows.  If that independent representation is sufficiently
    complete and textually compatible, it becomes the controlled source.  If
    the suspicious conversion cannot be independently checked, fail closed.
    """
    audit: Dict[str, object] = markdown_table_duplicate_audit(network_content)
    audit["selected_route"] = "surya"
    if int(audit.get("suspicious_blocks") or 0) == 0:
        return network_content, audit

    local_routes = (
        (
            "pdftotext_layout",
            lambda: _convert_with_pdftotext(
                pdf_path, timeout_seconds=timeout_seconds
            ),
        ),
        ("pymupdf_layout", lambda: _convert_with_pymupdf(pdf_path)),
        ("pypdf_text", lambda: _convert_with_pypdf(pdf_path)),
    )
    route_errors: List[str] = []
    for route_name, route in local_routes:
        try:
            local_content = route()
        except Exception as exc:
            route_errors.append(f"{route_name} failed: {exc}")
            continue
        if not _local_source_is_compatible(network_content, local_content):
            route_errors.append(f"{route_name} was not compatible")
            continue
        audit["selected_route"] = route_name
        print(
            "      → Source-quality arbitration selected independent "
            f"{route_name} text ({audit['duplicate_rows']} duplicated numeric "
            "table rows detected)",
            flush=True,
        )
        return local_content, audit

    raise RuntimeError(
        "SOURCE_CONVERSION_QUALITY_FAILURE: converted numeric table contains "
        "repeated rows and no independent compatible extraction route succeeded; "
        + "; ".join(route_errors)
    )


def convert_pdf_to_text(pdf_path: str, use_cache: bool = True) -> str:
    """Convert a PDF with bounded Surya attempts and a local text-layer fallback.
    
    Args:
        pdf_path: Path to the PDF file
        use_cache: Whether to use cached results (default: True)
        
    Returns:
        Extracted text/markdown content from the PDF
    """
    timeout_seconds = int(os.environ.get("PDFTOTEXT_TIMEOUT_SECONDS", "120"))

    # Cached network conversions still pass through quality arbitration.  This
    # prevents an older structurally corrupt conversion from bypassing a newer
    # runtime control merely because its bytes are already cached.
    if use_cache:
        cached = get_surya_cache(pdf_path)
        if cached is not None:
            content, _audit = _arbitrate_conversion_content(
                pdf_path, cached, timeout_seconds=timeout_seconds
            )
            if content != cached:
                set_surya_cache(pdf_path, content)
            return content
    
    attempts = max(1, int(os.environ.get("SURYA_CONVERSION_ATTEMPTS", "1")))
    errors = []
    content = ""
    for attempt in range(1, attempts + 1):
        try:
            content = _content_from_result(_convert_with_surya(pdf_path))
            if content and len(content.strip()) >= 100:
                content, _audit = _arbitrate_conversion_content(
                    pdf_path, content, timeout_seconds=timeout_seconds
                )
                break
            errors.append(f"Surya attempt {attempt} returned insufficient text")
        except RuntimeError as exc:
            if str(exc).startswith("SOURCE_CONVERSION_QUALITY_FAILURE:"):
                raise
            errors.append(f"Surya attempt {attempt} failed: {exc}")
            content = ""
        except Exception as exc:
            errors.append(f"Surya attempt {attempt} failed: {exc}")
            content = ""

    if not content or len(content.strip()) < 100:
        local_routes = (
            (
                "pdftotext",
                lambda: _convert_with_pdftotext(
                    pdf_path,
                    timeout_seconds=timeout_seconds,
                ),
            ),
            ("PyMuPDF", lambda: _convert_with_pymupdf(pdf_path)),
            ("pypdf", lambda: _convert_with_pypdf(pdf_path)),
        )
        for route_name, route in local_routes:
            try:
                candidate = route()
                if not candidate or len(candidate.strip()) < 100:
                    raise RuntimeError(f"{route_name} returned insufficient text")
                content = candidate
                print(f"      → Surya unavailable; local {route_name} fallback succeeded", flush=True)
                break
            except Exception as exc:
                errors.append(f"{route_name} fallback failed: {exc}")
        if not content or len(content.strip()) < 100:
            raise RuntimeError("; ".join(errors))
    
    # Cache the result
    if use_cache and content:
        set_surya_cache(pdf_path, content)
    
    return content
