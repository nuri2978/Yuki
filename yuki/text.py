"""Türkçe metin yardımcıları."""

import re
import unicodedata

_TR_UPPER = str.maketrans({"I": "ı", "İ": "i"})

# Eşleştirmede anlam taşımayan sık kelimeler.
STOPWORDS = {
    "ve", "ile", "bir", "bu", "şu", "o", "da", "de", "ki", "mi", "mı", "mu", "mü",
    "için", "gibi", "çok", "daha", "en", "ne", "ama", "ya", "veya", "her", "benim",
    "ben", "sen", "biz", "siz", "onu", "bunu", "şunu", "olan", "olarak", "ile",
    "hakkında", "konusunu", "konuyu", "konusu", "konu", "şey", "şeyi", "şeyleri", "artık",
    "lütfen", "ilgili", "dair", "bilgi", "bilgiyi", "bilgileri", "bilgisini", "olanı",
    "olanları", "kısmı", "kısmını", "tüm", "bütün",
}


def tr_lower(text: str) -> str:
    return text.translate(_TR_UPPER).lower()


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFC", tr_lower(text))
    text = re.sub(r"[^\w\s]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def keywords(text: str) -> set[str]:
    return {w for w in normalize(text).split() if len(w) > 1 and w not in STOPWORDS}


def _stem(word: str, length: int = 5) -> str:
    # Türkçe ekleri kabaca yok saymak için kelimenin başını kullan
    # ("kedimin", "kedim", "kedi" -> "kedi").
    return word[:length]


def similarity(query: str, text: str) -> float:
    """0..1 arası benzerlik: sorgudaki anahtar kelimelerin metinde geçme oranı."""
    q = keywords(query)
    if not q:
        return 0.0
    t = keywords(text)
    t_stems = {_stem(w) for w in t}
    hits = 0.0
    for word in q:
        if word in t:
            hits += 1
        elif _stem(word) in t_stems or any(w.startswith(word) or word.startswith(w) for w in t if len(w) > 3):
            hits += 0.8
    return hits / len(q)
