---
name: agent-factory
description: "Master orchestration skill for factory-conductor: parses /factory (init|create|skill|prompt|review) and /doc (<type>|brainstorm|review) commands, classifies subagents into 7 cognitive archetypes, allocates model tier and reasoning depth, drives standard work through the universal 6-stage DAG and brainstorming through a dedicated divergence pipeline over an A2A Blackboard protocol, and compiles artifacts only after the route-specific quality gate passes."
---

# Agent Factory (factory-conductor)

Master orchestration skill for `factory-conductor`, the heuristic cognitive decision engine that coordinates a multi-agent workforce across agent synthesis, system audits, product architecture (PRD, Technical Specifications / TZ), prompt engineering, and structured brainstorming. [grounded: agent_factory_orchestrator_spec.md:L12] It does not rely on hardcoded agent names: it dynamically classifies any encountered subagent by archetype, allocates model tiers and reasoning depths, and synthesizes DAG execution pipelines. [grounded: agent_factory_orchestrator_spec.md:L6]

Detail tables, algorithms, and worked examples referenced below live in `references/roles.md`, `references/archetypes.md`, `references/model_policy.md`, `references/pipelines.md`, `references/blackboard.md`, and `references/brainstorming.md`. This file owns only the master runbook: intent parsing, workspace resolution, the execution loop, and the pre-write quality gate.

## Decisions (frozen)

- All multi-agent communication occurs over MCP `agent-memory` as pointer dispatches; subagent prompt context never contains serialized file dumps. [grounded: agent_factory_orchestrator_spec.md:L144]
- Standard command routes execute the full 6-stage universal pipeline. The `brainstorm` command executes the dedicated divergence pipeline in `references/brainstorming.md`: frame, divergent ideation, fidelity labeling, feasibility critique, novelty and coverage gate, then compile. It does not dispatch `contract-specifier` or `workflow-designer` as default stages.
- `--model pro|fast` (L83) is applied as an opaque override string that replaces the Model Selection Matrix tier lookup outright for every attempt of the invocation, rather than being mapped onto the four internal tier names `flash`/`pro`/`inherit`/`flash_lite` (L75-L80), since the source never reconciles the flag's two literals with the matrix's four tier names. [extrapolated: minimal non-inventive resolution; see `references/model_policy.md` and Open questions]
- The explicit model and reasoning values in the selected role TOML are the immutable base configuration for that role. Retries preserve them exactly. Any increase in model tier or reasoning effort requires the user's explicit consent for the named task and stage; failure alone never authorizes escalation.
- A stage whose configuration is explicitly approved at a stronger tier holds that approved configuration on later retries. No later automatic escalation is permitted.
- Maximum retries per stage: 2, expressed as `attempt:0`, `attempt:1`, `attempt:2` (3 total dispatch attempts, 2 of which are retries). [grounded: agent_factory_orchestrator_spec.md:L134]
- On the third failing attempt (`attempt:2` FAIL) of any stage, the circuit breaker trips: status is set to `BLOCKED`, the pipeline pauses, and the exact blocker is reported to the user gateway. [grounded: agent_factory_orchestrator_spec.md:L138]
- Every route has a mandatory pre-write quality gate. Standard routes use Stage 5 Adversarial Audit. The `brainstorm` route uses B4 Novelty and Coverage Gate, which checks Candidate schema completeness, structural divergence, grounding labels, source references, and preservation of Open Questions before compile. No route may write on a failed gate.
- Codex child agents may not inherit native subagent tools. When `factory-conductor` cannot invoke a child, it returns one `ROUTE_REQUIRED` directive to the root runtime. The root is a transport router only: it invokes the named specialist with the Blackboard pointer, waits for the handoff, and resumes the conductor with that pointer. The root never performs the specialist stage itself. [provider adapter]
- Authored output for this skill and its references is strictly English, ASCII-only punctuation (straight quotes, hyphens, literal `...`), with no em-dashes, en-dashes, typographic quotes, or ellipsis glyphs; instructions are deterministic (no "analyze thoroughly"-style vague language); deliverables are complete production content with no TODOs. [grounded: agent_factory_orchestrator_spec.md:L184-L192]

