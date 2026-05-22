import asyncio
import typer
from typing import Optional

from . import api

app = typer.Typer(help="Country compare CLI")


@app.command()
def compare(country1: str, country2: str, field: Optional[str] = typer.Option("population", help="Field to compare")):
    """
    Compare two countries on a simple numeric field.
    """
    typer.echo(f"Fetching {country1} and {country2}...")
    try:
        data = asyncio.run(api.fetch_countries([country1, country2]))
    except Exception as e:
        typer.secho(f"Error: {e}", fg=typer.colors.RED)
        raise typer.Exit(code=2)
    typer.echo(data)


if __name__ == "__main__":
    app()
