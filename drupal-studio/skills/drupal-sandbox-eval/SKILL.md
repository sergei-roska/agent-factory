---
name: drupal-sandbox-eval
description: Controlled database sandbox and disposable clone management skill using the drupal-sandbox MCP server. Enables safe execution of database migrations, update hooks, and destructive queries against isolated clone schemas. Owner devops has the full lifecycle; backend-dev and qa may only call inspect_sandbox_state on a handed sandbox_id.
---

# Drupal Sandbox Database Testing (`drupal-sandbox-eval`)

## Overview
Provisions isolated, disposable MySQL/MariaDB database clones (`<live_db>_sb_<hash>`) for
speculative schema migrations, update hook testing, and batch operations without risking active
development or production databases.

## Activation Triggers
Activate this skill when:
- Testing `hook_update_N()` or `hook_post_update_NAME()` before applying them to development
  environments.
- Executing speculative batch scripts or data migrations.
- Running functional test suites that require isolated database environments.

## Input Contract (Draft-07 JSON Schema)
```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "title": "DrupalSandboxEvalInput",
  "type": "object",
  "required": ["project_root", "target"],
  "additionalProperties": false,
  "properties": {
    "project_root": {"type": "string"},
    "target": {"type": "string"},
    "sandbox_id": {"type": "string"},
    "snapshot_id": {"type": "string"},
    "confirm_target": {"type": "string"}
  }
}
```

## Output Contract (Draft-07 JSON Schema)

*Synchronized with AGENTS.md ENV-4: Encapsulated within `<handoff_payload>` as the `DrupalStudioHandoffPayload.output` payload.*
```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "title": "DrupalSandboxEvalOutput",
  "type": "object",
  "required": ["sandbox_id", "retention_reported", "verdict"],
  "additionalProperties": false,
  "properties": {
    "sandbox_id": {"type": "string"},
    "retention_reported": {"type": "object"},
    "verdict": {"type": "string", "enum": ["PASS", "FAIL"]}
  }
}
```

## Design-by-Contract (DbC)

### Preconditions (requires)
- Only `devops` may call `create_disposable_clone`, `create_snapshot`, `restore_disposable_clone`, or
  `destroy_disposable_clone`. `backend-dev` and `qa` may only call `inspect_sandbox_state` on a
  sandbox_id handed to them.
- Destroying a disposable clone requires `confirm_target` matching the fingerprint returned by `inspect_sandbox_state`.

### Postconditions (ensures)
- The sandbox retention window is not chosen by this skill. It is READ BACK from
  `drupal-sandbox:inspect_sandbox_state(project_root, sandbox_id)`.`retention` immediately after creation and
  recorded in the handoff payload as `retention_reported`.
- `destroy_disposable_clone(project_root, sandbox_id, confirm_target)` is executed on both the success and the
  failure path.

### Invariants
- No number of hours/minutes for sandbox lifetime is ever invented by this skill; retention is
  server-reported only.

## Procedure
1. Create Disposable Clone:
   - Call `drupal-sandbox:create_disposable_clone(project_root: <input.project_root>, target: <input.target>)`
2. Read Back Retention:
   - Call `drupal-sandbox:inspect_sandbox_state(project_root: <input.project_root>, sandbox_id: <sandbox_id>)`
   - REASONING: record the returned `retention` value and fingerprint as retention_reported.
3. Run Speculative Operation:
   - REASONING: hand sandbox_id to backend-dev/qa for hook_update_N or batch testing against
     the clone; they may only call inspect_sandbox_state.
4. Restore or Snapshot as Needed:
   - Call `drupal-sandbox:restore_disposable_clone(project_root: <input.project_root>, sandbox_id: <sandbox_id>, snapshot_id: <snapshot_id>)`
   - Call `drupal-sandbox:create_snapshot(project_root: <input.project_root>, target: <input.target>, label: <sandbox_id>)`
5. Destroy Disposable Clone (mandatory terminal step):
   - Call `drupal-sandbox:destroy_disposable_clone(project_root: <input.project_root>, sandbox_id: <sandbox_id>, confirm_target: <confirm_target>)`
   - REASONING: executed on both the success and the failure path; if this call fails, emit
     failure code SANDBOX_DESTROY_FAILED, mark the work item FAIL, and never report success.

## Failure Modes
| Code | Trigger | Detection | Recovery | Terminal? |
|------|---------|-----------|----------|-----------|
| SANDBOX_DESTROY_FAILED | destroy_disposable_clone errors or returns non-success | Tool error result | Retry once; if still failing, mark work item FAIL and escalate to devops | yes |
| CLONE_CREATE_FAILURE | create_disposable_clone errors | Tool error | Retry once, then escalate to circuit-breaker | yes |
| UNAUTHORIZED_MUTATION | backend-dev/qa attempts a mutating sandbox call | Precondition check | Reject call | yes |
| RESTORE_FAILURE | restore_disposable_clone errors | Tool error | Escalate to devops, do not proceed to destroy without investigation | no |
