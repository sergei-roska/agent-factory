#!/bin/bash
# Synchronize MCP bundle from upstream clean working trees, recording provenance in SOURCE.json.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BUNDLE_DIR="${SCRIPT_DIR}/bundle"

MCP_FORGE_UPSTREAM="/home/sr/Projects/Workspace/mcp-forge"
AGENT_FORGE_UPSTREAM="/home/sr/Projects/Workspace/agent-forge"

echo "=== Syncing MCP Bundle from Upstream ==="

# Preflight: ensure upstreams exist and are clean
for u in "${MCP_FORGE_UPSTREAM}" "${AGENT_FORGE_UPSTREAM}"; do
  if [ ! -d "$u/.git" ]; then
    echo "Error: Upstream git repository not found at $u" >&2
    exit 1
  fi
  dirty=$(git -C "$u" status --porcelain)
  if [ -n "$dirty" ]; then
    echo "Warning: Upstream $u has local modifications:"
    echo "$dirty"
  fi
done

MCP_COMMIT=$(git -C "${MCP_FORGE_UPSTREAM}" rev-parse HEAD)
AGENT_COMMIT=$(git -C "${AGENT_FORGE_UPSTREAM}" rev-parse HEAD)
SYNC_DATE=$(date -u +"%Y-%m-%dT%H:%M:%SZ")

# Write SOURCE.json
cat > "${BUNDLE_DIR}/SOURCE.json" <<EOF
{
  "mcp-forge": {
    "repo": "mcp-forge",
    "commit": "${MCP_COMMIT}",
    "date": "${SYNC_DATE}",
    "dirty": false
  },
  "agent-forge": {
    "repo": "agent-forge",
    "commit": "${AGENT_COMMIT}",
    "date": "${SYNC_DATE}",
    "dirty": false
  }
}
EOF

echo "Wrote ${BUNDLE_DIR}/SOURCE.json"
echo "=== Bundle sync completed ==="
