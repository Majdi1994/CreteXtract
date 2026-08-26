"""Multi-provider LLM client supporting OpenAI, Gemini, Anthropic Claude, and DeepSeek with caching."""
import requests
import os
import json
import base64
import hashlib
import uuid
import re
from datetime import datetime, timezone
from typing import Optional, List
from config import (
    LLM_PROVIDER,
    OPENAI_API_KEY, OPENAI_API_URL, OPENAI_MODEL, OPENAI_TIMEOUT_SECONDS,
    GEMINI_API_KEY, GEMINI_API_URL, GEMINI_MODEL, GEMINI_TIMEOUT_SECONDS,
    ANTHROPIC_API_KEY, ANTHROPIC_API_URL, ANTHROPIC_MODEL, ANTHROPIC_TIMEOUT_SECONDS,
    ANTHROPIC_EXTENDED_THINKING, ANTHROPIC_THINKING_BUDGET,
    DEEPSEEK_API_KEY, DEEPSEEK_API_URL, DEEPSEEK_MODEL, DEEPSEEK_TIMEOUT_SECONDS
)
from cache_utils import get_gpt_cache, set_gpt_cache


# =============================================================================
# Model Registry - Maps model names to their providers
# NOTE: This can be a superset of what we show in the UI. The /config/llm-models
# route returns a curated subset for the dropdown.
# =============================================================================
MODEL_REGISTRY = {
    # OpenAI Models
    "gpt-5.6-sol": {"provider": "openai"},
    "gpt-5.6-terra": {"provider": "openai"},
    "gpt-5.6-luna": {"provider": "openai"},
    "gpt-5.3-codex": {"provider": "openai"},
    "gpt-5.2": {"provider": "openai"},
    "gpt-5": {"provider": "openai"},
    "gpt-4o": {"provider": "openai"},
    "gpt-4o-mini": {"provider": "openai"},
    "gpt-4-turbo": {"provider": "openai"},
    "gpt-4-turbo-preview": {"provider": "openai"},
    "gpt-4": {"provider": "openai"},
    "gpt-4-32k": {"provider": "openai"},
    "gpt-3.5-turbo": {"provider": "openai"},
    "gpt-3.5-turbo-16k": {"provider": "openai"},
    "o1": {"provider": "openai"},
    "o1-mini": {"provider": "openai"},
    "o1-preview": {"provider": "openai"},
    "o3": {"provider": "openai"},
    "o3-mini": {"provider": "openai"},
    "o4-mini": {"provider": "openai"},
    
    # Google Gemini Models
    "gemini-3.1-pro-preview": {"provider": "gemini"},
    "gemini-3.7-flash": {"provider": "gemini"},
    "gemini-3.1-flash-lite": {"provider": "gemini"},
    "gemini-3-pro-preview": {"provider": "gemini"},
    "gemini-3-flash-preview": {"provider": "gemini"},
    "gemini-2.5-pro": {"provider": "gemini"},
    "gemini-2.5-pro-preview": {"provider": "gemini"},
    "gemini-2.5-flash": {"provider": "gemini"},
    "gemini-2.5-flash-preview": {"provider": "gemini"},
    "gemini-2.5-flash-lite": {"provider": "gemini"},
    "gemini-2.5-flash-lite-preview": {"provider": "gemini"},
    "gemini-2.0-flash": {"provider": "gemini"},
    "gemini-2.0-flash-lite": {"provider": "gemini"},
    "gemini-2.0-flash-exp": {"provider": "gemini"},
    "gemini-1.5-pro": {"provider": "gemini"},
    "gemini-1.5-flash": {"provider": "gemini"},
    "gemini-1.5-flash-8b": {"provider": "gemini"},
    "gemini-pro": {"provider": "gemini"},
    
    # Anthropic Claude Models
    "claude-opus-4-6": {"provider": "anthropic"},
    "claude-opus-4-5": {"provider": "anthropic"},
    "claude-sonnet-4-5": {"provider": "anthropic"},
    "claude-haiku-4-5": {"provider": "anthropic"},
    "claude-sonnet-4": {"provider": "anthropic"},
    "claude-haiku-3-5": {"provider": "anthropic"},
    "claude-3-opus": {"provider": "anthropic"},
    "claude-3-opus-20240229": {"provider": "anthropic"},
    "claude-3-sonnet": {"provider": "anthropic"},
    "claude-3-sonnet-20240229": {"provider": "anthropic"},
    "claude-3-haiku": {"provider": "anthropic"},
    "claude-3-haiku-20240307": {"provider": "anthropic"},
    "claude-3-5-sonnet-20241022": {"provider": "anthropic"},
    "claude-3-5-haiku-20241022": {"provider": "anthropic"},
    
    # DeepSeek Models
    "deepseek-chat": {"provider": "deepseek"},
    "deepseek-reasoner": {"provider": "deepseek"},
    "deepseek-coder": {"provider": "deepseek"},
}


