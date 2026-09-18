---
name: circuit-breaker
description: Circuit breaker pattern implementation for Drupal Studio tool invocations, Drush CLI automation, and subagent dispatches, featuring retry limits (maximum 2 retries), failure threshold monitoring, and fail-safe halting.
---

# Circuit Breaker for Drupal Studio (`circuit-breaker`)

## Overview
Implements the classic Circuit Breaker pattern across Drupal multi-agent workflows. Monitors
failure rates of Drush CLI executions, container runtimes, subagent handoffs, and external API
requests, transitioning states (`CLOSED` -> `OPEN` -> `HALF_OPEN`) to prevent cascading
failures, infinite loops, and token exhaustion. This is a CONTRACT-ONLY skill: it never calls
an MCP server tool other than `agent-memory`, used for journaling breaker state and for the
non-mutating HALF_OPEN probe.

## Activation Triggers
Activate this skill when:
- Executing mutating Drush operations dispatched via `drush-runner:drush_exec_mutating` that
  risk hanging or failing repeatedly.
- Managing subagent retry budgets (enforcing maximum 2 retries per stage).
- Calling external HTTP APIs or payment gateways during integration testing.

## Input Contract (Draft-07 JSON Schema)
```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "title": "CircuitBreakerInput",
  "type": "object",
  "required": ["task_id", "event"],
  "additionalProperties": false,
  "properties": {
    "task_id": {"type": "string"},
    "event": {"type": "string", "enum": ["ATTEMPT_FAIL", "ATTEMPT_PASS", "DISPATCH_REQ",
               "COOLDOWN_ELAPSED", "PROBE_RUN", "PROBE_PASS", "PROBE_FAIL"]},
    "attempt": {"type": "integer", "minimum": 0, "maximum": 2}
  }
}
```

## Output Contract (Draft-07 JSON Schema)

*Synchronized with AGENTS.md ENV-4: Encapsulated within `<handoff_payload>` as the `DrupalStudioHandoffPayload.output` payload.*
```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "title": "CircuitBreakerOutput",
  "type": "object",
  "required": ["task_id", "state", "cooldown_seconds"],
  "additionalProperties": false,
  "properties": {
    "task_id": {"type": "string"},
    "state": {"type": "string", "enum": ["CLOSED", "OPEN", "HALF_OPEN"]},
    "cooldown_seconds": {"type": "integer"},
    "probe_budget_remaining": {"type": "integer", "minimum": 0, "maximum": 1}
  }
}
```

## Design-by-Contract (DbC)

### Preconditions (requires)
- `attempt` is monotonically non-decreasing within a single CLOSED dwell and resets to 0 on
  any CLOSED ATTEMPT_PASS or on entry to CLOSED from HALF_OPEN.

### Postconditions (ensures)
- Every transition to OPEN records `opened_at` and sets `cooldown_seconds` per the constants
  below; no OPEN entry proceeds without a cooldown value.
- The only path back to CLOSED is `PROBE_PASS` fired from `HALF_OPEN`.

### Invariants
- No mutating command is ever dispatched while `state == OPEN`.
- `probe_budget` never exceeds 1 probe per cooldown window.

## Constants
- `failure_threshold` = 3 (attempt:0, attempt:1, attempt:2)
- `cooldown_seconds` = 300 (first OPEN entry)
- `cooldown_backoff` = multiply cooldown by 2 per consecutive failed probe, capped at 3600
- `probe_budget` = 1 probe per cooldown window, never more
- `success_threshold` = 1 (one successful probe closes the breaker)
- `max_transitions` = 12 per work item

## Probe Definition
A probe is non-mutating and reachable by both owning roles (`lead`, `devops`):
`Call agent-memory:search_memories(tags:["wi:<task_id>"], limit:1)`. A probe SUCCEEDS iff the
call returns without error within 30 seconds.

## Transition Table
| From | Event | Guard | To | Action |
|------|-------|-------|----|--------|
| CLOSED | ATTEMPT_FAIL | attempt_count < 3 | CLOSED | attempt_count += 1 |
| CLOSED | ATTEMPT_FAIL | attempt_count == 3 | OPEN | opened_at = now; cooldown = 300; status = BLOCKED |
| CLOSED | ATTEMPT_PASS | - | CLOSED | attempt_count = 0 |
| OPEN | DISPATCH_REQ | - | OPEN | reject; emit HALT_AND_ESCALATE |
| OPEN | COOLDOWN_ELAPSED | now - opened_at >= cooldown | HALF_OPEN | probe_used = false |
| HALF_OPEN | PROBE_RUN | probe_used == false | HALF_OPEN | probe_used = true |
| HALF_OPEN | PROBE_PASS | probe_used == true | CLOSED | attempt_count = 0; cooldown = 300 |
| HALF_OPEN | PROBE_FAIL | probe_used == true | OPEN | opened_at = now; cooldown = min(cooldown*2,3600) |
| HALF_OPEN | DISPATCH_REQ | - | HALF_OPEN | reject |

RETURN GUARD: the ONLY path back to CLOSED is PROBE_PASS from HALF_OPEN. An OPEN breaker never
reaches CLOSED directly and never executes a mutating command.

## Procedure
1. Ingest Event:
   - REASONING: read the incoming event and the current persisted state for task_id.
2. Apply Transition Table:
   - REASONING: look up the row matching (From=current state, Event, Guard) and apply its
     Action deterministically; reject any event with no matching row.
3. Run HALF_OPEN Probe:
   - Call `agent-memory:search_memories(tags:["wi:<task_id>"], limit:1)`
4. Journal New State:
   - Call `agent-memory:store_memory(type:"general", title:"breaker-state-<task_id>",
     content:<state, cooldown_seconds, attempt_count>, tags:["circuit-breaker", "wi:<task_id>"])`
5. Enforce Return Guard:
   - REASONING: verify the new state is CLOSED only if the applied transition was
     HALF_OPEN + PROBE_PASS; otherwise reject the state write.

## Failure Modes
| Code | Trigger | Detection | Recovery | Terminal? |
|------|---------|-----------|----------|-----------|
| HALT_AND_ESCALATE | DISPATCH_REQ received while state == OPEN | Transition table row OPEN/DISPATCH_REQ | Escalate to conductor, no retry | yes |
| PROBE_BUDGET_EXCEEDED | More than one probe attempted in a cooldown window | probe_used already true | Reject additional probe, wait for next window | no |
| COOLDOWN_OVERFLOW | cooldown_backoff would exceed 3600 | computed cooldown > 3600 | Cap at 3600 | no |
| STATE_WRITE_FAILURE | agent-memory:store_memory errors during journaling | Tool error | Retry once, then HALT_AND_ESCALATE | yes |
