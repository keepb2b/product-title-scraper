from __future__ import annotations

import base64
import os
from typing import Any

import httpx

DEFAULT_SCOPE = "https://api.ebay.com/oauth/api_scope/buy.item.read"


def _api_hosts() -> tuple[str, str]:
    if os.environ.get("EBAY_USE_SANDBOX", "").lower() in ("1", "true", "yes"):
        return "https://api.sandbox.ebay.com", "https://api.sandbox.ebay.com"
    return "https://api.ebay.com", "https://api.ebay.com"


def _application_token(client_id: str, client_secret: str, scope: str) -> str:
    api_root, _ = _api_hosts()
    token_url = f"{api_root}/identity/v1/oauth2/token"
    basic = base64.b64encode(f"{client_id}:{client_secret}".encode()).decode()
    with httpx.Client(timeout=30.0) as client:
        r = client.post(
            token_url,
            headers={
                "Authorization": f"Basic {basic}",
                "Content-Type": "application/x-www-form-urlencoded",
            },
            data={"grant_type": "client_credentials", "scope": scope},
        )
        r.raise_for_status()
        data: dict[str, Any] = r.json()
    token = data.get("access_token")
    if not token or not isinstance(token, str):
        raise RuntimeError("OAuth response missing access_token")
    return token


def fetch_title_browse_api(legacy_item_id: str) -> str:
    client_id = os.environ.get("EBAY_CLIENT_ID", "").strip()
    client_secret = os.environ.get("EBAY_CLIENT_SECRET", "").strip()
    if not client_id or not client_secret:
        raise RuntimeError("EBAY_CLIENT_ID and EBAY_CLIENT_SECRET must be set")

    scope = os.environ.get("EBAY_OAUTH_SCOPE", DEFAULT_SCOPE).strip()
    marketplace = os.environ.get("EBAY_MARKETPLACE_ID", "EBAY_US").strip()

    _, browse_root = _api_hosts()
    token = _application_token(client_id, client_secret, scope)

    item_url = f"{browse_root}/buy/browse/v1/item/get_item_by_legacy_id"
    with httpx.Client(timeout=30.0) as client:
        r = client.get(
            item_url,
            params={"legacy_item_id": legacy_item_id},
            headers={
                "Authorization": f"Bearer {token}",
                "X-EBAY-C-MARKETPLACE-ID": marketplace,
            },
        )
        r.raise_for_status()
        data = r.json()

    title = data.get("title")
    if title and isinstance(title, str) and title.strip():
        return title.strip()
    raise RuntimeError("Browse API JSON did not contain a usable title")
