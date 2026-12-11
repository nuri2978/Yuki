import json
import threading
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

import pytest

from yuki.assistant import Assistant
from yuki.config import Config
from yuki.memory import MemoryStore
from yuki.research import parse_duckduckgo_html
from yuki.web import make_handler


class FakeLLM:
    def stream(self, messages):
        yield "Mer"
        yield "haba"


def start(tmp_path, token=None):
    config = Config()
    config.memory_file = tmp_path / "hafiza.json"
    bot = Assistant(config, llm=FakeLLM(), memory=MemoryStore(config.memory_file))
    server = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(bot, token))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return bot, server, f"http://127.0.0.1:{server.server_port}"


def call(url, method="GET", data=None, headers=None):
    body = json.dumps(data).encode() if data is not None else None
    req = urllib.request.Request(url, data=body, method=method, headers=headers or {})
    if body:
        req.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(req, timeout=5) as resp:
        return resp.status, resp.read().decode()


@pytest.fixture
def web(tmp_path):
    bot, server, base = start(tmp_path)
    yield bot, base
    server.shutdown()


def test_page_and_chat_stream(web):
    bot, base = web
    status, html = call(base + "/")
    assert status == 200 and "<title>Yuki</title>" in html
    status, text = call(base + "/api/mesaj", "POST", {"message": "selam"})
    assert text == "Merhaba"


def test_memory_via_chat_list_and_delete(web):
    bot, base = web
    _, text = call(base + "/api/mesaj", "POST", {"message": "Hatırla: kedimin adı Pamuk"})
    assert "Hafızama aldım" in text
    _, items = call(base + "/api/hafiza")
    assert json.loads(items) == [{"id": 1, "text": "kedimin adı Pamuk"}]
    _, out = call(base + "/api/hafiza/1", "DELETE")
    assert json.loads(out) == {"silinen": ["kedimin adı Pamuk"], "hafiza": []}
    assert len(bot.memory) == 0


def test_token_required_on_network(tmp_path):
    bot, server, base = start(tmp_path, token="gizli")
    try:
        with pytest.raises(urllib.error.HTTPError) as err:
            call(base + "/api/hafiza")
        assert err.value.code == 403
        assert call(base + "/?k=gizli")[0] == 200
        assert call(base + "/api/hafiza", headers={"X-Yuki-Key": "gizli"})[1] == "[]"
    finally:
        server.shutdown()


def test_parse_duckduckgo_html():
    html = """
    <div class="result results_links result--ad"><a class="result__a" href="https://reklam.com">Reklam</a></div>
    <div class="result results_links">
      <a class="result__a" href="//duckduckgo.com/l/?uddg=https%3A%2F%2Ftr.wikipedia.org%2Fwiki%2FG%C3%BCne%C5%9F&amp;rut=x">Güneş - Vikipedi</a>
      <a class="result__snippet">Güneş, Güneş Sistemi'nin merkezindeki yıldızdır.</a>
    </div>
    <div class="result"><a class="result__a" href="https://ornek.com/a">Örnek</a></div>
    """
    sources = parse_duckduckgo_html(html, 5)
    assert [s.url for s in sources] == ["https://tr.wikipedia.org/wiki/Güneş", "https://ornek.com/a"]
    assert sources[0].title == "Güneş - Vikipedi"
    assert "merkezindeki" in sources[0].snippet
