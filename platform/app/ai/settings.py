"""Which model the tutor and the bosses talk to.

Saved in the local database from the Settings page. Before anything is saved,
environment variables supply the defaults, so `AI_PROVIDER=... docker compose up`
works without opening the UI. API keys are kept apart, in the keystore: they are not
in the database, exports or backups, and the API only ever reports whether a key is set.
"""

from __future__ import annotations

import logging
import os
from datetime import datetime

import db
import keystore

# The one place default model names live. They date, so check them against each provider's docs now and then.
# kind: which adapter speaks to it. base_url: OpenAI-compatible root.
# recommended: a frontier model Tetra is designed for. price: USD per million tokens, in and out.
DEFAULT_PROVIDER = "anthropic"

PRESETS = {
    "anthropic": {
        "label": "Claude (Anthropic)",
        "kind": "anthropic",
        "base_url": "",
        "model": "claude-opus-5-6",
        "needs_key": True,
        "recommended": True,
        "price": "$4 in, $20 out",
        "key_url": "https://platform.claude.com/settings/keys",
        "openrouter_model": "anthropic/claude-opus-5.6",
    },
    "openai": {
        "label": "GPT (OpenAI)",
        "kind": "openai",
        "base_url": "https://api.openai.com/v1",
        "model": "gpt-6.3-astra",
        "needs_key": True,
        "recommended": True,
        "price": "$8 in, $40 out",
        "key_url": "https://platform.openai.com/api-keys",
        "openrouter_model": "openai/gpt-6.3-astra",
    },
    "google": {
        "label": "Gemini (Google)",
        "kind": "openai",
        "base_url": "https://generativelanguage.googleapis.com/v1beta/openai",
        "model": "gemini-4-carbon",
        "needs_key": True,
        "recommended": True,
        "price": "$4 in, $20 out",
        "key_url": "https://aistudio.google.com/apikey",
        "openrouter_model": "google/gemini-4-carbon",
    },
    "openrouter": {
        "label": "OpenRouter",
        "kind": "openai",
        "base_url": "https://openrouter.ai/api/v1",
        "model": "anthropic/claude-opus-5.6",
        "needs_key": True,
        "key_url": "https://openrouter.ai/settings/keys",
    },
    "deepseek": {
        "label": "DeepSeek",
        "kind": "openai",
        "base_url": "https://api.deepseek.com/v1",
        "model": "deepseek-flash",
        "needs_key": True,
        "key_url": "https://platform.deepseek.com/api_keys",
    },
    "ollama": {
        "label": "Ollama (local)",
        "kind": "openai",
        "base_url": "http://host.docker.internal:11434/v1",
        "model": "",
        "needs_key": False,
    },
    "custom": {
        "label": "Custom (any OpenAI-compatible endpoint)",
        "kind": "openai",
        "base_url": "",
        "model": "",
        "needs_key": False,
    },
    "mock": {
        "label": "Mock (offline demo, canned scores)",
        "kind": "mock",
        "base_url": "",
        "model": "mock",
        "needs_key": False,
    },
}

_KEY = "ai"
_log = logging.getLogger("uvicorn.error")
_FALLBACK_KEY = "ai_fallback"


def _env_defaults() -> dict:
    provider = os.environ.get("AI_PROVIDER", "").strip().lower()
    if provider not in PRESETS:
        provider = DEFAULT_PROVIDER
    base_url = os.environ.get("AI_BASE_URL", "").strip()
    if not base_url and provider == "ollama" and os.environ.get("OLLAMA_BASE_URL"):
        base_url = os.environ["OLLAMA_BASE_URL"].rstrip("/") + "/v1"
    return {
        "provider": provider,
        "model": os.environ.get("AI_MODEL", "").strip(),
        "base_url": base_url,
        "api_key": os.environ.get("AI_API_KEY", "").strip(),
    }


def _address(provider: str, base_url: str | None) -> str:
    return (base_url or "").strip().rstrip("/") or PRESETS[provider]["base_url"].rstrip("/")


def _store_key(provider: str, base_url: str | None, api_key: str) -> None:
    keystore.put(_KEY, {"api_key": api_key, "provider": provider, "address": _address(provider, base_url)} if api_key else {})


def _saved() -> dict:
    """What was saved, or the defaults, with the key that belongs to it."""
    saved = db.get_setting(_KEY)
    if not saved:
        return _env_defaults()
    # The database can be swapped for another one. A key only goes to the address it was saved for.
    stored = keystore.get(_KEY)
    same = (stored.get("provider"), stored.get("address")) == (saved["provider"], _address(saved["provider"], saved.get("base_url")))
    return {**saved, "api_key": stored.get("api_key", "") if same else ""}


def move_key_to_keystore() -> None:
    """For a database from before the keystore."""
    saved = db.get_setting(_KEY)
    if not saved or "api_key" not in saved:
        return
    if api_key := saved.pop("api_key"):
        stored = keystore.get(_KEY)
        # An old copy of the database put back must not replace a newer key for the same place.
        if (stored.get("provider"), stored.get("address")) != (saved["provider"], _address(saved["provider"], saved.get("base_url"))):
            _store_key(saved["provider"], saved.get("base_url"), api_key)
        elif stored.get("api_key") != api_key:
            saved["expires_at"] = ""  # that date belongs to the key that is dropped
            _log.warning("progress.db held a different API key for %s. The one already stored is used. Enter the other in Settings if it is the right one.", saved["provider"])
    db.set_setting(_KEY, saved)


