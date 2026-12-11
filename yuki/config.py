"""Yuki ayarları. Hepsi ortam değişkenleriyle değiştirilebilir."""

import os
from dataclasses import dataclass, field
from pathlib import Path


def _env_bool(name: str, default: bool) -> bool:
    value = os.environ.get(name)
    if value is None:
        return default
    return value.strip().lower() in ("1", "true", "yes", "evet", "on")


@dataclass
class Config:
    # Ollama'daki model etiketi. `ollama list` ile kendi etiketinizi kontrol edin.
    model: str = field(default_factory=lambda: os.environ.get("YUKI_MODEL", "qwen3.5:0.8b"))
    ollama_url: str = field(
        default_factory=lambda: os.environ.get("OLLAMA_HOST", "http://localhost:11434").rstrip("/")
    )
    # Küçük modellerde "düşünme" modu yavaş ve gereksiz; varsayılan kapalı.
    think: bool = field(default_factory=lambda: _env_bool("YUKI_THINK", False))
    temperature: float = field(default_factory=lambda: float(os.environ.get("YUKI_TEMPERATURE", "0.6")))
    context_tokens: int = field(default_factory=lambda: int(os.environ.get("YUKI_NUM_CTX", "8192")))

    memory_file: Path = field(
        default_factory=lambda: Path(
            os.environ.get("YUKI_MEMORY_FILE", Path.home() / ".yuki" / "hafiza.json")
        )
    )
    # Bağlama en fazla kaç anı eklenir (küçük model için bağlamı şişirmemek adına).
    max_memories_in_prompt: int = field(
        default_factory=lambda: int(os.environ.get("YUKI_MAX_MEMORIES", "15"))
    )
    # Sohbet geçmişinde tutulan son mesaj sayısı.
    history_messages: int = field(default_factory=lambda: int(os.environ.get("YUKI_HISTORY", "12")))

    search_results: int = field(default_factory=lambda: int(os.environ.get("YUKI_SEARCH_RESULTS", "5")))
    pages_to_read: int = field(default_factory=lambda: int(os.environ.get("YUKI_PAGES", "3")))
    chars_per_page: int = field(default_factory=lambda: int(os.environ.get("YUKI_PAGE_CHARS", "2000")))
    search_region: str = field(default_factory=lambda: os.environ.get("YUKI_REGION", "tr-tr"))
