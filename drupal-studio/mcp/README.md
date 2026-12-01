# Drupal Studio MCP Server Configuration

## Purpose

This directory defines the Model Context Protocol (MCP) server inventory consumed by
`port.py` and, at runtime, by every Drupal Studio subagent. `mcp-servers.json` is a template
containing `${TARGET_DIR}`, `${AGENT_FORGE_DIR}`, `${MCP_FORGE_DIR}`, and `${DOCROOT}` placeholders. This
README is the normative environment contract that makes that template consumable: it defines
every variable `port.py` resolves, the order in which it resolves them, and the failure modes
that stop a port before it writes a broken `.mcp.json`.

## Required Environment Variables

| Variable | Required | Default | Validation |
| --- | --- | --- | --- |
| `AGENT_FORGE_DIR` | yes (defaulted) | `mcp/bundle/agent-forge` | must contain `servers/<name>/dist/index.js` for local-memory-indexer, local-memory-search, web-observe-capture, drupal-testing, drupal-sandbox |
| `MCP_FORGE_DIR` | yes (defaulted) | `mcp/bundle/mcp-forge` | must contain `<name>/bin/server.php` for the 7 drupal-* PHP servers |
| `DOCROOT` | no | `web` | relative web root path inside target project |

## Optional Environment Variables

| Variable | Required | Default | Validation |
| --- | --- | --- | --- |
| `LOCAL_VECTOR_SEARCH_DATA_ROOT` | no | `~/.agent-forge/local-memory-search` | shared by local-memory-indexer AND local-memory-search; overriding it for one without the other yields an empty index |
| `DRUPAL_TESTING_ARTIFACTS_DIR` | no | already set in mcp-servers.json | test artifact sink |

## Server Inventory (Measured via `mcp/probe.py`)

| Server | Transport | Path | Tools |
| --- | --- | --- | --- |
| `agent-memory` | stdio | external `memorygraph` binary (PATH) | 12 |
| `drush-runner` | stdio | `${TARGET_DIR}/.agents/mcp/drush-runner/server.py` | 6 |
| `local-memory-indexer` | stdio | `${AGENT_FORGE_DIR}/servers/local-memory-indexer/dist/index.js` | 6 |
| `local-memory-search` | stdio | `${AGENT_FORGE_DIR}/servers/local-memory-search/dist/index.js` | 15 |
| `web-observe-capture` | stdio | `${AGENT_FORGE_DIR}/servers/web-observe-capture/dist/index.js` | 13 |
| `drupal-static` | stdio | `${MCP_FORGE_DIR}/drupal-static/bin/server.php` | 12 |
| `drupal-config` | stdio | `${MCP_FORGE_DIR}/drupal-config/bin/server.php` | 10 |
| `drupal-content` | stdio | `${MCP_FORGE_DIR}/drupal-content/bin/server.php` | 16 |
| `drupal-ops` | stdio | `${MCP_FORGE_DIR}/drupal-ops/bin/server.php` | 14 |
| `drupal-render` | stdio | `${MCP_FORGE_DIR}/drupal-render/bin/server.php` | 10 |
| `drupal-db-ops` | stdio | `${MCP_FORGE_DIR}/drupal-db-ops/bin/server.php` | 14 |
| `drupal-browser` | stdio | `${MCP_FORGE_DIR}/drupal-browser/bin/server.php` | 8 |
| `drupal-testing` | stdio | `${AGENT_FORGE_DIR}/servers/drupal-testing/dist/index.js` | 12 |
| `drupal-sandbox` | stdio | `${AGENT_FORGE_DIR}/servers/drupal-sandbox/dist/index.js` | 9 |

Total: 14 servers, 157 tools.

## Server Opt-in Configurations (R-5)

Certain mutating and testing servers are hard-gated by default and require explicit project-level JSON configuration files:

1. **`drupal-sandbox`**: Requires `.drupal-sandbox.json` with `"enabled": true` and an allowlisted target matching `$databases['sandbox']`. Copy from `.drupal-sandbox.example.json`. If disabled, `devops` halts mutations with `SANDBOX_DISABLED`.
2. **`drupal-testing`**: Requires `.drupal-testing.json` for allowlisted test execution and artifact sink configuration. Copy from `.drupal-testing.example.json`.
3. **`web-observe-capture`**: Requires `.web-observe-capture.json` for non-anonymous accounts and base URL overrides. Copy from `.web-observe-capture.example.json`.

## Live Verification (`probe.py`)

Run the probe harness to verify all 14 servers respond to JSON-RPC handshake and `tools/list`:

```bash
python3 mcp/probe.py --output-json mcp/tool-registry.json
```

## Resolution Order

`port.py` resolves `AGENT_FORGE_DIR` and `MCP_FORGE_DIR` using this 4-level precedence, highest first:

1. CLI flags `--agent-forge-dir` / `--mcp-forge-dir` passed to `port.py`.
2. The process environment variables `AGENT_FORGE_DIR` / `MCP_FORGE_DIR`.
3. `mcp/.env`, parsed as flat `KEY=VALUE` lines with `#` comments skipped.
4. Studio autonomous bundle paths (`mcp/bundle/agent-forge` and `mcp/bundle/mcp-forge`). If the bundle is not present, `port.py` halts with an error.

`port.py` prints the chosen value and its source for each variable, for example:
`[MCP] AGENT_FORGE_DIR=mcp/bundle/agent-forge (source: bundle)`.

## Failure Modes

| Marker | Meaning | Behavior |
| --- | --- | --- |
| `[MCP] MISSING SERVER: <name> -> <path>` | A server's resolved filesystem path does not exist on disk. | `port.py` prints one line per missing server, does not write MCP configs, and exits with status 1. |
| `[MCP] UNRESOLVED PLACEHOLDER: <token>` | A `${TOKEN}` placeholder survived substitution. | `port.py` prints one line per residual token and exits with status 1 before any file is written. |