def load_settings() -> dict:
    """Effective settings, with preset defaults filled in."""
    saved = _saved()
    preset = PRESETS[saved["provider"]]
    return {
        "provider": saved["provider"],
        "kind": preset["kind"],
        "model": saved.get("model") or preset["model"],
        "base_url": (saved.get("base_url") or preset["base_url"]).rstrip("/"),
        "api_key": saved.get("api_key", ""),
        "expires_at": saved.get("expires_at", ""),
        "fallback": _load_fallback(saved),
    }


def _load_fallback(main: dict) -> dict | None:
    """The second model, or None. At the same address as the first it can use the same key."""
    saved = db.get_setting(_FALLBACK_KEY)
    if not saved or saved.get("provider") not in PRESETS:
        return None
    provider = saved["provider"]
    here = (provider, _address(provider, saved["base_url"]))
    stored = keystore.get(_FALLBACK_KEY)
    api_key = stored.get("api_key", "") if (stored.get("provider"), stored.get("address")) == here else ""
    if not api_key and here == (main["provider"], _address(main["provider"], main.get("base_url"))):
        api_key = main.get("api_key", "")
    return {
        "provider": provider,
        "kind": PRESETS[provider]["kind"],
        "model": saved["model"] or PRESETS[provider]["model"],
        "base_url": here[1],
        "api_key": api_key,
        "expires_at": "",
    }


def save_fallback(provider: str, model: str, base_url: str, api_key: str | None) -> None:
    """An empty provider turns it off. `api_key=None` keeps the stored key for the same provider at the same address."""
    if not provider:
        db.set_setting(_FALLBACK_KEY, {})
        keystore.put(_FALLBACK_KEY, {})
        return
    if provider not in PRESETS or provider == "mock":
        raise ValueError(f"Unknown provider: {provider}")
    address, model = _address(provider, base_url), model.strip()
    if not address and PRESETS[provider]["kind"] == "openai":
        raise ValueError("Set the base URL for this provider.")
    main = load_settings()
    if (provider, address, model or PRESETS[provider]["model"]) == (main["provider"], main["base_url"], main["model"]):
        raise ValueError("That is the model you already use. Choose a different one to fall back on.")
    previous = keystore.get(_FALLBACK_KEY)
    if api_key is not None:
        keystore.put(_FALLBACK_KEY, {"api_key": api_key.strip(), "provider": provider, "address": address} if api_key.strip() else {})
    elif (previous.get("provider"), previous.get("address")) != (provider, address):
        keystore.put(_FALLBACK_KEY, {})  # it belongs to another address
    try:
        db.set_setting(_FALLBACK_KEY, {"provider": provider, "model": model, "base_url": base_url.strip()})
    except BaseException:
        keystore.put(_FALLBACK_KEY, previous)
        raise


def sign_in_expired(settings: dict) -> bool:
    """With a fallback there is still a model to ask, so nothing has to wait for a new sign-in."""
    return not settings.get("fallback") and bool(settings["expires_at"]) and datetime.fromisoformat(settings["expires_at"]) <= db.now()


def has_key(settings: dict) -> bool:
    """The Anthropic SDK also reads a key from the environment."""
    return bool(settings["api_key"] or (settings["kind"] == "anthropic" and os.environ.get("ANTHROPIC_API_KEY")))


def save_settings(provider: str, model: str, base_url: str, api_key: str | None, expires_at: str = "") -> None:
    """`api_key=None` keeps the stored key for the same provider at the same address. `expires_at` is set for a key from a sign-in."""
    if provider not in PRESETS:
        raise ValueError(f"Unknown provider: {provider}")
    if api_key is None:
        current = _saved()
        # A key sent to a new address would hand it to whoever runs that address.
        same = current["provider"] == provider and _address(provider, current.get("base_url")) == _address(provider, base_url)
        api_key = current.get("api_key", "") if same else ""
        expires_at = current.get("expires_at", "") if same else ""
    previous = keystore.get(_KEY)
    _store_key(provider, base_url, api_key.strip())
    try:
        db.set_setting(
            _KEY,
            {
                "provider": provider,
                "model": model.strip(),
                "base_url": base_url.strip(),
                "expires_at": expires_at,
            },
        )
    except BaseException:
        keystore.put(_KEY, previous)  # the old settings still stand, so their key must too
        raise


def public_settings() -> dict:
    settings = load_settings()
    fallback = settings["fallback"]
    return {
        "provider": settings["provider"],
        "model": settings["model"],
        "base_url": settings["base_url"],
        "has_key": has_key(settings),
        "expires_at": settings["expires_at"],
        "fallback": fallback and {**{k: fallback[k] for k in ("provider", "model", "base_url")}, "has_key": has_key(fallback)},
        "presets": [
            {
                "id": key,
                **{k: preset[k] for k in ("label", "base_url", "model", "needs_key")},
                "recommended": preset.get("recommended", False),
                "price": preset.get("price", ""),
                "key_url": preset.get("key_url", ""),
                "openrouter_model": preset.get("openrouter_model", ""),
            }
            for key, preset in PRESETS.items()
        ],
    }
