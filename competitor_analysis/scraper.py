from __future__ import annotations

from dataclasses import dataclass
from html import escape
from pathlib import Path
from urllib.parse import quote_plus, urlparse
from urllib.request import Request, urlopen
from urllib.error import URLError, HTTPError
import csv
import re
import time

from .config import Company, ToolConfig

USER_AGENT = "Mozilla/5.0 (compatible; CompetitorAnalysisBot/0.1; +https://example.com/bot)"


@dataclass(frozen=True)
class ProductSeed:
    sku: str
    title: str
    source_url: str | None
    query: str


@dataclass(frozen=True)
class CompetitorMatch:
    competitor: str
    domain: str
    query: str
    url: str | None
    title: str | None
    confidence: str
    notes: str


def _get(url: str, timeout: int = 20) -> str:
    request = Request(url, headers={"User-Agent": USER_AGENT})
    with urlopen(request, timeout=timeout) as response:
        charset = response.headers.get_content_charset() or "utf-8"
        return response.read().decode(charset, errors="replace")


def _clean_text(value: str | None) -> str:
    return re.sub(r"\s+", " ", value or "").strip()


def _extract_title(html: str) -> str | None:
    patterns = [
        r"<meta[^>]+property=[\"\']og:title[\"\'][^>]+content=[\"\']([^\"\']+)[\"\']",
        r"<h1[^>]*>(.*?)</h1>",
        r"<title[^>]*>(.*?)</title>",
    ]
    for pattern in patterns:
        match = re.search(pattern, html, flags=re.IGNORECASE | re.DOTALL)
        if match:
            text = re.sub(r"<[^>]+>", " ", match.group(1))
            text = _clean_text(text)
            if text:
                return text
    return None


def find_home_product(sku: str, home: Company) -> ProductSeed:
    """Resolve a Home Depot SKU into a product title and source URL when possible."""
    search_query = quote_plus(sku)
    search_url = (home.search_url or "https://www.homedepot.ca/search?q={query}").format(query=search_query)

    try:
        html = _get(search_url)
    except (URLError, HTTPError, TimeoutError):
        return ProductSeed(sku=sku, title=sku, source_url=search_url, query=sku)

    product_link = None
    for href in re.findall(r"<a[^>]+href=[\"\']([^\"\']+)[\"\']", html, flags=re.IGNORECASE):
        if "/product/" in href or "/en/home/p." in href:
            product_link = href if href.startswith("http") else f"https://www.{home.domain}{href}"
            break

    if product_link:
        try:
            title = _extract_title(_get(product_link)) or sku
        except (URLError, HTTPError, TimeoutError):
            title = sku
        return ProductSeed(sku=sku, title=title, source_url=product_link, query=title)

    title = _extract_title(html) or sku
    return ProductSeed(sku=sku, title=title, source_url=search_url, query=sku)


def _duckduckgo_site_search(query: str, domain: str) -> tuple[str | None, str | None, str]:
    url = "https://html.duckduckgo.com/html/?q=" + quote_plus(f"site:{domain} {query}")
    try:
        html = _get(url)
    except (URLError, HTTPError, TimeoutError) as exc:
        return None, None, f"Search failed: {exc}"

    for match in re.finditer(r"<a[^>]+class=[\"\'][^\"\']*result__a[^\"\']*[\"\'][^>]+href=[\"\']([^\"\']+)[\"\'][^>]*>(.*?)</a>", html, flags=re.IGNORECASE | re.DOTALL):
        href = match.group(1)
        parsed = urlparse(href)
        if domain in parsed.netloc:
            title = _clean_text(re.sub(r"<[^>]+>", " ", match.group(2)))
            return href, title, "Found via DuckDuckGo site search"
    return None, None, "No likely result found"


def find_competitor_matches(seed: ProductSeed, competitors: tuple[Company, ...], delay: float = 1.0) -> list[CompetitorMatch]:
    matches: list[CompetitorMatch] = []
    for competitor in competitors:
        url, title, notes = _duckduckgo_site_search(seed.query, competitor.domain)
        matches.append(
            CompetitorMatch(
                competitor=competitor.name,
                domain=competitor.domain,
                query=seed.query,
                url=url,
                title=title,
                confidence="medium" if url else "none",
                notes=notes,
            )
        )
        time.sleep(delay)
    return matches


def write_csv(path: str | Path, seed: ProductSeed, matches: list[CompetitorMatch]) -> None:
    with Path(path).open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["input_sku", "home_title", "home_url", "competitor", "domain", "match_url", "match_title", "confidence", "notes"])
        for match in matches:
            writer.writerow([seed.sku, seed.title, seed.source_url, match.competitor, match.domain, match.url, match.title, match.confidence, match.notes])


def write_html(path: str | Path, seed: ProductSeed, matches: list[CompetitorMatch]) -> None:
    rows = "\n".join(
        "<tr>"
        f"<td>{escape(match.competitor)}</td>"
        f"<td>{escape(match.domain)}</td>"
        f"<td>{('<a href=' + repr(match.url) + '>Open match</a>') if match.url else 'Not found'}</td>"
        f"<td>{escape(match.title or '')}</td>"
        f"<td>{escape(match.confidence)}</td>"
        f"<td>{escape(match.notes)}</td>"
        "</tr>"
        for match in matches
    )
    html = f"""<!doctype html>
<html lang="en">
<head><meta charset="utf-8"><title>Competitor report for {escape(seed.sku)}</title>
<style>body{{font-family:Arial,sans-serif;margin:2rem}}table{{border-collapse:collapse;width:100%}}td,th{{border:1px solid #ddd;padding:.5rem}}th{{background:#f5f5f5;text-align:left}}</style></head>
<body><h1>Competitor report for {escape(seed.sku)}</h1>
<p><strong>Home product:</strong> {escape(seed.title)} {f'<a href="{escape(seed.source_url)}">Source</a>' if seed.source_url else ''}</p>
<table><thead><tr><th>Competitor</th><th>Domain</th><th>URL</th><th>Title</th><th>Confidence</th><th>Notes</th></tr></thead><tbody>{rows}</tbody></table>
</body></html>"""
    Path(path).write_text(html, encoding="utf-8")


def analyze_sku(sku: str, config: ToolConfig, output: str | Path, html_output: str | Path | None = None, delay: float = 1.0) -> ProductSeed:
    seed = find_home_product(sku, config.home)
    matches = find_competitor_matches(seed, config.competitors, delay=delay)
    write_csv(output, seed, matches)
    if html_output:
        write_html(html_output, seed, matches)
    return seed
