# Dynamic DAG Pipeline Assembly

Reference for `agent-factory` (`factory-conductor`). Loaded by SKILL.md at Execution Algorithm Step 4 (Pipeline Assembly) and Step 5 (Stage Execution Loop).

## Translation Mandate

The orchestrator translates commands or user intents into an executable Directed Acyclic Graph (DAG) of subagent handoffs.

## Universal Pipeline Pattern

Every command route follows the same 6-stage lifecycle:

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

Stage 6 is performed by `factory-conductor` itself, not an archetype-classified subagent, and is therefore tagged on the Blackboard with `role:factory-conductor` and no `archetype:<type>` tag.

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

All standard command routes execute the universal 6-stage pipeline. The
`brainstorm` route executes the dedicated divergence pipeline above.

## Supported Core Command Routes

Syntax mirrors `.claude/commands/factory.md`'s and `.claude/commands/doc.md`'s "Supported forms" sections.

### Factory Commands (`/factory`) — Subagents and Skills

| Command | Syntax | Description |
| --- | --- | --- |
| init | `/factory init <target_dir> [--profile core\|full]` | Scaffolds this pack's agent suite into a target project. |
| create | `/factory create <name> --source <path> [--target-dir <path>]` | Full 6-stage synthesis of a new subagent from raw source material, written to `.claude/agents/<name>.md` under the resolved target. |
| skill | `/factory skill <name> --target <agent> --source <path> [--target-dir <path>]` | Extracts and attaches a deterministic skill (`SKILL.md` + `references/`) to an existing agent. |
| prompt | `/factory prompt <name> --reqs <path> [--output <path>]` | Synthesizes a zero-drift production prompt from requirements. |
| review | `/factory review <target_path> [--mode fidelity\|executability\|all] [--fix]` | Runs targeted verification, or (with `--fix`) in-place refactoring, on an existing agent, skill, or prompt. |

### Documentation Commands (`/doc`) — Specifications and Ideation

| Command | Syntax | Description |
| --- | --- | --- |
| doc | `/doc <type> <subject> [--source <path>] [--output <path>]` | Generates `prd`, `tz` (Technical Specification), `adr`, or `task` documentation. |
| brainstorm | `/doc brainstorm <topic> [--source <path>] [--output <path>] [--method <forcing-method>]` | Runs the dedicated divergence route with forcing methods, Candidate schema validation, and novelty coverage checks. |
| review | `/doc review <target_path> [--mode fidelity\|executability\|all] [--fix]` | Runs targeted verification, or (with `--fix`) in-place refactoring, on formal documentation or specs. |

`review` exists under both `/factory` and `/doc`: both entry points dispatch the same
underlying `command: "review"` execution path in `SKILL.md`, differing only in what
kind of `target_path` is passed, not in any schema field.

## Circuit Breaker and Retry Protocol

- Maximum retries per stage: 2 (`attempt:0`, `attempt:1`, `attempt:2`).
- On `verdict:FAIL`:
  1. Conductor logs the defect trace to `agent-memory`.
  2. Dispatches the task back to the target archetype with `attempt:<n+1>` and a defect pointer attached.
  3. If 2 retries fail, trip the circuit breaker: set `status = "BLOCKED"`, pause the pipeline, and report the exact blocker to the user.

### Deterministic State Machine

```
attempt = 0
LOOP:
  dispatch stage S at attempt:<attempt>, model per model_policy.md
  await verdict
  IF verdict == PASS:
      EXIT LOOP, advance to next stage (or Stage 6 if S was Stage 5)
  IF verdict == FAIL:
      log defect trace to agent-memory
      IF attempt < 2:
          attempt = attempt + 1
          re-dispatch S with defect pointer attached
          CONTINUE LOOP
      ELSE:  -- this FAIL occurred at attempt == 2
          status = BLOCKED
          pause pipeline
          report exact blocker (stage, task_id, defect trace memory_id) to the user
          HALT (no further stages execute)
```

This state machine terminates in at most 3 dispatch attempts per stage (attempt:0, attempt:1, attempt:2) and either exits forward on PASS or halts the whole pipeline on the third FAIL; no unbounded loop is possible.

## Cross-References

- Model and reasoning-tag requirement per stage/attempt: `model_policy.md`.
- Archetype-to-subagent classification used to pick `target_role`: `archetypes.md`.
- Blackboard tags applied to each dispatch and handoff: `blackboard.md`.
- Master execution loop that drives this state machine per command: `SKILL.md` Execution Algorithm.
