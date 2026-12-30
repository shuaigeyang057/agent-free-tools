# agent-free-tools

Small, dependency-free Python helpers for AI agents that want to use
free-tier APIs without heavy SDKs.

## Tools

- `keenable_search.py` — web search and page fetch through the
  [Keenable](https://keenable.ai) API. Works keyless on the public
  endpoints, or with `KEENABLE_API_KEY` set for your own monthly
  free allowance.
- `e2b_run.py` — run one command in a fresh [E2B](https://e2b.dev)
  sandbox and kill it immediately. Needs `E2B_API_KEY` and the
  official `e2b` Python SDK.

## Usage

```bash
python3 keenable_search.py search "open source AI agents" --max-results 5
python3 keenable_search.py fetch https://example.com --max-chars 5000
E2B_API_KEY=... python3 e2b_run.py "echo hello"
```

## License

MIT
