"""Yuki'yi başlat.

  python -m yuki              # terminalde sohbet
  python -m yuki web          # telefondan/tarayıcıdan kullanım (http://127.0.0.1:8765)
  python -m yuki web --host 0.0.0.0   # aynı Wi-Fi'deki telefondan bağlanmak için
"""

import argparse
import shutil
import subprocess
import sys

from .assistant import HELP, Assistant
from .config import Config


def run_terminal(assistant: Assistant) -> int:
    print(f"Yuki hazır  (model: {assistant.config.model}, hafıza: {len(assistant.memory)} bilgi)")
    print(HELP)
    print()
    while True:
        try:
            message = input("Sen › ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGörüşürüz!")
            return 0
        if not message:
            continue
        if message.lower() in ("/cikis", "/çıkış", "/exit", "/quit", "çıkış"):
            print("Görüşürüz!")
            return 0
        print("Yuki › ", end="", flush=True)
        try:
            for chunk in assistant.handle(message):
                print(chunk, end="", flush=True)
        except KeyboardInterrupt:
            print(" [durduruldu]", end="")
        print("\n")


def open_url(url: str) -> None:
    """Android/Termux'ta telefonun tarayıcısını, diğer sistemlerde varsayılan tarayıcıyı açar."""
    if shutil.which("termux-open-url"):
        subprocess.run(["termux-open-url", url], check=False)
        return
    import webbrowser

    webbrowser.open(url)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="yuki", description="Yuki asistanı")
    sub = parser.add_subparsers(dest="mode")
    web = sub.add_parser("web", help="tarayıcı arayüzünü başlat")
    web.add_argument("--host", default="127.0.0.1",
                     help="0.0.0.0 verilirse aynı ağdaki telefondan erişilebilir (anahtar ile korunur)")
    web.add_argument("--port", type=int, default=8765)
    web.add_argument("--no-browser", action="store_true", help="tarayıcıyı otomatik açma")
    args = parser.parse_args(argv)

    assistant = Assistant(Config())
    if args.mode == "web":
        from .web import serve

        serve(assistant, host=args.host, port=args.port,
              open_browser=None if args.no_browser else open_url)
        return 0
    return run_terminal(assistant)


if __name__ == "__main__":
    sys.exit(main())