# This is the single backend source of truth for the run-creation dropdown.
# Legacy IDs stay in MODEL_REGISTRY so historical runs remain resolvable, but
# retired models are deliberately excluded from the selectable catalog.
CURATED_MODELS = [
    {"value": "gpt-5.6-sol", "label": "GPT-5.6 Sol", "provider": "openai"},
    {"value": "gpt-5.6-terra", "label": "GPT-5.6 Terra", "provider": "openai"},
    {"value": "gpt-5.6-luna", "label": "GPT-5.6 Luna", "provider": "openai"},
    {"value": "gemini-3.1-pro-preview", "label": "Gemini 3.1 Pro Preview", "provider": "gemini"},
    {"value": "gemini-3.7-flash", "label": "Gemini 3.7 Flash", "provider": "gemini"},
    {"value": "gemini-3.1-flash-lite", "label": "Gemini 3.1 Flash-Lite", "provider": "gemini"},
    {"value": "claude-opus-4-6", "label": "Claude Opus 4.6", "provider": "anthropic"},
    {"value": "claude-sonnet-4-5", "label": "Claude Sonnet 4.5", "provider": "anthropic"},
    {"value": "claude-haiku-4-5", "label": "Claude Haiku 4.5", "provider": "anthropic"},
    {"value": "deepseek-chat", "label": "DeepSeek V3.2 (Chat)", "provider": "deepseek"},
    {"value": "deepseek-reasoner", "label": "DeepSeek V3.2 Reasoner", "provider": "deepseek"},
    {"value": "deepseek-coder", "label": "DeepSeek Coder", "provider": "deepseek"},
]

DYNAMIC_MODEL_SEPARATOR = "::"
try:
    MODEL_DISCOVERY_LIMIT_PER_PROVIDER = max(1, int(os.environ.get("MODEL_DISCOVERY_LIMIT_PER_PROVIDER", "20")))
except ValueError:
    MODEL_DISCOVERY_LIMIT_PER_PROVIDER = 20


def encode_model_value(provider: str, model: str) -> str:
    """Keep registered model values stable and namespace future discovered IDs."""
    if get_provider_for_model(model) == provider:
        return model
    return f"{provider}{DYNAMIC_MODEL_SEPARATOR}{model}"


def decode_model_value(value: str):
    """Return a provider/model pair for namespaced live-catalog values."""
    if DYNAMIC_MODEL_SEPARATOR not in str(value or ""):
        return None
    provider, model = str(value).split(DYNAMIC_MODEL_SEPARATOR, 1)
    if provider not in {"openai", "gemini", "anthropic", "deepseek"} or not model:
        return None
    return provider, model


