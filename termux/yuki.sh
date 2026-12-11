#!/data/data/com.termux/files/usr/bin/bash
# Yuki'yi telefonda başlatır ve tarayıcıda açar.  Kullanım:  bash termux/yuki.sh
cd "$(dirname "$0")/.."
mkdir -p "$HOME/.yuki"

# Ekran kapanınca Android'in Termux'u uyutmasını engelle (Termux:API gerekmez).
command -v termux-wake-lock >/dev/null && termux-wake-lock

if ! curl -s http://127.0.0.1:11434 >/dev/null 2>&1; then
  echo "Ollama başlatılıyor..."
  ollama serve >"$HOME/.yuki/ollama.log" 2>&1 &
  OLLAMA_PID=$!
  for _ in $(seq 1 30); do curl -s http://127.0.0.1:11434 >/dev/null 2>&1 && break; sleep 1; done
fi

python -m yuki web "$@"

[ -n "$OLLAMA_PID" ] && kill "$OLLAMA_PID" 2>/dev/null
command -v termux-wake-unlock >/dev/null && termux-wake-unlock
