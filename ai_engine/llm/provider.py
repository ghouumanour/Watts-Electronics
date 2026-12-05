from __future__ import annotations

import logging
from abc import ABC, abstractmethod

import httpx

from app.core.config import Settings, get_settings

logger = logging.getLogger("watts_copilot")


class LLMProvider(ABC):
    """Interchangeable LLM provider interface (Gemini API / Ollama / Local Demo)."""

    mode_name: str = "base"

    @abstractmethod
    def generate_text(self, system_prompt: str, user_prompt: str, temperature: float = 0.1) -> str:
        raise NotImplementedError


class LocalDemoLLMProvider(LLMProvider):
    """
    Deterministic grounded fallback when no external API key or local Ollama is configured.
    Strictly formats verified backend results without inventing any metrics.
    """

    mode_name = "local_demo"

    def generate_text(self, system_prompt: str, user_prompt: str, temperature: float = 0.1) -> str:
        return user_prompt


class GeminiLLMProvider(LLMProvider):
    """Google Gemini API provider using GEMINI_API_KEY from environment (never hardcoded)."""

    mode_name = "gemini"

    def __init__(self, api_key: str, model: str = "gemini-2.5-flash") -> None:
        self.api_key = api_key
        self.model = model

    def generate_text(self, system_prompt: str, user_prompt: str, temperature: float = 0.1) -> str:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent"
        payload = {
            "system_instruction": {"parts": [{"text": system_prompt}]},
            "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
            "generationConfig": {"temperature": temperature, "maxOutputTokens": 1024},
        }
        try:
            with httpx.Client(timeout=15.0) as client:
                resp = client.post(url, params={"key": self.api_key}, json=payload)
                resp.raise_for_status()
                data = resp.json()
                candidates = data.get("candidates") or []
                if candidates:
                    parts = candidates[0].get("content", {}).get("parts", [])
                    text = "".join(p.get("text", "") for p in parts).strip()
                    if text:
                        return text
        except Exception as exc:
            logger.warning("Gemini API fallback toward local_demo (%s)", type(exc).__name__)
        return LocalDemoLLMProvider().generate_text(system_prompt, user_prompt, temperature)


class OllamaLLMProvider(LLMProvider):
    """Local Ollama LLM provider for offline execution."""

    mode_name = "ollama"

    def __init__(self, base_url: str = "http://localhost:11434", model: str = "llama3.2") -> None:
        self.base_url = base_url.rstrip("/")
        self.model = model

    def generate_text(self, system_prompt: str, user_prompt: str, temperature: float = 0.1) -> str:
        payload = {
            "model": self.model,
            "prompt": f"{system_prompt}\n\nQuestion:\n{user_prompt}",
            "stream": False,
            "options": {"temperature": temperature},
        }
        try:
            with httpx.Client(timeout=20.0) as client:
                resp = client.post(f"{self.base_url}/api/generate", json=payload)
                resp.raise_for_status()
                text = (resp.json().get("response") or "").strip()
                if text:
                    return text
        except Exception as exc:
            logger.warning("Ollama fallback toward local_demo (%s)", type(exc).__name__)
        return LocalDemoLLMProvider().generate_text(system_prompt, user_prompt, temperature)


def get_llm_provider(settings: Settings | None = None) -> LLMProvider:
    cfg = settings or get_settings()
    mode = cfg.LLM_PROVIDER.lower()
    if mode == "gemini":
        if cfg.GEMINI_API_KEY.strip():
            return GeminiLLMProvider(cfg.GEMINI_API_KEY.strip(), cfg.GEMINI_MODEL)
        return LocalDemoLLMProvider()
    if mode == "ollama":
        return OllamaLLMProvider(cfg.OLLAMA_BASE_URL, cfg.OLLAMA_MODEL)
    if mode == "local_demo":
        return LocalDemoLLMProvider()
    if cfg.GEMINI_API_KEY.strip():
        return GeminiLLMProvider(cfg.GEMINI_API_KEY.strip(), cfg.GEMINI_MODEL)
    return LocalDemoLLMProvider()


def synthesize_grounded_response(
    provider: LLMProvider,
    question: str,
    verified_facts_text: str,
) -> tuple[str, str]:
    """
    Uses external/local LLM only to rephrase already-computed verified facts.
    If local_demo is active, returns the verified factual synthesis directly.
    """
    if isinstance(provider, LocalDemoLLMProvider):
        return verified_facts_text, provider.mode_name

    system_prompt = (
        "Tu es Watts AI Copilot. Réponds uniquement en français, de manière claire et concise, "
        "en te basant STRICTEMENT sur les données vérifiées fournies ci-dessous. "
        "N'invente JAMAIS aucun chiffre, produit ou valeur absente des faits fournis."
    )
    user_prompt = f"Question utilisateur : {question}\n\nFaits vérifiés calculés par le système :\n{verified_facts_text}"
    reply = provider.generate_text(system_prompt, user_prompt, temperature=0.1)
    if reply == user_prompt:
        return verified_facts_text, "local_demo"
    return reply, provider.mode_name
