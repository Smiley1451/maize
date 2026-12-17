from __future__ import annotations
import json, time, os
import httpx
try:
    from openai import OpenAI
except ImportError:
    OpenAI = None

# In the integrated version, we'll try to get these from environment directly 
# or use defaults that match the user's setup.
LLM_PROVIDER = os.getenv("MAIZE_LLM_PROVIDER", "groq").lower()
LLM_BASE_URL = (os.getenv("MAIZE_LLM_BASE_URL", "https://api.groq.com/openai/v1") or "").rstrip("/")
LLM_API_KEY = os.getenv("MAIZE_LLM_API_KEY", "") or os.getenv("GROQ_API_KEY", "")
LLM_MODEL = os.getenv("MAIZE_LLM_MODEL", "llama-3.3-70b-versatile")
LLM_TIMEOUT = float(os.getenv("MAIZE_LLM_TIMEOUT", "30.0"))

class LLMError(RuntimeError):
    pass

class BaseProvider:
    def available(self) -> bool:
        return False

    def chat(self, messages: list[dict], temperature: float = 0.1) -> str:
        raise LLMError("Provider unavailable")

class GroqProvider(BaseProvider):
    def __init__(self):
        if OpenAI is None:
            raise LLMError("openai library not installed. Please install openai.")
        self.api_key = os.getenv("MAIZE_LLM_API_KEY", "") or os.getenv("GROQ_API_KEY", "")
        self.base_url = (os.getenv("MAIZE_LLM_BASE_URL", "https://api.groq.com/openai/v1") or "").rstrip("/")
        self.model = os.getenv("MAIZE_LLM_MODEL", "llama-3.3-70b-versatile")
        self.timeout = LLM_TIMEOUT
        self.client = OpenAI(
            api_key=self.api_key or "missing_key",
            base_url=self.base_url,
            timeout=self.timeout,
        )

    def available(self) -> bool:
        return bool(self.api_key and self.api_key != "missing_key")

    def chat(self, messages: list[dict], temperature: float = 0.1) -> str:
        if not self.available():
            raise LLMError("Groq API key not configured. Set GROQ_API_KEY or MAIZE_LLM_API_KEY.")
        try:
            r = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=temperature,
                timeout=self.timeout,
            )
            if not r.choices or not r.choices[0].message:
                raise LLMError("Groq response choices are empty.")
            content = r.choices[0].message.content
            if not content:
                raise LLMError("Empty text returned by Groq LLM.")
            return content.strip()
        except Exception as exc:
            raise LLMError(f"Groq API Error: {exc}")

class OpenAICompatibleProvider(BaseProvider):
    def __init__(self):
        self.api_key = os.getenv("MAIZE_LLM_API_KEY", "") or os.getenv("GROQ_API_KEY", "")
        self.base_url = (os.getenv("MAIZE_LLM_BASE_URL", "") or "").rstrip("/")
        self.model = os.getenv("MAIZE_LLM_MODEL", "llama-3.3-70b-versatile")
        self.timeout = LLM_TIMEOUT

    def available(self) -> bool:
        return bool(self.base_url and self.model and self.api_key)

    def chat(self, messages: list[dict], temperature: float = 0.1) -> str:
        if not self.available():
            raise LLMError("OpenAI-compatible provider not configured.")
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
        }
        url = self.base_url + "/chat/completions" if not self.base_url.endswith("/chat/completions") else self.base_url
        try:
            r = httpx.post(url, headers=headers, json=payload, timeout=self.timeout)
            r.raise_for_status()
            data = r.json()
            content = data.get("choices", [{}])[0].get("message", {}).get("content", "")
            if not content:
                raise LLMError("Empty response text from OpenAI-compatible endpoint.")
            return str(content).strip()
        except Exception as exc:
            raise LLMError(f"LLM synthesis error: {exc}")

class ProviderFactory:
    @staticmethod
    def get() -> BaseProvider | None:
        provider_name = os.getenv("MAIZE_LLM_PROVIDER", "groq").lower()
        if provider_name == "groq":
            try:
                p = GroqProvider()
                return p if p.available() else None
            except Exception:
                return None
        if provider_name in {"openai", "openai_compatible", "ollama", "local"} and provider_name != "local":
            try:
                p = OpenAICompatibleProvider()
                return p if p.available() else None
            except Exception:
                return None
        return None
