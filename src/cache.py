import json
import time
from pathlib import Path

CACHE_PATH = Path(".country_cache.json")
TTL = 3600


def load_cache():
    if not CACHE_PATH.exists():
        return {}
    try:
        with CACHE_PATH.open("r") as f:
            return json.load(f)
    except Exception:
        return {}


def save_cache(d):
    try:
        with CACHE_PATH.open("w") as f:
            json.dump(d, f)
    except Exception:
        pass


def get_cached(key):
    d = load_cache()
    item = d.get(key)
    if not item:
        return None
    if time.time() - item.get("ts", 0) > TTL:
        return None
    return item.get("value")


def set_cached(key, value):
    d = load_cache()
    d[key] = {"ts": time.time(), "value": value}
    save_cache(d)
