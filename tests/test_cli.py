import asyncio

from typer.testing import CliRunner

import src.cli as cli


runner = CliRunner()


def test_compare_prints_values(monkeypatch):
    async def fake_fetch_countries(names):
        return {
            names[0]: {"name": {"common": names[0]}, "population": 100, "area": 10},
            names[1]: {"name": {"common": names[1]}, "population": 200, "area": 20},
        }

    monkeypatch.setattr(cli.api, "fetch_countries", fake_fetch_countries)

    result = runner.invoke(cli.app, ["Alpha", "Beta", "--field", "population"])

    assert result.exit_code == 0
    assert "Alpha: 100" in result.stdout
    assert "Beta: 200" in result.stdout


def test_compare_suggests_on_bad_input(monkeypatch):
    async def fake_fetch_countries(names):
        return {names[0]: {"error": "404"}, names[1]: {"name": {"common": names[1]}, "population": 200}}

    async def fake_fetch_all_names():
        return ["Canada", "Cameroon", "Cambodia"]

    monkeypatch.setattr(cli.api, "fetch_countries", fake_fetch_countries)
    monkeypatch.setattr(cli.api, "fetch_all_names", fake_fetch_all_names)

    result = runner.invoke(cli.app, ["Canda", "Germany", "--field", "population"])

    assert result.exit_code == 2
    assert "Did you mean:" in result.stdout
