#!/usr/bin/env bash
# Smoke test script for drupal-static MCP server
set -euo pipefail

if [[ -z "${MCP_FORGE_DIR:-}" ]]; then
  echo "[SKIP] MCP_FORGE_DIR not set; smoke suite not run"
  exit 0
fi

SERVER_DIR="${MCP_FORGE_DIR}/drupal-static"
SUITE_FILE="$SERVER_DIR/tests/run_smoke_tests.php"

echo "=== Running drupal-static smoke tests ==="
if [[ -f "$SUITE_FILE" ]]; then
  php "$SUITE_FILE"
  echo "PASS: Smoke tests completed successfully."
else
  echo "[SKIP] MCP_FORGE_DIR not set; smoke suite not run"
  exit 0
fi
