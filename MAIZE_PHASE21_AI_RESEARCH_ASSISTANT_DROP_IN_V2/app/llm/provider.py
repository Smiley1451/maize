from __future__ import annotations
import json, time, os
import httpx
try:
    from openai import OpenAI
except ImportError:
    OpenAI = None
from ..config import LLM_PROVIDER, LLM_BASE_URL, LLM_API_KEY, LLM_MODEL

class LLMError(RuntimeError): pass

class BaseProvider:
    def available(self)->bool: return False
    def chat(self, messages:list[dict], temperature:float=0.1)->str: raise LLMError("Provider unavailable")

class GroqProvider(BaseProvider):
    def __init__(self):
        if OpenAI is None:
            raise LLMError("openai library not installed. Please run pip install openai.")
        self.client = OpenAI(
            api_key=LLM_API_KEY or os.environ.get("GROQ_API_KEY"),
            base_url=LLM_BASE_URL or "https://api.groq.com/openai/v1",
        )
        self.model = LLM_MODEL or "openai/gpt-oss-20b"

    def available(self) -> bool:
        return bool(LLM_API_KEY or os.environ.get("GROQ_API_KEY"))

    def chat(self, messages: list[dict], temperature: float = 0.1) -> str:
        prompt = ""
        for m in messages:
            prompt += f"{m['role'].upper()}: {m['content']}\n\n"
        
        try:
            # Use the user's requested snippet API
            response = self.client.responses.create(
                input=prompt,
                model=self.model,
            )
            return response.output_text
        except Exception as exc:
            # Fallback to standard chat completions if responses.create is not supported for the specific model or version
            try:
                # Strip 'openai/' prefix if it's not actually an OpenAI model but we're using their SDK for Groq
                model_to_use = self.model
                if model_to_use.startswith("openai/"):
                     # Some implementations might need this, but we'll try exactly as requested first
                     pass
                
                r = self.client.chat.completions.create(
                    model=model_to_use,
                    messages=messages,
                    temperature=temperature
                )
                return r.choices[0].message.content
            except Exception as exc2:
                raise LLMError(f"Groq API Error: {exc} | Fallback Error: {exc2}")

class OpenAICompatibleProvider(BaseProvider):
    def available(self)->bool: return bool(LLM_BASE_URL and LLM_MODEL and LLM_API_KEY)
    def chat(self, messages, temperature=0.1):
        if not self.available(): raise LLMError("OpenAI-compatible provider not configured")
        headers={"Authorization":f"Bearer {LLM_API_KEY}","Content-Type":"application/json"}
        payload={"model":LLM_MODEL,"messages":messages,"temperature":temperature}
        url=LLM_BASE_URL+"/chat/completions" if not LLM_BASE_URL.endswith("/chat/completions") else LLM_BASE_URL
        r=httpx.post(url,headers=headers,json=payload,timeout=60)
        r.raise_for_status(); data=r.json()
        try: return data["choices"][0]["message"]["content"] or ""
        except Exception as exc: raise LLMError(f"Unexpected LLM response: {exc}")

class ProviderFactory:
    @staticmethod
    def get():
        if LLM_PROVIDER == "groq":
            p = GroqProvider()
            return p if p.available() else None
        if LLM_PROVIDER in {"openai","openai_compatible","ollama","local"} and LLM_PROVIDER!="local":
            p=OpenAICompatibleProvider()
            return p if p.available() else None
        return None
