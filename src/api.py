import asyncio
from urllib.parse import quote
from typing import Any, Dict, List, Optional

import httpx

from . import cache

BASE = "https://restcountries.com/v3.1"
DEFAULT_TIMEOUT = 10.0
RETRIES = 3
BACKOFF_FACTOR = 0.5


class CountryLookupError(RuntimeError):
    """Raised when a country could not be fetched after retries."""


class CountryNotFoundError(CountryLookupError):
    """Raised when the API says the country does not exist."""


def _is_retryable_status(status_code: int) -> bool:
    return status_code == 429 or status_code >= 500


async def _get_with_retries(client: httpx.AsyncClient, url: str) -> httpx.Response:
    backoff = BACKOFF_FACTOR
    for attempt in range(1, RETRIES + 1):
        try:
            resp = await client.get(url)
            if resp.status_code == 404:
                resp.raise_for_status()
            if _is_retryable_status(resp.status_code):
                if attempt == RETRIES:
                    resp.raise_for_status()
                if resp.status_code == 429:
                    retry_after = resp.headers.get("Retry-After")
                    if retry_after:
                        try:
                            await asyncio.sleep(float(retry_after))
                        except Exception:
                            pass
                    else:
                        await asyncio.sleep(backoff)
                else:
                    await asyncio.sleep(backoff)
                backoff *= 2
                continue
            resp.raise_for_status()
            return resp
        except httpx.HTTPStatusError:
            raise
        except httpx.RequestError:
            if attempt == RETRIES:
                raise
            await asyncio.sleep(backoff)
            backoff *= 2


async def fetch_country(name: str, client: Optional[httpx.AsyncClient] = None) -> Dict[str, Any]:
    """Fetch country data by name. Uses cache and retries.

    Returns the first match or raises on repeated failure.
    """
    key = f"country:{name.lower().strip()}"
    cached = cache.get_cached(key)
    if cached:
        return cached

    close = False
    if client is None:
        client = httpx.AsyncClient(timeout=DEFAULT_TIMEOUT)
        close = True
    try:
        url = f"{BASE}/name/{quote(name.strip())}"
        try:
            resp = await _get_with_retries(client, url)
        except httpx.HTTPStatusError as exc:
            if exc.response.status_code == 404:
                raise CountryNotFoundError(name) from exc
            raise CountryLookupError(str(exc)) from exc
        data = resp.json()
        result = data[0] if isinstance(data, list) and data else data
        try:
            cache.set_cached(key, result)
        except Exception:
            pass
        return result
    finally:
        if close:
            await client.aclose()


async def fetch_all_names() -> List[str]:
    """Fetch all country common names (cached)."""
    key = "country:all_names"
    cached = cache.get_cached(key)
    if cached:
        return cached
    async with httpx.AsyncClient(timeout=DEFAULT_TIMEOUT) as client:
        url = f"{BASE}/all?fields=name"
        resp = await _get_with_retries(client, url)
        data = resp.json()
        names: List[str] = []
        for item in data:
            nm = item.get("name", {}).get("common")
            if nm:
                names.append(nm)
        cache.set_cached(key, names)
        return names


async def fetch_countries(names: List[str]) -> Dict[str, Any]:
    """Fetch multiple countries concurrently and return name->result mapping."""
    async with httpx.AsyncClient(timeout=DEFAULT_TIMEOUT) as client:
        tasks = [fetch_country(n, client=client) for n in names]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        out: Dict[str, Any] = {}
        for name, res in zip(names, results):
            if isinstance(res, Exception):
                out[name] = {"error": str(res)}
            else:
                out[name] = res
        return out
