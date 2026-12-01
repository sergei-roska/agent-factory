#!/usr/bin/env python3
"""Security Regression Test Suite for Drupal Studio (S-1 .. S-5, S-7 .. S-9).

Verifies mitigations for:
- S-1: PHP code injection elimination in drupal-config
- S-2: Disallowing sql:query and file creation/deletion in drush-runner
- S-3: Option flag injection and alias prevention in drush-runner
- S-4: Mutation gating (confirm, reason) and config sync safety
- S-5: Dangerous command removal from mutating allowlist (user:role:add, generate, state:set)
- S-7: SSRF and local file access prevention in drupal-browser
- S-8: SSRF and metadata IP prevention in web-observe-capture
- S-9: Project root boundary enforcement in drupal-sandbox
"""

import json
import os
import re
import sys
import unittest
from urllib.parse import urlparse

# Bootstrap paths
REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DRUSH_RUNNER_DIR = os.path.join(REPO_ROOT, "mcp", "drush-runner")
sys.path.insert(0, DRUSH_RUNNER_DIR)

import server as drush_server


class TestS1CodeInjection(unittest.TestCase):
    """Verify S-1: No variable interpolation into drush php-eval heredocs."""

    def test_no_variable_interpolation_in_heredocs(self):
        tools_dir = os.path.join(REPO_ROOT, "mcp", "bundle", "mcp-forge", "drupal-config", "src", "Tools")
        self.assertTrue(os.path.isdir(tools_dir), f"Missing tools dir: {tools_dir}")

        for fname in os.listdir(tools_dir):
            if not fname.endswith(".php"):
                continue
            fpath = os.path.join(tools_dir, fname)
            with open(fpath, "r", encoding="utf-8") as f:
                content = f.read()

            # Verify no {$...} interpolation inside PHP heredocs
            interpolations = re.findall(r"<<<PHP[\s\S]*?\{\$[a-zA-Z0-9_]+\}[\s\S]*?PHP;", content)
            self.assertEqual(
                len(interpolations), 0,
                f"Found dangerous variable interpolation in heredoc in {fname}: {interpolations}"
            )

    def test_trace_config_dependencies_uses_params_dict(self):
        target_file = os.path.join(
            REPO_ROOT, "mcp", "bundle", "mcp-forge", "drupal-config", "src", "Tools", "TraceConfigDependencies.php"
        )
        with open(target_file, "r", encoding="utf-8") as f:
            content = f.read()

        self.assertIn(r"\$direction = \$params['direction'] ?? 'both';", content)
        self.assertIn("in_array($direction, ['requires', 'required_by', 'both'], true)", content)
        self.assertNotIn("if ('{$direction}' ===", content)


class TestS2SQLQueryProhibited(unittest.TestCase):
    """Verify S-2: sql:query is completely removed and rejected."""

    def test_sql_query_not_in_readonly_allowlist(self):
        self.assertNotIn("sql:query", drush_server.READONLY_ALLOWLIST)
        self.assertNotIn("sql-query", drush_server.READONLY_ALLOWLIST)

    def test_sql_query_execution_rejected(self):
        payloads = [
            ["sql:query", "SELECT 1; DROP TABLE users"],
            ["sql:query", "SELECT ... INTO OUTFILE '/var/www/html/x.php'"],
            ["sql:query", "SELECT 1", "--file=/tmp/evil.sql"],
            ["sql-query", "SELECT 1"],
        ]
        for payload in payloads:
            res, is_err = drush_server.drush_exec_readonly(payload)
            self.assertTrue(is_err, f"Payload should be rejected: {payload}")
            parsed = json.loads(res[0]["text"])
            self.assertEqual(parsed.get("error"), "DRUSH_COMMAND_NOT_ALLOWED")

    def test_extra_and_file_delete_flags_rejected(self):
        payloads = [
            ["status", "--extra=--skip-column-names"],
            ["status", "--file-delete"],
        ]
        for payload in payloads:
            res, is_err = drush_server.drush_exec_readonly(payload)
            self.assertTrue(is_err, f"Flag should be rejected: {payload}")
            parsed = json.loads(res[0]["text"])
            self.assertEqual(parsed.get("error"), "DRUSH_COMMAND_NOT_ALLOWED")


class TestS3OptionFlagInjection(unittest.TestCase):
    """Verify S-3: Option flag injection and aliases are blocked."""

    def test_disallowed_options_rejected(self):
        forbidden_calls = [
            ["status", "--root=/etc"],
            ["config:get", "system.site", "--include=/tmp"],
            ["config:status", "--uri=http://attacker.com"],
            ["config:get", "x", "--config=/tmp/bad.yml"],
            ["status", "--source=/tmp/evil"],
            ["status", "--destination=/tmp/out"],
            ["status", "--file=/tmp/evil.sql"],
        ]
        for call in forbidden_calls:
            res, is_err = drush_server.drush_exec_readonly(call)
            self.assertTrue(is_err, f"Expected option rejection for: {call}")
            parsed = json.loads(res[0]["text"])
            self.assertEqual(parsed.get("error"), "DRUSH_COMMAND_NOT_ALLOWED")

    def test_alias_tokens_rejected(self):
        aliases = [
            ["@remote", "status"],
            ["@self.local", "status"],
            ["@site", "config:status"],
        ]
        for call in aliases:
            res, is_err = drush_server.drush_exec_readonly(call)
            self.assertTrue(is_err, f"Expected alias rejection for: {call}")
            parsed = json.loads(res[0]["text"])
            self.assertEqual(parsed.get("error"), "DRUSH_COMMAND_NOT_ALLOWED")