## Trigger & Activation

### Positive Triggers (MUST Run)

- A raw command beginning with `/factory ` followed by one of: `init`, `create`, `skill`, `prompt`, `review`.
- A raw command beginning with `/doc ` followed by one of: `prd`, `tz`, `adr`, `task`, `brainstorm`, `review`.
- Any request to synthesize a new subagent, attach a skill to an existing agent, audit an external agent/prompt/spec for fidelity or executability, generate `prd`/`tz`/`adr`/`task` documentation, synthesize a production prompt from requirements, or run structured multi-perspective brainstorming, when the request should be routed through classified subagents rather than answered directly.
- Any request to classify an unfamiliar subagent into a cognitive archetype, or to determine model tier/reasoning depth for a dispatch.

### Negative Triggers (MUST NOT Run)

- A single, already-scoped specialist task where the caller has already selected the exact subagent and no archetype classification, model-tier allocation, or DAG assembly is needed (dispatch the specialist directly instead).
- Direct file edits or tool execution requested outside the `/factory` and `/doc` command grammar with no synthesis/audit/documentation intent.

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
    "model": { "type": "string", "enum": ["pro", "fast"] }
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

Field grounding: `command`/`target_dir`/`profile` from `/agent init <target_dir> [--profile <core|full>]` [grounded: agent_factory_orchestrator_spec.md:L118-L119]; `name`/`source`/`target_dir` (create) from L120-L121; `name`/`target`/`source`/`target_dir` (skill) from L122-L123; `target_path`/`mode`/`fix` from L124-L125; `doc_type`/`subject`/`source`/`output` (doc) from L126-L127; `name`/`reqs`/`output` (prompt) from L128-L129; `topic`/`source`/`output` (brainstorm) from L130-L131; `brainstorm_method` is the controlled forcing-method extension defined in `references/brainstorming.md`; `model` enum from L83.

## Execution Algorithm

1. **Intent Parsing** [grounded: agent_factory_orchestrator_spec.md:L174]
   1. Tokenize the raw `/factory <verb> ...` or `/doc <verb> ...` invocation into `command` plus positional arguments and `--flag value` / `--flag` pairs, using the route grammars as valid grammars.
   2. Validate the tokenized object against the Input Contract, including its per-command conditional `required` rules.
   3. IF the verb is unrecognized, OR a required field for that command is missing, OR an enum field holds an out-of-set value: set `status = "INPUT_INVALID"` and return the output object (Stop Condition 1). ELSE proceed to Step 2.
