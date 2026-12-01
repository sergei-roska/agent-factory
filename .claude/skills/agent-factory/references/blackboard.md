# A2A Blackboard Memory Protocol

Reference for `agent-factory` (`factory-conductor`). Loaded by SKILL.md at every dispatch and every handoff-persistence step. See also the `agent-memory` skill for the shared low-level read/write protocol used by every subagent in this pack.

## Transport Mandate

All multi-agent communication occurs over MCP `agent-memory`. Subagent prompt context must never contain serialized file dumps; pass pointers instead.

## Brainstorm Context Packet

Before dispatching `B1` the conductor MUST store a complete brainstorm packet
in the Blackboard. The pointer carries only its `memory_id`; specialists read
the packet through `get_memory(memory_id)`.

The packet MUST contain:

```yaml
run_type: brainstorm
topic: ...
brainstorm_method: inversion | constraint_injection | scamper | first_principles
source_ref: absolute path or topic-only
source_hash: sha256 or null
source_memory_id: ...
raw_user_delta: ...
frozen_decisions: []
current_candidates: []
non_goals: []
approved_sources: []
candidate_schema_ref: references/brainstorming.md
requested_output: candidates
```

When `source_ref` points to a file, the conductor MUST verify that the file is
readable and store either its lossless content in the packet or a source
excerpt sufficient for the current run plus the exact path and hash. The
source is never silently replaced by a topic summary. `current_candidates`
must include IDs and statuses so B1 cannot repeat or promote existing ideas.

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
| `stage:<name>` | Pipeline stage that produced this handoff (e.g. `stage:sanitize_ground`). Enables per-(wi,stage) lookup required by the conflict resolution read rule. |
| `pipeline-state` | Task lifecycle state record. |
| `status:obsolete` | Applied by `update_memory` to a superseded handoff or pipeline-state record. Marks it as no longer authoritative without deleting it. |
| `status:running` / `status:paused` / `status:resumed` / `status:success` / `status:blocked` | Pipeline state or root work-item terminal outcome indicator. |

### Deterministic Tag Application

- `work-item` and `wi:<task_id>` are applied once, at task creation, to the root Blackboard entry the Conductor writes for the whole task. On terminal transition, exactly one of `status:success` or `status:blocked` is appended to this record via `update_memory`.
- `handoff`, `role:<name>`, `archetype:<type>`, `wi:<task_id>`, `stage:<name>`, `attempt:<n>`, `verdict:PASS`/`verdict:FAIL`, `scope:<context>` are applied together to every stage-level subagent output record. Stage 1-5 records also carry `archetype:<type>`; a subagent classified with a primary and a secondary archetype (per `archetypes.md`) carries two `archetype:<type>` tags on the same handoff record. The Stage 6 record (written by the Conductor itself) carries `role:factory-conductor`, `stage:compile_persist`, and no `archetype:<type>` tag.
- Exactly one of `verdict:PASS` or `verdict:FAIL` is present on every stage-level handoff record; never both, never neither.
- `status:obsolete` is applied only by the Conductor's `update_memory` retraction calls (see Handoff Conflict Resolution and Pipeline-State Record Protocol); it is never present on a freshly written record.
- `pipeline-state` records are tagged `pipeline-state`, `wi:<task_id>`, and exactly one state tag (`status:running`, `status:paused`, `status:resumed`, `status:success`, or `status:blocked`).

## Reasoning-Tag Envelope to Blackboard Mapping

An `opus`-tier subagent's `<handoff_payload>` JSON (see `model_policy.md`) is the source of the `role`, `archetype`, `attempt`, `verdict`, `scope` values the conductor writes into the tag set above at persistence time; the `work-item`/`handoff` labels are Conductor-side structural tags, not something the subagent emits.

## Handoff Conflict Resolution

### Problem

The Blackboard is append-only. When stage S retries (attempt:0 then attempt:1 or higher), multiple handoff records exist under the same `wi:<task_id>` + `stage:<S>` tag pair with potentially contradictory verdicts. Without a resolution rule, any `search_memories` call for that (wi, stage) pair returns all records and the consumer cannot identify the authoritative verdict.

### Write Protocol: Retract-Then-Supersede

