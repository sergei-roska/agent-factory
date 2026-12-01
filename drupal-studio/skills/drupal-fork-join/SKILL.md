---
name: drupal-fork-join
description: Fork-join and barrier synchronization skill for concurrent execution across Drupal Configuration, Backend, and Frontend operational planes.
---

# Drupal Fork-Join Coordination (`drupal-fork-join`)

## Overview
Coordinate parallel multi-agent execution across the three decoupled operational planes of
Drupal: Declarative Configuration (`site-builder`), Backend PHP Logic (`backend-dev`), and
Frontend Components (`themer`). Blocks at an explicit barrier until all concurrent tracks
complete before advancing to verification gates. This is a CONTRACT-ONLY skill: it never calls
an MCP server tool other than `agent-memory`, which it uses exclusively to journal fork/join
state on the Blackboard.

## Activation Triggers
Activate this skill when:
- Executing feature development that requires simultaneous updates to configuration, PHP code,
  and templates.
- Coordinating parallel subagent dispatches with isolated workspaces or branches.
- Enforcing synchronization barriers prior to executing integration test suites.

## Input Contract (Draft-07 JSON Schema)
```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "title": "DrupalForkJoinInput",
  "type": "object",
  "required": ["task_id"],
  "additionalProperties": false,
  "properties": {
    "task_id": {"type": "string"},
    "phases": {
      "type": "array",
      "items": {
        "type": "object",
        "required": ["phase_id", "branches"],
        "properties": {
          "phase_id": {"type": "string"},
          "branches": {
            "type": "array",
            "minItems": 1,
            "items": {
              "type": "object",
              "required": ["branch_id", "owner_role"],
              "properties": {
                "branch_id": {"type": "string"},
                "owner_role": {"type": "string", "enum": ["site-builder", "backend-dev", "themer", "architect"]}
              }
            }
          }
        }
      }
    },
    "branches": {
      "type": "array",
      "minItems": 1,
      "items": {
        "type": "object",
        "required": ["branch_id", "owner_role"],
        "additionalProperties": false,
        "properties": {
          "branch_id": {"type": "string"},
          "owner_role": {"type": "string", "enum": ["site-builder", "backend-dev", "themer", "architect"]}
        }
      }
    },
    "barrier_timeout_seconds": {"type": "integer", "minimum": 60, "maximum": 3600, "default": 900}
  }
}
```

## Output Contract (Draft-07 JSON Schema)

*Synchronized with AGENTS.md ENV-4: Encapsulated within `<handoff_payload>` as the `DrupalStudioHandoffPayload.output` payload.*
```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "title": "DrupalForkJoinOutput",
  "type": "object",
  "required": ["task_id", "barrier_status", "branch_results"],
  "additionalProperties": false,
  "properties": {
    "task_id": {"type": "string"},
    "barrier_status": {"type": "string", "enum": ["JOINED", "TIMED_OUT", "PARTIAL_FAIL"]},
    "branch_results": {
      "type": "array",
      "items": {
        "type": "object",
        "required": ["branch_id", "verdict"],
        "properties": {
          "branch_id": {"type": "string"},
          "verdict": {"type": "string", "enum": ["PASS", "FAIL", "PENDING"]}
        }
      }
    }
  }
}
```

## Design-by-Contract (DbC)

### Preconditions (requires)
- Every `branch_id` is unique within `branches` and across `phases`.
- No two concurrent branches declare an overlapping write scope (enforced upstream by AGENTS.md I-3).
- Downstream dependent tracks (Configuration, Frontend) must be placed in a subsequent phase relative to foundational tracks (Backend).

### Postconditions (ensures)
- `barrier_status` is `JOINED` only if every branch's `verdict` is `PASS`.
- Every fork is journaled to the Blackboard before dispatch and every join is journaled after
  barrier resolution; no branch result is reported without a corresponding journal entry.

### Invariants
- The barrier never advances until every declared branch reports a terminal verdict
  (`PASS` or `FAIL`) or `barrier_timeout_seconds` elapses.
- A `TIMED_OUT` barrier never silently degrades to `JOINED`.

## Procedure
1. Phased Execution Driver:
   - If `phases` is provided, iterate through each phase sequentially.
   - For each phase:
     a. Fork Journal: Call `agent-memory:store_memory(type:"task", title:"fork-<task_id>-<phase_id>", content:<branches>, tags:["fork-join", "wi:<task_id>", "phase:<phase_id>"])`.
     b. Dispatch Phase Branches: Dispatch branches for the current phase concurrently with isolated scopes. Inject prior phase Blackboard pointers so downstream workers ingest upstream symbols.
     c. Poll Phase Barrier: Call `agent-memory:search_memories(tags:["wi:<task_id>", "branch-result"])` until all branches in current phase report terminal verdicts.
     d. Evaluate Phase Barrier: If any branch reports `FAIL`, set `barrier_status = PARTIAL_FAIL` and halt execution immediately (tripping circuit breaker).
2. Fallback Flat Fork (when `phases` omitted):
   - HOST: execute all branches in `branches` concurrently, blocking at single barrier.
3. Merge in Deterministic Order:
   - REASONING: merge branch_results in the initial branch declaration order across phases.
4. Join Journal:
   - Call `agent-memory:store_memory(type:"solution", title:"join-<task_id>", content:<merged output>, tags:["fork-join", "wi:<task_id>"])`.

## Failure Modes
| Code | Trigger | Detection | Recovery | Terminal? |
|------|---------|-----------|----------|-----------|
| BARRIER_TIMEOUT | A branch never reports a terminal verdict within barrier_timeout_seconds | Poll loop exceeds timeout | Escalate to circuit-breaker HALT_AND_ESCALATE | yes |
| BRANCH_FAIL | A branch reports verdict FAIL | search_memories result contains verdict:FAIL | Report PARTIAL_FAIL and stop remaining dependent stages | yes |
| WRITE_SCOPE_OVERLAP | Two branches declare overlapping write globs | Precondition check before dispatch | Reject fork request, re-scope branches | no |
| JOURNAL_WRITE_FAILURE | agent-memory:store_memory call errors | Non-2xx/tool error from store_memory | Retry once, then escalate | no |