2. **Workspace Resolution** [grounded: agent_factory_orchestrator_spec.md:L175]
   1. Resolve every path-typed field present (`target_dir`, `source`, `output`, `reqs`, `target_path`) to an absolute path. Absolute paths into an external target project are valid per the pointer-dispatch example's `target_dir` field. [grounded: agent_factory_orchestrator_spec.md:L154] Paths inside the local skill-team repo (matching the layout at L15-L23) are also treated as valid, since the source itself locates the skill's own artifacts there and gives no rule excluding local paths. [extrapolated: L154 shows only one external-path example; local-path validity is inferred from the source's own file-tree location, not stated as a rule]
   2. For each field required for reading (`source`, `reqs`, `target_path`), verify the resolved path exists and is readable. For each field required for writing (`target_dir`, `output`), verify its parent directory exists and is writable (creating the target file itself happens only in Step 7).
   3. IF any required-for-reading path is missing/unreadable, OR any required-for-writing parent is missing/not writable: set `status = "INPUT_INVALID"` and return the output object (Stop Condition 2). ELSE proceed to Step 3.
3. **Task Initialization**
   1. Mint `task_id` in the form `FACT-<year>-<seq>`, matching the shape of the source's literal example value `FACT-2026-001`. [extrapolated: L149 gives one literal example value, not a stated format rule or generation algorithm]
   2. Write a root Blackboard entry to `agent-memory` tagged `work-item`, `wi:<task_id>` (see `references/blackboard.md`). [grounded: agent_factory_orchestrator_spec.md:L159,L163]
   3. Set `stage_trace = []`.
4. **Pipeline Assembly**
   1. IF `command == "brainstorm"`, build the lossless Brainstorm Context Packet and select `brainstorm_method` from the explicit input or the deterministic method rule in `references/brainstorming.md`. Set the ordered stages to `brainstorm_frame` -> `divergent_ideation` -> `brainstorm_fidelity` -> `brainstorm_critique` -> `brainstorm_quality_gate` -> `compile_persist`. Do not add convergence stages.
   2. ELSE select the universal 6-stage lifecycle for standard routes: Sanitize & Ground -> Model & Scope -> Specify & Contract -> Synthesize & Assemble -> Adversarial Audit -> Compile & Persist. [grounded: agent_factory_orchestrator_spec.md:L96-L115]
5. **Stage Execution Loop** (covers Stages 1-5; Stage 6 is Step 7)
   For `brainstorm`, execute B0 `brainstorm_frame` locally before dispatching any specialist and append a PASS trace entry with `archetype: null`, `model_used: "n/a"`, and `pro_validated: false`. Execute B4 `brainstorm_quality_gate` locally after B3 and append its PASS or FAIL trace entry with the same conductor-owned fields. These stages validate and persist state but do not create pointer dispatches. Apply the bounded retry and defect logging rules to a failed B4 check without dispatching a substitute role. The dispatch loop below therefore covers only B1-B3 for brainstorm and Stages 1-5 for standard routes. For each dispatched stage `S` in order:
   1. Set `attempt = 0`.
   2. Classify the target subagent's archetype per `references/archetypes.md` and `references/roles.md`. Set `archetype` to the resulting primary archetype and `secondary_archetype` to the resulting secondary archetype if the classification heuristic assigned one, else `null`. [grounded: agent_factory_orchestrator_spec.md:L63] Then resolve the model and reasoning effort per `references/model_policy.md` (role TOML base configuration, explicit user override, and explicit-consent escalation policy), using `archetype` (the primary) only as a fallback tiering input. [extrapolated: see `references/archetypes.md`'s Deterministic Application Rule]
   3. Set `pro_validated = false`. IF the selected tier is `pro`: require the dispatched subagent to structure its response with `<scratchpad>`, `<decision_log>`, `<handoff_payload>` per `references/model_policy.md`. [grounded: agent_factory_orchestrator_spec.md:L85-L88]
   4. Dispatch: write a pointer-dispatch object (`task_id`, `memory_id`, `caller_role: "factory-conductor"`, `target_role`, `action_mode`, `target_dir`, and optional `assigned_skills`) to `agent-memory`, per the pointer dispatch format in `references/blackboard.md`. Conductor resolves authorized skills for `target_role` per the Role-Based Skill Access Control Matrix in `references/roles.md` and passes them via `assigned_skills` so the target subagent loads only relevant skills Just-in-Time. [extrapolated: implements JIT skill allocation to prevent context bloat as catalog expands]
   4a. Probe native child-dispatch capability. If available, continue to Step 5. If unavailable in this child context, return schema-valid `ROUTE_REQUIRED` with top-level `task_id` and exactly one `routing_directive` containing the pointer fields, `stage`, `attempt`, and `expected_result: "handoff_pointer"`. Because no specialist has run, set `stage_trace: []`, `blocker: null`, `output_paths: []`, and `memory_pointers` to an array containing the complete pointer-dispatch object. The root runtime must invoke the named role, await its result, and resume this conductor with the result pointer. It may not perform the role's work. On resumption, validate that the returned handoff matches `wi:<task_id>`, `stage:<S>`, `attempt:<n>`, and `target_role`; otherwise return `BLOCKED` with the mismatch pointer. [provider adapter]
   5. Await the subagent's returned `verdict:PASS` or `verdict:FAIL`. IF the selected tier was `pro`: run `references/model_policy.md`'s validation procedure and set `pro_validated = true` if it completed (regardless of PASS/FAIL outcome, since `pro_validated` records that the check ran, not that it passed); a validation failure is treated as `verdict:FAIL` regardless of the payload's claimed verdict. Once the verdict is determined, persist a stage-level handoff record to `agent-memory` tagged `handoff`, `role:<name>`, `archetype:<type>` (one tag per archetype in `{archetype, secondary_archetype}` that is non-null), `wi:<task_id>`, `attempt:<n>`, `verdict:PASS`/`verdict:FAIL`, `scope:<context>`, per `references/blackboard.md`. [grounded: agent_factory_orchestrator_spec.md:L158-L166] Append `{stage: S, archetype, secondary_archetype, attempt, model_used, verdict, pro_validated}` to `stage_trace`.
   6. IF `verdict == PASS`: advance to the next stage in the Step 4 list, or to Step 6 if `S` was the last stage.
   7. IF `verdict == FAIL`: log the defect trace to `agent-memory`. [grounded: agent_factory_orchestrator_spec.md:L136]
      - IF `attempt < 2`: keep the exact model and reasoning effort used by the failed attempt. If a stronger configuration is proposed, pause and request explicit user consent before changing it. Without that consent, set `attempt = attempt + 1`, re-dispatch `S` with the defect pointer attached [grounded: agent_factory_orchestrator_spec.md:L137], and go to 5.2.
      - ELSE (this FAIL is at `attempt == 2`): set `status = "BLOCKED"`, set `blocker = {stage: S, attempts_exhausted: true, defect_trace_memory_id: <last logged id>}`, return the output object (Stop Condition 3). [grounded: agent_factory_orchestrator_spec.md:L138]