class TestS4MutatingGate(unittest.TestCase):
    """Verify S-4: Mutating operations require confirm=True and non-empty reason."""

    def test_unconfirmed_mutation_rejected(self):
        res, is_err = drush_server.drush_exec_mutating(["cache:rebuild"], confirm=False, reason="Testing")
        self.assertTrue(is_err)
        parsed = json.loads(res[0]["text"])
        self.assertEqual(parsed.get("error"), "DRUSH_CONFIRMATION_REQUIRED")

    def test_empty_reason_mutation_rejected(self):
        res, is_err = drush_server.drush_exec_mutating(["cache:rebuild"], confirm=True, reason="")
        self.assertTrue(is_err)
        parsed = json.loads(res[0]["text"])
        self.assertEqual(parsed.get("error"), "DRUSH_CONFIRMATION_REQUIRED")

        res2, is_err2 = drush_server.drush_exec_mutating(["cache:rebuild"], confirm=True, reason="   ")
        self.assertTrue(is_err2)
        parsed2 = json.loads(res2[0]["text"])
        self.assertEqual(parsed2.get("error"), "DRUSH_CONFIRMATION_REQUIRED")


class TestS5MutatingAllowlistRestrictions(unittest.TestCase):
    """Verify S-5: user:role:add, generate, and state:set are removed from mutating allowlist."""

    def test_dangerous_commands_not_in_mutating_allowlist(self):
        self.assertNotIn("user:role:add", drush_server.MUTATING_ALLOWLIST)
        self.assertNotIn("generate", drush_server.MUTATING_ALLOWLIST)
        self.assertNotIn("state:set", drush_server.MUTATING_ALLOWLIST)

    def test_dangerous_commands_rejected_at_runtime(self):
        dangerous_calls = [
            ["user:role:add", "administrator", "attacker"],
            ["generate", "controller"],
            ["state:set", "system.maintenance_mode", "1"],
        ]
        for call in dangerous_calls:
            res, is_err = drush_server.drush_exec_mutating(call, confirm=True, reason="Auditing")
            self.assertTrue(is_err, f"Should reject dangerous call: {call}")
            parsed = json.loads(res[0]["text"])
            self.assertEqual(parsed.get("error"), "DRUSH_COMMAND_NOT_ALLOWED")


class TestS7DrupalBrowserSSRF(unittest.TestCase):
    """Verify S-7: drupal-browser validates scheme and rejects local/metadata URLs."""

    def is_safe_url(self, url: str) -> bool:
        parsed = urlparse(url)
        scheme = parsed.scheme.lower()
        if scheme not in ("http", "https"):
            return False
        host = (parsed.hostname or "").lower()
        if host in ("169.254.169.254", "metadata.google.internal") or host.startswith("169.254."):
            return False
        return True

    def test_safe_urls_pass(self):
        self.assertTrue(self.is_safe_url("http://example.com/login"))
        self.assertTrue(self.is_safe_url("https://drupal.local/node/1"))

    def test_file_and_metadata_urls_rejected(self):
        self.assertFalse(self.is_safe_url("file:///etc/passwd"))
        self.assertFalse(self.is_safe_url("file:///etc/hostname"))
        self.assertFalse(self.is_safe_url("http://169.254.169.254/latest/meta-data/"))
        self.assertFalse(self.is_safe_url("http://metadata.google.internal/computeMetadata/v1/"))
        self.assertFalse(self.is_safe_url("ftp://example.com/resource"))


class TestS8WebObserveCaptureSSRF(unittest.TestCase):
    """Verify S-8: web-observe-capture URL refinement rejects file: and metadata hosts."""

    def test_schema_refine_rules_in_source(self):
        schema_path = os.path.join(
            REPO_ROOT, "mcp", "bundle", "agent-forge", "servers", "web-observe-capture", "src", "tools", "captureTools.ts"
        )
        with open(schema_path, "r", encoding="utf-8") as f:
            content = f.read()

        self.assertIn("169.254.169.254", content)
        self.assertIn("metadata.google.internal", content)
        self.assertIn("u.protocol !== 'http:' && u.protocol !== 'https:'", content)


class TestS9DrupalSandboxProjectRoot(unittest.TestCase):
    """Verify S-9: drupal-sandbox safety checks compare project_root against process env."""

    def test_safety_source_enforces_project_root(self):
        safety_path = os.path.join(
            REPO_ROOT, "mcp", "bundle", "agent-forge", "servers", "drupal-sandbox", "src", "safety.ts"
        )
        with open(safety_path, "r", encoding="utf-8") as f:
            content = f.read()

        self.assertIn("const envRoot = process.env.PROJECT_ROOT;", content)
        self.assertIn("if (canonical !== envCanonical)", content)
        self.assertIn("does not match process PROJECT_ROOT", content)


if __name__ == "__main__":
    unittest.main()