def redact_sensitive_text(value: str) -> str:
    """Remove credentials from URLs and exception text before logging."""
    text = str(value or "")
    text = re.sub(r"([?&](?:key|api_key|token)=)[^&\s]+", r"\1[REDACTED]", text, flags=re.IGNORECASE)
    text = re.sub(r"(Bearer\s+)[A-Za-z0-9._~+/=-]+", r"\1[REDACTED]", text, flags=re.IGNORECASE)
    return text


class LLMAPIError(RuntimeError):
    """Provider error with a safe, actionable message and no credentials."""

    def __init__(self, provider: str, model: str, status_code: int, detail: str = "", error_code: str = ""):
        self.provider = provider
        self.model = model
        self.status_code = status_code
        self.detail = redact_sensitive_text(detail)[:2000]
        self.error_code = str(error_code or "")
        code_suffix = f" ({self.error_code})" if self.error_code else ""
        detail_suffix = f": {self.detail}" if self.detail else ""
        super().__init__(
            f"{provider} model '{model}' failed with HTTP {status_code}{code_suffix}{detail_suffix}"
        )


def _raise_for_api_error(response, provider: str, model: str) -> None:
    if response.status_code < 400:
        return

    detail = ""
    error_code = ""
    try:
        payload = response.json()
        error = payload.get("error", payload) if isinstance(payload, dict) else payload
        if isinstance(error, dict):
            detail = error.get("message") or error.get("detail") or json.dumps(error, ensure_ascii=False)
            error_code = error.get("code") or error.get("status") or error.get("type") or ""
        else:
            detail = str(error)
    except Exception:
        detail = getattr(response, "text", "") or ""

    raise LLMAPIError(provider, model, response.status_code, detail, error_code)


def _is_openai_text_generation_model(model_id: str) -> bool:
    value = model_id.lower()
    included = value.startswith(("gpt-", "chatgpt-", "o1", "o3", "o4", "o5"))
    excluded_tokens = (
        "realtime", "audio", "transcribe", "tts", "image", "embedding",
        "moderation", "search", "instruct", "whisper", "dall-e",
    )
    return included and not any(token in value for token in excluded_tokens)


def _catalog_created_value(item: dict) -> int:
    raw = item.get("created_at") or item.get("created") or 0
    try:
        return int(raw)
    except (TypeError, ValueError):
        try:
            return int(datetime.fromisoformat(str(raw).replace("Z", "+00:00")).timestamp())
        except (TypeError, ValueError):
            return 0


def _natural_model_sort_value(model_id: str) -> str:
    return re.sub(r"\d+", lambda match: f"{int(match.group()):08d}", model_id)


def discover_models_for_provider(provider: str, api_key: str, limit: int = None) -> List[str]:
    """List access-specific text-generation models from one provider catalog."""
    if provider not in {"openai", "gemini", "anthropic", "deepseek"}:
        raise ValueError(f"Unknown provider: {provider}")
    if not api_key:
        raise ValueError(f"{provider} API key is not configured")

    timeout = 30
    if provider == "openai":
        url = os.environ.get("OPENAI_MODELS_API_URL", "https://api.openai.com/v1/models")
        headers = {"Authorization": f"Bearer {api_key}"}
    elif provider == "gemini":
        url = os.environ.get("GEMINI_MODELS_API_URL", "https://generativelanguage.googleapis.com/v1beta/models")
        headers = {"x-goog-api-key": api_key}
    elif provider == "anthropic":
        url = os.environ.get("ANTHROPIC_MODELS_API_URL", "https://api.anthropic.com/v1/models")
        headers = {"x-api-key": api_key, "anthropic-version": "2023-06-01"}
    else:
        url = os.environ.get("DEEPSEEK_MODELS_API_URL", "https://api.deepseek.com/models")
        headers = {"Authorization": f"Bearer {api_key}"}

    response = requests.get(url, headers=headers, timeout=timeout)
    _raise_for_api_error(response, provider, "model-catalog")
    payload = response.json()
    discovered = []

    if provider == "gemini":
        for item in payload.get("models", []):
            model_id = str(item.get("name", "")).removeprefix("models/")
            methods = set(item.get("supportedGenerationMethods") or [])
            if model_id.startswith("gemini-") and "generateContent" in methods:
                discovered.append((model_id, 0))
    else:
        for item in payload.get("data", []):
            model_id = str(item.get("id", "")).strip()
            if not model_id:
                continue
            if provider == "openai":
                shutdown_date = item.get("shutdown_date")
                if shutdown_date and str(shutdown_date) <= datetime.now(timezone.utc).date().isoformat():
                    continue
                if not _is_openai_text_generation_model(model_id):
                    continue
            elif provider == "anthropic" and not model_id.startswith("claude-"):
                continue
            elif provider == "deepseek" and not model_id.startswith("deepseek-"):
                continue
            discovered.append((model_id, _catalog_created_value(item)))

    # Provider timestamps determine priority when available. Exact IDs provide
    # deterministic ordering for Gemini and equal-timestamp entries.
    unique = {}
    for model_id, created in discovered:
        unique[model_id] = max(created, unique.get(model_id, 0))
    ordered = sorted(
        unique,
        key=lambda model_id: (unique[model_id], _natural_model_sort_value(model_id)),
        reverse=True,
    )
    return ordered[: limit or MODEL_DISCOVERY_LIMIT_PER_PROVIDER]


