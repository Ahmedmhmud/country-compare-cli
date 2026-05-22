import asyncio
import typer
from typing import Optional

from . import api, utils

app = typer.Typer(help="Country compare CLI")


def _fmt_num(n):
    try:
        return f"{int(n):,}"
    except Exception:
        return str(n)


@app.command()
def compare(country1: str, country2: str, field: Optional[str] = typer.Option("population", help="Field to compare (population|area)")):
    """
    Compare two countries on a simple numeric field (population or area).
    """
    field = field or "population"
    if field not in ("population", "area"):
        typer.secho("Unsupported field. Use 'population' or 'area'.", fg=typer.colors.RED)
        raise typer.Exit(code=2)

    typer.echo(f"Fetching {country1} and {country2}...")
    had_error = False
    try:
        data = asyncio.run(api.fetch_countries([country1, country2]))
    except Exception as e:
        typer.secho(f"Error fetching countries: {e}", fg=typer.colors.RED)
        raise typer.Exit(code=2)

    for name in (country1, country2):
        item = data.get(name)
        if not item:
            typer.secho(f"No data for {name}", fg=typer.colors.RED)
            continue
        if isinstance(item, Exception):
            typer.secho(f"{name}: API error: {item}", fg=typer.colors.RED)
            had_error = True
            try:
                all_names = asyncio.run(api.fetch_all_names())
                sugg = utils.fuzzy_suggest(name, all_names, limit=5)
                if sugg:
                    typer.echo(f"Did you mean: {', '.join(sugg)} ?")
            except Exception:
                pass
            continue
        if isinstance(item, dict) and "error" in item:
            typer.secho(f"{name}: API error: {item['error']}", fg=typer.colors.RED)
            had_error = True
            try:
                all_names = asyncio.run(api.fetch_all_names())
                sugg = utils.fuzzy_suggest(name, all_names, limit=5)
                if sugg:
                    typer.echo(f"Did you mean: {', '.join(sugg)} ?")
            except Exception:
                pass
            continue

        # show requested field
        val = item.get(field)
        display_name = item.get("name", {}).get("common") or name
        typer.echo(f"{display_name}: { _fmt_num(val) }")

    if had_error:
        raise typer.Exit(code=2)


if __name__ == "__main__":
    app()
