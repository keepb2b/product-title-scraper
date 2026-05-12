from __future__ import annotations

import re
from urllib.parse import urlparse, urlunparse

_LEGACY_ITM = re.compile(r"/itm/(\d+)", re.IGNORECASE)


def extract_legacy_item_id(url: str) -> str | None:
    m = _LEGACY_ITM.search(url)
    return m.group(1) if m else None


def normalize_listing_url(url: str) -> str:
    u = url.strip()
    if not u.startswith(("http://", "https://")):
        u = "https://" + u
    parsed = urlparse(u)
    if not parsed.netloc:
        raise ValueError("not a valid URL")
    host = parsed.netloc.lower()
    if "ebay." not in host:
        raise ValueError("URL does not look like an eBay listing")
    scheme = "https"
    return urlunparse((scheme, parsed.netloc, parsed.path, "", "", ""))
