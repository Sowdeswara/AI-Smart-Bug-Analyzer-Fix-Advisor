"""
llm_service.py

Production-ready LLM integration service supporting multiple providers
(Google Gemini, OpenAI, Generic API) with seamless fallback to deterministic reasoning.

Grounding Principle:
  All LLM calls receive the existing context (submission, triage output,
  log analysis output, and historical bug matches) and reason strictly on that
  grounded context. No additional retrieval or embedding generation is performed.
"""

from __future__ import annotations

import json
import logging
import os
import re
from typing import Any, Dict, List, Optional

from config import settings

logger = logging.getLogger("ai_bug_analyzer.llm_service")


def get_configured_provider() -> str:
    """Return the active LLM provider based on configuration and environment variables."""
    provider = (settings.LLM_PROVIDER or "auto").lower()
    
    gemini_key = settings.GEMINI_API_KEY or os.environ.get("GEMINI_API_KEY")
    openai_key = settings.OPENAI_API_KEY or os.environ.get("OPENAI_API_KEY")
    xai_key = settings.XAI_API_KEY or os.environ.get("XAI_API_KEY")
    generic_key = settings.LLM_API_KEY or os.environ.get("LLM_API_KEY")

    if provider == "gemini" and gemini_key:
        return "gemini"
    if provider == "xai" and xai_key:
        return "xai"
    if provider == "openai" and openai_key:
        return "openai"
    
    # Auto-detection
    if gemini_key:
        return "gemini"
    if xai_key:
        return "xai"
    if openai_key:
        return "openai"
    if generic_key:
        return "generic"
    
    return "none"


def is_llm_configured() -> bool:
    """Check if any valid LLM credentials are configured."""
    return get_configured_provider() != "none"


def generate_completion(
    prompt: str,
    system_prompt: Optional[str] = None,
    temperature: Optional[float] = None,
    max_tokens: Optional[int] = None,
) -> Optional[str]:
    """
    Generate completion using the configured LLM provider.
    Returns None if no LLM is configured or if the call fails, allowing
    deterministic fallback.
    """
    provider = get_configured_provider()
    if provider == "none":
        logger.debug("No LLM provider configured. Operating in deterministic rule-based mode.")
        return None

    temp = temperature if temperature is not None else settings.LLM_TEMPERATURE
    max_tok = max_tokens if max_tokens is not None else settings.LLM_MAX_TOKENS

    try:
        if provider == "gemini":
            return _call_gemini(prompt, system_prompt, temp, max_tok)
        elif provider == "xai":
            return _call_xai(prompt, system_prompt, temp, max_tok)
        elif provider == "openai":
            return _call_openai(prompt, system_prompt, temp, max_tok)
        else:
            logger.info("Generic LLM provider configured but no custom handler; skipping.")
            return None
    except Exception as exc:
        logger.warning("LLM completion call failed (%s: %s). Falling back to rule-based reasoning.", type(exc).__name__, exc)
        return None


def _call_gemini(
    prompt: str,
    system_prompt: Optional[str],
    temperature: float,
    max_tokens: int,
) -> Optional[str]:
    """Invoke Google Gemini using google-generativeai or google-genai if installed."""
    api_key = settings.GEMINI_API_KEY or os.environ.get("GEMINI_API_KEY") or settings.LLM_API_KEY or os.environ.get("LLM_API_KEY")
    if not api_key:
        return None

    model_name = settings.LLM_MODEL or "gemini-3.5-flash"

    try:
        # Try google.generativeai package
        import google.generativeai as genai  # type: ignore

        genai.configure(api_key=api_key)
        
        generation_config = {
            "temperature": temperature,
            "max_output_tokens": max_tokens,
        }
        
        model = genai.GenerativeModel(
            model_name=model_name,
            system_instruction=system_prompt if system_prompt else None,
            generation_config=generation_config,
        )
        
        response = model.generate_content(prompt)
        if response and response.text:
            return response.text.strip()
    except ImportError:
        logger.debug("google-generativeai package not installed; checking urllib/requests REST API.")
        return _call_gemini_rest(prompt, system_prompt, api_key, model_name, temperature, max_tokens)
    
    return None


def _call_gemini_rest(
    prompt: str,
    system_prompt: Optional[str],
    api_key: str,
    model_name: str,
    temperature: float,
    max_tokens: int,
) -> Optional[str]:
    """REST API fallback for Gemini without SDK dependency."""
    try:
        import urllib.request
        import urllib.error

        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={api_key}"
        
        contents = []
        if system_prompt:
            contents.append({"role": "user", "parts": [{"text": f"System Instruction: {system_prompt}"}]})
            contents.append({"role": "model", "parts": [{"text": "Understood. I will follow the instructions."}]})
        
        contents.append({"role": "user", "parts": [{"text": prompt}]})

        payload = {
            "contents": contents,
            "generationConfig": {
                "temperature": temperature,
                "maxOutputTokens": max_tokens,
            },
        }

        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )

        with urllib.request.urlopen(req, timeout=60) as response:
            result = json.loads(response.read().decode("utf-8"))
            candidates = result.get("candidates", [])
            if candidates:
                parts = candidates[0].get("content", {}).get("parts", [])
                if parts:
                    return parts[0].get("text", "").strip()
    except urllib.error.HTTPError as err:
        error_body = err.read().decode("utf-8") if hasattr(err, "read") else ""
        logger.warning("Gemini REST API HTTP Error %s: %s", err.code, error_body)
        raise
    except Exception as err:
        logger.warning("Gemini REST API call failed: %s", err)
        raise

    return None


