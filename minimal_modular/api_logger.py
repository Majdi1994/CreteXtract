"""
Unified External API Call Logger - Captures ALL outward HTTP calls with full request/response.

Monkey-patches requests and aiohttp to intercept all external HTTP calls.
Automatically detects LLM API calls and extracts provider/model metadata.
Single source of truth for all external API call logging.

Logs to JSONL file specified by OUTWARD_CALLS_PATH env var.
"""

import os
import json
import time
import uuid
import functools
import re
from datetime import datetime, timezone
from typing import Optional, Any, Dict, Tuple

_log_path: Optional[str] = None
_enabled: bool = False

# LLM provider detection patterns
LLM_PROVIDERS = {
    "openai": {
        "url_pattern": r"api\.openai\.com",
        "model_path": ["model"],
    },
    "gemini": {
        "url_pattern": r"generativelanguage\.googleapis\.com",
        "model_from_url": r"/models/([^/:]+)",
    },
    "anthropic": {
        "url_pattern": r"api\.anthropic\.com",
        "model_path": ["model"],
    },
    "deepseek": {
        "url_pattern": r"api\.deepseek\.com",
        "model_path": ["model"],
    },
}


def _detect_llm_call(url: str, request_body: Any) -> Tuple[Optional[str], Optional[str]]:
    """Detect if this is an LLM API call and extract provider/model.
    
    Returns (provider, model) tuple, or (None, None) if not an LLM call.
    """
    url_str = str(url)
    
    for provider, config in LLM_PROVIDERS.items():
        if re.search(config["url_pattern"], url_str, re.IGNORECASE):
            model = None
            
            # Try to extract model from URL (Gemini style)
            if "model_from_url" in config:
                match = re.search(config["model_from_url"], url_str)
                if match:
                    model = match.group(1)
            
            # Try to extract model from request body
            if not model and "model_path" in config and request_body:
                try:
                    body = request_body
                    if isinstance(body, str):
                        body = json.loads(body)
                    if isinstance(body, dict):
                        for key in config["model_path"]:
                            body = body.get(key)
                            if body is None:
                                break
                        if isinstance(body, str):
                            model = body
                except:
                    pass
            
            return provider.upper(), model
    
    return None, None


def init_logger(log_path: str = None):
    """Initialize the API logger with the output path."""
    global _log_path, _enabled
    
    _log_path = log_path or os.environ.get("OUTWARD_CALLS_PATH")
    if _log_path:
        _enabled = True
        _patch_requests()
        _patch_aiohttp()
        print(f"[API_LOGGER] Initialized - logging to {_log_path}")
    else:
        print("[API_LOGGER] Disabled - no OUTWARD_CALLS_PATH set")


def _write_log(record: Dict[str, Any]):
    """Write a log record to the JSONL file."""
    if not _enabled or not _log_path:
        return
    
    try:
        with open(_log_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(record, default=str, ensure_ascii=False) + "\n")
    except Exception as e:
        print(f"[API_LOGGER] Failed to write log: {e}")


def _serialize_body(body: Any) -> str:
    """Serialize request/response body to string."""
    if body is None:
        return None
    if isinstance(body, bytes):
        try:
            return body.decode("utf-8")
        except:
            return f"<binary data: {len(body)} bytes>"
    if isinstance(body, (dict, list)):
        try:
            return json.dumps(body, default=str, ensure_ascii=False)
        except:
            return str(body)
    return str(body)


def _redact_url(url: Any) -> str:
    """Redact credentials carried in query parameters before persistence."""
    value = str(url or "")
    return re.sub(
        r"([?&](?:key|api_key|access_token|token)=)[^&\s]+",
        r"\1[REDACTED]",
        value,
        flags=re.IGNORECASE,
    )


def _redact_error(value: Any) -> Optional[str]:
    if value is None:
        return None
    text = _redact_url(value)
    return re.sub(
        r"(Bearer\s+)[A-Za-z0-9._~+/=-]+",
        r"\1[REDACTED]",
        text,
        flags=re.IGNORECASE,
    )


def _serialize_headers(headers: Any) -> Dict[str, str]:
    """Serialize headers to dict."""
    if headers is None:
        return {}
    if isinstance(headers, dict):
        values = {str(k): str(v) for k, v in headers.items()}
    else:
        try:
            values = {str(k): str(v) for k, v in dict(headers).items()}
        except Exception:
            return {"_raw": "[UNSERIALIZABLE HEADERS]"}

    sensitive_names = {"authorization", "proxy-authorization", "x-api-key", "x-goog-api-key", "api-key"}
    return {
        key: "[REDACTED]" if key.lower() in sensitive_names or "token" in key.lower() or "secret" in key.lower() else value
        for key, value in values.items()
    }


_requests_patched = False
_original_requests_request = None


