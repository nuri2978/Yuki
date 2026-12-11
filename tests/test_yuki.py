import json

import pytest

from yuki.assistant import Assistant
from yuki.config import Config
from yuki.intents import parse
from yuki.memory import MemoryStore
from yuki.research import Source, build_research_prompt, extract_text


class FakeLLM:
    def __init__(self, reply="tamam"):
        self.reply = reply
        self.calls = []

    def stream(self, messages):
        self.calls.append(messages)
        yield self.reply


def run(assistant, message):
    return "".join(assistant.handle(message))


@pytest.fixture
def bot(tmp_path):
    config = Config()
    config.memory_file = tmp_path / "hafiza.json"
    searcher = lambda q, c: [Source("Başlık", "https://ornek.com", "özet", "içerik")]
    return Assistant(config, llm=FakeLLM(), memory=MemoryStore(config.memory_file), searcher=searcher)


@pytest.mark.parametrize("message,kind,arg", [
    ("/ara kuantum bilgisayar", "research", "kuantum bilgisayar"),
    ("Araştır: yapay zeka haberleri", "research", "yapay zeka haberleri"),
    ("güneş enerjisi hakkında araştırma yap", "research", "güneş enerjisi"),
    ("İstanbul hava durumunu internette ara", "research", "İstanbul hava durumunu"),
    ("Ara sıra kitap okurum", "chat", "Ara sıra kitap okurum"),
    ("Hatırla: kedimin adı Pamuk", "remember", "kedimin adı Pamuk"),
    ("Kedimin adı Pamuk, bunu unutma.", "remember", "Kedimin adı Pamuk"),
    ("Unutma: annemin doğum günü 5 Mayıs", "remember", "annemin doğum günü 5 Mayıs"),
    ("aklında tut, kahveyi şekersiz içerim", "remember", "kahveyi şekersiz içerim"),
    ("/unut kedi", "forget", "kedi"),
    ("Unut: kedi", "forget", "kedi"),
    ("kedimle ilgili bilgiyi unut", "forget", "kedimle ilgili bilgiyi"),
    ("doğum günü bilgisini hafızandan çıkart", "forget", "doğum günü bilgisini"),
    ("hepsini unut", "forget_all", ""),
    ("/unut hepsi", "forget_all", ""),
    ("/hafiza", "list", ""),
    ("Merhaba nasılsın?", "chat", "Merhaba nasılsın?"),
])
def test_parse(message, kind, arg):
    intent = parse(message)
    assert (intent.kind, intent.arg) == (kind, arg)


def test_remember_persists_and_goes_into_prompt(bot, tmp_path):
    assert "Hafızama aldım" in run(bot, "Hatırla: kedimin adı Pamuk")
    assert "zaten biliyorum" in run(bot, "hatırla kedimin adı pamuk")
    data = json.loads((tmp_path / "hafiza.json").read_text(encoding="utf-8"))
    assert [m["text"] for m in data["memories"]] == ["kedimin adı Pamuk"]

    run(bot, "Kedimin adı ne?")
    system = bot.llm.calls[-1][0]["content"]
    assert "kedimin adı Pamuk" in system

    # Yeniden başlatınca da hatırlıyor.
    again = MemoryStore(tmp_path / "hafiza.json")
    assert again.items[0].text == "kedimin adı Pamuk"


def test_forget_removes_from_disk_and_prompt(bot, tmp_path):
    run(bot, "Hatırla: kedimin adı Pamuk")
    run(bot, "Hatırla: en sevdiğim renk mavi")
    reply = run(bot, "kedimle ilgili bilgiyi unut")
    assert "Pamuk" in reply and "sildim" in reply

    data = json.loads((tmp_path / "hafiza.json").read_text(encoding="utf-8"))
    assert [m["text"] for m in data["memories"]] == ["en sevdiğim renk mavi"]
    assert "Pamuk" not in (tmp_path / "hafiza.json").read_text(encoding="utf-8")

    run(bot, "selam")
    assert "Pamuk" not in bot.llm.calls[-1][0]["content"]


def test_forget_by_id_and_unknown(bot):
    run(bot, "Hatırla: doktor randevum salı günü")
    assert "sildim" in run(bot, "/unut #1")
    assert "hatırlamıyorum" in run(bot, "/unut uçak bileti")


def test_forget_multiple_asks_for_confirmation(bot):
    run(bot, "Hatırla: annemin doğum günü 5 Mayıs")
    run(bot, "Hatırla: babamın doğum günü 9 Ekim")
    run(bot, "Hatırla: kahveyi şekersiz içerim")
    reply = run(bot, "/unut doğum günü")
    assert "2 bilgi" in reply
    assert "sildim" in run(bot, "2")
    assert [m.text for m in bot.memory.items] == ["annemin doğum günü 5 Mayıs", "kahveyi şekersiz içerim"]


def test_forget_all_with_confirmation(bot, tmp_path):
    run(bot, "Hatırla: a bilgisi bir")
    run(bot, "Hatırla: b bilgisi iki")
    run(bot, "hepsini unut")
    assert "silmedim" in run(bot, "hayır")
    assert len(bot.memory) == 2
    run(bot, "/unut hepsi")
    assert "hepsini unuttum" in run(bot, "evet")
    assert len(bot.memory) == 0
    assert not (tmp_path / "hafiza.json").exists()


def test_research_flow(bot):
    reply = run(bot, "/ara kuantum bilgisayar")
    assert "https://ornek.com" in reply
    prompt = bot.llm.calls[-1][-1]["content"]
    assert "içerik" in prompt and "kuantum bilgisayar" in prompt
    # Takip sorusu için geçmişe ekleniyor.
    assert "Kaynaklar" in bot.history[-1]["content"]


def test_history_is_trimmed(bot):
    bot.config.history_messages = 4
    for i in range(10):
        run(bot, f"mesaj {i}")
    assert len(bot.history) == 4


def test_extract_text():
    html = "<html><body><nav>menü</nav><article><p>" + "Önemli paragraf metni. " * 5 + \
           "</p></article><script>x=1</script></body></html>"
    text = extract_text(html, 1000)
    assert "Önemli paragraf" in text and "menü" not in text and "x=1" not in text


def test_research_prompt_cites_sources():
    prompt = build_research_prompt("konu", [Source("T", "https://a.b", "s", "")])
    assert "[1] T" in prompt and "https://a.b" in prompt
