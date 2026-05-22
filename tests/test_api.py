import asyncio

import httpx

from src import api, cache


def test_fetch_country_uses_cache(monkeypatch, tmp_path):
    monkeypatch.setattr(cache, "CACHE_PATH", tmp_path / "cache.json")
    cache.set_cached("country:france", {"name": {"common": "France"}, "population": 1})

    class FailingClient:
        async def get(self, url):
            raise AssertionError("network should not be called when cache is warm")

    result = asyncio.run(api.fetch_country("France", client=FailingClient()))

    assert result["name"]["common"] == "France"


def test_fetch_country_raises_not_found(monkeypatch, tmp_path):
    monkeypatch.setattr(cache, "CACHE_PATH", tmp_path / "cache.json")

    async def handler(request):
        return httpx.Response(404, json={"status": 404, "message": "Not found"}, request=request)

    transport = httpx.MockTransport(handler)

    async def run():
        async with httpx.AsyncClient(transport=transport) as client:
            return await api.fetch_country("NoCountryHere", client=client)

    try:
        asyncio.run(run())
    except api.CountryNotFoundError as exc:
        assert "NoCountryHere" in str(exc)
    else:
        raise AssertionError("expected CountryNotFoundError")


def test_retry_on_rate_limit(monkeypatch, tmp_path):
    monkeypatch.setattr(cache, "CACHE_PATH", tmp_path / "cache.json")
    sleeps = []

    async def fake_sleep(seconds):
        sleeps.append(seconds)

    monkeypatch.setattr(api.asyncio, "sleep", fake_sleep)

    calls = {"count": 0}

    async def handler(request):
        calls["count"] += 1
        if calls["count"] == 1:
            return httpx.Response(429, headers={"Retry-After": "1"}, request=request)
        return httpx.Response(200, json=[{"name": {"common": "Spain"}, "population": 10}], request=request)

    transport = httpx.MockTransport(handler)

    async def run():
        async with httpx.AsyncClient(transport=transport) as client:
            return await api.fetch_country("Spain", client=client)

    result = asyncio.run(run())

    assert result["name"]["common"] == "Spain"
    assert calls["count"] == 2
    assert sleeps[0] == 1.0