# Dynamic DAG Pipeline Assembly

Reference for `agent-factory` (`factory-conductor`). Loaded by SKILL.md at Execution Algorithm Step 4 (Pipeline Assembly) and Step 5 (Stage Execution Loop).

## Translation Mandate

The orchestrator translates commands or user intents into an executable Directed Acyclic Graph (DAG) of subagent handoffs. [grounded: sources/factory_conductor_skill_spec_prompt.md:L94]

## Universal Pipeline Pattern

Every robust analytical or synthesis task follows the 6-stage lifecycle: [grounded: sources/factory_conductor_skill_spec_prompt.md:L96-L97]

```text
Stage 1: Sanitize & Ground       (archetype:censor)
             |
             v
Stage 2: Model & Scope           (archetype:modeler)
             |
             v
Stage 3: Specify & Contract      (archetype:specifier)
             |
             v
Stage 4: Synthesize & Assemble   (archetype:synthesizer)
             |
             v
Stage 5: Adversarial Audit (DoD) (archetype:critic)
             |
             v
Stage 6: Compile & Persist       (factory-conductor)
```

[grounded: sources/factory_conductor_skill_spec_prompt.md:L98-L115]

Note: Stage 6 is annotated `(factory-conductor)`, the conductor's own literal role, not an `archetype:*` tag like Stages 1-5. [grounded: sources/factory_conductor_skill_spec_prompt.md:L114] Stage 6 is therefore tagged on the Blackboard with `role:factory-conductor` and no `archetype:<type>` tag. [extrapolated: direct reading of the asymmetry between L99/102/105/108/111 (archetype-tagged) and L114 (role-named, not archetype-tagged)]

## Brainstorm Divergence Route

The `brainstorm` command is a route-specific exception to the universal
pipeline. It MUST use the dedicated divergence contract in
`references/brainstorming.md`:

```text
B0 Frame and Preserve        (factory-conductor, deterministic)
             |
             v
B1 Divergent Ideation        (archetype:creative, creative-lead)
             |
             v
B2 Fidelity Labeling         (archetype:censor, fidelity-skeptic)
             |
             v
B3 Feasibility Critique      (archetype:critic, executability-critic)
             |
             v
B4 Novelty and Coverage Gate (factory-conductor, deterministic)
             |
             v
B5 Compile and Persist       (factory-conductor)
```

The conductor MUST NOT dispatch `contract-specifier` or `workflow-designer` in
this route unless the user explicitly requests a second technicalization pass.
B4 is the mandatory pre-write quality gate for this route. The universal Stage
5 gate remains mandatory for all non-brainstorm routes.

### Command-Route Coverage Rule

The universal pattern applies to standard analytical and synthesis routes. The
`brainstorm` command is explicitly routed through the dedicated divergence
pipeline above so that ideation is not collapsed into specification. All other
routes retain the universal six-stage lifecycle.

## Supported Core Command Routes

[grounded: sources/factory_conductor_skill_spec_prompt.md:L118-L131]

| Category | Command | Syntax | Description |
| --- | --- | --- | --- |
| Factory | init | `/factory init <target_dir> [--profile <core\|full>]` | Scaffolds external projects with tailored agent suites. |
| Factory | create | `/factory create <name> --source <path> [--target-dir <path>]` | Full 6-stage synthesis from raw materials to `.agents/agents/<name>/`. |
| Factory | skill | `/factory skill <name> --target <agent> --source <path> [--target-dir <path>]` | Extracts and attaches a deterministic skill to an existing agent. |
| Factory | prompt | `/factory prompt <name> --reqs <path> [--output <path>]` | Synthesizes zero-drift production prompts from ambiguous or complex requirements. |
| Factory | review | `/factory review <target_path> [--mode fidelity\|executability\|all] [--fix]` | Runs targeted verification or in-place refactoring on external agents, skills, or prompts. |
| Factory | spike | `/factory spike <name> --goal <str> [--target-dir <path>]` | Rapid unconstrained exploratory prototyping in isolated scratchpad before formalization. |
| Doc | doc | `/doc <type> <subject> [--source <path>] [--output <path>] [--fast-path]` | Generates `prd`, `tz` (Technical Specification), `adr`, or `task` documentation. |
| Doc | brainstorm | `/doc brainstorm <topic> [--source <path>] [--output <path>] [--method <forcing-method>]` | Runs the dedicated divergence route with forcing methods, Candidate schema validation, and novelty coverage checks. |
| Doc | review | `/doc review <target_path> [--mode fidelity\|executability\|all] [--fix]` | Runs targeted verification or audit on formal documentation and specifications. |

