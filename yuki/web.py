"""Telefondan kullanmak için tarayıcı arayüzü (yalnızca Python standart kütüphanesi).

- Android/Termux: telefonda çalışır, tarayıcıda http://127.0.0.1:8765 açılır.
- iPhone: bilgisayarda `--host 0.0.0.0` ile çalıştırılır, telefon aynı Wi-Fi'den bağlanır.
"""

import json
import secrets
import socket
import threading
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib import resources
from urllib.parse import parse_qs, urlparse

from .assistant import Assistant

LOCAL_HOSTS = {"127.0.0.1", "localhost", "::1"}


def lan_ip() -> str:
    """Bilgisayarın yerel ağdaki adresi (paket göndermez, yalnızca yönlendirme tablosuna bakar)."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("10.255.255.255", 1))
            return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"


def make_handler(assistant: Assistant, token: str | None):
    lock = threading.Lock()
    page = resources.files("yuki").joinpath("static/index.html").read_bytes()

    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, *args):  # konsolu sessiz tut
            pass

        # -- yardımcılar ---------------------------------------------------
        def _authorized(self) -> bool:
            if token is None:
                return True
            query = parse_qs(urlparse(self.path).query)
            supplied = self.headers.get("X-Yuki-Key") or (query.get("k") or [""])[0]
            return secrets.compare_digest(supplied, token)

        def _send(self, status: int, body: bytes, content_type: str) -> None:
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def _json(self, data, status: int = 200) -> None:
            self._send(status, json.dumps(data, ensure_ascii=False).encode(), "application/json; charset=utf-8")

        def _read_json(self) -> dict:
            length = int(self.headers.get("Content-Length") or 0)
            if not length:
                return {}
            try:
                return json.loads(self.rfile.read(length))
            except json.JSONDecodeError:
                return {}

        def _memories(self) -> list[dict]:
            return [{"id": m.id, "text": m.text} for m in assistant.memory.items]

        # -- uç noktalar -----------------------------------------------------
        def do_GET(self):
            path = urlparse(self.path).path
            if path in ("/", "/index.html"):
                if not self._authorized():
                    return self._send(403, "Erişim anahtarı gerekli (?k=...)".encode(), "text/plain; charset=utf-8")
                return self._send(200, page, "text/html; charset=utf-8")
            if not self._authorized():
                return self._json({"error": "yetkisiz"}, 403)
            if path == "/api/hafiza":
                return self._json(self._memories())
            if path == "/api/durum":
                return self._json({"model": assistant.config.model, "hafiza": len(assistant.memory)})
            self._json({"error": "bulunamadı"}, 404)

        def do_POST(self):
            if not self._authorized():
                return self._json({"error": "yetkisiz"}, 403)
            path = urlparse(self.path).path
            if path == "/api/mesaj":
                message = str(self._read_json().get("message", "")).strip()
                if not message:
                    return self._json({"error": "boş mesaj"}, 400)
                return self._stream(message)
            if path == "/api/temizle":
                with lock:
                    "".join(assistant.handle("/temizle"))
                return self._json({"ok": True})
            self._json({"error": "bulunamadı"}, 404)

        def do_DELETE(self):
            if not self._authorized():
                return self._json({"error": "yetkisiz"}, 403)
            path = urlparse(self.path).path
            if path.startswith("/api/hafiza/") and path.rsplit("/", 1)[-1].isdigit():
                with lock:
                    removed = assistant.forget_ids([int(path.rsplit("/", 1)[-1])])
                return self._json({"silinen": [m.text for m in removed], "hafiza": self._memories()})
            self._json({"error": "bulunamadı"}, 404)

        def _stream(self, message: str) -> None:
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Transfer-Encoding", "chunked")
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Accel-Buffering", "no")
            self.end_headers()

            def write(data: bytes) -> None:
                self.wfile.write(f"{len(data):X}\r\n".encode() + data + b"\r\n")
                self.wfile.flush()

            try:
                with lock:
                    for chunk in assistant.handle(message):
                        if chunk:
                            write(chunk.encode("utf-8"))
                self.wfile.write(b"0\r\n\r\n")
                self.wfile.flush()
            except (BrokenPipeError, ConnectionResetError):
                pass  # kullanıcı sayfayı kapattı

    return Handler


def serve(assistant: Assistant, host: str = "127.0.0.1", port: int = 8765, open_browser=None) -> None:
    token = None if host in LOCAL_HOSTS else secrets.token_urlsafe(8)
    server = ThreadingHTTPServer((host, port), make_handler(assistant, token))
    shown_host = lan_ip() if host in ("0.0.0.0", "::") else host
    url = f"http://{shown_host}:{port}/" + (f"?k={token}" if token else "")
    print(f"Yuki hazır  (model: {assistant.config.model}, hafıza: {len(assistant.memory)} bilgi)")
    print(f"Tarayıcıda aç: {url}")
    if token:
        print("Bu adresi yalnızca kendi telefonunda aç; anahtarı (k=...) kimseyle paylaşma.")
    print("Durdurmak için Ctrl+C")
    if open_browser:
        open_browser(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nGörüşürüz!")
    finally:
        server.server_close()
