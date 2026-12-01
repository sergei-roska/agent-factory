---
name: update-hook-safety
description: Design, implement, verify, and execute safe Drupal schema and data migrations via hook_update_N() and hook_post_update_NAME() with batching, pre-flight snapshots, idempotency, and rollback recovery. Environment detection is delegated to the MCP server layer.
---

# Safe Drupal Update Hooks (`update-hook-safety`)

## Overview
Author, verify, and run deterministic, recoverable database updates (`hook_update_N`) and
post-updates (`hook_post_update_NAME`) adhering to Drupal 10.3+/11 database and entity update
standards (Drush 13).

## Activation Triggers
Activate this skill when:
- Adding or modifying database tables, columns, indexes, or entity schema definitions.
- Migrating data between field storages or updating configuration entities in bulk.
- Executing database updates in production or staging environments.

## Input Contract (Draft-07 JSON Schema)
```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "title": "UpdateHookSafetyInput",
  "type": "object",
  "required": ["project_root", "target", "hook_number", "module_name"],
  "additionalProperties": false,
  "properties": {
    "project_root": {"type": "string"},
    "target": {"type": "string"},
    "hook_number": {"type": "string", "pattern": "^(10|11)[0-9]{1,2}[0-9]{2}$"},
    "module_name": {"type": "string"},
    "reason": {"type": "string"}
  }
}
```

## Output Contract (Draft-07 JSON Schema)

*Synchronized with AGENTS.md ENV-4: Encapsulated within `<handoff_payload>` as the `DrupalStudioHandoffPayload.output` payload.*
```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "title": "UpdateHookSafetyOutput",
  "type": "object",
  "required": ["hook_number", "snapshot_id", "verdict"],
  "additionalProperties": false,
  "properties": {
    "hook_number": {"type": "string"},
    "snapshot_id": {"type": "string"},
    "verdict": {"type": "string", "enum": ["PASS", "FAIL"]}
  }
}
```

## Design-by-Contract (DbC)

### Preconditions (requires)
- Update hook numbers on the 10.3+/11 baseline match `^(10|11)[0-9]{1,2}[0-9]{2}$`: the first two digits are the core major (10 or 11), followed by 1-2 digits for the module's own major release version (0 for unversioned custom modules), and the last two are a zero-padded sequential counter starting at 01. Hook numbers must be strictly greater than the highest existing `<module>_update_N` in the `.install` file, and never reuse or renumber a number that has shipped.

### Postconditions (ensures)
- `create_snapshot` always completes and returns a `snapshot_id` before `updatedb` is ever
  dispatched; there is no path to `updatedb` without a snapshot_id.

### Invariants
- Environment detection is performed by the MCP server layer (Lando probe, then DDEV probe,
  then `$PROJECT_ROOT/vendor/bin/drush`). This skill never selects a wrapper.
- `hook_post_update_NAME` batching templates using `\Drupal::entityQuery()` are conformant:
  `// Procedural context: CS-2 procedural carve-out applies.`

## Procedure
1. Create Pre-Flight Snapshot:
   - Call `drupal-sandbox:create_snapshot(project_root: <input.project_root>, target: <input.target>, label: <input.hook_number>)`
2. Author Update Hook:
   - HOST: write - implement hook_update_<input.hook_number> or
     hook_post_update_<input.module_name> with the inline comment
     `// Procedural context: CS-2 procedural carve-out applies.` on every `\Drupal::` call.
3. Verify Pre-State:
   - Call `drupal-ops:debug_update_state()`
   - Call `drupal-db-ops:debug_update_state()`
4. Run Database Updates:
   - Call `drush-runner:drush_exec_mutating(arguments:["updatedb"], confirm:true,
     reason: <input.reason>)`
5. Verify Post-State:
   - Call `drupal-ops:debug_update_state()`
   - Call `drupal-db-ops:debug_update_state()`
6. Set Verdict:
   - REASONING: verdict = PASS iff step 5 shows the update applied idempotently and no
     regression versus the step-1 snapshot baseline.

## Failure Modes
| Code | Trigger | Detection | Recovery | Terminal? |
|------|---------|-----------|----------|-----------|
| INVALID_HOOK_NUMBER | hook_number does not match ^(10\|11)[0-9]{1,2}[0-9]{2}$ | Precondition check | Reject request | yes |
| SNAPSHOT_FAILURE | create_snapshot errors or returns no snapshot_id | Tool error | Retry once, then halt before updatedb | yes |
| UPDATEDB_FAILURE | drush_exec_mutating(updatedb) returns non-zero | Tool error result | Restore from snapshot_id, escalate to devops | yes |
| POST_STATE_REGRESSION | debug_update_state shows a regression versus pre-state | Step 5 comparison | Restore from snapshot_id | yes |
