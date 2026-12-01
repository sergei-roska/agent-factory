# A2A Blackboard Memory Protocol

Reference for `agent-factory` (`factory-conductor`). Loaded by SKILL.md at every dispatch and every handoff-persistence step.

## Transport Mandate

All multi-agent communication occurs over MCP `agent-memory`. Subagent prompt context must never contain serialized file dumps. [grounded: sources/factory_conductor_skill_spec_prompt.md:L144]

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
  "assigned_skills": ["divide-and-conquer", "actor-model"]
}
```

[grounded: sources/factory_conductor_skill_spec_prompt.md:L147-L155]

## Codex Parent-Managed Routing

When a child `factory-conductor` cannot invoke nested subagents, it emits a `ROUTE_REQUIRED` result instead of treating the provider capability boundary as a stage failure. The result carries one pointer-only `routing_directive` with `task_id`, `memory_id`, `stage`, `attempt`, `target_role`, `action_mode`, `assigned_skills`, and `expected_result: "handoff_pointer"`.

The root runtime is a transport router only. In Codex it uses `multi_agent_v1__spawn_agent`, `multi_agent_v1__wait_agent`, and, when needed, `multi_agent_v1__resume_agent` plus `multi_agent_v1__send_input` to invoke the named specialist with the pointer, await its Blackboard handoff, and return that handoff pointer to the conductor. The root must not inspect or synthesize the specialist deliverable. A returned handoff must match the directive's task, stage, attempt, and target role; otherwise the conductor returns `BLOCKED`.

### Field Definitions

| Field | Type | Meaning |
| --- | --- | --- |
| `task_id` | string | Work-item identifier for the whole task, format `<PREFIX>-<year>-<seq>` (literal example `FACT-2026-001`). |
| `memory_id` | string | Opaque identifier of this pointer record inside `agent-memory`, returned by the MCP write call, format `mem_<opaque>` (literal example `mem_01JH8Q72XYZ`). |
| `caller_role` | string | Role issuing the dispatch. At the top level this is always `factory-conductor`. |
| `target_role` | string | Subagent name or `archetype:<type>` literal receiving the dispatch. |
| `action_mode` | string | Verb naming the unit of work for the target (source's only literal example: `DECOMPOSE_DOMAIN`). |
| `target_dir` | string | Absolute path of the workspace the dispatched work operates on. |
| `assigned_skills` | string[] | Optional JIT skill names assigned to target subagent for this specific stage execution per the Role-Based Skill Access Control Matrix. |

`task_id` and `memory_id` formats above are shape-only patterns inferred from the source's single literal example; no ID-generation rule is stated in the source. [extrapolated: format shape matches L149-150, generation/sequencing rule is not in the source]

`action_mode` has no enumerated value list in the source beyond the one literal example `DECOMPOSE_DOMAIN` for a modeler-archetype target. [grounded: sources/factory_conductor_skill_spec_prompt.md:L153] Do not present any other `action_mode` string as grounded; construct new ones only as `[extrapolated]` values that name the unit of work being dispatched (see worked examples below), never invented as unlabeled fact.

## Mandatory Tagging Schema

[grounded: sources/factory_conductor_skill_spec_prompt.md:L158-L166]

| Tag | Meaning | Source Line |
| --- | --- | --- |
| `work-item` | Root task item created by Conductor. | L159 |
| `handoff` | Output delivered by any subagent. | L160 |
| `role:<name>` | Specific agent name (e.g. `role:fidelity-skeptic`). | L161 |
| `archetype:<type>` | Functional archetype (e.g. `archetype:censor`). | L162 |
| `wi:<task_id>` | Unique work-item identifier. | L163 |
| `attempt:<n>` | Retry index. | L164 |
| `verdict:PASS` / `verdict:FAIL` | Validation gate outcome. | L165 |
| `scope:<context>` | Operational context (e.g. `scope:prd`, `scope:external-agent`). | L166 |
| `catalog:skill` | Skill catalog registration node in Blackboard. | [extrapolated] |
| `skill:<name>` | Specific architectural skill identifier. | [extrapolated] |

### Deterministic Tag Application

- `work-item` and `wi:<task_id>` are applied once, at task creation, to the root Blackboard entry the Conductor writes for the whole task. [grounded: sources/factory_conductor_skill_spec_prompt.md:L159,L163]
- `handoff`, `role:<name>`, `archetype:<type>`, `wi:<task_id>`, `attempt:<n>`, `verdict:PASS`/`verdict:FAIL`, `scope:<context>` are applied together to every stage-level subagent output record. [grounded: sources/factory_conductor_skill_spec_prompt.md:L160-L166] A subagent classified with a primary and a secondary archetype (per `archetypes.md`) carries two `archetype:<type>` tags on the same handoff record. [extrapolated: L63 states the dual-assignment outcome but not how it propagates into Blackboard tagging; tagging both is the minimal rule consistent with "primary and secondary" naming, not an added feature]
- Exactly one of `verdict:PASS` or `verdict:FAIL` is present on every stage-level handoff record; never both, never neither. [grounded: sources/factory_conductor_skill_spec_prompt.md:L165]

## Reasoning-Tag Envelope to Blackboard Mapping

A `pro`-tier subagent's `<handoff_payload>` JSON (see `model_policy.md`) is the source of the `role`, `archetype`, `attempt`, `verdict`, `scope` values the conductor writes into the tag set above at persistence time; the `work-item`/`handoff` labels are conductor-assigned structural tags, not something the subagent emits. [extrapolated: L159-160 describe these as "Root task item created by Conductor" and "Output delivered by any subagent," i.e. conductor-side bookkeeping]

## Few-Shot Dispatch Examples

Each example below fills the literal pointer-dispatch shape (L147-L155) with illustrative values; only the shape and the field names are grounded, illustrative values (task IDs, memory IDs, directory paths, non-literal `action_mode` strings) are `[extrapolated]` unless noted as reused from the source's own example.

### Example 1: `/factory create`, Stage 3 (Specify & Contract, archetype:specifier)

Command: `/factory create pricing-engine --source sources/pricing_spec.md --target-dir /home/projects/acme-app`

```json
{
  "task_id": "FACT-2026-014",
  "memory_id": "mem_01JHA3K9QRS",
  "caller_role": "factory-conductor",
  "target_role": "contract-specifier",
  "action_mode": "DRAFT_CONTRACT",
  "target_dir": "/home/projects/acme-app"
}
```

Tags persisted once the handoff resolves with a passing verdict:

```
handoff, role:contract-specifier, archetype:specifier, wi:FACT-2026-014, attempt:0, verdict:PASS, scope:pricing-engine
```

`action_mode: "DRAFT_CONTRACT"` is constructed by parallel construction with Stage 3's name "Specify & Contract" (L105) and the `archetype:specifier` exemplar `contract-specifier` (L46). [extrapolated]

### Example 2: `/factory skill`, Stage 4 (Synthesize & Assemble, archetype:synthesizer)

Command: `/factory skill extractor --target pricing-engine --source sources/methodology.md`

```json
{
  "task_id": "FACT-2026-015",
  "memory_id": "mem_01JHA3M2VWX",
  "caller_role": "factory-conductor",
  "target_role": "workflow-designer",
  "action_mode": "SYNTHESIZE_SKILL",
  "target_dir": "/home/projects/acme-app/.agents/agents/pricing-engine"
}
```

Tags persisted, showing a failing verdict (first attempt before a retry):

```
handoff, role:workflow-designer, archetype:synthesizer, wi:FACT-2026-015, attempt:0, verdict:FAIL, scope:skill-attach
```

The `--target pricing-engine` CLI flag names the existing agent receiving the new skill, which resolves `target_dir` to that agent's own directory; this is distinct from `target_role`, the specialist performing the synthesis work at this stage. [extrapolated: the source states the `skill` route "attaches a deterministic skill to an existing agent" (L123) but never spells out this exact directory-resolution mechanics]

### Example 3: `/factory review --mode executability`, Stage 5 (Adversarial Audit / DoD, archetype:critic)

Command: `/factory review /home/projects/acme-app/.agents/agents/legacy-billing-agent.md --mode executability`

```json
{
  "task_id": "FACT-2026-016",
  "memory_id": "mem_01JHA3P7LMN",
  "caller_role": "factory-conductor",
  "target_role": "executability-critic",
  "action_mode": "AUDIT_EXECUTABILITY",
  "target_dir": "/home/projects/acme-app/.agents/agents/legacy-billing-agent.md"
}
```

Tags persisted, at `attempt:1` (a retry) with a passing verdict, reusing the source's own literal `scope:external-agent` value:

```
handoff, role:executability-critic, archetype:critic, wi:FACT-2026-016, attempt:1, verdict:PASS, scope:external-agent
```

`target_role`/`archetype:critic` follow the exemplar `executability-critic` given in the source [grounded: sources/factory_conductor_skill_spec_prompt.md:L54]. `action_mode: "AUDIT_EXECUTABILITY"` is [extrapolated: constructed as "AUDIT_" + the --mode flag value; no action_mode string is given anywhere in the source for the review route]. `scope:external-agent` reuses the source's own literal scope example verbatim [grounded: sources/factory_conductor_skill_spec_prompt.md:L166].

## Cross-References

- Archetype-to-subagent mapping used to fill `target_role`: `archetypes.md`.
- Model tier and reasoning-tag envelope that produces the `handoff_payload` these tags are derived from: `model_policy.md`.
- Retry/attempt semantics and circuit breaker behavior: `pipelines.md`.
