from __future__ import annotations

import argparse
import sys

from ebay_title.title import fetch_title


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Print eBay listing title for a given item URL.")
    p.add_argument("url", help="Listing URL, e.g. https://www.ebay.com/itm/123456789")
    p.add_argument(
        "--no-api",
        action="store_true",
        help="Do not use Browse API even if EBAY_CLIENT_* env vars are set.",
    )
    p.add_argument(
        "--no-playwright",
        action="store_true",
        help="Skip Playwright headless Chromium.",
    )
    p.add_argument(
        "--no-selenium",
        action="store_true",
        help="Skip Selenium + Chrome.",
    )
    p.add_argument(
        "--ddg-fallback",
        action="store_true",
        help="After HTTP fails, query DuckDuckGo Lite before Playwright/Selenium (search snippet; may differ from live page).",
    )
    args = p.parse_args(argv)

    prefer_api: bool | None = False if args.no_api else None
    try:
        title = fetch_title(
            args.url,
            prefer_api=prefer_api,
            use_playwright=not args.no_playwright,
            use_selenium=not args.no_selenium,
            use_ddg_fallback=True if args.ddg_fallback else None,
        )
    except (ValueError, RuntimeError) as e:
        print(e, file=sys.stderr)
        return 1
    print(title)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