def get_provider_for_model(model: str) -> Optional[str]:
    """Return provider name for a model, or None if unknown."""
    return MODEL_REGISTRY.get(model, {}).get("provider")


def get_all_models() -> List[str]:
    """Return list of all registered model names."""
    return list(MODEL_REGISTRY.keys())


def get_models_for_provider(provider: str) -> List[str]:
    """Return list of model names for a specific provider."""
    return [m for m, info in MODEL_REGISTRY.items() if info.get("provider") == provider]


def get_default_model_for_provider(provider: str) -> Optional[str]:
    return {
        "openai": OPENAI_MODEL,
        "gemini": GEMINI_MODEL,
        "anthropic": ANTHROPIC_MODEL,
        "deepseek": DEEPSEEK_MODEL,
    }.get(provider)


def is_truncated(response: dict) -> bool:
    """
    Check if an LLM response was truncated due to max tokens.
    
    Works with normalized responses from any provider.
    """
    finish_reason = response.get("_finish_reason", "")
    if not finish_reason:
        # Try to extract from raw response structure
        choices = response.get("choices", [])
        if choices:
            finish_reason = choices[0].get("finish_reason", "")
    
    # Check for truncation indicators across providers
    # OpenAI/DeepSeek: "length"
    # Gemini: "MAX_TOKENS" or "FINISH_REASON_MAX_TOKENS"  
    # Anthropic: "max_tokens"
    truncation_indicators = {"length", "max_tokens", "MAX_TOKENS", "FINISH_REASON_MAX_TOKENS"}
    return finish_reason in truncation_indicators


def call_openai_api(system_prompt: str, user_prompt: str, model: str, timeout: int, temperature: Optional[float] = None) -> dict:
    """Call OpenAI Chat Completions API"""
    if not OPENAI_API_KEY:
        raise ValueError("OPENAI_API_KEY is not set in config.py")
    
    headers = {
        "Authorization": f"Bearer {OPENAI_API_KEY}",
        "Content-Type": "application/json",
    }
    
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
    }
    if temperature is not None:
        payload["temperature"] = float(temperature)
    
    resp = requests.post(
        OPENAI_API_URL,
        headers=headers,
        json=payload,
        timeout=timeout
    )
    _raise_for_api_error(resp, "openai", model)
    response = resp.json()
    
    # Extract finish_reason for truncation detection
    if 'choices' in response and len(response['choices']) > 0:
        response['_finish_reason'] = response['choices'][0].get('finish_reason', '')
    response['_original_provider'] = 'openai'
    
    return response


