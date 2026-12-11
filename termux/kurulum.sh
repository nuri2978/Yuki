#!/data/data/com.termux/files/usr/bin/bash
# Yuki'yi Android telefona (Termux) kurar.  Kullanım:  bash termux/kurulum.sh
set -e
cd "$(dirname "$0")/.."
MODEL="${YUKI_MODEL:-qwen3.5:0.8b}"

echo "==> Paketler kuruluyor (python, ollama)..."
pkg update -y
pkg install -y python ollama curl

echo "==> Python kütüphaneleri kuruluyor..."
pip install -r requirements.txt

echo "==> Ollama başlatılıyor..."
mkdir -p "$HOME/.yuki"
if ! curl -s http://127.0.0.1:11434 >/dev/null 2>&1; then
  ollama serve >"$HOME/.yuki/ollama.log" 2>&1 &
  for _ in $(seq 1 30); do curl -s http://127.0.0.1:11434 >/dev/null 2>&1 && break; sleep 1; done
fi

echo "==> Model indiriliyor: $MODEL (yaklaşık 1 GB, Wi-Fi önerilir)..."
ollama pull "$MODEL"

echo
echo "Kurulum tamam!  Başlatmak için:  bash termux/yuki.sh"
