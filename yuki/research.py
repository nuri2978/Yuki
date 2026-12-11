"""İnternette arama ve sayfa okuma (API anahtarı gerektirmez, DuckDuckGo)."""

import re
from dataclasses import dataclass
from urllib.parse import parse_qs, urlparse

import requests
from bs4 import BeautifulSoup

from .config import Config

USER_AGENT = "Mozilla/5.0 (Linux; Android 14; Mobile) YukiAssistant/1.0"


@dataclass
class Source:
    title: str
    url: str
    snippet: str
    content: str = ""


class SearchError(RuntimeError):
    pass


def web_search(query: str, config: Config) -> list[Source]:
    """`ddgs` yüklüyse onu, değilse saf Python DuckDuckGo HTML aramasını kullanır.

    Telefonda (Termux) `ddgs` paketinin derlenmesi sorun çıkarabildiği için
    yedek yol yalnızca requests + BeautifulSoup ile çalışır.
    """
    try:
        from ddgs import DDGS
    except ImportError:
        try:
            from duckduckgo_search import DDGS  # eski paket adı
        except ImportError:
            return duckduckgo_html_search(query, config)
    try:
        results = DDGS().text(query, region=config.search_region, max_results=config.search_results)
    except Exception:  # ddgs çeşitli istisnalar fırlatabiliyor; yedek yolu dene
        return duckduckgo_html_search(query, config)
    sources = []
    for r in results or []:
        url = r.get("href") or r.get("url")
        if url:
            sources.append(Source(title=r.get("title", url), url=url, snippet=r.get("body", "")))
    return sources


def duckduckgo_html_search(query: str, config: Config) -> list[Source]:
    try:
        resp = requests.post(
            "https://html.duckduckgo.com/html/",
            data={"q": query, "kl": config.search_region},
            headers={"User-Agent": USER_AGENT},
            timeout=15,
        )
        resp.raise_for_status()
    except requests.RequestException as exc:
        raise SearchError(f"Arama başarısız: {exc}") from exc
    return parse_duckduckgo_html(resp.text, config.search_results)


def parse_duckduckgo_html(html: str, limit: int) -> list[Source]:
    soup = BeautifulSoup(html, "html.parser")
    sources: list[Source] = []
    for result in soup.select("div.result"):
        if "result--ad" in (result.get("class") or []):
            continue
        link = result.select_one("a.result__a")
        if not link or not link.get("href"):
            continue
        url = _unwrap_ddg_url(link["href"])
        if not url.startswith("http"):
            continue
        snippet = result.select_one(".result__snippet")
        sources.append(Source(
            title=link.get_text(" ", strip=True),
            url=url,
            snippet=snippet.get_text(" ", strip=True) if snippet else "",
        ))
        if len(sources) >= limit:
            break
    return sources


def _unwrap_ddg_url(href: str) -> str:
    # DuckDuckGo bağlantıları bazen //duckduckgo.com/l/?uddg=<gerçek adres> şeklinde gelir.
    if href.startswith("//"):
        href = "https:" + href
    parsed = urlparse(href)
    if parsed.netloc.endswith("duckduckgo.com") and parsed.path.startswith("/l/"):
        target = parse_qs(parsed.query).get("uddg")
        if target:
            return target[0]
    return href


def fetch_text(url: str, max_chars: int) -> str:
    try:
        resp = requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=12)
        resp.raise_for_status()
    except requests.RequestException:
        return ""
    if "html" not in resp.headers.get("Content-Type", "html"):
        return ""
    return extract_text(resp.text, max_chars)


def extract_text(html: str, max_chars: int) -> str:
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "nav", "header", "footer", "aside", "form", "noscript", "svg"]):
        tag.decompose()
    root = soup.find("article") or soup.find("main") or soup.body or soup
    paragraphs = [p.get_text(" ", strip=True) for p in root.find_all(["p", "li", "h1", "h2", "h3"])]
    text = "\n".join(p for p in paragraphs if len(p) > 40) or root.get_text(" ", strip=True)
    text = re.sub(r"\s+\n", "\n", re.sub(r"[ \t]+", " ", text))
    return text[:max_chars]


def gather(query: str, config: Config) -> list[Source]:
    """Arama yapar ve ilk birkaç sayfanın metnini indirir."""
    sources = web_search(query, config)
    for source in sources[: config.pages_to_read]:
        source.content = fetch_text(source.url, config.chars_per_page)
    return sources


def build_research_prompt(query: str, sources: list[Source]) -> str:
    blocks = []
    for i, s in enumerate(sources, 1):
        body = s.content or s.snippet
        blocks.append(f"[{i}] {s.title}\nURL: {s.url}\n{body}")
    joined = "\n\n".join(blocks)
    return (
        f"Konu: {query}\n\n"
        f"Aşağıda internetten bulunan kaynaklar var:\n\n{joined}\n\n"
        "Görev: Bu kaynaklara dayanarak konuyu Türkçe, açık ve düzenli bir şekilde özetle. "
        "Önemli noktaları madde madde yaz. Her bilginin sonunda hangi kaynaktan geldiğini "
        "[1], [2] gibi belirt. Kaynaklarda olmayan bilgi uydurma; emin olmadığın yerde bunu söyle."
    )