def call_gemini_api(system_prompt: str, user_prompt: str, model: str, timeout: int, temperature: Optional[float] = None) -> dict:
    """Call Google Gemini API"""
    if not GEMINI_API_KEY:
        raise ValueError("GEMINI_API_KEY is not set in config.py")
    
    # Gemini uses a different format - combine system and user prompts
    combined_prompt = f"{system_prompt}\n\n{user_prompt}"
    
    url = GEMINI_API_URL.format(model=model)
    headers = {
        "Content-Type": "application/json",
        "x-goog-api-key": GEMINI_API_KEY,
    }
    
    payload = {
        "contents": [{
            "parts": [{
                "text": combined_prompt
            }]
        }]
    }
    if temperature is not None:
        payload["generationConfig"] = {"temperature": float(temperature)}
    
    resp = requests.post(
        url,
        headers=headers,
        json=payload,
        timeout=timeout
    )
    _raise_for_api_error(resp, "gemini", model)
    gemini_response = resp.json()
    
    # Convert Gemini response to OpenAI format for compatibility
    candidate = gemini_response['candidates'][0]
    text_content = candidate['content']['parts'][0]['text']
    finish_reason = candidate.get('finishReason', '')
    
    return {
        'choices': [{
            'message': {
                'content': text_content
            }
        }],
        '_original_provider': 'gemini',
        '_finish_reason': finish_reason
    }


def call_gemini_document_api(
    system_prompt: str,
    user_prompt: str,
    pdf_path: str,
    model: str,
    timeout: int,
    temperature: Optional[float] = 0,
) -> dict:
    """Call Gemini with the original PDF so figure values remain visible."""
    if not GEMINI_API_KEY:
        raise ValueError("GEMINI_API_KEY is not set in config.py")
    with open(pdf_path, "rb") as handle:
        encoded_pdf = base64.b64encode(handle.read()).decode("ascii")
    url = GEMINI_API_URL.format(model=model)
    payload = {
        "contents": [{
            "parts": [
                {"inline_data": {"mime_type": "application/pdf", "data": encoded_pdf}},
                {"text": f"{system_prompt}\n\n{user_prompt}"},
            ]
        }]
    }
    if temperature is not None:
        payload["generationConfig"] = {"temperature": float(temperature)}
    response = requests.post(
        url,
        headers={"Content-Type": "application/json", "x-goog-api-key": GEMINI_API_KEY},
        json=payload,
        timeout=timeout,
    )
    _raise_for_api_error(response, "gemini", model)
    provider_response = response.json()
    candidate = provider_response["candidates"][0]
    return {
        "choices": [{"message": {"content": candidate["content"]["parts"][0]["text"]}}],
        "_original_provider": "gemini",
        "_finish_reason": candidate.get("finishReason", ""),
    }