def _patch_requests():
    """Monkey-patch requests.Session.request to intercept all HTTP calls."""
    global _requests_patched, _original_requests_request
    
    if _requests_patched:
        return
    
    try:
        import requests
        _original_requests_request = requests.Session.request
        
        @functools.wraps(_original_requests_request)
        def _logged_request(self, method, url, **kwargs):
            call_id = str(uuid.uuid4())
            start_time = time.time()
            timestamp = datetime.now(timezone.utc).isoformat()
            execution_id = os.environ.get("EXECUTION_ID")
            
            request_headers = _serialize_headers(kwargs.get("headers"))
            request_body = _serialize_body(kwargs.get("json") or kwargs.get("data"))
            
            error = None
            response_status = None
            response_headers = None
            response_body = None
            
            try:
                response = _original_requests_request(self, method, url, **kwargs)
                response_status = response.status_code
                response_headers = _serialize_headers(response.headers)
                
                try:
                    response_body = response.text
                except:
                    response_body = "<could not read response body>"
                
                return response
                
            except Exception as e:
                error = _redact_error(e)
                raise
                
            finally:
                duration_ms = int((time.time() - start_time) * 1000)
                
                # Detect if this is an LLM call
                provider, model = _detect_llm_call(url, request_body)
                
                record = {
                    "id": call_id,
                    "execution_id": execution_id,
                    "type": "llm_call" if provider else "http_request",
                    "library": "requests",
                    "timestamp": timestamp,
                    "method": method,
                    "url": _redact_url(url),
                    "request_headers": request_headers,
                    "request_body": request_body,
                    "response_status": response_status,
                    "response_headers": response_headers,
                    "response_body": response_body,
                    "duration_ms": duration_ms,
                    "error": error,
                }
                
                # Add LLM-specific fields if detected
                if provider:
                    record["provider"] = provider
                    record["model"] = model
                
                _write_log(record)
        
        requests.Session.request = _logged_request
        _requests_patched = True
        print("[API_LOGGER] Patched requests.Session.request")
        
    except ImportError:
        print("[API_LOGGER] requests library not available")


_aiohttp_patched = False
_original_aiohttp_request = None


def _patch_aiohttp():
    """Monkey-patch aiohttp.ClientSession._request to intercept all async HTTP calls."""
    global _aiohttp_patched, _original_aiohttp_request
    
    if _aiohttp_patched:
        return
    
    try:
        import aiohttp
        _original_aiohttp_request = aiohttp.ClientSession._request
        
        @functools.wraps(_original_aiohttp_request)
        async def _logged_aiohttp_request(self, method, url, **kwargs):
            call_id = str(uuid.uuid4())
            start_time = time.time()
            timestamp = datetime.now(timezone.utc).isoformat()
            execution_id = os.environ.get("EXECUTION_ID")
            
            request_headers = _serialize_headers(kwargs.get("headers", {}))
            if hasattr(self, "_default_headers"):
                session_headers = _serialize_headers(self._default_headers)
                request_headers = {**session_headers, **request_headers}
            
            request_body = _serialize_body(kwargs.get("data") or kwargs.get("json"))
            
            error = None
            response_status = None
            response_headers = None
            response_body = None
            
            try:
                response = await _original_aiohttp_request(self, method, url, **kwargs)
                response_status = response.status
                response_headers = _serialize_headers(response.headers)
                
                try:
                    response_body = await response.text()
                except:
                    response_body = "<could not read response body>"
                
                return response
                
            except Exception as e:
                error = _redact_error(e)
                raise
                
            finally:
                duration_ms = int((time.time() - start_time) * 1000)
                
                # Detect if this is an LLM call
                provider, model = _detect_llm_call(url, request_body)
                
                record = {
                    "id": call_id,
                    "execution_id": execution_id,
                    "type": "llm_call" if provider else "http_request",
                    "library": "aiohttp",
                    "timestamp": timestamp,
                    "method": str(method),
                    "url": _redact_url(url),
                    "request_headers": request_headers,
                    "request_body": request_body,
                    "response_status": response_status,
                    "response_headers": response_headers,
                    "response_body": response_body,
                    "duration_ms": duration_ms,
                    "error": error,
                }
                
                # Add LLM-specific fields if detected
                if provider:
                    record["provider"] = provider
                    record["model"] = model
                
                _write_log(record)
        
        aiohttp.ClientSession._request = _logged_aiohttp_request
        _aiohttp_patched = True
        print("[API_LOGGER] Patched aiohttp.ClientSession._request")
        
    except ImportError:
        print("[API_LOGGER] aiohttp library not available")


def log_outward_call(
    call_type: str,
    method: str = None,
    url: str = None,
    request_headers: Dict = None,
    request_body: Any = None,
    response_status: int = None,
    response_headers: Dict = None,
    response_body: Any = None,
    duration_ms: int = None,
    error: str = None,
    extra: Dict = None
):
    """Manually log an outward call."""
    record = {
        "id": str(uuid.uuid4()),
        "type": call_type,
        "library": "manual",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "method": method,
        "url": _redact_url(url),
        "request_headers": _serialize_headers(request_headers),
        "request_body": _serialize_body(request_body),
        "response_status": response_status,
        "response_headers": _serialize_headers(response_headers),
        "response_body": _serialize_body(response_body),
        "duration_ms": duration_ms,
        "error": _redact_error(error)
    }
    
    if extra:
        record.update(extra)
    
    _write_log(record)
