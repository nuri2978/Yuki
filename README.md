# Yuki 🧠🔎

Bilgisayarında **Ollama + Qwen3.5 (1B)** ile çalışan, Türkçe konuşan kişisel asistan.

- **İnternette araştırır:** DuckDuckGo'da arar, ilk sayfaları okur, kaynak göstererek özetler (API anahtarı gerekmez).
- **Hafıza:** Yalnızca *açıkça söylediğin* bilgileri kalıcı olarak hatırlar. Program kapansa da unutmaz.
- **Unutma:** "Unut" dediğin bilgiyi hafıza dosyasından **tamamen siler**. Arşiv ya da çöp kutusu yoktur, yer kaplamaz.

## Kurulum

```bash
# 1) Ollama'yı kur: https://ollama.com/download
# 2) Modeli indir
ollama pull qwen3.5:1b        # etiket farklıysa: ollama.com/library/qwen3.5

# 3) Yuki
git clone <bu depo> && cd Yuki
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m yuki
```

> Ollama'daki model etiketi farklıysa (ör. `qwen3.5:0.8b`) `YUKI_MODEL` ile belirt:
> `YUKI_MODEL=qwen3.5:0.8b python -m yuki`

## Kullanım

Komut da yazabilirsin, normal cümle de kurabilirsin:

| Ne yapar | Komut | Doğal cümle örnekleri |
|---|---|---|
| Araştırma | `/ara <konu>` | "Araştır: yapay zeka haberleri", "güneş enerjisi hakkında araştırma yap", "bunu internette ara" |
| Hatırlama | `/hatirla <bilgi>` | "Hatırla: kedimin adı Pamuk", "Kahveyi şekersiz içerim, bunu unutma.", "Aklında tut: ..." |
| Unutma | `/unut <konu>` veya `/unut #3` | "kedimle ilgili bilgiyi unut", "Unut: doğum günü", "... hafızandan çıkart" |
| Hepsini unutma | `/unut hepsi` | "hepsini unut", "hafızanı temizle" (onay ister) |
| Hafızayı göster | `/hafiza` | |
| Sohbeti sıfırla | `/temizle` | (hafıza kalır) |

Örnek:

```
Sen › Hatırla: kedimin adı Pamuk
Yuki › 🧠 Hafızama aldım (#1): kedimin adı Pamuk

Sen › Kedimin adı neydi?
Yuki › Kedinin adı Pamuk.

Sen › kedimle ilgili bilgiyi unut
Yuki › 🗑️ Unuttum ve hafızamdan tamamen sildim:
  #1  kedimin adı Pamuk
```

Unutma isteği birden fazla bilgiye uyarsa Yuki önce listeyi gösterir ve sorar
(`evet` / `hayır` / yalnızca silinecek numaralar).

## Nasıl çalışır?

1B'lik bir model araç çağırmada (tool calling) güvenilir olmadığı için "araştır / hatırla / unut"
kararını model değil, `yuki/intents.py` içindeki kurallar verir. Model yalnızca sohbet eder ve
araştırma sonuçlarını özetler.

- `yuki/memory.py`: `~/.yuki/hafiza.json` dosyasında saklanır. Unutulan kayıt dosyadan silinir ve
  oturumdaki sohbet geçmişinden de çıkarılır.
- Hafıza büyürse modele hepsi değil, mesajla **en ilgili** 15 bilgi verilir. Böylece küçük modelin
  bağlamı dolmaz.
- `yuki/research.py`: arama, sayfa metnini çıkarma ve kaynaklı özet istemi.

## Ayarlar (ortam değişkenleri)

| Değişken | Varsayılan | Açıklama |
|---|---|---|
| `YUKI_MODEL` | `qwen3.5:1b` | Ollama model etiketi |
| `OLLAMA_HOST` | `http://localhost:11434` | Ollama adresi |
| `YUKI_THINK` | `false` | Qwen'in düşünme modu (küçük modelde yavaşlatır) |
| `YUKI_MEMORY_FILE` | `~/.yuki/hafiza.json` | Hafıza dosyası |
| `YUKI_MAX_MEMORIES` | `15` | Modele verilecek en fazla bilgi sayısı |
| `YUKI_HISTORY` | `12` | Saklanan son sohbet mesajı sayısı |
| `YUKI_SEARCH_RESULTS` / `YUKI_PAGES` | `5` / `3` | Arama sonucu / okunacak sayfa sayısı |
| `YUKI_REGION` | `tr-tr` | Arama bölgesi |

## Test

```bash
pip install pytest && python -m pytest -q
```
