# ANSWERS.md

1. How to run:

- Create a virtual environment, install dependencies, and run the CLI:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m src.cli "United States" "Germany" --field population
```

2. Stack choice:

- I picked Python with Typer and httpx. Typer keeps the CLI small and easy to run on a fresh machine, and httpx gives simple async requests with timeouts. That matters here because the task is mostly about making a reliable API consumer, not building a heavy UI.
- A worse choice would have been a bigger web stack or a frontend-first app. It would add more setup, more moving parts, and more ways for the project to fail the "run it quickly on a fresh machine" requirement.

3. One real edge case:

- The code handles a bad or misspelled country name by treating a 404 as a real "not found" case instead of retrying it forever. See [src/api.py](src/api.py#L76-L82).
- Without that handling, a typo would be retried like a server failure, which would waste time and make the CLI feel broken instead of helpful.
- The CLI then turns that failure into a suggestion flow using fuzzy matches. See [src/cli.py](src/cli.py#L40-L59).

4. AI usage:

- Tool: GitHub Copilot in VS Code.
- Asked: scaffold the project, implement the REST Countries client, add retries and caching, write tests, and draft the README/ANSWERS structure.
- It gave: the initial repo scaffold, the async API client, the CLI shape, retry/caching logic, and the first pass at tests and documentation.
- I changed the AI output in a few places: I fixed the CLI invocation shape to match how Typer actually ran here, changed retry behavior so 404s are not retried, and adjusted the tests to assert the real exit code and suggestion behavior.

5. Honest gap:

- The project is intentionally minimal. The cache is just a local JSON file, and there is no richer ranking/filtering UI or persistent index. Given another day, I would add a small command to browse or compare more fields, plus a more robust cache layer and a few more integration tests.
