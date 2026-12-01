# Role-Based Skill Access Control Matrix and JIT Allocation

Reference for `agent-factory` (`factory-conductor`). Loaded by `SKILL.md` at Execution Algorithm Step 5.4 (Dispatch) to compute the `assigned_skills` field of every pointer dispatch, and by each of the 6 subagents on receipt of a dispatch to know which `.claude/skills/<name>/SKILL.md` files they are authorized to load via the Skill tool.

## Mandate

To prevent prompt bloat, attention dilution, and invalid tool invocation, subagents never scan or globally load the full `.claude/skills/` catalog (20 skills). Each subagent role is restricted to its authorized skill partition below, and any single dispatch further narrows that partition to only the skills relevant to the specific `action_mode` being executed.

## Role-Based Skill Access Control Matrix

| Subagent Role | Primary Archetype | Authorized Skills Partition |
|:---|:---|:---|
| `factory-conductor` | `archetype:conductor` | `agent-factory`, `agent-memory`, `serial-item-processor`, `supervisor-tree`, `rate-limiter-throttler`, `circuit-breaker`, `dead-letter-queue`, `fork-join` |
| `fidelity-skeptic` | `archetype:censor` | `agent-memory`, `design-by-contract` |
| `domain-architect` | `archetype:modeler` | `agent-memory`, `divide-and-conquer`, `actor-model`, `finite-state-machine`, `raft-quorum-consensus`, `fork-join` |
| `creative-lead` | `archetype:creative` | `agent-memory` |
| `contract-specifier` | `archetype:specifier` | `agent-memory`, `design-by-contract`, `finite-state-machine`, `pipes-and-filters`, `actor-model` |
| `workflow-designer` | `archetype:synthesizer` | `agent-memory`, `two-phase-commit`, `saga-transaction-manager`, `copy-on-write`, `idempotency-key-filter`, `event-sourcing`, `lru-context-pruner` |
| `executability-critic` | `archetype:critic` | `agent-memory`, `design-by-contract`, `dead-letter-queue`, `circuit-breaker` |

A dispatch's `target_role` (or, when classified by archetype alone per `archetypes.md`'s unlisted-subagent heuristic, its `archetype:<type>` literal) indexes this table by row. `assigned_skills` for that dispatch MUST be a subset of the indexed row; it is a protocol violation to include a skill from outside the role's own row.

## Just-in-Time (JIT) Skill Allocation Protocol

1. **Centralized Skill Index in Blackboard (`agent-memory`)**: skills are registered as nodes with entity type `skill` and tags `catalog:skill`, `skill:<skill_name>`, `role:<authorized_role>`, `archetype:<authorized_archetype>` (seeded at `/factory init --profile full`, Section 6.4.1 of `claude_agent_factory_orchestrator_spec.md`). The catalog index stores only title and a 1-line description.

2. **Pointer Dispatch with Skill Allotment (`assigned_skills`)**: when `factory-conductor` (in practice, the top-level Claude Code session acting under its rules, per the dispatch-topology constraint in Section 2.1.1) dispatches a subagent for a stage, it computes `assigned_skills` as follows:
   - Start from the target role's full row in the matrix above.
   - Narrow to only the skills genuinely relevant to the current `action_mode` (e.g. a `contract-specifier` dispatch with `action_mode: "DRAFT_CONTRACT"` for a stateless request/response schema needs `design-by-contract` and `pipes-and-filters`, not necessarily `actor-model` or `finite-state-machine` if no concurrency or state-machine modeling is in scope for that specific artifact).
   - `agent-memory` is included in `assigned_skills` whenever the dispatch involves any Blackboard read/write beyond the mandatory pointer dispatch itself (in practice, always — every subagent reads its own dispatch pointer and writes a handoff).
   - If no meaningful narrowing applies, `assigned_skills` defaults to the full row.
   - Attach the resulting array as `assigned_skills` in the pointer dispatch object (see `blackboard.md` Section "Pointer Dispatch Format").

3. **Just-in-Time Retrieval by Subagent**: the receiving subagent:
   - NEVER scans or loads `.claude/skills/` globally.
   - Inspects `assigned_skills` from its dispatch pointer (retrieved via `get_memory(memory_id)` per the `agent-memory` skill protocol).
   - Loads ONLY the designated `.claude/skills/<name>/SKILL.md` files, via the Skill tool, into its working context for that stage.
   - IF `assigned_skills` is missing or empty on a dispatch (a malformed or legacy pointer): falls back to its own full row in the matrix above rather than failing the dispatch.
   - Upon stage completion, the subagent's handoff and blackboard record do not need to repeat the loaded skill names; `assigned_skills` on the dispatch record is itself the audit trail.

## Worked Example

Dispatch for `workflow-designer`, `action_mode: "SYNTHESIZE_SKILL"`, synthesizing a new skill's `SKILL.md` and `evals.json` for a two-phase-commit-style atomic mutation pattern:
```json
{
  "task_id": "FACT-2026-021",
  "memory_id": "mem_01JHB1X9QRS",
  "caller_role": "factory-conductor",
  "target_role": "workflow-designer",
  "action_mode": "SYNTHESIZE_SKILL",
  "target_dir": "/home/projects/acme-app/.claude/skills/checkout-commit",
  "assigned_skills": ["agent-memory", "two-phase-commit", "idempotency-key-filter"]
}
```
`workflow-designer`'s full row also authorizes `saga-transaction-manager`, `copy-on-write`, `event-sourcing`, and `lru-context-pruner`, but none of those are relevant to this specific atomic-commit synthesis task, so the dispatch narrows to the 3 skills above.

## Cross-References

- Pointer dispatch field definitions (including `assigned_skills`): `blackboard.md`.
- Archetype classification used to select the matrix row when `target_role` is unlisted: `archetypes.md`.
- Where this computation happens in the master runbook: `SKILL.md` Execution Algorithm Step 5.4.