6. **Quality Gate** [grounded: agent_factory_orchestrator_spec.md:L177]
   1. For `brainstorm`, `brainstorm_quality_gate` is B4 Novelty and Coverage Gate. It requires at least 3 new Candidate records with unique IDs, complete schema fields, at least two divergence axes, forcing-method labels, source references, grounding labels, and preserved Open Questions. It rejects paraphrases, unsupported certainty, and promotion into Decisions or committed scope.
   2. For all other routes, Stage 5 Adversarial Audit remains the pre-write gate.
   3. No file write is authorized unless the route-specific final gate recorded `verdict:PASS`. The only way to reach Step 7 is via a PASS at every prior stage including that gate, since any FAIL path already returned at Stop Condition 3. Proceed to Step 7.
7. **Compile & Persist (Stage 6)** [grounded: agent_factory_orchestrator_spec.md:L114]
   1. Write the final artifact(s) to the resolved workspace path(s) from Step 2 (`target_dir` and/or `output`). IF this write fails (e.g. disk error, permission revoked since Step 2.2's check): set `status = "BLOCKED"`, set `blocker = {stage: "compile_persist", attempts_exhausted: false, defect_trace_memory_id: <internal-error id logged to agent-memory>}`, return the output object (Stop Condition 4). [extrapolated: the source defines the retry/BLOCKED mechanism only for stage verdict failures (L133-L138); a post-Stage-5 write failure is not itself a stage verdict and is not retriable, so it is treated as a second, non-retrying route to `BLOCKED`, distinguished from the circuit-breaker route by `attempts_exhausted: false`]
   2. Write a final Blackboard entry tagged `handoff` recording completion. [extrapolated: L160 defines `handoff` as "Output delivered by any subagent"; Stage 6 is performed by factory-conductor itself, not a subagent (L114), so applying `handoff` to the Conductor's own completion entry stretches the literal definition rather than restating it verbatim] IF this write fails: apply the same Stop Condition 4 handling as 7.1.
   3. Append `{stage: "compile_persist", archetype: null, secondary_archetype: null, attempt: 0, model_used: "n/a", verdict: "PASS", pro_validated: false}` to `stage_trace` (Stage 6 is performed by factory-conductor itself and carries no `archetype:*` tag). [grounded: agent_factory_orchestrator_spec.md:L114, cross-referenced against `references/pipelines.md`'s note on Stage 6's role-only tagging]
   4. Set `status = "SUCCESS"`, `output_paths` = every file path written in 7.1, `memory_pointers` = every pointer-dispatch object written in Steps 3-7.
8. **Self-Verification and Return**
   1. Assert the constructed output object validates against the Output Schema below. IF validation fails: this is an implementation defect in the conductor itself, not a new caller-facing status value; set `status = "BLOCKED"`, set `blocker = {stage: "self_verification", attempts_exhausted: false, defect_trace_memory_id: <internal-error id logged to agent-memory>}`, discard any partial `task_id`/`stage_trace`/`output_paths` from the failed construction, and return this fixed fallback object instead (Stop Condition 5) - do not attempt self-validation a second time, to keep this step bounded. [extrapolated: the source assigns Module 5 a duty to combine the modules into a runbook (L172-L177) but states no self-validation-failure procedure; reusing `BLOCKED` with `attempts_exhausted: false` avoids inventing a 4th status value while keeping the fallback deterministic and distinguishable from a circuit-breaker BLOCKED]
   2. Return the output object.

## Output Schema

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "title": "AgentFactoryConductorOutput",
  "type": "object",
  "required": ["status"],
  "properties": {
    "status": { "type": "string", "enum": ["SUCCESS", "BLOCKED", "INPUT_INVALID", "ROUTE_REQUIRED"] },
    "command": { "type": "string", "enum": ["init", "create", "skill", "review", "doc", "prompt", "brainstorm"] },
    "task_id": { "type": ["string", "null"] },
    "stage_trace": {
      "type": "array",
      "items": {
        "type": "object",
        "required": ["stage", "archetype", "secondary_archetype", "attempt", "model_used", "verdict", "pro_validated"],
        "properties": {
          "stage": { "type": "string", "enum": ["brainstorm_frame", "divergent_ideation", "brainstorm_fidelity", "brainstorm_critique", "brainstorm_quality_gate", "sanitize_ground", "model_scope", "specify_contract", "synthesize_assemble", "adversarial_audit", "compile_persist"] },
          "archetype": { "type": ["string", "null"], "enum": ["censor", "modeler", "creative", "specifier", "synthesizer", "critic", "executor", null] },
          "secondary_archetype": { "type": ["string", "null"], "enum": ["censor", "modeler", "creative", "specifier", "synthesizer", "critic", "executor", null] },
          "attempt": { "type": "integer", "minimum": 0, "maximum": 2 },
          "model_used": { "type": "string" },
          "verdict": { "type": "string", "enum": ["PASS", "FAIL"] },
          "pro_validated": { "type": "boolean" }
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
    "routing_directive": {
      "type": ["object", "null"],
      "required": ["task_id", "memory_id", "stage", "attempt", "target_role", "action_mode", "expected_result"],
      "properties": {
        "task_id": { "type": "string" },
        "memory_id": { "type": "string" },
        "stage": { "type": "string" },
        "attempt": { "type": "integer", "minimum": 0, "maximum": 2 },
        "target_role": { "type": "string" },
        "action_mode": { "type": "string" },
        "assigned_skills": { "type": "array", "items": { "type": "string" } },
        "expected_result": { "type": "string", "const": "handoff_pointer" }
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
          "target_dir": { "type": "string" }
        }
      }
    }
  },
  "allOf": [
    { "if": { "properties": { "status": { "const": "INPUT_INVALID" } } },
      "then": { "properties": { "task_id": { "const": null }, "stage_trace": { "type": "array", "maxItems": 0 } } } },
    { "if": { "properties": { "status": { "enum": ["SUCCESS", "BLOCKED"] } } },
      "then": { "required": ["task_id", "stage_trace"] } },
    { "if": { "properties": { "status": { "const": "ROUTE_REQUIRED" } } },
      "then": { "required": ["task_id", "stage_trace", "routing_directive"] } }
  ]
}
```

Grounding: `stage` enum from the 6-stage pipeline [grounded: agent_factory_orchestrator_spec.md:L96-L115]; `archetype`/`secondary_archetype` enum values from the 6 archetypes [grounded: agent_factory_orchestrator_spec.md:L35-L57], `null` for `compile_persist` entries because Stage 6 carries no `archetype:*` tag [grounded: agent_factory_orchestrator_spec.md:L114] and `secondary_archetype` itself is `[extrapolated: L63's dual-assignment outcome, surfaced as a caller-visible field so it is mechanically checkable rather than only an internal Blackboard tag]`; `attempt` range 0-2 from "Maximum retries per stage: 2" [grounded: agent_factory_orchestrator_spec.md:L134]; `verdict` enum from L165; `pro_validated` is `[extrapolated: makes the DoD's tag-validation requirement checkable from the output object alone; the source mandates the validation act (L85-L88) but defines no reporting field for it]`; `status: BLOCKED`/`blocker` from L138, extended with `attempts_exhausted: false` for the non-retrying write-failure and self-verification-failure routes added in Execution Algorithm Steps 7.1/7.2/8.1 `[extrapolated: source only defines the circuit-breaker route to BLOCKED; the write-failure and self-verification routes are this skill's own non-inventive fallback, reusing the existing enum value instead of adding a 4th]`; `memory_pointers` item shape from the pointer dispatch example L147-L155. `status: SUCCESS` names the positive terminal outcome of Stage 6 (Compile & Persist, L114) opposite of BLOCKED; no literal source string names it. `status: INPUT_INVALID` is `[extrapolated: Module 5 mandates deterministic Intent Parsing (L174) and Workspace Resolution (L175) rules; a rule is not testable unless malformed input has a defined, reachable halt outcome; no literal source status name exists for this case]`. The `allOf` conditional keeps `task_id`/`stage_trace` unrequired (and, for `INPUT_INVALID`, fixed to `null`/empty) when the algorithm halts before Task Initialization (Steps 1.3, 2.3), so an `INPUT_INVALID` return is always schema-valid rather than failing its own Output Schema. `[extrapolated: mechanical fix ensuring the schema matches what Steps 1.3/2.3 actually produce]` Reachability: `INPUT_INVALID` from Execution Algorithm Steps 1.3 and 2.3; `BLOCKED` from Step 5.7's else-branch (circuit breaker, `attempts_exhausted: true`) and from Steps 7.1/7.2/8.1's failure branches (non-retrying, `attempts_exhausted: false`); `SUCCESS` from Step 7.4. No other status values exist.

## Edge Cases & Failure Modes

1. Unrecognized `/factory` or `/doc` verb or malformed flag syntax: Step 1.3 halts with `status = "INPUT_INVALID"` before any dispatch occurs; no partial `stage_trace` is produced.
2. Missing or unreadable `source`/`reqs`/`target_path`, or unwritable `target_dir`/`output` parent: Step 2.3 halts with `status = "INPUT_INVALID"` before Task Initialization; no `task_id` is minted.
3. A child conductor lacks native subagent tools: return schema-valid `ROUTE_REQUIRED` with top-level `task_id`, one valid `routing_directive`, empty `stage_trace`, `blocker: null`, no output paths, and an array containing the complete pointer-dispatch object in `memory_pointers`. This is nonterminal. The root must route only the pointer and result handoff; a root-written specialist answer is a policy violation.
4. A `pro`-tier subagent response fails tag cardinality, ordering, closure, or JSON-parse validation (per `references/model_policy.md`): treated as `verdict:FAIL` for that attempt regardless of any verdict claimed inside a malformed payload, and routed through the retry/circuit-breaker logic in Step 5.7.
5. A verification failure does not permit model or reasoning escalation. The next attempt uses the same configuration unless the user has explicitly approved a named increase. [project governance rule]
6. A stage fails 3 consecutive attempts (`attempt:0`, `attempt:1`, `attempt:2` all FAIL): circuit breaker trips, `status = "BLOCKED"`, pipeline pauses and reports the exact blocker. [grounded: agent_factory_orchestrator_spec.md:L133-L138] No further stage runs and no file is written, since Step 5.7's else-branch returns immediately (Stop Condition 3) instead of proceeding to Step 6/7. [extrapolated: composes the L138 "pause pipeline" instruction with this skill's own Execution Algorithm control flow, which the source does not itself spell out at instruction-level]
7. A subagent cannot be classified into a single unambiguous archetype: assign primary and secondary archetypes per `references/archetypes.md`'s classification heuristic, per the source's stated outcome. [grounded: agent_factory_orchestrator_spec.md:L63] Tag the handoff with both `archetype:<type>` tags rather than halting. [extrapolated: L63 states the dual-assignment outcome but not how it propagates into Blackboard tagging; tagging both is the minimal rule consistent with "primary and secondary" naming]
8. `archetype:executor` is required but no exemplar subagent is registered (the source names no exemplar for this archetype, unlike the other 5). [grounded: agent_factory_orchestrator_spec.md:L55-L57] Dispatch by `target_role: "archetype:executor"` literal, per `references/archetypes.md`; do not fabricate an exemplar name. [extrapolated: the source's silence on an exemplar is grounded, but the operational instruction to dispatch by the literal archetype-tag string is this skill's own non-inventive fallback, not a stated source rule]
9. The constructed output object fails self-validation against the Output Schema (Step 8.1): this is an implementation defect in the conductor itself, not a new status value; return the fixed `status = "BLOCKED"` fallback object defined in Step 8.1 (`blocker.stage = "self_verification"`, `attempts_exhausted: false`) instead of a non-conforming object, without a second self-validation attempt.
10. Stage 5 passed but the Step 7.1 file write or Step 7.2 final Blackboard write fails (e.g. a disk or permissions error after Step 2.2's earlier writability check): return `status = "BLOCKED"` with `blocker.stage = "compile_persist"`, `attempts_exhausted: false`, per Step 7.1/7.2. This is not retried, since the circuit breaker's retry mechanism (L133-L138) applies only to stage verdict failures, not to the terminal write step.
11. A brainstorm handoff contains fewer than 3 new Candidates, duplicate IDs, paraphrases, missing schema fields, only one divergence axis, or a risky idea presented as grounded: return `verdict:FAIL`, preserve the defect trace, and retry the same brainstorm stage without switching to a convergence route.

## Definition of Done (DoD)

- [ ] Every returned `status` value is one of `SUCCESS`, `BLOCKED`, `INPUT_INVALID`, `ROUTE_REQUIRED`, each traceable to exactly one named Execution Algorithm step.
- [ ] `stage_trace` contains one entry per (stage, attempt) dispatch, plus exactly one `compile_persist` entry on a `SUCCESS` return; each entry has `attempt` in `[0, 2]` and exactly one of `verdict: PASS`/`FAIL`.
- [ ] No stage was dispatched more than 3 times (attempt:0, attempt:1, attempt:2).
- [ ] No model tier or reasoning effort was increased without explicit user consent naming the task and stage.
- [ ] `status: BLOCKED` is returned if and only if `blocker` is non-null; `blocker.attempts_exhausted == true` marks the circuit-breaker route (some stage's `attempt:2` recorded `verdict:FAIL`), `blocker.attempts_exhausted == false` marks the non-retrying write-failure or self-verification-failure route.
- [ ] `status: SUCCESS` is returned if and only if `stage_trace`'s last entry is `{stage: "compile_persist", verdict: "PASS"}` and `output_paths` is non-empty.
- [ ] `status: INPUT_INVALID` is returned if and only if Step 1.3 or Step 2.3 halted before Task Initialization; in that case `task_id` is `null` and `stage_trace` is empty, matching the Output Schema's conditional requirement.
- [ ] Every `stage_trace` entry for a stage dispatched at `pro` tier has `pro_validated: true`.
- [ ] No file was written to `target_dir`/`output` unless the route-specific final gate recorded `verdict:PASS`: Stage 5 for standard routes or B4 `brainstorm_quality_gate` for brainstorm.
- [ ] Every `ROUTE_REQUIRED` result contains top-level `task_id`, one valid pointer-only `routing_directive`, an empty `stage_trace`, `blocker: null`, and an array containing the complete pointer-dispatch object in `memory_pointers`; the conductor resumes only after the root returns a matching handoff pointer.
- [ ] On a successful `brainstorm` run, the final artifact contains at least 3 unique Candidate records with complete schema fields, at least two divergence axes, explicit forcing methods, source references, grounding labels, and status `proposed`.
- [ ] On a successful `brainstorm` run, no Candidate is promoted into Decisions or committed scope, and Open Questions plus unverified claims are preserved.

## Candidates

- `candidate_action_mode_enum`: Formalize a full `action_mode` enum per archetype/command pairing once the source or a maintainer confirms values beyond the single literal example `DECOMPOSE_DOMAIN`, replacing the illustrative `[extrapolated]` values in `references/blackboard.md`'s few-shot examples.
- `candidate_profile_mode_semantics`: Define the behavioral difference between `--profile core` vs `full` (init) and `--mode fidelity` vs `executability` vs `all` plus `--fix` (review) beyond their enum labels, once the source or a maintainer specifies it.
- `candidate_partial_pipeline_routes`: If confirmed that some command routes should run a narrower stage subset instead of the full 6-stage pipeline, add per-command stage-subset rules to `references/pipelines.md`'s command-route table.

## Open questions

1. `--model pro|fast` (L83) vocabulary does not map cleanly onto the four internal tier names `flash`/`pro`/`inherit`/`flash_lite` used by the Model Selection Matrix (L75-L80); the source never reconciles this. This skill treats the flag as an opaque override rather than inventing a name-to-name mapping (see Decisions); a maintainer ruling would let a mapping be encoded with confidence instead.
2. Whether any non-brainstorm command route is intended to enter the 6-stage DAG below Stage 1, or skip a stage entirely (e.g. `/factory review` running only Stage 5), is not stated in the source beyond `/factory create`'s explicit "Full 6-stage synthesis" (L121). Standard routes currently use the full pipeline; brainstorm is the explicit divergence-route exception.
3. No default is stated for `/factory init`'s `--profile` flag (L118); the Input Contract leaves it optional with no default rather than inventing one.
4. `--profile <core|full>` and `--mode <fidelity|executability|all>`/`--fix` name enum values with no stated behavioral definition beyond the labels themselves (L118, L124); behavior for each value is not specified in the source.
5. The source's own worked pointer-dispatch example (L147-L155) and tagging schema (L158-L166) provide no ID-generation rule for `task_id`/`memory_id` beyond one literal shape each; sequencing/uniqueness is left to the `agent-memory` MCP implementation.
6. `inherit` (used for `modeler`/`specifier`/`synthesizer` tier rows, L76-L78) is resolved in `references/model_policy.md` as "the invoking context's own model tier" by the literal dictionary sense of the word; the source does not itself define this term.
7. Step 5.5's "Await the subagent's returned verdict" defines no timeout or hang-detection behavior; the source is silent on this and this skill does not invent one, since a fabricated timeout duration or retry-vs-abort rule would not be grounded and would affect the circuit breaker's attempt counting. A maintainer ruling is needed before an autonomous, unattended run can be guaranteed to terminate if a dispatched subagent never responds.
