# gh-issue-triager

Read-only CLI agent that pulls open issues from a public GitHub repo, asks a local LLM to classify each one (`bug` / `feature` / `question` / `docs` / `other`) with a priority and possible duplicate, and writes a Markdown triage report.

Roughly 200 lines of agent logic; the rest is plumbing and tests.

## Usage

```bash
pip install -e ".[dev]"

# Offline / CI mode using a deterministic mock LLM.
issue-triager owner/repo --model mock --limit 10

# Real run via Ollama.
ollama pull llama3.1
issue-triager fastapi/fastapi --limit 20 --model ollama:llama3.1 --out triage.md
```

`GITHUB_TOKEN` is optional. With it, you get the higher rate limit; without it, public repos still work.

## How it works

Four stages.

`GitHubClient.list_open_issues` fetches `/repos/{owner}/{repo}/issues?state=open` and filters out PRs, which GitHub returns from the same endpoint.

For each issue, the prompt builder creates a one-line summary of every *other* open issue and includes them as candidate duplicates. This is what makes duplicate detection work without embeddings; the model picks up overlap from the titles.

The system prompt pins a strict JSON schema:

```
{"kind": "...", "priority": "...", "duplicate_of": <int|null>, "rationale": "..."}
```

With Ollama the request also sets `format: json` to use JSON mode. Temperature is 0.

The response goes through `parse_classification` (regex-extract the JSON block, fall back on parse failure) and then `_validate`, which clamps `kind` and `priority` to the allowed sets and only accepts `duplicate_of` if it actually points at one of the other issues. The whole point is that you cannot trust an LLM to keep its own schema, so the agent validates the output rather than relying on it.

Sorted by priority then issue number, rendered as Markdown.

## Example output

See [`examples/example-report.md`](examples/example-report.md).

## Limitations

Duplicate detection only sees titles, not bodies. For a real maintenance workflow you'd want to embed title+body and pass top-k candidates as context. I left embeddings out because they balloon the dependency footprint and the title-level approximation is right often enough for triage suggestions where a human will review before any label is applied.

## Development

```bash
pip install -e ".[dev]"
pytest          # 13 tests, no network
ruff check src tests
```

## License

MIT.