Before writing a retry handoff record (i.e., `attempt > 0` for stage S within the same pipeline run), the conductor MUST execute the following sequence:

1. **Lookup**: call `search_memories` with tags `["handoff", "wi:<task_id>", "stage:<S>"]` to retrieve all prior handoff records for that (wi, stage) pair. From the results, identify the record with the highest `attempt` value; record its `memory_id` as `prev_memory_id`. Exclude any record already tagged `status:obsolete` from this selection.
2. **Retract**: call `update_memory(memory_id=prev_memory_id, tags=[...all existing tags of that record..., "status:obsolete"])` to mark the prior record as superseded. If this call fails, do NOT write the new record; treat the failure as a stage execution error subject to the circuit-breaker retry logic (SKILL.md Step 5.8).
3. **Write**: write the new handoff record to `agent-memory` with all mandatory tags plus `supersedes:<prev_memory_id>` included in the record content. The `supersedes` field value is `prev_memory_id` from step 1; it is `null` (and the field may be omitted) for `attempt:0` records that have no predecessor.

This sequence is the atomic invalidation unit for one (wi, stage, attempt) transition. Steps 2 and 3 are not transactionally atomic at the MCP level; the ordering (retract first, write second) guarantees that a partially-completed sequence leaves at most one `status:obsolete` record and at most zero new records, never two simultaneously active non-obsolete records for the same (wi, stage) pair.

### Read Rule: Latest-Attempt-Wins

To determine the authoritative verdict for stage S of task `wi:<task_id>`:

1. Call `search_memories` with `tags=["handoff", "wi:<task_id>", "stage:<S>"]`.
2. Discard every result that carries the tag `status:obsolete`.
3. From the remaining results, select the record with the highest `attempt` value.
4. The selected record's `verdict` (PASS or FAIL) is the sole authoritative outcome for that (wi, stage) pair.
5. If step 3 yields zero records: the Blackboard is in a corrupt state (all records for this stage were retracted but no replacement was written); treat as a `BLOCKED` condition and halt.
6. If step 3 yields multiple records sharing the same maximum `attempt` value: this is a duplicate-write defect; treat as `BLOCKED` and halt.

The read rule is deterministic: exactly one non-obsolete record with the maximum attempt index is always the authoritative verdict, provided the write protocol above was followed.

## Pipeline-State Record Protocol

### Problem

When a pipeline progresses through phases (e.g. running, PAUSED at a budget boundary or awaiting user guidance, RESUMED, then terminal SUCCESS or BLOCKED), multiple `pipeline-state` records accumulate in `agent-memory` for the same `wi:<task_id>`. Without a retraction protocol, all of them remain active simultaneously and a fresh reader cannot determine which is authoritative.

### Write Protocol: Retract-Then-Supersede for Pipeline-State

Whenever the conductor writes a new `pipeline-state` record for a given `wi:<task_id>` (on running, PAUSED, RESUMED, or terminal transition), it MUST execute the following sequence:

1. **Lookup**: call `search_memories` with tags `["pipeline-state", "wi:<task_id>"]`. Collect all results not already tagged `status:obsolete`.
2. **Retract**: for each result from step 1, call `update_memory(memory_id=<id>, tags=[...existing tags..., "status:obsolete"])`. If any `update_memory` call fails, do NOT write the new record; treat the failure as an operational error subject to circuit-breaker logic (SKILL.md Step 5.8).
3. **Write**: write a single new `pipeline-state` record to `agent-memory` with the updated status tag (`status:running`, `status:paused`, `status:resumed`, `status:success`, or `status:blocked`). Include `supersedes:[list of memory_ids retracted in step 2]` in the record content.

### Lifecycle State Transitions

The protocol governs all pipeline lifecycle state transitions for a task:

