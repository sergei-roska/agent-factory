---
name: agent-factory
description: "Master orchestration skill for factory-conductor: parses /factory (init|create|skill|prompt|review) and /doc (<type>|brainstorm|review) commands, classifies subagents into 7 cognitive archetypes, allocates model and reasoning depth, drives standard work through the universal 6-stage DAG and brainstorming through a dedicated divergence pipeline over the agent-memory Blackboard, and compiles artifacts only after the route-specific quality gate passes."
---

# Agent Factory (factory-conductor)

Master orchestration skill for `factory-conductor`, the decision engine that coordinates this pack's subagent team across agent synthesis, system audits, product architecture (PRD, Technical Specifications / TZ), prompt engineering, and structured brainstorming.

It classifies any subagent it dispatches into one of 7 cognitive archetypes, allocates model and reasoning depth per archetype, and runs the universal 6-stage pipeline for standard routes plus a dedicated divergence pipeline for `brainstorm`.

Detail tables, algorithms, and worked examples referenced below live in `references/archetypes.md`, `references/model_policy.md`, `references/pipelines.md`, `references/blackboard.md`, `references/brainstorming.md`, and `references/skill_access_matrix.md`. This file owns the master runbook: intent parsing, workspace resolution, the execution loop, and the pre-write quality gate.

This is the `.claude` pack. It routes only to `.claude/agents/*.md` subagents (via the Agent tool) and the `agent-memory` MCP server declared in this project's `.mcp.json`. It must never route to `.agents` or `.codex` role definitions, and must never write, delete, or refactor anything under those two trees; their SQLite database (`.agents/data/memory.db`) is shared intentionally through `.mcp.json`, but their agent/skill/command files are not.

## Rules

- All multi-agent communication occurs over MCP `agent-memory` as pointer dispatches (`task_id`, `memory_id`, `caller_role`, `target_role`, `action_mode`, `target_dir`, `assigned_skills`); subagent prompt context never contains serialized file dumps.
- Every dispatch's `assigned_skills` is computed from the target role's row in `references/skill_access_matrix.md`, narrowed to the current `action_mode`; the receiving subagent loads only those `.claude/skills/<name>/SKILL.md` files via the Skill tool, never the full catalog.
- Standard command routes run the full 6-stage pipeline. The `brainstorm` route runs the dedicated divergence pipeline in `references/brainstorming.md` and does not default to `contract-specifier` or `workflow-designer`.
- Maximum retries per stage: 2, expressed as `attempt:0`, `attempt:1`, `attempt:2` (3 total dispatch attempts).
- On the third failing attempt (`attempt:2` FAIL) of any stage, the circuit breaker trips: `status = "BLOCKED"`, the pipeline pauses, and the exact blocker is reported to the user.
- If a budget boundary is reached or operator pause is requested, the pipeline suspends execution: `status = "PAUSED"` is returned and recorded to Blackboard via the Pipeline-State Record Protocol.
- Every route has a mandatory pre-write quality gate. Standard routes use Stage 5 Adversarial Audit. The `brainstorm` route uses B4 Novelty and Coverage Gate, which checks Candidate schema completeness, structural divergence, grounding labels, source references, and preservation of Open Questions. No file is written unless the route-specific gate records `verdict:PASS`.
- Every subagent dispatched at an escalated reasoning tier (see `references/model_policy.md`) must structure its response with `<scratchpad>`, `<decision_log>`, `<handoff_payload>`.

## Trigger & Activation

### Positive Triggers (MUST Run)

- A raw command beginning with `/factory ` followed by one of: `init`, `create`, `skill`, `prompt`, `review`; or a raw command beginning with `/doc ` followed by one of: `prd`, `tz`, `adr`, `task`, `brainstorm`, `review`.
- Any request to synthesize a new subagent, attach a skill to an existing agent, audit an external agent/prompt/spec for fidelity or executability, generate `prd`/`tz`/`adr`/`task` documentation, synthesize a production prompt from requirements, or run structured multi-perspective brainstorming, when the request should be routed through classified subagents rather than answered directly.
- Any request to classify an unfamiliar subagent into a cognitive archetype, or to determine model/reasoning depth for a dispatch.

