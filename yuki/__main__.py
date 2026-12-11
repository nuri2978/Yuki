"""Komut satırı arayüzü: `python -m yuki`"""

import sys

from .assistant import HELP, Assistant
from .config import Config


def main() -> int:
    config = Config()
    assistant = Assistant(config)
    print(f"Yuki hazır  (model: {config.model}, hafıza: {len(assistant.memory)} bilgi)")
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


if __name__ == "__main__":
    sys.exit(main())