def call_anthropic_api(system_prompt: str, user_prompt: str, model: str, timeout: int, temperature: Optional[float] = None) -> dict:
    """
    Call Anthropic Claude API with optional extended thinking.
    
    Extended thinking allows Claude to perform step-by-step reasoning
    for complex tasks before providing a final answer.
    """
    if not ANTHROPIC_API_KEY:
        raise ValueError("ANTHROPIC_API_KEY is not set in config.py")
    
    headers = {
        "x-api-key": ANTHROPIC_API_KEY,
        "Content-Type": "application/json",
        "anthropic-version": "2023-06-01",  # Required API version header
    }
    
    # Build the payload
    payload = {
        "model": model,
        "max_tokens": 8192,
        "system": system_prompt,
        "messages": [
            {"role": "user", "content": user_prompt}
        ]
    }
    if temperature is not None:
        payload["temperature"] = float(temperature)
    
    # Add extended thinking if enabled
    if ANTHROPIC_EXTENDED_THINKING:
        headers["anthropic-beta"] = "interleaved-thinking-2025-05-14"
        payload["thinking"] = {
            "type": "enabled",
            "budget_tokens": ANTHROPIC_THINKING_BUDGET
        }
        # Extended thinking requires higher max_tokens
        payload["max_tokens"] = max(16000, ANTHROPIC_THINKING_BUDGET + 8192)
    
    resp = requests.post(
        ANTHROPIC_API_URL,
        headers=headers,
        json=payload,
        timeout=timeout
    )
    _raise_for_api_error(resp, "anthropic", model)
    anthropic_response = resp.json()
    
    # Extract text content from Claude response
    # Claude can return multiple content blocks (thinking + text)
    text_content = ""
    thinking_content = ""
    
    for block in anthropic_response.get('content', []):
        if block.get('type') == 'text':
            text_content += block.get('text', '')
        elif block.get('type') == 'thinking':
            thinking_content += block.get('thinking', '')
    
    # Extract stop_reason for truncation detection
    stop_reason = anthropic_response.get('stop_reason', '')
    
    # Convert to OpenAI format for compatibility
    return {
        'choices': [{
            'message': {
                'content': text_content
            }
        }],
        '_original_provider': 'anthropic',
        '_thinking': thinking_content if thinking_content else None,
        '_finish_reason': stop_reason
    }


def call_deepseek_api(system_prompt: str, user_prompt: str, model: str, timeout: int, temperature: Optional[float] = None) -> dict:
    """
    Call DeepSeek API (OpenAI-compatible).
    
    Models:
    - deepseek-chat: DeepSeek-V3 (general purpose)
    - deepseek-reasoner: DeepSeek-R1 (advanced reasoning with chain-of-thought)
    """
    if not DEEPSEEK_API_KEY:
        raise ValueError("DEEPSEEK_API_KEY is not set in config.py")
    
    headers = {
        "Authorization": f"Bearer {DEEPSEEK_API_KEY}",
        "Content-Type": "application/json",
    }
    
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
    }
    if temperature is not None:
        payload["temperature"] = float(temperature)
    
    resp = requests.post(
        DEEPSEEK_API_URL,
        headers=headers,
        json=payload,
        timeout=timeout
    )
    _raise_for_api_error(resp, "deepseek", model)
    deepseek_response = resp.json()
    
    # DeepSeek returns OpenAI-compatible format, add provider tag
    deepseek_response['_original_provider'] = 'deepseek'
    
    # Extract finish_reason and reasoning content
    if 'choices' in deepseek_response and len(deepseek_response['choices']) > 0:
        choice = deepseek_response['choices'][0]
        deepseek_response['_finish_reason'] = choice.get('finish_reason', '')
        message = choice.get('message', {})
        if 'reasoning_content' in message:
            deepseek_response['_reasoning'] = message['reasoning_content']
    
    return deepseek_response


def preflight_llm(provider: str, model: str) -> None:
    """Verify the configured key, endpoint, and exact model before paid PDF processing."""
    if not provider or not model:
        raise ValueError("LLM provider and model are required for preflight")

    if get_provider_for_model(model) not in (None, provider):
        raise ValueError(f"Model '{model}' does not belong to provider '{provider}'")

    system_prompt = "This is a connection preflight. Follow the user's instruction exactly."
    user_prompt = "Reply with only OK."

    if provider == "openai":
        call_openai_api(
            system_prompt, user_prompt, model, min(OPENAI_TIMEOUT_SECONDS, 60), temperature=0
        )
    elif provider == "gemini":
        call_gemini_api(
            system_prompt, user_prompt, model, min(GEMINI_TIMEOUT_SECONDS, 60), temperature=0
        )
    elif provider == "anthropic":
        call_anthropic_api(
            system_prompt, user_prompt, model, min(ANTHROPIC_TIMEOUT_SECONDS, 60), temperature=0
        )
    elif provider == "deepseek":
        call_deepseek_api(
            system_prompt, user_prompt, model, min(DEEPSEEK_TIMEOUT_SECONDS, 60), temperature=0
        )
    else:
        raise ValueError(f"Unknown provider: {provider}")


