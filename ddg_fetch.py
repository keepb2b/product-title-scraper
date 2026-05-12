from __future__ import annotations

"""
Optional fallback: parse DuckDuckGo Lite HTML for a result pointing at the same /itm/<id>.

Uses the ``result-snippet`` row when present (often fuller than the truncated result link).
Respect DuckDuckGo's terms for automated access; prefer eBay Browse API or a real browser when possible.
"""

from urllib.parse import unquote

import httpx
from bs4 import BeautifulSoup

from ebay_title.http_fetch import _strip_ebay_suffix

_DDG_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
}


def _href_targets_item(href: str, legacy_id: str) -> bool:
    decoded = unquote(href).lower()
    needle = f"/itm/{legacy_id}"
    return needle in href.lower() or needle in decoded


def fetch_title_ddg_lite(legacy_item_id: str, timeout: float = 25.0) -> str | None:
    params = {"q": f"ebay {legacy_item_id}"}
    try:
        with httpx.Client(
            headers=_DDG_HEADERS,
            follow_redirects=True,
            timeout=timeout,
        ) as client:
            r = client.get("https://lite.duckduckgo.com/lite/", params=params)
    except httpx.RequestError:
        return None
    if r.status_code != 200:
        return None

    soup = BeautifulSoup(r.text, "lxml")
    for a in soup.find_all("a", href=True):
        if not _href_targets_item(a["href"], legacy_item_id):
            continue
        link_title = _strip_ebay_suffix(a.get_text(" ", strip=True))
        row = a.find_parent("tr")
        snippet_text: str | None = None
        if row:
            nxt = row.find_next_sibling("tr")
            if nxt:
                sn = nxt.select_one("td.result-snippet")
                if sn:
                    snippet_text = _strip_ebay_suffix(sn.get_text(" ", strip=True))

        if snippet_text and len(snippet_text) > len(link_title.rstrip(".")):
            return snippet_text
        if link_title and not link_title.endswith("..."):
            return link_title
        if snippet_text:
            return snippet_text
        if link_title:
            return link_title.rstrip(".")
    return None
