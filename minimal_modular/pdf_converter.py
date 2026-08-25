"""Resilient PDF-to-text conversion with Surya and local fallbacks."""
import os
import subprocess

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


def convert_pdf_to_text(pdf_path: str, use_cache: bool = True) -> str:
    """Convert a PDF with bounded Surya attempts and a local text-layer fallback.
    
    Args:
        pdf_path: Path to the PDF file
        use_cache: Whether to use cached results (default: True)
        
    Returns:
        Extracted text/markdown content from the PDF
    """
    # Check cache first
    if use_cache:
        cached = get_surya_cache(pdf_path)
        if cached is not None:
            return cached
    
    attempts = max(1, int(os.environ.get("SURYA_CONVERSION_ATTEMPTS", "1")))
    errors = []
    content = ""
    for attempt in range(1, attempts + 1):
        try:
            content = _content_from_result(_convert_with_surya(pdf_path))
            if content and len(content.strip()) >= 100:
                break
            errors.append(f"Surya attempt {attempt} returned insufficient text")
        except Exception as exc:
            errors.append(f"Surya attempt {attempt} failed: {exc}")

    if not content or len(content.strip()) < 100:
        local_routes = (
            (
                "pdftotext",
                lambda: _convert_with_pdftotext(
                    pdf_path,
                    timeout_seconds=int(os.environ.get("PDFTOTEXT_TIMEOUT_SECONDS", "120")),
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