def _call_openai(
    prompt: str,
    system_prompt: Optional[str],
    temperature: float,
    max_tokens: int,
) -> Optional[str]:
    """Invoke OpenAI API using openai package or REST fallback."""
    api_key = settings.OPENAI_API_KEY or os.environ.get("OPENAI_API_KEY") or settings.LLM_API_KEY or os.environ.get("LLM_API_KEY")
    if not api_key:
        return None

    model_name = settings.LLM_MODEL or "gpt-4o-mini"

    messages = []
    if system_prompt:
        messages.append({"role": "system", "content": system_prompt})
    messages.append({"role": "user", "content": prompt})

    try:
        import openai  # type: ignore

        client = openai.OpenAI(api_key=api_key)
        response = client.chat.completions.create(
            model=model_name,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
        )
        if response.choices and response.choices[0].message.content:
            return response.choices[0].message.content.strip()
    except ImportError:
        logger.debug("openai package not installed; checking urllib REST API.")
        return _call_openai_rest(messages, api_key, model_name, temperature, max_tokens)
    except Exception as e:
        logger.warning("OpenAI SDK call failed: %s", e)
        return None

    return None


def _call_openai_rest(
    messages: List[Dict[str, str]],
    api_key: str,
    model_name: str,
    temperature: float,
    max_tokens: int,
) -> Optional[str]:
    """REST API fallback for OpenAI without SDK dependency."""
    try:
        import urllib.request

        url = "https://api.openai.com/v1/chat/completions"
        payload = {
            "model": model_name,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }

        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {api_key}",
            },
            method="POST",
        )

        with urllib.request.urlopen(req, timeout=60) as response:
            result = json.loads(response.read().decode("utf-8"))
            choices = result.get("choices", [])
            if choices:
                return choices[0].get("message", {}).get("content", "").strip()
    except Exception as err:
        logger.warning("OpenAI REST API call failed: %s", err)
        return None

    return None


def _call_xai(
    prompt: str,
    system_prompt: Optional[str],
    temperature: float,
    max_tokens: int,
) -> Optional[str]:
    """Invoke xAI API using openai package or REST fallback."""
    api_key = settings.XAI_API_KEY or os.environ.get("XAI_API_KEY")
    if not api_key:
        return None

    model_name = settings.XAI_MODEL or "grok-beta"

    messages = []
    if system_prompt:
        messages.append({"role": "system", "content": system_prompt})
    messages.append({"role": "user", "content": prompt})

    try:
        import openai  # type: ignore

        client = openai.OpenAI(api_key=api_key, base_url="https://api.x.ai/v1")
        response = client.chat.completions.create(
            model=model_name,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
        )
        if response.choices and response.choices[0].message.content:
            return response.choices[0].message.content.strip()
    except ImportError:
        logger.debug("openai package not installed; checking urllib REST API for xAI.")
        return _call_xai_rest(messages, api_key, model_name, temperature, max_tokens)
    except Exception as e:
        logger.warning("xAI SDK call failed: %s", e)
        return None

    return None


def _call_xai_rest(
    messages: List[Dict[str, str]],
    api_key: str,
    model_name: str,
    temperature: float,
    max_tokens: int,
) -> Optional[str]:
    """REST API fallback for xAI without SDK dependency."""
    try:
        import urllib.request

        url = "https://api.x.ai/v1/chat/completions"
        payload = {
            "model": model_name,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }

        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {api_key}",
            },
            method="POST",
        )

        with urllib.request.urlopen(req, timeout=60) as response:
            result = json.loads(response.read().decode("utf-8"))
            choices = result.get("choices", [])
            if choices:
                return choices[0].get("message", {}).get("content", "").strip()
    except Exception as err:
        logger.warning("xAI REST API call failed: %s", err)
        return None

    return None


def parse_json_response(raw_text: str) -> Optional[Dict[str, Any]]:
    """Extract and parse JSON object from LLM response text."""
    if not raw_text:
        return None

    # Try direct parse
    try:
        return json.loads(raw_text)
    except Exception:
        pass

    # Try markdown json block
    match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", raw_text, re.DOTALL)
    if match:
        try:
            return json.loads(match.group(1))
        except Exception:
            pass

    # Try isolating outer curly braces
    start = raw_text.find("{")
    end = raw_text.rfind("}")
    if start != -1 and end != -1 and end > start:
        try:
            return json.loads(raw_text[start : end + 1])
        except Exception:
            pass

    return None

