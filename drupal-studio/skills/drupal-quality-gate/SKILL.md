---
name: drupal-quality-gate
description: Unified quality gate skill for Drupal Studio enforcing PHPCS coding standards, PHPStan level 5+ static analysis, security vulnerability scanning, and cacheability metadata profiling via drupal-testing:run_quality_checks. Owner auditor.
---

# Drupal Unified Quality Gate (`drupal-quality-gate`)

## Overview
Serves as the mandatory Stage 5 pre-commit and pre-merge quality gatekeeper for Drupal Studio.
Audits staged code across coding standards (PHPCS), static analysis (PHPStan level 5+), and
extended checks by binding to `drupal-testing:run_quality_checks`, which performs read-only
quality checks without autofix and separates changed-scope findings from affected existing
findings.

## Activation Triggers
Activate this skill when:
- Running pre-commit or pre-merge quality verification on custom modules and themes.
- Evaluating whether candidate code is certified for disk persistence in Stage 5 Adversarial
  Audit.
- Conducting security audits on EntityQuery and SQL calls.

## Input Contract (Draft-07 JSON Schema)
```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "title": "DrupalQualityGateInput",
  "type": "object",
  "required": ["project_root", "changed_paths"],
  "additionalProperties": false,
  "properties": {
    "project_root": {"type": "string"},
    "changed_paths": {"type": "array", "items": {"type": "string"}},
    "checks": {"type": "array", "items": {"type": "string", "enum": ["phpcs", "phpstan",
                "drupal_check", "rector", "twig_cs", "eslint", "stylelint",
                "composer_validate", "composer_audit"]}}
  }
}
```

## Output Contract (Draft-07 JSON Schema)

*Synchronized with AGENTS.md ENV-4: Encapsulated within `<handoff_payload>` as the `DrupalStudioHandoffPayload.output` payload.*
```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "title": "DrupalQualityGateOutput",
  "type": "object",
  "required": ["findings", "verdict_marker"],
  "additionalProperties": false,
  "properties": {
    "findings": {"type": "array", "items": {"type": "object"}},
    "verdict_marker": {"type": "string", "enum":
      ["=== DRUPAL QUALITY GATE VERDICT: PASS ===", "=== DRUPAL QUALITY GATE VERDICT: FAIL ==="]}
  }
}
```

## Design-by-Contract (DbC)

### Preconditions (requires)
- `project_root` is a valid Drupal project root containing `composer.json`.
- `changed_paths` is non-empty.

### Postconditions (ensures)
- The marker is the auditor's adjudication over the findings returned by
  `run_quality_checks`. The server returns FINDINGS, not a verdict string. `auditor` computes
  `verdict_marker` from those findings.
- `verdict_marker` is `=== DRUPAL QUALITY GATE VERDICT: PASS ===` only if `run_quality_checks`
  returns zero findings on `changed_paths`; otherwise it is
  `=== DRUPAL QUALITY GATE VERDICT: FAIL ===`.

### Invariants
- No `shell_allowlist` entry for `vendor/bin/phpcs` or `vendor/bin/phpstan` is ever declared;
  all quality execution flows through `drupal-testing:run_quality_checks`.

## Procedure
1. Run Quality Checks:
   - Call `drupal-testing:run_quality_checks(project_root: <input.project_root>, checks:["phpcs","phpstan"], paths: <input.changed_paths>, timeout_ms: 900000)`
2. Run Extended Checks (optional):
   - Call `drupal-testing:run_quality_checks(project_root: <input.project_root>, checks:["drupal_check","rector","twig_cs","eslint","stylelint","composer_validate","composer_audit"], paths: <input.changed_paths>, timeout_ms: 900000)`
3. Adjudicate Verdict:
   - REASONING: the server returns FINDINGS, not a verdict string; the auditor computes
     verdict_marker as PASS iff both steps return zero findings on changed_paths.
4. Emit Marker:
   - REASONING: emit the literal trailing line
     `=== DRUPAL QUALITY GATE VERDICT: PASS ===` or
     `=== DRUPAL QUALITY GATE VERDICT: FAIL ===` after the closing </handoff_payload>, per
     AGENTS.md section 3 MK-1 exception.

## Failure Modes
| Code | Trigger | Detection | Recovery | Terminal? |
|------|---------|-----------|----------|-----------|
| PHPCS_FINDINGS | run_quality_checks reports phpcs findings | Step 1 output non-empty | Set verdict FAIL, hand to backend-dev/themer | yes |
| PHPSTAN_FINDINGS | run_quality_checks reports phpstan findings at level 5+ | Step 1 output non-empty | Set verdict FAIL, hand to backend-dev | yes |
| EXTENDED_CHECK_FAILURE | An extended check in step 2 reports findings | Step 2 output non-empty | Set verdict FAIL, report per-check findings | no |
| QUALITY_SERVER_UNAVAILABLE | drupal-testing MCP server unreachable | Tool call error | Retry once, then escalate to circuit-breaker | yes |
