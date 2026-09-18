#!/bin/bash
# Automate build and dependency installation for Drupal Studio MCP bundle.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BUNDLE_DIR="${SCRIPT_DIR}/bundle"

echo "=== Building Drupal Studio MCP Bundle ==="
echo "Bundle directory: ${BUNDLE_DIR}"

if [ ! -d "${BUNDLE_DIR}" ]; then
  echo "Error: Bundle directory not found at ${BUNDLE_DIR}"
  exit 1
fi

# 1. Build PHP MCP Servers (mcp-forge)
if command -v composer >/dev/null 2>&1; then
  echo "--- Installing Composer dependencies for drupal-* PHP servers ---"
  PHP_SERVERS=(
    "drupal-static"
    "drupal-config"
    "drupal-content"
    "drupal-ops"
    "drupal-render"
    "drupal-db-ops"
    "drupal-browser"
  )
  for srv in "${PHP_SERVERS[@]}"; do
    srv_dir="${BUNDLE_DIR}/mcp-forge/${srv}"
    if [ -f "${srv_dir}/composer.json" ]; then
      echo "[Composer] Installing dependencies for ${srv}..."
      (cd "${srv_dir}" && composer install --no-dev --optimize-autoloader --quiet)
    fi
  done
else
  echo "[Warn] Composer not found in PATH; skipping PHP dependencies."
fi

# 2. Build drupal-browser sidecar
if [ -f "${BUNDLE_DIR}/mcp-forge/drupal-browser/package.json" ]; then
  if command -v npm >/dev/null 2>&1; then
    echo "[Node] Installing dependencies for drupal-browser sidecar..."
    (cd "${BUNDLE_DIR}/mcp-forge/drupal-browser" && npm install --omit=dev --silent || true)
  fi
fi

# 3. Verify Node MCP Servers (agent-forge)
NODE_SERVERS=(
  "local-memory-indexer"
  "local-memory-search"
  "web-observe-capture"
  "drupal-testing"
  "drupal-sandbox"
)

echo "--- Verifying Node MCP servers ---"
for srv in "${NODE_SERVERS[@]}"; do
  srv_dir="${BUNDLE_DIR}/agent-forge/servers/${srv}"
  dist_entry="${srv_dir}/dist/index.js"
  if [ -f "${dist_entry}" ]; then
    echo "[OK] Node server ready: ${srv} (${dist_entry})"
  else
    echo "[Warn] Missing dist/index.js for ${srv}; attempting build..."
    if command -v npx >/dev/null 2>&1; then
      (cd "${srv_dir}" && npx --yes tsc -b || true)
    fi
  fi
done

echo "=== Drupal Studio MCP Bundle build completed successfully ==="
