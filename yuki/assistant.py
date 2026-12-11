"""Yuki'nin beyni: niyete göre araştırır, hatırlar, unutur ya da sohbet eder."""

from collections.abc import Iterator
from datetime import datetime

from . import research
from .config import Config
from .intents import Intent, parse
from .llm import LLMError, OllamaClient
from .memory import Memory, MemoryStore
from .text import similarity, tr_lower

HELP = """Komutlar (doğal cümleler de olur):
  /ara <konu>        İnternette araştırır      ör. "yapay zeka haberlerini araştır"
  /hatirla <bilgi>   Hafızaya kaydeder         ör. "Hatırla: kedimin adı Pamuk"
  /unut <konu|#no>   Hafızadan tamamen siler   ör. "kedimle ilgili bilgiyi unut"
  /unut hepsi        Tüm hafızayı siler
  /hafiza            Hafızadakileri listeler
  /temizle           Sohbet geçmişini sıfırlar (hafıza kalır)
  /cikis             Çıkış"""

SYSTEM_PROMPT = """Sen Yuki'sin: yardımsever, kısa ve net cevap veren bir Türkçe asistan.
Bugünün tarihi: {date}.
Kullanıcıyla aynı dilde cevap ver. Bilmediğin bir şeyi uydurma; gerekirse
kullanıcıya "/ara <konu>" yazarak internette araştırma yaptırabileceğini söyle.
{memories}"""

YES = {"evet", "e", "olur", "tamam", "hepsi", "hepsini", "sil", "evet sil", "yes", "y"}
NO = {"hayır", "hayir", "h", "vazgeç", "vazgec", "iptal", "no", "n"}


