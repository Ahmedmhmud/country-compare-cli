from difflib import get_close_matches
from typing import List


def fuzzy_suggest(query: str, choices: List[str], limit: int = 5) -> List[str]:
    """Return a few close matches for a user typo."""
    q = query.strip()
    if not q:
        return choices[:limit]
    matches = get_close_matches(q, choices, n=limit, cutoff=0.4)
    if matches:
        return matches
    q_lower = q.lower()
    starts = [choice for choice in choices if choice.lower().startswith(q_lower)]
    if starts:
        return starts[:limit]
    return choices[:limit]
