---
name: query-performance-investigator
description: Investigate slow queries, missing indexes, N+1 query loops, and entity load bottlenecks in Drupal 10.3+/11 using the sql:query EXPLAIN allowlist path and static query profiling.
---

# Drupal Query Performance Investigator (`query-performance-investigator`)

## Overview
Profile, analyze, and optimize database queries executed by Drupal Core, contributed modules,
and custom code. Detects database bottlenecks and unindexed joins or filters via `drupal-db-ops`,
and locates the query construction site via static analysis and grep.

## Activation Triggers
Activate this skill when:
- Diagnosing high database latency on specific views, API routes, or cron jobs.
- Investigating suspected N+1 entity query loops in preprocess functions or controllers.
- Validating index coverage for new custom schema tables or entity base fields.

## Input Contract (Draft-07 JSON Schema)
```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "title": "QueryPerformanceInvestigatorInput",
  "type": "object",
  "required": ["symbol"],
  "additionalProperties": false,
  "properties": {
    "symbol": {"type": "string"},
    "sql_statement": {"type": "string"}
  }
}
```

## Output Contract (Draft-07 JSON Schema)

*Synchronized with AGENTS.md ENV-4: Encapsulated within `<handoff_payload>` as the `DrupalStudioHandoffPayload.output` payload.*
```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "title": "QueryPerformanceInvestigatorOutput",
  "type": "object",
  "required": ["diagnosis", "remediation"],
  "additionalProperties": false,
  "properties": {
    "diagnosis": {"type": "object"},
    "remediation": {"type": "string"}
  }
}
```

## Design-by-Contract (DbC)

### Preconditions (requires)
- `symbol` identifies the target method, hook, or entity type under investigation.

### Postconditions (ensures)
- Remediation for an installed module is stated as a `hook_update_N()` calling
  `\Drupal::database()->schema()->addIndex(...)`; mutating `hook_schema()` alone is inert.
  Entity base-field indexes are not addressable via `hook_schema()` at all and require
  `hook_update_N()` with an entity definition update.

### Invariants
- Database inspection is strictly read-only and mediated exclusively through `drupal-db-ops`
  diagnostic tools and static grep inspection.

## Procedure
1. Locate Query Construction Site:
   - HOST: grep for query construction sites or EntityQuery invocations matching `<input.symbol>` in custom modules
2. Debug Runtime Health:
   - Call `drupal-db-ops:debug_runtime_health()`
3. Debug Failed Operations:
   - Call `drupal-db-ops:debug_failed_operations()`
4. Inspect Watchdog Logs:
   - Call `drupal-db-ops:debug_watchdog()`
5. Diagnose Bottleneck:
   - REASONING: cross-reference runtime health, failed operations, and query construction patterns to classify the bottleneck as missing index, N+1 loop, or unindexed join/filter.
6. Propose Remediation:
   - REASONING: for an installed module an index is added by a `hook_update_N()` calling
     `\Drupal::database()->schema()->addIndex(...)`; mutating `hook_schema()` alone is inert.
     Entity base-field indexes are not addressable via `hook_schema()` at all and require
     `hook_update_N()` with an entity definition update.

## Failure Modes
| Code | Trigger | Detection | Recovery | Terminal? |
|------|---------|-----------|----------|-----------|
| DB_OPS_UNAVAILABLE | drupal-db-ops MCP server unreachable | Tool call error | Retry once, then escalate to circuit-breaker | yes |
| N_PLUS_ONE_DETECTED | grep shows an entity load or query inside a loop body | Static trace cross-reference | Report to backend-dev with batching remediation | no |
