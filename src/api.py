import httpx
import asyncio
from typing import Any, Dict, List, Optional

BASE = "https://restcountries.com/v3.1"


async def fetch_country(name: str, client: Optional[httpx.AsyncClient] = None) -> Dict[str, Any]:
    """Fetch country data by name from REST Countries API.

    Returns the first match or raises an httpx.HTTPStatusError on non-2xx.
    """
    close = False
    if client is None:
        client = httpx.AsyncClient(timeout=10.0)
        close = True
    try:
        resp = await client.get(f"{BASE}/name/{name}")
        resp.raise_for_status()
        data = resp.json()
        if isinstance(data, list) and data:
            return data[0]
        return data
    finally:
        if close:
            await client.aclose()


async def fetch_countries(names: List[str]) -> Dict[str, Any]:
    """Fetch multiple countries concurrently.

    Returns a mapping name -> data or error string.
    """
    async with httpx.AsyncClient(timeout=10.0) as client:
        tasks = [fetch_country(n, client=client) for n in names]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        out: Dict[str, Any] = {}
        for name, res in zip(names, results):
            if isinstance(res, Exception):
                out[name] = {"error": str(res)}
            else:
                out[name] = res
        return out
