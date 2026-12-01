---
name: dev-testcode
description: Drive Drupal feature development using Test-Driven Development (TDD) and scaffolding while preserving requirement traceability, selecting test levels, and validating Red/Green execution states under PHPUnit.
---

# Developer TDD & Scaffolding (`dev-testcode`)

## Overview
Author and execute PHPUnit tests in Drupal 10.3+/11 using strict TDD workflows. Validates that
tests fail for the intended missing feature (VALID_RED) before writing implementation code to
turn them green (GREEN).

## Activation Triggers
Activate this skill when:
- Authoring unit, kernel, or functional test suites for custom modules.
- Creating test fixtures, mock entities, or mock service containers.
- Executing TDD cycles to verify acceptance criteria.

## Input Contract (Draft-07 JSON Schema)
```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "title": "DevTestcodeInput",
  "type": "object",
  "required": ["project_root", "test_level", "module_name", "class_name", "requirement", "entity_type"],
  "additionalProperties": false,
  "properties": {
    "project_root": {"type": "string"},
    "test_level": {"type": "string", "enum": ["unit", "kernel", "functional",
                    "functional_javascript", "javascript"]},
    "module_name": {"type": "string"},
    "class_name": {"type": "string"},
    "requirement": {"type": "string"},
    "entity_type": {"type": "string"},
    "filter": {"type": "string"},
    "group": {"type": "string"},
    "timeout_ms": {"type": "integer", "minimum": 1, "maximum": 900000}
  }
}
```

## Output Contract (Draft-07 JSON Schema)

*Synchronized with AGENTS.md ENV-4: Encapsulated within `<handoff_payload>` as the `DrupalStudioHandoffPayload.output` payload.*
```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "title": "DevTestcodeOutput",
  "type": "object",
  "required": ["test_level", "run_state", "test_run_id"],
  "additionalProperties": false,
  "properties": {
    "test_level": {"type": "string"},
    "run_state": {"type": "string", "enum": ["VALID_RED", "GREEN", "INVALID_RED"]},
    "test_run_id": {"type": "string"}
  }
}
```

## Design-by-Contract (DbC)

### Preconditions (requires)
- `test_level` is one of `unit`, `kernel`, `functional`, `functional_javascript`, `javascript`
  (the server's registered enum, lowercase with underscores); `timeout_seconds` never exceeds
  900.

### Postconditions (ensures)
- A test for `functional_javascript` or `javascript` is scaffolded under
  `tests/src/FunctionalJavascript/` or `tests/src/Nightwatch/`, in addition to the existing
  `tests/src/{Unit|Kernel|Functional}/` coverage.
- `run_state` is `VALID_RED` only if the test fails for the intended missing feature, never for
  a syntax or fixture error.

### Invariants
- No implementation code is written before a `VALID_RED` state is confirmed.

## Procedure
1. Inspect Test Environment:
   - Call `drupal-testing:inspect_test_environment(project_root: <input.project_root>)`
2. Discover Tests:
   - Call `drupal-testing:discover_tests(project_root: <input.project_root>, module: <input.module_name>, levels: [<input.test_level>])`
3. Select Tests For Changeset:
   - Call `drupal-testing:select_tests_for_changeset(project_root: <input.project_root>, changeset: [<input.module_name>])`
4. Scaffold Test Skeleton:
   - Call `drupal-testing:scaffold_test_skeleton(project_root: <input.project_root>, requirement: <input.requirement>, level: <input.test_level>, module_name: <input.module_name>, class_name: <input.class_name>)`
5. Scaffold Test Fixtures:
   - Call `drupal-testing:scaffold_test_fixtures(project_root: <input.project_root>, entity_type: <input.entity_type>)`
6. Run Test (RED):
   - Call `drupal-testing:run_test(project_root: <input.project_root>, test_level: <input.test_level>, filter: <input.filter>, group: <input.group>, timeout_ms: <input.timeout_ms>)`
   - REASONING: confirm run_state = VALID_RED before writing implementation code.
7. Implement Feature:
   - HOST: write - implement the minimal code to satisfy the test.
8. Run Test (GREEN):
   - Call `drupal-testing:run_test(project_root: <input.project_root>, test_level: <input.test_level>, filter: <input.filter>, group: <input.group>, timeout_ms: <input.timeout_ms>)`
9. Collect Test Artifacts:
   - Call `drupal-testing:collect_test_artifacts(project_root: <input.project_root>, test_run_id: <test_run_id>, include_output: true, max_chars: 20000)`

## Failure Modes
| Code | Trigger | Detection | Recovery | Terminal? |
|------|---------|-----------|----------|-----------|
| INVALID_RED | Test fails for a reason other than the intended missing feature | run_test output classification | Fix fixture/syntax, re-run RED | no |
| TIMEOUT_EXCEEDED | timeout_seconds > 900 requested | Precondition check | Cap at 900 | no |
| TEST_LEVEL_UNKNOWN | test_level not in the 5-value server enum | Precondition check | Reject request | yes |
| TESTING_SERVER_UNAVAILABLE | drupal-testing MCP server unreachable | Tool call error | Retry once, then escalate to circuit-breaker | yes |
