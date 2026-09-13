# A2A Blackboard Memory Protocol

Reference for `agent-factory` (`factory-conductor`). Loaded by SKILL.md at every dispatch and every handoff-persistence step. See also the `agent-memory` skill for the shared low-level read/write protocol used by every subagent in this pack.

## Transport Mandate

All multi-agent communication occurs over MCP `agent-memory`. Subagent prompt context must never contain serialized file dumps; pass pointers instead.

## Pointer Dispatch Format

```json
{
  "task_id": "FACT-2026-001",
  "memory_id": "mem_01JH8Q72XYZ",
  "caller_role": "factory-conductor",
  "target_role": "domain-architect",
  "action_mode": "DECOMPOSE_DOMAIN",
  "target_dir": "/absolute/path/to/target/project",
  "assigned_skills": ["agent-memory", "divide-and-conquer"]
}
```

### Field Definitions

| Field | Type | Meaning |
| --- | --- | --- |
| `task_id` | string | Work-item identifier for the whole task, format `FACT-<year>-<seq>` (e.g. `FACT-2026-001`). |
| `memory_id` | string | Opaque identifier of this pointer record inside `agent-memory`, returned by the MCP write call (e.g. `mem_01JH8Q72XYZ`). |
| `caller_role` | string | Role issuing the dispatch. At the top level this is always `factory-conductor`. |
| `target_role` | string | Subagent name (e.g. `domain-architect`) or `archetype:<type>` literal receiving the dispatch. |
| `action_mode` | string | Verb naming the unit of work for the target (e.g. `DECOMPOSE_DOMAIN`, `DRAFT_CONTRACT`). |
| `target_dir` | string | Absolute path of the workspace the dispatched work operates on. |
| `assigned_skills` | array of strings | JIT skill allotment: the subset of `target_role`'s authorized skill partition (see `skill_access_matrix.md`) relevant to this specific `action_mode`. The receiving subagent loads ONLY these `.claude/skills/<name>/SKILL.md` files via the Skill tool, never the full catalog. If absent or empty, the subagent falls back to its own full authorized partition. |

## Mandatory Tagging Schema

| Tag | Meaning |
| --- | --- |
| `work-item` | Root task item created by the Conductor. |
| `handoff` | Output delivered by any subagent (or by the Conductor for Stage 6). |
| `role:<name>` | Specific agent name (e.g. `role:fidelity-skeptic`). |
| `archetype:<type>` | Functional archetype (e.g. `archetype:censor`). |
| `wi:<task_id>` | Unique work-item identifier. |
| `attempt:<n>` | Retry index. |
| `verdict:PASS` / `verdict:FAIL` | Validation gate outcome. |
| `scope:<context>` | Operational context (e.g. `scope:prd`, `scope:external-agent`). |

### Deterministic Tag Application

- `work-item` and `wi:<task_id>` are applied once, at task creation, to the root Blackboard entry the Conductor writes for the whole task.
- `handoff`, `role:<name>`, `wi:<task_id>`, `attempt:<n>`, `verdict:PASS`/`verdict:FAIL`, `scope:<context>` are applied together to every stage-level subagent output record. Stage 1-5 records also carry `archetype:<type>`; a subagent classified with a primary and a secondary archetype (per `archetypes.md`) carries two `archetype:<type>` tags on the same handoff record. The Stage 6 record (written by the Conductor itself) carries `role:factory-conductor` and no `archetype:<type>` tag.
- Exactly one of `verdict:PASS` or `verdict:FAIL` is present on every stage-level handoff record; never both, never neither.

## Reasoning-Tag Envelope to Blackboard Mapping

An `opus`-tier subagent's `<handoff_payload>` JSON (see `model_policy.md`) is the source of the `role`, `archetype`, `attempt`, `verdict`, `scope` values the conductor writes into the tag set above at persistence time; the `work-item`/`handoff` labels are Conductor-side structural tags, not something the subagent emits.

## Few-Shot Dispatch Examples

### Example 1: `/factory create`, Stage 3 (Specify & Contract, archetype:specifier)

Command: `/factory create pricing-engine --source sources/pricing_spec.md --target-dir /home/projects/acme-app`

```json
{
  "task_id": "FACT-2026-014",
  "memory_id": "mem_01JHA3K9QRS",
  "caller_role": "factory-conductor",
  "target_role": "contract-specifier",
  "action_mode": "DRAFT_CONTRACT",
  "target_dir": "/home/projects/acme-app",
  "assigned_skills": ["agent-memory", "design-by-contract", "pipes-and-filters"]
}
```

Tags persisted once the handoff resolves with a passing verdict:

```
handoff, role:contract-specifier, archetype:specifier, wi:FACT-2026-014, attempt:0, verdict:PASS, scope:pricing-engine
```

### Example 2: `/factory skill`, Stage 4 (Synthesize & Assemble, archetype:synthesizer)

Command: `/factory skill extractor --target pricing-engine --source sources/methodology.md`

```json
{
  "task_id": "FACT-2026-015",
  "memory_id": "mem_01JHA3M2VWX",
  "caller_role": "factory-conductor",
  "target_role": "workflow-designer",
  "action_mode": "SYNTHESIZE_SKILL",
  "target_dir": "/home/projects/acme-app/.claude/skills/extractor",
  "assigned_skills": ["agent-memory", "copy-on-write"]
}
```

Tags persisted, showing a failing verdict (first attempt before a retry):

```
handoff, role:workflow-designer, archetype:synthesizer, wi:FACT-2026-015, attempt:0, verdict:FAIL, scope:skill-attach
```

The `--target pricing-engine` CLI flag names the existing agent receiving the new skill; `target_dir` resolves to that skill's own directory under the target project's `.claude/skills/`, distinct from `target_role`, the specialist performing the synthesis work at this stage.

### Example 3: `/factory review --mode executability`, Stage 5 (Adversarial Audit / DoD, archetype:critic)

Command: `/factory review /home/projects/acme-app/.claude/agents/legacy-billing-agent.md --mode executability`

```json
{
  "task_id": "FACT-2026-016",
  "memory_id": "mem_01JHA3P7LMN",
  "caller_role": "factory-conductor",
  "target_role": "executability-critic",
  "action_mode": "AUDIT_EXECUTABILITY",
  "target_dir": "/home/projects/acme-app/.claude/agents/legacy-billing-agent.md",
  "assigned_skills": ["agent-memory", "design-by-contract"]
}
```

Tags persisted, at `attempt:1` (a retry) with a passing verdict:

```
handoff, role:executability-critic, archetype:critic, wi:FACT-2026-016, attempt:1, verdict:PASS, scope:external-agent
```

## Cross-References

- Archetype-to-subagent mapping used to fill `target_role`: `archetypes.md`.
- Model and reasoning-tag envelope that produces the `handoff_payload` these tags are derived from: `model_policy.md`.
- Retry/attempt semantics and circuit breaker behavior: `pipelines.md`.
- Role-based authorization matrix and JIT computation rule for `assigned_skills`: `skill_access_matrix.md`.
