#!/usr/bin/env bash
# Automated CI and Validation Runner for Drupal Studio
# Executes linter, security tests, bundle build with probe, and port dry-run against fixture.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
STUDIO_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"

echo "=== STEP 1: Static Linter Negative Test Suite ==="
python3 "${STUDIO_DIR}/scripts/lint_pack.py" --test

echo "=== STEP 2: Static Pack Linter ==="
python3 "${STUDIO_DIR}/scripts/lint_pack.py"

echo "=== STEP 3: Security Regression Tests ==="
python3 "${STUDIO_DIR}/tests/test_security_regressions.py"

echo "=== STEP 4: Eval-Ops CLI Verification ==="
python3 "${STUDIO_DIR}/skills/eval-ops/scripts/eval_ops_cli.py" --help > /dev/null

echo "=== STEP 5: Bundle Build and Live Stdio Probe ==="
bash "${STUDIO_DIR}/mcp/build.sh"

echo "=== STEP 6: Cross-Host Portability Tests (Fixture) ==="
FIXTURE_DIR="$(mktemp -d /tmp/drupal_fixture_XXXXXX)"
trap 'rm -rf "${FIXTURE_DIR}"' EXIT

mkdir -p "${FIXTURE_DIR}/web"
cat << 'EOF' > "${FIXTURE_DIR}/composer.json"
{
  "name": "fixture/drupal-site",
  "type": "project",
  "require": {
    "drupal/core-recommended": "^11.0"
  }
}
EOF

for fmt in claude cursor antigravity all; do
  echo "--- Testing port --format ${fmt} (dry-run) ---"
  python3 "${STUDIO_DIR}/port.py" --target "${FIXTURE_DIR}" --format "${fmt}" --dry-run
done

echo "--- Testing live port --format all --bundle-mcp --skip-probe ---"
python3 "${STUDIO_DIR}/port.py" --target "${FIXTURE_DIR}" --format all --bundle-mcp --skip-probe

echo "=== ALL DRUPAL STUDIO VERIFICATIONS PASSED SUCCESSFULLY ==="
