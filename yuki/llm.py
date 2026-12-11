"""Ollama sohbet API'si için küçük istemci."""

import json
from collections.abc import Iterator

import requests

from .config import Config


class LLMError(RuntimeError):
    pass


class OllamaClient:
    def __init__(self, config: Config):
        self.config = config
        self._send_think = True

    def _payload(self, messages: list[dict], stream: bool) -> dict:
        payload = {
            "model": self.config.model,
            "messages": messages,
            "stream": stream,
            "options": {
                "temperature": self.config.temperature,
                "num_ctx": self.config.context_tokens,
            },
        }
        if self._send_think:
            payload["think"] = self.config.think
        return payload

    def _post(self, messages: list[dict], stream: bool) -> requests.Response:
        url = f"{self.config.ollama_url}/api/chat"
        try:
            resp = requests.post(url, json=self._payload(messages, stream), stream=stream, timeout=300)
            if resp.status_code == 400 and self._send_think and "think" in resp.text.lower():
                # Eski Ollama sürümleri / düşünme desteklemeyen modeller.
                self._send_think = False
                resp = requests.post(url, json=self._payload(messages, stream), stream=stream, timeout=300)
        except requests.ConnectionError as exc:
            raise LLMError(
                f"Ollama'ya bağlanılamadı ({self.config.ollama_url}). `ollama serve` çalışıyor mu?"
            ) from exc
        if resp.status_code == 404:
            raise LLMError(
                f"'{self.config.model}' modeli bulunamadı. `ollama pull {self.config.model}` "
                "komutunu çalıştırın ya da YUKI_MODEL ile doğru etiketi verin."
            )
        if resp.status_code >= 400:
            raise LLMError(f"Ollama hatası {resp.status_code}: {resp.text[:300]}")
        return resp

    def chat(self, messages: list[dict]) -> str:
        resp = self._post(messages, stream=False)
        return resp.json().get("message", {}).get("content", "").strip()

    def stream(self, messages: list[dict]) -> Iterator[str]:
        resp = self._post(messages, stream=True)
        for line in resp.iter_lines():
            if not line:
                continue
            data = json.loads(line)
            if "error" in data:
                raise LLMError(data["error"])
            chunk = data.get("message", {}).get("content", "")
            if chunk:
                yield chunk
            if data.get("done"):
                break
