"""Kullanıcı mesajından niyeti çıkarır: araştır / hatırla / unut / sohbet.

1B'lik bir model araç çağırmada güvenilir olmadığı için bu kararı model değil,
bu kurallar veriyor. Hem `/komut` hem de doğal Türkçe ifadeler desteklenir.
"""

import re
from dataclasses import dataclass

from .text import tr_lower


@dataclass
class Intent:
    kind: str  # "research" | "remember" | "forget" | "forget_all" | "list" | "help" | "reset" | "quit" | "chat"
    arg: str = ""


_P = "[\\s:,;.\\-–—]*"  # ayraçlar
_END = r"[\s.!?]*$"

REMEMBER_HEAD = re.compile(
    r"^(?:lütfen\s+)?(?:şunu\s+|bunu\s+)?"
    r"(?:hatırla|aklında\s+tut|aklında\s+bulundur|unutma|not\s+al|kaydet|"
    r"hafızana\s+(?:al|ekle|kaydet|yaz))" + _P + r"(?P<arg>.+)$",
    re.IGNORECASE | re.DOTALL,
)
REMEMBER_TAIL = re.compile(
    r"^(?P<arg>.+?)[\s,;.\-–—]+(?:lütfen\s+)?(?:bunu\s+|bunları\s+)?"
    r"(?:hatırla|aklında\s+tut|aklında\s+bulundur|unutma|not\s+al|hafızana\s+(?:al|ekle|kaydet|yaz))"
    r"(?:\s+lütfen)?" + _END,
    re.IGNORECASE | re.DOTALL,
)

_FORGET_VERB = (
    r"(?:unut|hafızandan\s+(?:sil|çıkar|çıkart|kaldır)|aklından\s+(?:çıkar|çıkart|sil)|"
    r"hafızadan\s+(?:sil|çıkar|çıkart|kaldır))"
)
FORGET_ALL = re.compile(
    r"^(?:lütfen\s+)?(?:her\s*şeyi|hepsini|tüm\s+hafızanı|bütün\s+hafızanı|hafızanı)\s+"
    r"(?:unut|sil|temizle|boşalt)" + _END,
    re.IGNORECASE,
)
FORGET_HEAD = re.compile(
    r"^(?:lütfen\s+)?(?:şunu\s+)?" + _FORGET_VERB + r"(?![a-zçğıöşü])" + _P + r"(?P<arg>.+)$",
    re.IGNORECASE | re.DOTALL,
)
FORGET_TAIL = re.compile(
    r"^(?P<arg>.+?)\s+(?:lütfen\s+)?" + _FORGET_VERB + r"(?:\s+lütfen)?" + _END,
    re.IGNORECASE | re.DOTALL,
)

RESEARCH_HEAD = re.compile(
    r"^(?:lütfen\s+)?(?:internette\s+|webde\s+|nette\s+)?"
    r"(?:araştır|araştırma\s+yap|internette\s+ara|ara(?=\s*:)|google(?:la)?)" + _P + r"(?P<arg>.+)$",
    re.IGNORECASE | re.DOTALL,
)
RESEARCH_TAIL = re.compile(
    r"^(?P<arg>.+?)\s+(?:hakkında\s+|konusunda\s+|ile\s+ilgili\s+)?"
    r"(?:internette\s+|webde\s+|nette\s+)?"
    r"(?:araştır(?:ır\s+mısın|abilir\s+misin|ma\s+yap(?:ar\s+mısın|abilir\s+misin)?)?|"
    r"(?<=internette\s)ara(?:r\s+mısın)?|(?<=webde\s)ara|(?<=nette\s)ara)"
    r"(?:\s+lütfen)?" + _END,
    re.IGNORECASE | re.DOTALL,
)

COMMANDS = {
    "ara": "research", "araştır": "research", "arastir": "research", "search": "research",
    "hatırla": "remember", "hatirla": "remember", "kaydet": "remember", "remember": "remember",
    "unut": "forget", "sil": "forget", "forget": "forget",
    "hafıza": "list", "hafiza": "list", "memory": "list", "liste": "list",
    "yardım": "help", "yardim": "help", "help": "help",
    "temizle": "reset", "yeni": "reset", "reset": "reset",
    "çıkış": "quit", "cikis": "quit", "çık": "quit", "exit": "quit", "quit": "quit",
}

_ALL_WORDS = {"hepsi", "hepsini", "her şeyi", "herşeyi", "tümü", "tümünü", "tamamını", "*"}


def _clean(arg: str) -> str:
    return arg.strip().strip("\"'“”").strip(" .,:;-–—").strip()


def parse(message: str) -> Intent:
    text = message.strip()
    if not text:
        return Intent("chat", "")

    if text.startswith("/"):
        name, _, arg = text[1:].partition(" ")
        kind = COMMANDS.get(tr_lower(name))
        if kind is None:
            return Intent("help")
        arg = _clean(arg)
        if kind == "forget" and tr_lower(arg) in _ALL_WORDS:
            return Intent("forget_all")
        return Intent(kind, arg)

    if FORGET_ALL.match(text):
        return Intent("forget_all")

    # "unutma" bir hatırlatma isteğidir, bu yüzden önce hatırla kalıplarına bakılır.
    for kind, patterns in (
        ("remember", (REMEMBER_HEAD, REMEMBER_TAIL)),
        ("forget", (FORGET_HEAD, FORGET_TAIL)),
        ("research", (RESEARCH_HEAD, RESEARCH_TAIL)),
    ):
        for pattern in patterns:
            m = pattern.match(text)
            if m:
                arg = _clean(m.group("arg"))
                if kind == "forget" and tr_lower(arg) in _ALL_WORDS:
                    return Intent("forget_all")
                if arg and tr_lower(arg) not in {"bunu", "şunu", "onu"}:
                    return Intent(kind, arg)
    return Intent("chat", text)
