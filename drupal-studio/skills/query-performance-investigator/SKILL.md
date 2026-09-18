---
name: query-performance-investigator
description: Investigate slow queries, missing indexes, N+1 query loops, and entity load bottlenecks in Drupal 10.3+/11 using the sql:query EXPLAIN allowlist path and static query profiling.
---

# Drupal Query Performance Investigator (`query-performance-investigator`)

## Overview
Profile, analyze, and optimize database queries executed by Drupal Core, contributed modules,
and custom code. Analyzes EXPLAIN execution plans via the `drush-runner` read-only `sql:query`
allowlist path, detects unindexed joins or filters via `drupal-db-ops`, and locates the query
construction site via `drupal-static`.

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
    "explain_plan": {"type": "object"},
    "remediation": {"type": "string"}
  }
}
```

## Design-by-Contract (DbC)

### Preconditions (requires)
- `sql_statement` supplied to the EXPLAIN path matches the read-only allowlist regex
  `^\s*(SELECT|EXPLAIN)\b`. No other statement form is ever executed by this skill.

### Postconditions (ensures)
- Remediation for an installed module is stated as a `hook_update_N()` calling
  `\Drupal::database()->schema()->addIndex(...)`; mutating `hook_schema()` alone is inert.
  Entity base-field indexes are not addressable via `hook_schema()` at all and require
  `hook_update_N()` with an entity definition update.

### Invariants
- No server in this pack exposes a raw EXPLAIN or SQL execution tool other than the
  `drush-runner:drush_exec_readonly(arguments:["sql:query", ...])` allowlist path; this skill
  is its sole consumer.

## Procedure
1. Locate Query Construction Site:
   - Call `drupal-static:trace_code_references(symbol: <input.symbol>, symbol_type:"auto")`
2. Debug Runtime Health:
   - Call `drupal-db-ops:debug_runtime_health()`
3. Debug Failed Operations:
   - Call `drupal-db-ops:debug_failed_operations()`
4. Run EXPLAIN Plan:
   - Call `drush-runner:drush_exec_readonly(arguments:["sql:query",
     "EXPLAIN <input.sql_statement>"])`
5. Diagnose Bottleneck:
   - REASONING: cross-reference the EXPLAIN plan rows against the trace_code_references hit to
     classify the bottleneck as missing index, N+1 loop, or unindexed join/filter.
6. Propose Remediation:
   - REASONING: for an installed module an index is added by a `hook_update_N()` calling
     `\Drupal::database()->schema()->addIndex(...)`; mutating `hook_schema()` alone is inert.
     Entity base-field indexes are not addressable via `hook_schema()` at all and require
     `hook_update_N()` with an entity definition update.

## Failure Modes
| Code | Trigger | Detection | Recovery | Terminal? |
|------|---------|-----------|----------|-----------|
| DISALLOWED_STATEMENT | sql_statement does not match ^\s*(SELECT\|EXPLAIN)\b | Precondition check before dispatch | Reject the EXPLAIN request | yes |
| NO_INDEX_CANDIDATE | EXPLAIN shows full table scan with no addressable column | Manual review of EXPLAIN rows | Escalate to backend-dev for schema redesign | no |
| DB_OPS_UNAVAILABLE | drupal-db-ops MCP server unreachable | Tool call error | Retry once, then escalate to circuit-breaker | yes |
| N_PLUS_ONE_DETECTED | trace_code_references shows an entity load inside a loop body | Static trace cross-reference | Report to backend-dev with batching remediation | no |