`--profile <core|full>` (init) and `--mode <fidelity|executability|all>` / `--fix` (review) name their enum values in the source with no stated behavioral definition beyond the enum labels themselves. [grounded: sources/factory_conductor_skill_spec_prompt.md:L118,L124]

### Fast-Path Pipeline Pattern (`--fast-path`)

When `--fast-path` is passed for bounded, tactical changes:
- Stages 1-3 (Sanitize & Ground, Model & Scope, Specify & Contract) are bypassed and stamped as `status: "SKIPPED"` in `stage_trace`.
- Execution dispatches directly to Stage 4: Synthesize & Assemble (`archetype:synthesizer`).
- Stage 5: Adversarial Audit (`archetype:critic`) is MANDATORY and NEVER skipped.
- Stage 6: Compile & Persist executes upon Stage 5 `verdict:PASS`.

### Stage 4 Micro-Subagent Delegation

During Stage 4, the synthesizer role (`workflow-designer`) may spawn transient on-the-fly micro-subagents (`worker:search`, `worker:draft`, `worker:linter-fixer`) within its active turn. Micro-workers return structured text chunks to the synthesizer, which verifies and consolidates them before emitting the single Stage 4 handoff pointer to `agent-memory`.

## Circuit Breaker and Retry Protocol

[grounded: sources/factory_conductor_skill_spec_prompt.md:L133-L138]

- Maximum retries per stage: 2 (`attempt:0`, `attempt:1`, `attempt:2`). [grounded: sources/factory_conductor_skill_spec_prompt.md:L134]
- On `verdict:FAIL`: [grounded: sources/factory_conductor_skill_spec_prompt.md:L135]
  1. Conductor logs defect trace to `agent-memory`. [grounded: sources/factory_conductor_skill_spec_prompt.md:L136]
  2. Dispatches task back to target archetype with `attempt:<n+1>` and defect pointer. [grounded: sources/factory_conductor_skill_spec_prompt.md:L137]
  3. If 2 retries fail, trip circuit breaker: set status to `BLOCKED`, pause pipeline, and report exact blocker to user gateway. [grounded: sources/factory_conductor_skill_spec_prompt.md:L138]

### Deterministic State Machine

```
attempt = 0
LOOP:
  dispatch stage S at attempt:<attempt>, model tier per model_policy.md
  await verdict
  IF verdict == PASS:
      EXIT LOOP, advance to next stage (or Stage 6 if S was Stage 5)
  IF verdict == FAIL:
      log defect trace to agent-memory                         [grounded: L136]
      IF attempt < 2:
          attempt = attempt + 1
          re-dispatch S with defect pointer attached            [grounded: L137]
          CONTINUE LOOP
      ELSE:  -- this FAIL occurred at attempt == 2
          status = BLOCKED                                      [grounded: L138]
          pause pipeline
          report exact blocker (stage, task_id, defect trace memory_id)
              to the user gateway                                [grounded: L138]
          HALT (no further stages execute)
```

This state machine terminates in at most 3 dispatch attempts per stage (attempt:0, attempt:1, attempt:2) and either exits forward on PASS or halts the whole pipeline on the third FAIL - no unbounded loop is possible.

## Cross-References

- Concrete Factory team roles and operational modes: `roles.md`.
- Model tier and reasoning-tag requirement per stage/attempt: `model_policy.md`.
- Archetype-to-subagent classification used to pick `target_role`: `archetypes.md`.
- Blackboard tags applied to each dispatch and handoff: `blackboard.md`.
- Master execution loop that drives this state machine per command: `SKILL.md` Execution Algorithm.
