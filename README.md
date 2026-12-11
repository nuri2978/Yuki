# Yuki 🧠🔎

Telefonunda veya bilgisayarında **Ollama + Qwen3.5 (0.8B, yani yaklaşık 1B)** ile çalışan, Türkçe konuşan kişisel asistan.

- **İnternette araştırır:** DuckDuckGo'da arar, ilk sayfaları okur, kaynak göstererek özetler (API anahtarı gerekmez).
- **Hafıza:** Yalnızca *açıkça söylediğin* bilgileri kalıcı olarak hatırlar. Program kapansa da unutmaz.
- **Unutma:** "Unut" dediğin bilgiyi hafıza dosyasından **tamamen siler**. Arşiv ya da çöp kutusu yoktur, yer kaplamaz.

## 💻 Windows'ta kurulum (en kolay yol)

1. **Python**'u kur: https://www.python.org/downloads/ (kurarken **"Add Python to PATH"** kutusunu işaretle)
2. **Ollama**'yı kur: https://ollama.com/download
3. Yuki klasöründeki **`kurulum.bat`** dosyasına çift tıkla. Kütüphaneleri ve modeli (~1 GB) indirir.
4. Her kullanımda **`yuki.bat`** dosyasına çift tıkla. Tarayıcıda sohbet ekranı açılır.

> `.sh` dosyaları yalnızca Android'deki Termux içindir, Windows'ta kullanılmaz.

## 📱 Telefonda kullanım

### Android: her şey telefonda çalışır

1. **Termux**'u [F-Droid](https://f-droid.org/packages/com.termux/) ya da
   [GitHub](https://github.com/termux/termux-app/releases) üzerinden kur. (Play Store sürümü eski, onu kullanma.)
2. Termux'u açıp şunları yaz:
   ```bash
   pkg install -y git
   git clone https://github.com/nuri2978/Yuki.git && cd Yuki
   bash termux/kurulum.sh      # python + ollama + model (~1 GB, Wi-Fi önerilir)
   ```
3. Her kullanımda:
   ```bash
   cd Yuki && bash termux/yuki.sh
   ```
   Tarayıcıda Yuki'nin sohbet ekranı açılır (`http://127.0.0.1:8765`). Açılmazsa adresi elle yaz.
   Chrome menüsünden **"Ana ekrana ekle"** dersen uygulama gibi açılır.

**İpuçları**
- En az **4 GB RAM** önerilir. Model yaklaşık 1 GB yer kaplar ve cevaplar telefonun işlemcisinde üretilir.
  Yeni telefonlarda akıcıdır, eski telefonlarda yavaş olabilir.
- Termux arka plana atılınca Android onu kapatabilir. Betik `termux-wake-lock` kullanıyor.
  Yine de kapanıyorsa Ayarlar → Uygulamalar → Termux → Pil → **Kısıtlama yok** seç.
- Kapatmak için Termux'ta `Ctrl+C` (Termux klavye çubuğundaki CTRL + c).

### iPhone: bilgisayarda çalışır, telefondan kullanılır

iOS'ta Ollama/Python çalıştırılamadığı için Yuki bilgisayarında çalışır, iPhone aynı Wi-Fi'den bağlanır:

```bash
ollama pull qwen3.5:0.8b
pip install -r requirements.txt
python -m yuki web --host 0.0.0.0
```

Ekrana `http://192.168.x.x:8765/?k=...` gibi bir adres yazılır. Bu adresi iPhone Safari'de aç, sonra
Paylaş → **Ana Ekrana Ekle** de. Adresteki `k=...` anahtarı, ağdaki başkalarının hafızana erişmesini engeller.
Anahtar her başlatmada değişir.

### Bilgisayarda (terminal)

```bash
ollama pull qwen3.5:0.8b
pip install -r requirements.txt
python -m yuki           # terminalde sohbet
python -m yuki web       # tarayıcıda sohbet
```

> Daha akıllı ama biraz daha yavaş bir model istersen `qwen3.5:2b` kullanabilirsin:
> `ollama pull qwen3.5:2b && YUKI_MODEL=qwen3.5:2b python -m yuki web`
>
> `pip install ddgs` isteğe bağlıdır ve aramayı biraz daha sağlam yapar. Telefonda kurulamazsa
> sorun değil, Yuki onsuz da arar.

## Kullanım

Komut da yazabilirsin, normal cümle de kurabilirsin:

| Ne yapar | Komut | Doğal cümle örnekleri |
|---|---|---|
| Araştırma | `/ara <konu>` | "Araştır: yapay zeka haberleri", "güneş enerjisi hakkında araştırma yap", "bunu internette ara" |
| Hatırlama | `/hatirla <bilgi>` | "Hatırla: kedimin adı Pamuk", "Kahveyi şekersiz içerim, bunu unutma.", "Aklında tut: ..." |
| Unutma | `/unut <konu>` veya `/unut #3` | "kedimle ilgili bilgiyi unut", "Unut: doğum günü", "... hafızandan çıkart" |
| Hepsini unutma | `/unut hepsi` | "hepsini unut", "hafızanı temizle" (onay ister) |
| Hafızayı göster | `/hafiza` | Telefonda: sağ üstteki 🧠 düğmesi (oradan tek dokunuşla da silebilirsin) |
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
- `yuki/web.py` + `yuki/static/index.html`: telefona uygun sohbet ekranı (ek paket gerektirmez).

## Ayarlar (ortam değişkenleri)

| Değişken | Varsayılan | Açıklama |
|---|---|---|
| `YUKI_MODEL` | `qwen3.5:0.8b` | Ollama model etiketi |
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
