"""Sign in with OpenRouter instead of pasting a key (OAuth with PKCE).

    begin()   makes a one-time secret and returns the OpenRouter page to send the learner to
    finish()  trades the code OpenRouter sends back, plus that secret, for a key

The secret never leaves this machine until the exchange, so a code planted by someone
else is useless here. The key expires and can only spend a limited amount.
https://openrouter.ai/docs/guides/overview/auth/oauth
"""

from __future__ import annotations

import base64
import hashlib
import re
import secrets
from datetime import datetime, timedelta
from urllib.parse import urlencode

import httpx

import db

from .providers import AIError
from .settings import PRESETS, save_settings

AUTH_URL = "https://openrouter.ai/auth"
KEYS_URL = "https://openrouter.ai/api/v1/auth/keys"
KEY_DAYS = 30
KEY_LIMIT_USD = 10
_PENDING_KEY = "openrouter_pending"
_PENDING_MINUTES = 15
_LOCAL_ORIGIN = re.compile(r"http://(localhost|127\.0\.0\.1|\[::1\])(:\d{1,5})?")


def begin(origin: str, model: str) -> str:
    """`origin` is where the learner has Tetra open, so OpenRouter can send them back to it."""
    if not _LOCAL_ORIGIN.fullmatch(origin):
        raise ValueError("Open Tetra at http://localhost to sign in.")
    verifier = secrets.token_urlsafe(48)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    db.set_setting(_PENDING_KEY, {"verifier": verifier, "model": model.strip(), "at": db.now().isoformat()})
    query = {
        "callback_url": f"{origin}/connect/openrouter",
        "code_challenge": challenge,
        "code_challenge_method": "S256",
        "limit": KEY_LIMIT_USD,
        "expiration": f"{KEY_DAYS}-days",
    }
    return f"{AUTH_URL}?{urlencode(query)}"


async def finish(code: str, transport: httpx.AsyncBaseTransport | None = None) -> None:
    pending = db.get_setting(_PENDING_KEY) or {}
    db.set_setting(_PENDING_KEY, {})  # one attempt per sign-in
    if not pending or db.now() - datetime.fromisoformat(pending["at"]) > timedelta(minutes=_PENDING_MINUTES):
        raise AIError("This sign-in is no longer valid. Start again.")
    body = {"code": code, "code_verifier": pending["verifier"], "code_challenge_method": "S256"}
    try:
        async with httpx.AsyncClient(timeout=20, transport=transport) as client:
            response = await client.post(KEYS_URL, json=body)
        if response.status_code >= 400:
            raise AIError("OpenRouter did not accept this sign-in. Start again.")
        key = response.json()["key"]
    except (httpx.HTTPError, ValueError, KeyError, TypeError) as exc:
        raise AIError("Could not reach OpenRouter to finish signing in. Start again.") from exc
    save_settings(
        "openrouter",
        pending["model"] or PRESETS["openrouter"]["model"],
        "",
        key,
        expires_at=(db.now() + timedelta(days=KEY_DAYS)).isoformat(),
    )
