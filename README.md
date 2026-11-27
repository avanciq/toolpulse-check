# Toolpulse check (GitHub Action)

Run on every release of your MCP server. It asks [Toolpulse](https://toolpulse.avanciq.com) (free) two things and fails the build if either is bad:

1. Does any tool text carry a **hidden-instruction flag** (text that may work against the person using it)? A flag is a signal, not a verdict; the exact words are shown.
2. Did the **tool surface change** from the version you approved? Unexpected tool or description changes are how "rug pulls" happen.

```yaml
name: toolpulse
on: [release, workflow_dispatch]
jobs:
  check:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: avanciq/toolpulse-check@v1
        with:
          server: io.github.you/your-server      # or your public https MCP URL
          # approved-hash-file: .toolpulse-hash  # default; first run: set update-hash: true, then commit the file
          # fail-on-down: true
```

Approve a reviewed change: run once with `update-hash: true` and commit `.toolpulse-hash`.

Inputs: `server`, `tool`, `approved-hash-file`, `update-hash`, `fail-on-flags`, `fail-on-change`, `fail-on-down`, `api-key` (free key: `curl -X POST https://toolpulse.avanciq.com/v1/keys`), `api-base`. Outputs: `current-hash`, `flags`.

Privacy: only the server name/URL and the hash are sent. Toolpulse never calls your tools and never logs in. Standard library Python only.

## Badge for your README
`[![Toolpulse](https://toolpulse.avanciq.com/badge/ID.svg)](https://toolpulse.avanciq.com/s/ID/)` - ID is on your server's Toolpulse page.

MIT licence, Avanciq.
