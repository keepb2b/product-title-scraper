from __future__ import annotations

import os

from ebay_title.api_fetch import fetch_title_browse_api
from ebay_title.ddg_fetch import fetch_title_ddg_lite
from ebay_title.http_fetch import fetch_title_http
from ebay_title.parse_url import extract_legacy_item_id, normalize_listing_url
from ebay_title.playwright_fetch import fetch_title_playwright
from ebay_title.selenium_fetch import fetch_title_selenium

_BLOCK_TITLES = frozenset(
    {
        "access denied",
        "forbidden",
        "403 forbidden",
        "not found",
        "page not found",
        "attention required! | cloudflare",
        "just a moment...",
    }
)


def _looks_like_listing_title(title: str) -> bool:
    t = title.strip().lower()
    if len(t) < 8:
        return False
    if t in _BLOCK_TITLES:
        return False
    if any(t == x or t.startswith(x + " ") for x in _BLOCK_TITLES):
        return False
    return True


def fetch_title(
    url: str,
    *,
    prefer_api: bool | None = None,
    use_playwright: bool = True,
    use_selenium: bool = True,
    use_ddg_fallback: bool | None = None,
) -> str:
    """
    Return the listing title for an eBay item URL.

    Resolution order:
    1. Browse API when ``prefer_api`` is True or EBAY_CLIENT_* env vars are set.
    2. HTTP GET + BeautifulSoup (``og:title``, JSON-LD Product, ``h1.x-item-title__mainTitle``, etc.).
    3. DuckDuckGo Lite (optional): when ``use_ddg_fallback`` is True or env ``EBAY_TITLE_DDG_FALLBACK=1``,
       runs **after HTTP** and **before** Playwright/Selenium for speed (search snippet; may differ from live HTML).
    4. Playwright (headless Chromium) when ``use_playwright`` is True.
    5. Selenium + Chrome when ``use_selenium`` is True.

    ``prefer_api`` defaults to True when both EBAY_CLIENT_ID and EBAY_CLIENT_SECRET are set.
    ``use_ddg_fallback`` defaults from env EBAY_TITLE_DDG_FALLBACK (1/true/yes).
    """
    normalized = normalize_listing_url(url)
    legacy_id = extract_legacy_item_id(normalized)
    if not legacy_id:
        raise ValueError("Could not find legacy item id in URL (expected /itm/<digits>)")

    if prefer_api is None:
        prefer_api = bool(
            os.environ.get("EBAY_CLIENT_ID", "").strip()
            and os.environ.get("EBAY_CLIENT_SECRET", "").strip()
        )

    if use_ddg_fallback is None:
        use_ddg_fallback = os.environ.get("EBAY_TITLE_DDG_FALLBACK", "").lower() in (
            "1",
            "true",
            "yes",
        )

    errors: list[str] = []

    if prefer_api:
        try:
            return fetch_title_browse_api(legacy_id)
        except Exception as e:
            errors.append(f"api: {e}")

    title = fetch_title_http(normalized)
    if title and _looks_like_listing_title(title):
        return title
    if title and not _looks_like_listing_title(title):
        errors.append("http: parsed text looks like an error/block page, not a listing title")
    elif not title:
        errors.append("http: no title or non-200 response")

    if use_ddg_fallback:
        ddg = fetch_title_ddg_lite(legacy_id)
        if ddg and _looks_like_listing_title(ddg):
            return ddg
        if ddg:
            errors.append("ddg: result text rejected as block/boilerplate")
        else:
            errors.append("ddg: no matching search result")

    if use_playwright:
        try:
            t = fetch_title_playwright(normalized)
            if _looks_like_listing_title(t):
                return t
            errors.append("playwright: title looked like block/boilerplate page")
        except Exception as e:
            errors.append(f"playwright: {e}")

    if use_selenium:
        try:
            t = fetch_title_selenium(normalized)
            if _looks_like_listing_title(t):
                return t
            errors.append("selenium: title looked like block/boilerplate page")
        except Exception as e:
            errors.append(f"selenium: {e}")

    msg = "; ".join(errors) if errors else "failed to resolve title"
    if errors:
        msg += (
            "\n\nIf HTTP fails and Playwright is missing: pip error 407 means your proxy rejected PyPI "
            "(set HTTPS_PROXY user:pass@host:port or fix corporate pip settings). "
            "Reliable alternative: eBay Developer keys — set EBAY_CLIENT_ID and EBAY_CLIENT_SECRET, "
            "then run again (Browse API). "
            "Optional: py -m ebay_title URL --ddg-fallback uses DuckDuckGo Lite after HTTP (before browsers; "
            "search snippet may differ slightly from live HTML)."
        )
    raise RuntimeError(msg)
