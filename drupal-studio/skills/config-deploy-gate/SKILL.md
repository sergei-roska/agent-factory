---
name: config-deploy-gate
description: Gate Drupal configuration deployment drift before import by classifying active-vs-sync differences, dependency trees, split/recipe states, and residual validation gaps. Report-only gate ensuring safe configuration deployments. Owned exclusively by site-builder.
---

# Drupal Config Deploy Gate (`config-deploy-gate`)

## Overview
Assess configuration deployment readiness by analyzing differences between active database
configuration and sync directory (`config/sync/`). Halts imports if uncommitted changes,
conflicting splits, or missing dependencies are detected. This skill is owned exclusively by
`site-builder`; it is never authorized for `lead`.

## Activation Triggers
Activate this skill when:
- Preparing to run a configuration import in CI/CD or local deployment.
- Investigating unexpected configuration drift on active sites.
- Answering the question "what changes will configuration import apply?" without mutating
  active state.

## Input Contract (Draft-07 JSON Schema)
```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "title": "ConfigDeployGateInput",
  "type": "object",
  "required": ["operation"],
  "additionalProperties": false,
  "properties": {
    "operation": {"type": "string", "enum": ["detect_drift", "diff", "summarize_risk",
                   "analyze_impact"]},
    "config_name": {"type": "string"}
  }
}
```

## Output Contract (Draft-07 JSON Schema)

*Synchronized with AGENTS.md ENV-4: Encapsulated within `<handoff_payload>` as the `DrupalStudioHandoffPayload.output` payload.*
```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "title": "ConfigDeployGateOutput",
  "type": "object",
  "required": ["operation", "gate_verdict"],
  "additionalProperties": false,
  "properties": {
    "operation": {"type": "string"},
    "gate_verdict": {"type": "string", "enum": ["SAFE_TO_IMPORT", "BLOCKED"]},
    "drift": {"type": "object"},
    "risk_summary": {"type": "object"},
    "impact_analysis": {"type": "object"}
  }
}
```

## Design-by-Contract (DbC)

### Preconditions (requires)
- A read-only status probe has been run in the current session before any drift classification
  is reported.

### Postconditions (ensures)
- `gate_verdict` is `SAFE_TO_IMPORT` only if `detect_config_drift` reports zero conflicting
  changes and `summarize_deployment_risk` reports no unresolved high-risk item.

### Invariants
- This skill never mutates active configuration; it has no `apply`/`import` operation.

## Procedure
1. Check Drush Status:
   - Call `drush-runner:drush_exec_readonly(arguments:["status","--format=json"])`
2. Detect Config Drift:
   - Call `drupal-config:detect_config_drift()`
3. Summarize Deployment Risk:
   - Call `drupal-config:summarize_deployment_risk()`
4. Analyze Config Impact:
   - Call `drupal-config:analyze_config_impact(config_name: <input.config_name>)`
5. Diff Active vs Sync:
   - Call `drupal-config:diff_active_vs_sync(config_name: <input.config_name>)`
6. Compute Gate Verdict:
   - REASONING: set gate_verdict = SAFE_TO_IMPORT only if drift step 2 shows no conflicting
     change and risk step 3 shows no unresolved high-risk item; otherwise BLOCKED.

## Failure Modes
| Code | Trigger | Detection | Recovery | Terminal? |
|------|---------|-----------|----------|-----------|
| DRIFT_CONFLICT | detect_config_drift reports a conflicting active-vs-sync change | Non-empty conflict list | Set gate_verdict BLOCKED, report to site-builder | yes |
| HIGH_RISK_UNRESOLVED | summarize_deployment_risk reports unresolved high-risk item | Risk severity field == high | Set gate_verdict BLOCKED | yes |
| STATUS_PROBE_FAILURE | drush_exec_readonly status call errors | Tool error | Retry once, then escalate | no |
| CONFIG_SERVER_UNAVAILABLE | drupal-config MCP server unreachable | Tool call error | Escalate to circuit-breaker | yes |
