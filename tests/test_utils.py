from src.utils import fuzzy_suggest


def test_fuzzy_suggest_prefers_close_matches():
    choices = ["Canada", "Cameroon", "Cambodia", "Germany"]

    result = fuzzy_suggest("Canda", choices, limit=3)

    assert result[0] in {"Canada", "Cameroon", "Cambodia"}
    assert "Germany" not in result[:1]
