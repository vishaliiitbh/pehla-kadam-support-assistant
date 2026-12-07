"""Hugging Face Inference Providers client (OpenAI-compatible chat endpoint)."""
import json
import urllib.error
import urllib.request
from .config import DEFAULT_MODEL, HF_API_BASE

class HuggingFaceLLM:
    def __init__(self, token="", model=DEFAULT_MODEL, timeout=90):
        self.token = token.strip()
        self.model = model
        self.timeout = timeout
        self.input_tokens = 0
        self.output_tokens = 0
        self.requests = 0

    def chat(self, messages, max_tokens=500, temperature=0.1):
        if not self.token:
            raise RuntimeError("Hugging Face token is not configured.")
        payload = {
            "model": self.model,
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": temperature,
        }
        request = urllib.request.Request(
            HF_API_BASE,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {self.token}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                data = json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")[:800]
            raise RuntimeError(f"Hugging Face API HTTP {exc.code}: {detail}") from exc
        except urllib.error.URLError as exc:
            raise RuntimeError(f"Could not reach Hugging Face: {exc.reason}") from exc

        usage = data.get("usage") or {}
        self.input_tokens += int(usage.get("prompt_tokens", 0) or 0)
        self.output_tokens += int(usage.get("completion_tokens", 0) or 0)
        self.requests += 1
        choices = data.get("choices") or []
        if not choices:
            raise RuntimeError("Hugging Face returned no completion choices.")
        return choices[0]["message"]["content"].strip()