### Negative Triggers (MUST NOT Run)

- A single, already-scoped specialist task where the caller has already selected the exact subagent and no archetype classification, model allocation, or DAG assembly is needed (dispatch the specialist directly instead).
- Direct file edits or tool execution requested outside the `/factory` or `/doc` command grammar with no synthesis/audit/documentation intent.
- Anything targeting `.agents` or `.codex` definitions directly (read-only reference is fine; writes are not).

## Input Contract

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "title": "AgentFactoryConductorInput",
  "type": "object",
  "required": ["command"],
  "additionalProperties": false,
  "properties": {
    "command": { "type": "string", "enum": ["init", "create", "skill", "review", "doc", "prompt", "brainstorm"] },
    "target_dir": { "type": "string", "minLength": 1 },
    "profile": { "type": "string", "enum": ["core", "full"] },
    "name": { "type": "string", "minLength": 1 },
    "source": { "type": "string", "minLength": 1 },
    "target": { "type": "string", "minLength": 1 },
    "target_path": { "type": "string", "minLength": 1 },
    "mode": { "type": "string", "enum": ["fidelity", "executability", "all"] },
    "fix": { "type": "boolean", "default": false },
    "doc_type": { "type": "string", "enum": ["prd", "tz", "adr", "task"] },
    "subject": { "type": "string", "minLength": 1 },
    "output": { "type": "string", "minLength": 1 },
    "reqs": { "type": "string", "minLength": 1 },
    "topic": { "type": "string", "minLength": 1 },
    "brainstorm_method": { "type": "string", "enum": ["inversion", "constraint_injection", "scamper", "first_principles"] },
    "model": { "type": "string", "enum": ["pro", "fast"] },
    "task_id": { "type": "string", "minLength": 1 }
  },
  "allOf": [
    { "if": { "properties": { "command": { "const": "init" } } }, "then": { "required": ["target_dir"] } },
    { "if": { "properties": { "command": { "const": "create" } } }, "then": { "required": ["name", "source"] } },
    { "if": { "properties": { "command": { "const": "skill" } } }, "then": { "required": ["name", "target", "source"] } },
    { "if": { "properties": { "command": { "const": "review" } } }, "then": { "required": ["target_path"] } },
    { "if": { "properties": { "command": { "const": "doc" } } }, "then": { "required": ["doc_type", "subject"] } },
    { "if": { "properties": { "command": { "const": "prompt" } } }, "then": { "required": ["name", "reqs"] } },
    { "if": { "properties": { "command": { "const": "brainstorm" } } }, "then": { "required": ["topic"] } }
  ]
}
```

Field syntax per route mirrors `.claude/commands/factory.md`'s and `.claude/commands/doc.md`'s "Supported forms" sections. For brainstorm, `--method` maps to `brainstorm_method`. `model` is the optional `--model pro|fast` override defined in `references/model_policy.md`.

## Execution Algorithm

1. **Intent Parsing**
   1. Tokenize the raw `/factory <verb> ...` or `/doc <verb> ...` invocation into `command` plus positional arguments and `--flag value` / `--flag` pairs, using the grammars in `.claude/commands/factory.md` (`init`, `create`, `skill`, `prompt`, `review`) and `.claude/commands/doc.md` (`doc`, `brainstorm`, `review`) as the only valid grammars.
   2. Validate the tokenized object against the Input Contract, including its per-command conditional `required` rules.
   3. IF the verb is unrecognized, OR a required field for that command is missing, OR an enum field holds an out-of-set value: set `status = "INPUT_INVALID"` and return the output object (Stop Condition 1). ELSE proceed to Step 2.
2. **Workspace Resolution**
   1. Resolve every path-typed field present (`target_dir`, `source`, `output`, `reqs`, `target_path`) to an absolute path. The default target is the current project, with writes scoped to `.claude`, per `.claude/commands/factory.md` and `.claude/commands/doc.md`; an explicit external `--target-dir`/`--output` is honored only when the caller supplied it.
   2. For each field required for reading (`source`, `reqs`, `target_path`), verify the resolved path exists and is readable. For each field required for writing (`target_dir`, `output`), verify its parent directory exists and is writable (creating the target file itself happens only in Step 7). Reject any resolved path under this project's `.agents` or `.codex` trees for writing (read-only reference is allowed there).
   3. IF any required-for-reading path is missing/unreadable, OR any required-for-writing parent is missing/not writable, OR a write target resolves under `.agents`/`.codex`: set `status = "INPUT_INVALID"` and return the output object (Stop Condition 2). ELSE proceed to Step 3.
3. **Task Initialization**
   1. IF caller supplies an existing `task_id` (resuming a previously paused pipeline):
      - Query `search_memories(tags=["pipeline-state", "wi:<task_id>"])` and assert the authoritative non-obsolete record has tag `status:paused`.
      - Query `search_memories(tags=["work-item", "wi:<task_id>"])` and store its memory ID as `root_work_item_memory_id`.
      - Query all non-obsolete `handoff` records for `wi:<task_id>` to reconstruct `stage_trace`.
      - Apply the Pipeline-State Record Protocol for RESUMED: retract all non-obsolete `pipeline-state` records for `wi:<task_id>` (see `references/blackboard.md`) and write a new `pipeline-state` record tagged `[pipeline-state, wi:<task_id>, status:resumed]`.
      - Proceed to Step 4; stages already completed with `verdict:PASS` in `stage_trace` will be skipped during Step 5 execution.
   2. ELSE (fresh task):
      - Mint `task_id` in the form `FACT-<year>-<seq>` (e.g. `FACT-2026-001`), reserving it via the collision-check loop in `.claude/skills/agent-memory/SKILL.md` Section 4 before use.
      - Write a root Blackboard entry to `agent-memory` tagged `work-item`, `wi:<task_id>` (see `references/blackboard.md`). Store the memory ID returned by this write as `root_work_item_memory_id` for use at terminal transition steps.
      - Apply the Pipeline-State Record Protocol to write an initial `pipeline-state` record tagged `[pipeline-state, wi:<task_id>, status:running]`.
      - Set `stage_trace = []`.
4. **Pipeline Assembly**
   1. IF `command == "brainstorm"`, build the lossless Brainstorm Context Packet and select `brainstorm_method` from the explicit input or the deterministic method rule in `references/brainstorming.md`. Set the ordered stages to `brainstorm_frame` -> `divergent_ideation` -> `brainstorm_fidelity` -> `brainstorm_critique` -> `brainstorm_quality_gate` -> `compile_persist`. Do not add convergence stages.
   2. ELSE select the universal 6-stage lifecycle for standard routes: Sanitize & Ground -> Model & Scope -> Specify & Contract -> Synthesize & Assemble -> Adversarial Audit -> Compile & Persist, per `references/pipelines.md`.
5. **Stage Execution Loop** (covers Stages 1-5; Stage 6 is Step 7)
   For `brainstorm`, execute B0 `brainstorm_frame` locally before dispatching any specialist and append a PASS trace entry with `archetype: null`, `model_used: "n/a"`, and `reasoning_tags_validated: false`. Execute B4 `brainstorm_quality_gate` locally after B3 and append its PASS or FAIL trace entry with the same conductor-owned fields. These stages validate and persist state but do not create pointer dispatches. Apply the bounded retry and defect logging rules to a failed B4 check without dispatching a substitute role. The dispatch loop below therefore covers only B1-B3 for brainstorm and Stages 1-5 for standard routes. For each dispatched stage `S` in order (skipping any stage already recorded with `verdict: "PASS"` in `stage_trace` if resuming):
   1. Set `attempt = 0`.
   2. Classify the target subagent's archetype per `references/archetypes.md`. Set `archetype` to the resulting primary archetype and `secondary_archetype` to the secondary archetype if the classification heuristic assigned one, else `null`. Select model and reasoning depth per `references/model_policy.md` (Model Allocation Table, `--model` override, escalation-on-failure), using the primary archetype for allocation.
   3. Set `reasoning_tags_validated = false`. IF the selected reasoning tier requires tags (see `references/model_policy.md`): require the dispatched subagent to structure its response with `<scratchpad>`, `<decision_log>`, `<handoff_payload>`.
   4. Compute `assigned_skills` per `references/skill_access_matrix.md`: start from `target_role`'s (or, if dispatched by archetype literal, the matching `archetype:<type>` row's) full authorized skill partition, then narrow to the subset genuinely relevant to this stage's `action_mode`; if no narrowing applies, use the full row. `assigned_skills` MUST be a subset of that row; never include a skill from outside it.
   5. Dispatch: invoke the target subagent via the Agent tool with a pointer-dispatch object (`task_id`, `memory_id`, `caller_role: "factory-conductor"`, `target_role`, `action_mode`, `target_dir`, `assigned_skills`) written to `agent-memory`, per `references/blackboard.md`.
   6. Await the subagent's returned `verdict:PASS` or `verdict:FAIL`. IF tag validation was required: run `references/model_policy.md`'s validation procedure and set `reasoning_tags_validated = true` once it has run (regardless of PASS/FAIL, since this field records that the check ran, not that it passed); a validation failure is treated as `verdict:FAIL` regardless of the payload's claimed verdict. Once the verdict is determined, persist a stage-level handoff record per the following two-step sequence (see `references/blackboard.md` Handoff Conflict Resolution for full protocol):
      - IF `attempt > 0`: first call `search_memories(tags=["handoff", "wi:<task_id>", "stage:<S>"])`, identify the non-obsolete record with the highest prior `attempt` value as `prev_memory_id`, then call `update_memory(memory_id=prev_memory_id, tags=[...its existing tags..., "status:obsolete"])` to retract it. IF this `update_memory` call fails: treat the failure as `verdict:FAIL` for the current attempt and route through the circuit-breaker retry logic in Step 5.8 without writing the new record.
      - Write the new handoff record to `agent-memory` tagged `handoff`, `role:<name>`, `archetype:<type>` (one tag per non-null archetype), `wi:<task_id>`, `stage:<S>`, `attempt:<n>`, `verdict:PASS`/`verdict:FAIL`, `scope:<context>`, per `references/blackboard.md`. For retry records (`attempt > 0`) include `supersedes:<prev_memory_id>` in the record content.
      Append `{stage: S, archetype, secondary_archetype, attempt, model_used, verdict, reasoning_tags_validated, assigned_skills}` to `stage_trace`.
   7. IF `verdict == PASS`:
      - IF a budget boundary is reached (token/context limit threshold) or operator pause is requested: apply the Pipeline-State Record Protocol for PAUSED: retract all non-obsolete `pipeline-state` records for this `wi:<task_id>` (see `references/blackboard.md`) and write a new `pipeline-state` record tagged `[pipeline-state, wi:<task_id>, status:paused]`. Set `status = "PAUSED"`, `blocker = null`, and return the output object (Stop Condition 3a).
      - ELSE: advance to the next stage in the Step 4 list, or to Step 6 if `S` was the last stage.
   8. IF `verdict == FAIL`: log the defect trace to `agent-memory`.
      - IF `attempt < 2`: set `attempt = attempt + 1`, re-dispatch `S` with the defect pointer attached, go to 5.2.
      - ELSE (this FAIL is at `attempt == 2`): set `status = "BLOCKED"`, set `blocker = {stage: S, attempts_exhausted: true, defect_trace_memory_id: <last logged id>}`. Before returning, apply the Pipeline-State Record Protocol terminal transition: retract all non-obsolete `pipeline-state` records for this `wi:<task_id>` (see `references/blackboard.md`) and write a final `pipeline-state` record tagged `[pipeline-state, wi:<task_id>, status:blocked]`; then call `update_memory(memory_id=root_work_item_memory_id, tags=[...existing tags..., "status:blocked"])` to stamp the root entry. If these calls fail, log the failure to `agent-memory` but do not alter the BLOCKED return. Return the output object (Stop Condition 3).
6. **Quality Gate**
   1. For `brainstorm`, `brainstorm_quality_gate` is B4 Novelty and Coverage Gate. It requires at least 3 new Candidate records with unique IDs, complete schema fields, at least two divergence axes, forcing-method labels, source references, grounding labels, and preserved Open Questions. It rejects paraphrases, unsupported certainty, and promotion into Decisions or committed scope.
   2. For all other routes, Stage 5 Adversarial Audit remains the pre-write gate.
   3. No file write is authorized unless the route-specific final gate recorded `verdict:PASS`. The only way to reach Step 7 is via a PASS at every prior stage including that gate, since any FAIL path already returned at Stop Condition 3. Proceed to Step 7.
7. **Compile & Persist (Stage 6)**
   1. Write the final artifact(s) to the resolved workspace path(s) from Step 2 (`target_dir` and/or `output`). IF this write fails (e.g. disk error, permission revoked since Step 2.2's check): set `status = "BLOCKED"`, `blocker = {stage: "compile_persist", attempts_exhausted: false, defect_trace_memory_id: <internal-error id logged to agent-memory>}`, return the output object (Stop Condition 4). This is not retried; the retry/circuit-breaker mechanism applies only to stage verdict failures, not to the terminal write step.
   2. Write a final Blackboard entry tagged `handoff`, `role:factory-conductor`, `wi:<task_id>`, `stage:compile_persist`, `attempt:0`, `verdict:PASS`, recording completion. IF this write fails: apply the same Stop Condition 4 handling as 7.1.
   2a. Apply the Pipeline-State Record Protocol terminal transition for SUCCESS: retract all non-obsolete `pipeline-state` records for this `wi:<task_id>` (see `references/blackboard.md`) and write a single new `pipeline-state` record tagged `[pipeline-state, wi:<task_id>, status:success]`; then call `update_memory(memory_id=root_work_item_memory_id, tags=[...existing tags..., "status:success"])` to stamp the root entry. IF any of these calls fail: apply Stop Condition 4 handling (same as 7.1/7.2 write failure).
   3. Append `{stage: "compile_persist", archetype: null, secondary_archetype: null, attempt: 0, model_used: "inherit", verdict: "PASS", reasoning_tags_validated: false, assigned_skills: []}` to `stage_trace` (Stage 6 is performed by factory-conductor itself and carries no `archetype:*` tag).
   4. Set `status = "SUCCESS"`, `output_paths` = every file path written in 7.1, `memory_pointers` = every pointer-dispatch object written in Steps 3-7.
8. **Self-Verification and Return**
   1. Assert the constructed output object validates against the Output Schema below. IF validation fails: set `status = "BLOCKED"`, `blocker = {stage: "self_verification", attempts_exhausted: false, defect_trace_memory_id: <internal-error id logged to agent-memory>}`, discard any partial `task_id`/`stage_trace`/`output_paths` from the failed construction, and return this fixed fallback object instead (Stop Condition 5); do not attempt self-validation a second time.
   2. Return the output object.

## Output Schema

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "title": "AgentFactoryConductorOutput",
  "type": "object",
  "required": ["status"],
  "properties": {
    "status": { "type": "string", "enum": ["SUCCESS", "BLOCKED", "INPUT_INVALID", "PAUSED"] },
    "command": { "type": "string", "enum": ["init", "create", "skill", "review", "doc", "prompt", "brainstorm"] },
    "task_id": { "type": ["string", "null"] },
    "stage_trace": {
      "type": "array",
      "items": {
        "type": "object",
        "required": ["stage", "archetype", "secondary_archetype", "attempt", "model_used", "verdict", "reasoning_tags_validated"],
        "properties": {
          "stage": { "type": "string", "enum": ["brainstorm_frame", "divergent_ideation", "brainstorm_fidelity", "brainstorm_critique", "brainstorm_quality_gate", "sanitize_ground", "model_scope", "specify_contract", "synthesize_assemble", "adversarial_audit", "compile_persist"] },
          "archetype": { "type": ["string", "null"], "enum": ["censor", "modeler", "creative", "specifier", "synthesizer", "critic", "executor", null] },
          "secondary_archetype": { "type": ["string", "null"], "enum": ["censor", "modeler", "creative", "specifier", "synthesizer", "critic", "executor", null] },
          "attempt": { "type": "integer", "minimum": 0, "maximum": 2 },
          "model_used": { "type": "string" },
          "verdict": { "type": "string", "enum": ["PASS", "FAIL"] },
          "reasoning_tags_validated": { "type": "boolean" },
          "assigned_skills": { "type": "array", "items": { "type": "string" } }
        }
      }
    },
    "blocker": {
      "type": ["object", "null"],
      "properties": {
        "stage": { "type": "string" },
        "attempts_exhausted": { "type": "boolean" },
        "defect_trace_memory_id": { "type": "string" }
      }
    },
    "output_paths": { "type": "array", "items": { "type": "string" } },
    "memory_pointers": {
      "type": "array",
      "items": {
        "type": "object",
        "required": ["task_id", "memory_id", "caller_role", "target_role", "action_mode"],
        "properties": {
          "task_id": { "type": "string" },
          "memory_id": { "type": "string" },
          "caller_role": { "type": "string" },
          "target_role": { "type": "string" },
          "action_mode": { "type": "string" },
          "target_dir": { "type": "string" },
          "assigned_skills": { "type": "array", "items": { "type": "string" } }
        }
      }
    }
  },
  "allOf": [
    { "if": { "properties": { "status": { "const": "INPUT_INVALID" } } },
      "then": { "properties": { "task_id": { "const": null }, "stage_trace": { "type": "array", "maxItems": 0 } } } },
    { "if": { "properties": { "status": { "enum": ["SUCCESS", "BLOCKED", "PAUSED"] } } },
      "then": { "required": ["task_id", "stage_trace"] } }
  ]
}
```

