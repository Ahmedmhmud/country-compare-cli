import httpx
import asyncio
import time
from typing import Any, Dict, List, Optional

from . import cache

BASE = "https://restcountries.com/v3.1"
DEFAULT_TIMEOUT = 10.0
RETRIES = 3
BACKOFF_FACTOR = 0.5


async def _get_with_retries(client: httpx.AsyncClient, url: str) -> httpx.Response:
    backoff = BACKOFF_FACTOR
    for attempt in range(1, RETRIES + 1):
        try:
            resp = await client.get(url)
            if resp.status_code == 429:
                ra = resp.headers.get("Retry-After")
                if ra:
                    try:
                        await asyncio.sleep(int(ra))
                    except Exception:
                        pass
                resp.raise_for_status()
            resp.raise_for_status()
            return resp
        except (httpx.RequestError, httpx.HTTPStatusError) as e:
            if attempt == RETRIES:
                raise
            await asyncio.sleep(backoff)
            backoff *= 2


async def fetch_country(name: str, client: Optional[httpx.AsyncClient] = None) -> Dict[str, Any]:
    """Fetch country data by name. Uses cache and retries.

    Returns the first match or raises on repeated failure.
    """
    key = f"country:{name.lower()}"
    cached = cache.get_cached(key)
    if cached:
        return cached

    close = False
    if client is None:
        client = httpx.AsyncClient(timeout=DEFAULT_TIMEOUT)
        close = True
    try:
        url = f"{BASE}/name/{name}"
        resp = await _get_with_retries(client, url)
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
