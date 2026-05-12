from __future__ import annotations

from ebay_title.http_fetch import _strip_ebay_suffix


def fetch_title_playwright(url: str, timeout_ms: int = 60_000) -> str:
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as e:
        raise RuntimeError(
            "Playwright is not installed. Install with: "
            "py -m pip install -r requirements-playwright.txt && py -m playwright install chromium "
            "(from the package directory that contains requirements-playwright.txt). "
            "If pip shows 407 Proxy Authentication Required, configure HTTPS_PROXY with credentials "
            "or use an internal PyPI mirror; alternatively set EBAY_CLIENT_ID and EBAY_CLIENT_SECRET "
            "for the official Browse API and omit Playwright."
        ) from e

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        try:
            page = browser.new_page()
            page.goto(url, wait_until="domcontentloaded", timeout=timeout_ms)

            og = page.locator('meta[property="og:title"]')
            if og.count() > 0:
                content = og.first.get_attribute("content")
                if content and content.strip():
                    return _strip_ebay_suffix(content.strip())

            for sel in (
                "h1.x-item-title__mainTitle",
                '[data-testid="x-item-title"] h1',
                "h1.it-ttl",
                "h1",
            ):
                loc = page.locator(sel).first
                try:
                    loc.wait_for(state="attached", timeout=15_000)
                    text = loc.inner_text(timeout=5_000).strip()
                    if text and len(text) > 3:
                        return _strip_ebay_suffix(text)
                except Exception:
                    continue
        finally:
            browser.close()
    raise RuntimeError("Could not read title from page (og:title / eBay h1 selectors)")