- **RUNNING**: Written at Task Initialization (SKILL.md Step 3.2) when the pipeline begins fresh execution. Record is tagged `[pipeline-state, wi:<task_id>, status:running]`.
- **PAUSED**: Written when execution is suspended (e.g. at a budget boundary, waiting for external input, or when operator intervention is requested per SKILL.md Step 5.7). The conductor executes the retract-then-supersede protocol, writing a record tagged `[pipeline-state, wi:<task_id>, status:paused]`. The record content includes structured metadata: `{ "task_id": "<task_id>", "state": "PAUSED", "reason": "<reason>", "stage": "<stage>", "timestamp": "<iso8601>" }`.
- **RESUMED**: Written when a paused task is resumed (SKILL.md Step 3.1). The conductor executes the retract-then-supersede protocol, writing a record tagged `[pipeline-state, wi:<task_id>, status:resumed]`. The record content includes: `{ "task_id": "<task_id>", "state": "RESUMED", "resumed_at_stage": "<stage>", "timestamp": "<iso8601>" }`.
- **SUCCESS (Terminal)**: Immediately before returning `status: SUCCESS` at Step 7.4, the conductor executes the retract-then-supersede protocol with tag `status:success`, and executes the Work-Item Terminal-State Protocol to stamp the root entry.
- **BLOCKED (Terminal)**: Immediately before returning `status: BLOCKED` (Step 5.8 circuit breaker or Steps 7.1/7.2 write failure), the conductor executes the retract-then-supersede protocol with tag `status:blocked`, and executes the Work-Item Terminal-State Protocol to stamp the root entry. If retraction or write fails during a BLOCKED termination, log the failure to `agent-memory` but do not alter the BLOCKED return.

### Read Rule: Single Non-Obsolete Record

To determine the current pipeline state for task `wi:<task_id>`:

1. Call `search_memories` with `tags=["pipeline-state", "wi:<task_id>"]`.
2. Discard every result that carries the tag `status:obsolete`.
3. From the remaining results, assert exactly one record exists.
4. That record's `status:*` tag is the sole authoritative pipeline state (`status:running`, `status:paused`, `status:resumed`, `status:success`, or `status:blocked`).
5. If step 3 yields zero records: no pipeline-state record has been written yet (task not yet initialized) or the Blackboard is in a corrupt state; treat as `BLOCKED` if the task_id is known to have been initialized.
6. If step 3 yields multiple records: this is a duplicate-write defect (step 2 of the write protocol was not executed or failed silently); treat as `BLOCKED` and halt.

## Work-Item Terminal-State Protocol

### Write Protocol: Terminal Tag Update

The root work-item entry is written once at Task Initialization (SKILL.md Step 3.2) and is never replaced or deleted. Instead, on pipeline termination the conductor appends a terminal status tag to the existing entry via `update_memory`:

- **On SUCCESS**: call `update_memory(memory_id=<root_work_item_memory_id>, tags=[...existing tags..., "status:success"])`. Store `root_work_item_memory_id` at Step 3.2 for use here.
- **On BLOCKED**: call `update_memory(memory_id=<root_work_item_memory_id>, tags=[...existing tags..., "status:blocked"])`. If this call fails during a BLOCKED termination, log the failure but do not change the BLOCKED return.

The root entry must never carry more than one `status:*` tag. Exactly one of `status:success` or `status:blocked` is added exactly once, at the moment of terminal transition.

### Read Rule

To determine whether a task has terminated and with what outcome:

1. Call `search_memories` with `tags=["work-item", "wi:<task_id>"]`.
2. The result is the single root entry for that task.
3. If it carries `status:success`: the task completed successfully.
4. If it carries `status:blocked`: the task terminated with a BLOCKED error.
5. If it carries neither: the task is still running or was interrupted before a terminal transition was written.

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
handoff, role:contract-specifier, archetype:specifier, wi:FACT-2026-014, stage:specify_contract, attempt:0, verdict:PASS, scope:pricing-engine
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
handoff, role:workflow-designer, archetype:synthesizer, wi:FACT-2026-015, stage:synthesize_assemble, attempt:0, verdict:FAIL, scope:skill-attach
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
handoff, role:executability-critic, archetype:critic, wi:FACT-2026-016, stage:adversarial_audit, attempt:1, verdict:PASS, scope:external-agent
```

## Cross-References

- Archetype-to-subagent mapping used to fill `target_role`: `archetypes.md`.
- Model and reasoning-tag envelope that produces the `handoff_payload` these tags are derived from: `model_policy.md`.
- Retry/attempt semantics and circuit breaker behavior: `pipelines.md`.
- Role-based authorization matrix and JIT computation rule for `assigned_skills`: `skill_access_matrix.md`.
