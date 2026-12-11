"""Kalıcı hafıza: yalnızca kullanıcının açıkça söylediği bilgiler saklanır.

Unutulan bilgiler dosyadan tamamen silinir (arşiv/çöp kutusu yok), böylece
hafıza dosyası yer kaplamaz.
"""

import json
import os
import tempfile
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path

from .text import normalize, similarity


@dataclass
class Memory:
    id: int
    text: str
    created: str


class MemoryStore:
    def __init__(self, path: Path):
        self.path = Path(path)
        self.items: list[Memory] = []
        self._load()

    # -- dosya işlemleri -------------------------------------------------
    def _load(self) -> None:
        if not self.path.exists():
            return
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
            self.items = [Memory(**item) for item in data.get("memories", [])]
        except (json.JSONDecodeError, TypeError, KeyError):
            backup = self.path.with_suffix(".bozuk.json")
            self.path.replace(backup)
            self.items = []

    def _save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = {"memories": [asdict(m) for m in self.items]}
        # Atomik yazım: önce geçici dosya, sonra yerine taşı.
        fd, tmp = tempfile.mkstemp(dir=self.path.parent, prefix=".hafiza-", suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(payload, f, ensure_ascii=False, separators=(",", ":"))
            os.replace(tmp, self.path)
        except BaseException:
            if os.path.exists(tmp):
                os.unlink(tmp)
            raise

    # -- işlemler ---------------------------------------------------------
    def add(self, text: str) -> tuple[Memory, bool]:
        """Bilgiyi ekler. Aynısı zaten varsa (mevcut, False) döner."""
        text = " ".join(text.split())
        key = normalize(text)
        for m in self.items:
            if normalize(m.text) == key:
                return m, False
        next_id = max((m.id for m in self.items), default=0) + 1
        memory = Memory(id=next_id, text=text, created=datetime.now().isoformat(timespec="seconds"))
        self.items.append(memory)
        self._save()
        return memory, True

    def find(self, query: str, threshold: float = 0.5) -> list[Memory]:
        """Sorguya uyan anıları, en iyi eşleşme önce olacak şekilde döner."""
        query = query.strip()
        if query.lstrip("#").isdigit():
            wanted = int(query.lstrip("#"))
            return [m for m in self.items if m.id == wanted]
        scored = [(similarity(query, m.text), m) for m in self.items]
        scored = [(s, m) for s, m in scored if s >= threshold]
        scored.sort(key=lambda pair: pair[0], reverse=True)
        return [m for _, m in scored]

    def remove(self, ids: list[int]) -> list[Memory]:
        wanted = set(ids)
        removed = [m for m in self.items if m.id in wanted]
        if removed:
            self.items = [m for m in self.items if m.id not in wanted]
            self._save()
        return removed

    def clear(self) -> int:
        count = len(self.items)
        self.items = []
        if self.path.exists():
            self.path.unlink()
        return count

    def relevant(self, message: str, limit: int) -> list[Memory]:
        """Bağlama eklenecek anılar: azsa hepsi, çoksa mesajla en ilgili olanlar."""
        if len(self.items) <= limit:
            return list(self.items)
        scored = sorted(
            self.items,
            key=lambda m: (similarity(message, m.text), m.id),
            reverse=True,
        )
        return scored[:limit]

    def __len__(self) -> int:
        return len(self.items)
