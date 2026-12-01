#!/bin/bash
# Automate build, bundling, dependency installation, and live verification for Drupal Studio MCP bundle.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BUNDLE_DIR="${SCRIPT_DIR}/bundle"

echo "=== Building Drupal Studio MCP Bundle ==="
echo "Bundle directory: ${BUNDLE_DIR}"

if [ ! -d "${BUNDLE_DIR}" ]; then
  echo "Error: Bundle directory not found at ${BUNDLE_DIR}" >&2
  exit 1
fi

# Preflight: require composer, php, node
for bin in composer php node python3; do
  if ! command -v "$bin" >/dev/null 2>&1; then
    echo "Error: Required binary '$bin' not found in PATH." >&2
    exit 1
  fi
done

# 1. Build PHP MCP Servers (mcp-forge)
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
  else
    echo "Error: Missing composer.json in ${srv_dir}" >&2
    exit 1
  fi
done

# 2. Build drupal-browser sidecar
if [ -f "${BUNDLE_DIR}/mcp-forge/drupal-browser/package.json" ]; then
  echo "[Node] Installing dependencies for drupal-browser sidecar..."
  (cd "${BUNDLE_DIR}/mcp-forge/drupal-browser" && npm install --omit=dev --silent)
fi

# 3. Verify & install Node MCP Servers (agent-forge)
NODE_SERVERS=(
  "local-memory-indexer"
  "local-memory-search"
  "web-observe-capture"
  "drupal-testing"
  "drupal-sandbox"
)

echo "--- Installing & verifying Node MCP servers ---"
for srv in "${NODE_SERVERS[@]}"; do
  srv_dir="${BUNDLE_DIR}/agent-forge/servers/${srv}"
  if [ -f "${srv_dir}/package.json" ]; then
    echo "[Node] Installing dependencies for ${srv}..."
    (cd "${srv_dir}" && npm install --omit=dev --silent)
  fi
  dist_entry="${srv_dir}/dist/index.js"
  if [ ! -f "${dist_entry}" ]; then
    echo "Error: Missing dist/index.js for ${srv}" >&2
    exit 1
  fi
  echo "[OK] Node server ready: ${srv} (${dist_entry})"
done

# 4. Run live probe against all servers
echo "--- Running live MCP server probe ---"
python3 "${SCRIPT_DIR}/probe.py" --output-json "${SCRIPT_DIR}/tool-registry.json"

echo "=== Drupal Studio MCP Bundle build completed successfully ==="
