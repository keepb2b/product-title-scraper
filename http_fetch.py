from __future__ import annotations

import json

import httpx
from bs4 import BeautifulSoup

_BROWSER_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
    ),
    "Accept": (
        "text/html,application/xhtml+xml,application/xml;q=0.9,"
        "image/avif,image/webp,*/*;q=0.8"
    ),
    "Accept-Language": "en-US,en;q=0.9",
    "Cache-Control": "no-cache",
    "Pragma": "no-cache",
}


def _title_from_soup(soup: BeautifulSoup) -> str | None:
    og = soup.find("meta", property="og:title")
    if og and og.get("content"):
        t = str(og["content"]).strip()
        if t:
            return _strip_ebay_suffix(t)
    for script in soup.find_all("script", type="application/ld+json"):
        raw = script.string or script.get_text() or ""
        if '"name"' in raw and "Product" in raw:
            try:
                payload = json.loads(raw)
            except json.JSONDecodeError:
                continue
            names: list[str] = []

            def collect(obj: object) -> None:
                if isinstance(obj, dict):
                    types = obj.get("@type")
                    if isinstance(types, str):
                        type_set = {types}
                    elif isinstance(types, list):
                        type_set = {t for t in types if isinstance(t, str)}
                    else:
                        type_set = set()
                    if type_set & {"Product", "IndividualProduct"} and isinstance(
                        obj.get("name"), str
                    ):
                        names.append(obj["name"])
                    for v in obj.values():
                        collect(v)
                elif isinstance(obj, list):
                    for x in obj:
                        collect(x)

            collect(payload)
            if names:
                return _strip_ebay_suffix(names[0].strip())

    for sel in (
        "h1.x-item-title__mainTitle",
        "h1.it-ttl",
        '[data-testid="x-item-title"] h1',
    ):
        h1 = soup.select_one(sel)
        if h1:
            t = h1.get_text(" ", strip=True)
            if t:
                return _strip_ebay_suffix(t)

    h1 = soup.find("h1", class_=lambda c: c and "title" in str(c).lower())
    if h1:
        t = h1.get_text(strip=True)
        if t:
            return _strip_ebay_suffix(t)

    title_el = soup.select_one('[itemprop="name"]')
    if title_el:
        t = title_el.get_text(" ", strip=True)
        if t and len(t) > 5:
            return _strip_ebay_suffix(t)

    return None


def _strip_ebay_suffix(title: str) -> str:
    for suffix in (" | eBay", " on eBay", " - eBay"):
        if title.endswith(suffix):
            return title[: -len(suffix)].strip()
    return title


def fetch_title_http(url: str, timeout: float = 30.0) -> str | None:
    try:
        with httpx.Client(
            headers=_BROWSER_HEADERS,
            follow_redirects=True,
            timeout=timeout,
        ) as client:
            r = client.get(url)
    except httpx.RequestError:
        return None
    if r.status_code != 200:
        return None
    ct = (r.headers.get("content-type") or "").lower()
    if "html" not in ct and "text" not in ct and ct:
        return None
    soup = BeautifulSoup(r.text, "lxml")
    return _title_from_soup(soup)
