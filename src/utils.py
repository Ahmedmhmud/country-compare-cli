from typing import List


def fuzzy_suggest(query: str, choices: List[str], limit: int = 5) -> List[str]:
    """Very small fallback fuzzy suggestion: startswith then head.

    We'll improve with `rapidfuzz` later.
    """
    q = query.lower()
    starts = [c for c in choices if c.lower().startswith(q)]
    if starts:
        return starts[:limit]
    return choices[:limit]
