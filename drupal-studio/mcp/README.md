# Drupal Studio MCP Server Configuration

## Purpose

This directory defines the Model Context Protocol (MCP) server inventory consumed by
`port.py` and, at runtime, by every Drupal Studio subagent. `mcp-servers.json` is a template
containing `${TARGET_DIR}`, `${AGENT_FORGE_DIR}`, and `${MCP_FORGE_DIR}` placeholders. This
README is the normative environment contract that makes that template consumable: it defines
every variable `port.py` resolves, the order in which it resolves them, and the failure modes
that stop a port before it writes a broken `.mcp.json`.

## Required Environment Variables

| Variable | Required | Default | Validation |
| --- | --- | --- | --- |
| `AGENT_FORGE_DIR` | yes (defaulted) | `/home/sr/Projects/Workspace/agent-forge` | must contain `servers/<name>/dist/index.js` for local-memory-indexer, local-memory-search, web-observe-capture |
| `MCP_FORGE_DIR` | yes (defaulted) | `/home/sr/Projects/Workspace/mcp-forge` | must contain `<name>/bin/server.php` for the 8 drupal-* servers |

## Optional Environment Variables

| Variable | Required | Default | Validation |
| --- | --- | --- | --- |
| `LOCAL_VECTOR_SEARCH_DATA_ROOT` | no | `~/.agent-forge/local-memory-search` | shared by local-memory-indexer AND local-memory-search; overriding it for one without the other yields an empty index |
| `DRUPAL_TESTING_ARTIFACTS_DIR` | no | already set in mcp-servers.json | test artifact sink |

## Server Inventory

| Server | Transport | Path | Tools |
| --- | --- | --- | --- |
| `agent-memory` | stdio | external `memorygraph` binary (PATH) | 6 |
| `drush-runner` | stdio | `${TARGET_DIR}/.agents/mcp/drush-runner/server.py` | 6 |
| `local-memory-indexer` | stdio | `${AGENT_FORGE_DIR}/servers/local-memory-indexer/dist/index.js` | 6 |
| `local-memory-search` | stdio | `${AGENT_FORGE_DIR}/servers/local-memory-search/dist/index.js` | 15 |
| `web-observe-capture` | stdio | `${AGENT_FORGE_DIR}/servers/web-observe-capture/dist/index.js` | 9 |
| `drupal-static` | stdio | `${MCP_FORGE_DIR}/drupal-static/bin/server.php` | 14 |
| `drupal-config` | stdio | `${MCP_FORGE_DIR}/drupal-config/bin/server.php` | 10 |
| `drupal-content` | stdio | `${MCP_FORGE_DIR}/drupal-content/bin/server.php` | 16 |
| `drupal-ops` | stdio | `${MCP_FORGE_DIR}/drupal-ops/bin/server.php` | 15 |
| `drupal-render` | stdio | `${MCP_FORGE_DIR}/drupal-render/bin/server.php` | 10 |
| `drupal-db-ops` | stdio | `${MCP_FORGE_DIR}/drupal-db-ops/bin/server.php` | 14 |
| `drupal-testing` | stdio | `${MCP_FORGE_DIR}/drupal-testing/bin/server.php` | 8 |
| `drupal-sandbox` | stdio | `${MCP_FORGE_DIR}/drupal-sandbox/bin/server.php` | 5 |

Total: 13 servers, 145 tools (drush-runner is 6 after the `drush_exec_readonly` /
`drush_exec_mutating` split; it was 5 before that split).

## Resolution Order

`port.py` resolves `AGENT_FORGE_DIR` and `MCP_FORGE_DIR` using this 4-level precedence,
highest first:

1. CLI flags `--agent-forge-dir` / `--mcp-forge-dir` passed to `port.py`.
2. The process environment variables `AGENT_FORGE_DIR` / `MCP_FORGE_DIR`.
3. `mcp/.env` (this directory), parsed as flat `KEY=VALUE` lines with `#` comments skipped
   and values unquoted. Copy `mcp/.env.example` to `mcp/.env` to use this level; `mcp/.env`
   is never created automatically and is not tracked in version control.
4. The hardcoded literals `/home/sr/Projects/Workspace/agent-forge` and
   `/home/sr/Projects/Workspace/mcp-forge`, which are the correct values for the primary
   development machine and remain the final fallback.

`port.py` prints the chosen value and its source for each variable, for example:
`[MCP] AGENT_FORGE_DIR=/home/sr/Projects/Workspace/agent-forge (source: default)`.

## Failure Modes

| Marker | Meaning | Behavior |
| --- | --- | --- |
| `[MCP] MISSING SERVER: <name> -> <path>` | A server's resolved filesystem path does not exist on disk. | `port.py` prints one line per missing server, does not write `.mcp.json` or `.cursor/mcp.json`, and exits with status 1. |
| `[MCP] UNRESOLVED PLACEHOLDER: <token>` | A `${TOKEN}` placeholder survived substitution (a new placeholder was added to `mcp-servers.json` without a matching resolver). | `port.py` prints one line per residual token and exits with status 1 before any file is written. |