class Assistant:
    def __init__(self, config: Config | None = None, llm=None, memory: MemoryStore | None = None,
                 searcher=None):
        self.config = config or Config()
        self.llm = llm or OllamaClient(self.config)
        self.memory = memory or MemoryStore(self.config.memory_file)
        self.searcher = searcher or research.gather
        self.history: list[dict] = []
        # Birden fazla eşleşmede kullanıcı onayı beklenirken saklanan adaylar.
        self._pending_forget: list[Memory] | None = None
        self._pending_forget_all = False

    # -- genel giriş noktası ---------------------------------------------
    def handle(self, message: str) -> Iterator[str]:
        """Mesajı işler; cevabı parça parça (stream) döner."""
        if self._pending_forget is not None or self._pending_forget_all:
            yield from self._resolve_pending(message)
            return

        intent = parse(message)
        handler = {
            "research": self._research,
            "remember": self._remember,
            "forget": self._forget,
            "forget_all": self._forget_all,
            "list": self._list,
            "help": lambda _: iter([HELP]),
            "reset": self._reset,
        }.get(intent.kind)
        if handler is None:
            yield from self._chat(intent.arg or message)
        else:
            yield from handler(intent)

    # -- sohbet -------------------------------------------------------------
    def _system_message(self, message: str) -> dict:
        memories = self.memory.relevant(message, self.config.max_memories_in_prompt)
        if memories:
            lines = "\n".join(f"- {m.text}" for m in memories)
            block = ("\nKullanıcının sana özellikle hatırlamanı söylediği bilgiler "
                     "(gerektiğinde kullan):\n" + lines)
        else:
            block = ""
        date = datetime.now().strftime("%d.%m.%Y")
        return {"role": "system", "content": SYSTEM_PROMPT.format(date=date, memories=block)}

    def _ask(self, user_content: str, record_as: str | None = None) -> Iterator[str]:
        history = self.history[-self.config.history_messages:]
        messages = [self._system_message(user_content), *history,
                    {"role": "user", "content": user_content}]
        parts: list[str] = []
        try:
            for chunk in self.llm.stream(messages):
                parts.append(chunk)
                yield chunk
        except LLMError as exc:
            yield f"\n[Hata] {exc}"
            return
        answer = "".join(parts).strip()
        self.history.append({"role": "user", "content": record_as or user_content})
        self.history.append({"role": "assistant", "content": answer})
        self.history = self.history[-self.config.history_messages:]

    def _chat(self, message: str) -> Iterator[str]:
        if not message.strip():
            return
        yield from self._ask(message)

    def _reset(self, _: Intent) -> Iterator[str]:
        self.history.clear()
        yield "Sohbet geçmişi temizlendi. (Hafızadaki bilgiler duruyor.)"

    # -- araştırma ----------------------------------------------------------
    def _research(self, intent: Intent) -> Iterator[str]:
        topic = intent.arg
        if not topic:
            yield "Neyi araştırmamı istersin? Örnek: /ara Türkiye'de güneş enerjisi"
            return
        yield f"🔎 \"{topic}\" araştırılıyor...\n"
        try:
            sources = self.searcher(topic, self.config)
        except research.SearchError as exc:
            yield f"[Hata] {exc}"
            return
        if not sources:
            yield "İnternette sonuç bulamadım. Farklı kelimelerle denemek ister misin?"
            return
        yield f"📄 {len(sources)} kaynak bulundu, özetleniyor...\n\n"
        prompt = research.build_research_prompt(topic, sources)
        yield from self._ask(prompt, record_as=f"İnternette şunu araştır: {topic}")
        source_list = "\n".join(f"[{i}] {s.title} — {s.url}" for i, s in enumerate(sources, 1))
        yield f"\n\nKaynaklar:\n{source_list}"
        if self.history:
            self.history[-1]["content"] += f"\n\nKaynaklar:\n{source_list}"

    # -- hafıza ---------------------------------------------------------------
    def _remember(self, intent: Intent) -> Iterator[str]:
        if not intent.arg:
            yield "Neyi hatırlamamı istersin? Örnek: /hatirla doğum günüm 3 Mart"
            return
        memory, created = self.memory.add(intent.arg)
        if created:
            yield f"🧠 Hafızama aldım (#{memory.id}): {memory.text}"
        else:
            yield f"Bunu zaten biliyorum (#{memory.id}): {memory.text}"

    def _list(self, _: Intent) -> Iterator[str]:
        if not self.memory.items:
            yield "Hafızam boş. \"Hatırla: ...\" diyerek bir şey kaydedebilirsin."
            return
        lines = "\n".join(f"  #{m.id}  {m.text}" for m in self.memory.items)
        yield f"Hafızamdakiler ({len(self.memory)}):\n{lines}"

    def _forget(self, intent: Intent) -> Iterator[str]:
        if not intent.arg:
            yield "Neyi unutmamı istersin? Örnek: /unut kedi  veya  /unut #3"
            return
        matches = self.memory.find(intent.arg)
        if not matches:
            yield (f"\"{intent.arg}\" ile ilgili bir şey hatırlamıyorum. "
                   "Hafızadakileri görmek için /hafiza yaz.")
            return
        if len(matches) == 1:
            yield from self._do_forget(matches)
            return
        self._pending_forget = matches
        lines = "\n".join(f"  #{m.id}  {m.text}" for m in matches)
        yield (f"Bununla ilgili {len(matches)} bilgi buldum:\n{lines}\n"
               "Hepsini sileyim mi? (evet / hayır / sadece silinecek numaralar, ör. 2 5)")

    def _forget_all(self, _: Intent) -> Iterator[str]:
        if not self.memory.items:
            yield "Hafızam zaten boş."
            return
        self._pending_forget_all = True
        yield f"Hafızamdaki {len(self.memory)} bilginin hepsini kalıcı olarak sileyim mi? (evet / hayır)"

    def _resolve_pending(self, message: str) -> Iterator[str]:
        answer = tr_lower(message.strip()).strip(".!")
        candidates = self._pending_forget or []
        delete_all = self._pending_forget_all
        self._pending_forget = None
        self._pending_forget_all = False

        if answer in NO:
            yield "Tamam, hiçbir şeyi silmedim."
            return
        if delete_all:
            if answer in YES:
                count = self.memory.clear()
                self.history.clear()
                yield f"🗑️ {count} bilginin hepsini unuttum. Hafızam artık boş."
            else:
                yield "Onay vermediğin için silmedim."
            return
        if answer in YES:
            yield from self._do_forget(candidates)
            return
        numbers = {int(tok.lstrip("#")) for tok in answer.replace(",", " ").split()
                   if tok.lstrip("#").isdigit()}
        chosen = [m for m in candidates if m.id in numbers]
        if chosen:
            yield from self._do_forget(chosen)
            return
        # Onay değilse normal mesaj olarak devam et.
        yield "(Silme işlemini iptal ettim.)\n"
        yield from self.handle(message)

    def forget_ids(self, ids: list[int]) -> list[Memory]:
        """Verilen numaralı bilgileri hafızadan ve sohbet geçmişinden siler."""
        removed = self.memory.remove(ids)
        # Sohbet geçmişinde de bu bilgiyi taşıyan mesajları çıkar ki model
        # unutulan şeyi bu oturumda tekrar kullanmasın.
        self.history = [
            msg for msg in self.history
            if not any(similarity(m.text, msg["content"]) >= 0.8 for m in removed)
        ]
        return removed

    def _do_forget(self, memories: list[Memory]) -> Iterator[str]:
        removed = self.forget_ids([m.id for m in memories])
        lines = "\n".join(f"  #{m.id}  {m.text}" for m in removed)
        yield f"🗑️ Unuttum ve hafızamdan tamamen sildim:\n{lines}"