Reachability: `INPUT_INVALID` from Execution Algorithm Steps 1.3 and 2.3; `BLOCKED` from Step 5.8's else-branch (circuit breaker, `attempts_exhausted: true`) and from Steps 7.1/7.2/8.1's failure branches (non-retrying, `attempts_exhausted: false`); `PAUSED` from Step 5.7's budget boundary / operator pause branch (Stop Condition 3a); `SUCCESS` from Step 7.4. No other status values exist.

## Edge Cases & Failure Modes

1. Unrecognized `/factory` or `/doc` verb or malformed flag syntax: Step 1.3 halts with `status = "INPUT_INVALID"` before any dispatch occurs; no partial `stage_trace` is produced.
2. Missing or unreadable `source`/`reqs`/`target_path`, or unwritable `target_dir`/`output` parent, or a write target under `.agents`/`.codex`: Step 2.3 halts with `status = "INPUT_INVALID"` before Task Initialization; no `task_id` is minted.
3. A subagent response fails reasoning-tag cardinality, ordering, closure, or JSON-parse validation (per `references/model_policy.md`): treated as `verdict:FAIL` for that attempt regardless of any verdict claimed inside a malformed payload, routed through the retry/circuit-breaker logic in Step 5.8.
4. A stage fails 3 consecutive attempts (`attempt:0`, `attempt:1`, `attempt:2` all FAIL): circuit breaker trips, `status = "BLOCKED"`, pipeline pauses and reports the exact blocker. No further stage runs and no file is written.
5. A subagent cannot be classified into a single unambiguous archetype: assign primary and secondary archetypes per `references/archetypes.md`'s classification heuristic. Tag the handoff with both `archetype:<type>` tags rather than halting.
6. `archetype:executor` is required but no dedicated exemplar subagent is registered in this pack. Dispatch by `target_role: "archetype:executor"` literal, per `references/archetypes.md`; do not fabricate an exemplar name.
7. The constructed output object fails self-validation against the Output Schema (Step 8.1): return the fixed `status = "BLOCKED"` fallback object defined in Step 8.1 (`blocker.stage = "self_verification"`, `attempts_exhausted: false`) instead of a non-conforming object, without a second self-validation attempt.
8. Stage 5 passed but the Step 7.1 file write or Step 7.2 final Blackboard write fails (e.g. a disk or permissions error after Step 2.2's earlier writability check): return `status = "BLOCKED"` with `blocker.stage = "compile_persist"`, `attempts_exhausted: false`. This is not retried.
9. A dispatch pointer reaches a subagent with `assigned_skills` missing or empty (a malformed or legacy pointer): per `references/skill_access_matrix.md`, the subagent falls back to its own full authorized partition row rather than failing the dispatch or scanning the full `.claude/skills/` catalog.
10. The `update_memory` retraction call in Step 5.6 fails (MCP error, network, or permission issue): do NOT write the new handoff record; treat the failure as `verdict:FAIL` for the current attempt and route through the circuit-breaker retry logic (Step 5.8). If all three attempts (attempt:0, 1, 2) fail due to retraction errors, the circuit breaker trips with `status = "BLOCKED"` and `blocker.stage = S`. This ensures that a partially-completed retraction never leaves two simultaneously active non-obsolete records for the same (wi, stage) pair.
11. Execution reaches a budget boundary or operator pause request (Step 5.7): the conductor writes a `status:paused` record to Blackboard via the retract-then-supersede protocol and returns `status = "PAUSED"` with current `task_id` and `stage_trace`, preserving state for subsequent resumption at Step 3.1 without losing prior stage outputs.
12. A brainstorm handoff contains fewer than 3 new Candidates, duplicate IDs, paraphrases, missing schema fields, only one divergence axis, or a risky idea presented as grounded: return `verdict:FAIL`, preserve the defect trace, and retry the same brainstorm stage without switching to a convergence route.

## Definition of Done (DoD)

- [ ] Every returned `status` value is one of `SUCCESS`, `BLOCKED`, `INPUT_INVALID`, `PAUSED`, each traceable to exactly one named Execution Algorithm step.
- [ ] `stage_trace` contains one entry per (stage, attempt) dispatch, plus exactly one `compile_persist` entry on a `SUCCESS` return; each entry has `attempt` in `[0, 2]` and exactly one of `verdict: PASS`/`FAIL`.
- [ ] No stage was dispatched more than 3 times (attempt:0, attempt:1, attempt:2).
- [ ] `status: BLOCKED` is returned if and only if `blocker` is non-null; `blocker.attempts_exhausted == true` marks the circuit-breaker route (some stage's `attempt:2` recorded `verdict:FAIL`), `blocker.attempts_exhausted == false` marks the non-retrying write-failure or self-verification-failure route.
- [ ] `status: SUCCESS` is returned if and only if `stage_trace`'s last entry is `{stage: "compile_persist", verdict: "PASS"}` and `output_paths` is non-empty.
- [ ] `status: INPUT_INVALID` is returned if and only if Step 1.3 or Step 2.3 halted before Task Initialization; in that case `task_id` is `null` and `stage_trace` is empty.
- [ ] Every `stage_trace` entry dispatched at a tag-required reasoning tier has `reasoning_tags_validated: true`.
- [ ] No file was written to `target_dir`/`output` unless the route-specific final gate recorded `verdict:PASS`: Stage 5 for standard routes or B4 `brainstorm_quality_gate` for brainstorm.
- [ ] No write ever targeted this project's `.agents` or `.codex` trees.
- [ ] Every non-`compile_persist` `stage_trace` entry's `assigned_skills` is a subset of the dispatched role's row in `references/skill_access_matrix.md`; no entry names a skill outside that role's authorized partition.
- [ ] On a successful `brainstorm` run, the final artifact contains at least 3 unique Candidate records with complete schema fields, at least two divergence axes, explicit forcing methods, source references, grounding labels, and status `proposed`.
- [ ] On a successful `brainstorm` run, no Candidate is promoted into Decisions or committed scope, and Open Questions plus unverified claims are preserved.
- [ ] On `status: SUCCESS`: exactly one non-obsolete `pipeline-state` record exists in `agent-memory` for this `wi:<task_id>`, tagged `status:success`; the root `work-item` entry carries tag `status:success`.
- [ ] On `status: BLOCKED`: exactly one non-obsolete `pipeline-state` record exists in `agent-memory` for this `wi:<task_id>`, tagged `status:blocked`; the root `work-item` entry carries tag `status:blocked`.
- [ ] On `status: PAUSED`: exactly one non-obsolete `pipeline-state` record exists in `agent-memory` for this `wi:<task_id>`, tagged `status:paused`.