def call_openai(
    system_prompt: str,
    user_prompt: str,
    use_cache: bool = True,
    cache_write_only: bool = False,
    provider: Optional[str] = None,
    model_override: Optional[str] = None,
    temperature: Optional[float] = None,
    timeout_seconds: Optional[int] = None,
) -> dict:
    """
    Call LLM API (OpenAI, Gemini, Anthropic, or DeepSeek) with caching.
    
    Args:
        system_prompt: System message for the LLM
        user_prompt: User message with extraction request
        use_cache: Whether to use cached results (default: True)
        cache_write_only: If True, skip cache reads but still write results to cache
        provider: Override provider ("openai", "gemini", "anthropic", or "deepseek")
        timeout_seconds: Optional per-call timeout override.  Validation advisory
            calls use this to avoid inheriting extraction-scale timeouts.
        
    Returns:
        API response dict in OpenAI format
        
    Raises:
        ValueError: If API key is not set
        requests.HTTPError: If API request fails
    """
    # Determine which provider to use
    active_provider = provider or LLM_PROVIDER
    
    if active_provider == "openai":
        model = model_override or OPENAI_MODEL
        timeout = OPENAI_TIMEOUT_SECONDS
    elif active_provider == "gemini":
        model = model_override or GEMINI_MODEL
        timeout = GEMINI_TIMEOUT_SECONDS
    elif active_provider == "anthropic":
        model = model_override or ANTHROPIC_MODEL
        timeout = ANTHROPIC_TIMEOUT_SECONDS
    elif active_provider == "deepseek":
        model = model_override or DEEPSEEK_MODEL
        timeout = DEEPSEEK_TIMEOUT_SECONDS
    else:
        raise ValueError(f"Unknown provider: {active_provider}. Use 'openai', 'gemini', 'anthropic', or 'deepseek'")
    if timeout_seconds is not None:
        timeout = max(1, int(timeout_seconds))
    
    # Check cache first (cache key includes provider and temperature when set)
    # Skip cache read if cache_write_only is True
    cache_key_model = f"{active_provider}:{model}"
    if temperature is not None:
        cache_key_model += f":T{temperature}"
    prompt_hash = hashlib.md5((system_prompt + user_prompt).encode()).hexdigest()[:16]
    
    if use_cache and not cache_write_only:
        cached = get_gpt_cache(system_prompt, user_prompt, cache_key_model)
        if cached is not None:
            print(f"      [CACHE HIT] {active_provider.upper()}: {cache_key_model}")
            return cached
    
    # Log cache miss and network call
    if cache_write_only:
        print(f"      [CACHE SKIP] {active_provider.upper()}: {cache_key_model} (write-only mode)")
    else:
        print(f"      [CACHE MISS] {active_provider.upper()}: {cache_key_model} → Making API call...")
    
    # Call appropriate API with timing
    import time
    api_start_time = time.time()
    
    if active_provider == "openai":
        response = call_openai_api(system_prompt, user_prompt, model, timeout, temperature)
    elif active_provider == "gemini":
        response = call_gemini_api(system_prompt, user_prompt, model, timeout, temperature)
    elif active_provider == "anthropic":
        response = call_anthropic_api(system_prompt, user_prompt, model, timeout, temperature)
    else:  # deepseek
        response = call_deepseek_api(system_prompt, user_prompt, model, timeout, temperature)
    
    api_duration_ms = int((time.time() - api_start_time) * 1000)
    print(f"      [API CALL] {active_provider.upper()}: {model} completed in {api_duration_ms}ms")
    
    # Cache the result (write even if cache_write_only)
    if use_cache or cache_write_only:
        set_gpt_cache(system_prompt, user_prompt, cache_key_model, response)
    
    return response
