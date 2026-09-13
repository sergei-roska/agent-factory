# Specification: Agent Factory Orchestrator Pattern (agent-factory)

## 1. Domain Problem & Scope

### 1.1. Context & Architectural Failure Modes
Autonomous agent construction, skill synthesis, and multi-agent artifact compilation often suffer from critical architectural breakdowns when handled ad-hoc:
1. **Context Window Saturation**: Passing raw files, source dumps, and large prompt templates across subagent prompt boundaries causes token exhaustion and attention degradation.
2. **Ungrounded Hallucinations**: Synthesizing agent prompts or schemas without formal grounding against reference materials produces decorative fluff and unexecutable instructions.
3. **Missing Quality Gates**: Persisting unverified skills and prompts to disk without adversarial audits leads to broken workflows, missing error branches, and runtime failures.
4. **Cascading Failure Loops**: Failing pipeline steps retry indefinitely without circuit breaking or backoff bounds, stalling execution and consuming compute budgets.
5. **Rigid Hardcoded Workflows**: Static agent topologies cannot adapt model tiers, reasoning depths, or pipeline topologies based on task complexity or role archetypes.

### 1.2. Scope & Behavioral Boundaries
The `agent-factory` pattern formalizes the master orchestration engine (`factory-conductor`) for synthesizing autonomous agents, executable skills, system prompts, product specifications, and structured technical brainstorming:
- Enforces a decoupled Semantic Agent-to-Agent (A2A) Blackboard Protocol over MCP `agent-memory`.
- Implements pointer-based dispatches (`task_id`, `memory_id`), ensuring zero raw file context passing.
- Dynamically classifies subagents into 6 cognitive archetypes (`censor`, `modeler`, `specifier`, `synthesizer`, `critic`, `conductor`).
- Allocates model tiers (`flash`, `pro`, `inherit`, `flash_lite`) and reasoning depth policies deterministically.
- Drives a universal 6-stage DAG pipeline (`Sanitize & Ground` -> `Model & Scope` -> `Specify & Contract` -> `Synthesize & Assemble` -> `Adversarial Audit` -> `Compile & Persist`).
- Enforces a deterministic 2-retry circuit breaker per stage.
- Mandates Stage 5 Adversarial Audit as a non-bypassable pre-write quality gate before writing artifacts to disk.

---

## 2. Triggering Conditions & Classification

### 2.1. Positive Triggers
- Invocation of raw CLI commands starting with `/factory` or `/doc` across the supported routes:
  - `/factory init <target_dir> [--profile <core|full>]`
  - `/factory create <name> --source <path> [--target-dir <path>]`
  - `/factory skill <name> --target <agent> --source <path> [--target-dir <path>]`
  - `/factory prompt <name> --reqs <path> [--output <path>]`
  - `/factory review <target_path> [--mode <fidelity|executability|all>] [--fix]`
  - `/doc <type> <subject> [--source <path>] [--output <path>]`
  - `/doc brainstorm <topic> [--source <path>] [--output <path>]`
  - `/doc review <target_path> [--mode <fidelity|executability|all>] [--fix]`
- Requests to synthesize new agents, attach skills, audit existing agents/prompts, generate documentation (`prd`, `tz`, `adr`, `task`), or conduct structured multi-perspective brainstorming.
- Cognitive archetype classification and model tier assignment requests.

### 2.2. Negative Triggers
- Single, already-scoped specialist tasks where the caller directly designates a subagent without requiring DAG assembly or blackboard orchestration.
- Direct filesystem operations or shell commands requested outside the `/factory` and `/doc` grammar with no synthesis or audit intent.

### 2.3. Workspace Initialization & Pack Deployment (`/factory init`)
When `/factory init <target_dir> [--profile <core|full>]` is invoked:
1. **Profile Scope**:
   - `core` (default): Deploys foundational runtime directory structure (`.agents/`), 6 core subagent definitions (`.agents/agents/`), operational integrity rule (`.agents/rules/operational_integrity.md`), SQLite database initialization (`.agents/data/memory.db`), `agent-memory` plugin configuration (`.agents/plugins/agent-memory/`), and foundational skills (`agent-memory`, `agent-factory`, `serial-item-processor`). Registers Role-Based Skill Matrix in Blackboard.
   - `full`: Deploys all items from `core` profile plus the entire catalog of 20 precompiled architectural skills in `.agents/skills/` and indexes them in Blackboard under `catalog:skill`.
2. **Conflict Resolution & Collision Handling**:
   - **Non-Destructive Merge**: If target directory already contains `.agents/`, existing custom subagent files and custom skills are preserved.
   - **Collision Backup**: If a foundational agent or skill file collides with an existing file, a timestamped backup (`<file>.bak.<timestamp>`) is created before the file is updated.
   - **Database Non-Destruction**: If `.agents/data/memory.db` already exists, existing task history and memories are retained; catalog entries are registered or updated idempotently.

---

## 3. Invariants & Non-Negotiable Rules

1. **POINTER_BASED_DISPATCH_MANDATE = TRUE**: All inter-agent data exchange must flow exclusively through MCP `agent-memory` using lightweight pointer payloads (`task_id`, `memory_id`, `caller_role`, `target_role`, `action_mode`, `target_dir`). Serialized file dumps in prompt contexts are strictly prohibited.
2. **MANDATORY_PRE_WRITE_QUALITY_GATE = TRUE**: Stage 5 (Adversarial Audit, `archetype:critic`) is a mandatory quality gate. Writing artifacts to disk in Stage 6 is strictly forbidden unless Stage 5 records `verdict:PASS`.
3. **DETERMINISTIC_RETRY_BOUNDS = TRUE**: Each pipeline stage allows a maximum of 2 retries (expressed as `attempt:0`, `attempt:1`, `attempt:2`). If `attempt:2` fails, the circuit breaker trips, sets status to `BLOCKED`, pauses the pipeline, and reports the blocker.
4. **FAIL_OVER_MODEL_ESCALATION = TRUE**: Dispatches failing on `flash` must automatically escalate to `pro` for retry attempts. Dispatches at `pro` remain at `pro`.
5. **PRO_TIER_STRUCTURAL_ENVELOPE = TRUE**: Any dispatch executed at `pro` tier must structure output with `<scratchpad>`, `<decision_log>`, and `<handoff_payload>` envelopes.
6. **STRICT_ASCII_ENCODING = TRUE**: All authored repository files, schemas, prompts, and code artifacts must strictly use 7-bit ASCII English with standard keyboard punctuation.

---

## 4. Rigid Data Contracts & Schemas

### 4.1. Input Contract Schema (`AgentFactoryConductorInput`)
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

### 4.2. Pointer Dispatch Schema (`PointerDispatch`)
```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "PointerDispatch",
  "type": "object",
  "required": ["task_id", "memory_id", "caller_role", "target_role", "action_mode", "target_dir"],
  "properties": {
    "task_id": { "type": "string", "pattern": "^FACT-[0-9]{4}-[0-9]{3,}$" },
    "memory_id": { "type": "string" },
    "caller_role": { "type": "string", "default": "factory-conductor" },
    "target_role": { "type": "string" },
    "action_mode": { "type": "string" },
    "target_dir": { "type": "string" },
    "assigned_skills": {
      "type": "array",
      "items": { "type": "string" },
      "description": "Optional JIT skill identifiers assigned to target subagent for this specific stage execution"
    }
  },
  "additionalProperties": false
}
```

### 4.3. Output Contract Schema (`AgentFactoryConductorOutput`)
```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "title": "AgentFactoryConductorOutput",
  "type": "object",
  "required": ["status"],
  "properties": {
    "status": { "type": "string", "enum": ["SUCCESS", "BLOCKED", "INPUT_INVALID"] },
    "command": { "type": "string", "enum": ["init", "create", "skill", "review", "doc", "prompt", "brainstorm"] },
    "task_id": { "type": ["string", "null"] },
    "stage_trace": {
      "type": "array",
      "items": {
        "type": "object",
        "required": ["stage", "archetype", "secondary_archetype", "attempt", "model_used", "verdict", "pro_validated"],
        "properties": {
          "stage": { "type": "string", "enum": ["sanitize_ground", "model_scope", "specify_contract", "synthesize_assemble", "adversarial_audit", "compile_persist"] },
          "archetype": { "type": ["string", "null"], "enum": ["censor", "modeler", "specifier", "synthesizer", "critic", "executor", null] },
          "secondary_archetype": { "type": ["string", "null"], "enum": ["censor", "modeler", "specifier", "synthesizer", "critic", "executor", null] },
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
    "output_paths": { "type": "array", "items": { "type": "string" } },
    "memory_pointers": { "type": "array", "items": { "type": "object" } }
  }
}
```

### 4.4. Role-Based Skill Access Control Matrix & JIT Allocation Protocol

To prevent prompt saturation, context budget exhaustion, and conflicting tool instructions, subagents are strictly prohibited from ingesting the entire skill catalog. Each subagent role is restricted to its authorized skill partition:

| Subagent Role | Primary Archetype | Authorized Skills Partition |
|:---|:---|:---|
| `factory-conductor` | `archetype:conductor` | `agent-factory`, `agent-memory`, `serial-item-processor`, `supervisor-tree`, `rate-limiter-throttler`, `circuit-breaker`, `dead-letter-queue`, `fork-join` |
| `fidelity-skeptic` | `archetype:censor` | `agent-memory`, `design-by-contract` |
| `domain-architect` | `archetype:modeler` | `agent-memory`, `divide-and-conquer`, `actor-model`, `finite-state-machine`, `raft-quorum-consensus`, `fork-join` |
| `contract-specifier` | `archetype:specifier` | `agent-memory`, `design-by-contract`, `finite-state-machine`, `pipes-and-filters`, `actor-model` |
| `workflow-designer` | `archetype:synthesizer` | `agent-memory`, `two-phase-commit`, `saga-transaction-manager`, `copy-on-write`, `idempotency-key-filter`, `event-sourcing`, `lru-context-pruner` |
| `executability-critic` | `archetype:critic` | `agent-memory`, `design-by-contract`, `dead-letter-queue`, `circuit-breaker` |

#### JIT Skill Allocation Rules:
1. **Conductor Assignment**: During Step 5 of the execution algorithm, `factory-conductor` populates the optional `assigned_skills` field in `PointerDispatch` with 1-2 authorized skills required for that specific stage.
2. **Subagent Scoping**: The target subagent reads only the `assigned_skills` files (or their Blackboard node summaries) into its working context.
3. **No Global Directory Scans**: Subagents are strictly prohibited from scanning or loading `.agents/skills/` globally.
4. **Context Teardown**: Upon emitting its stage handoff to Blackboard, the subagent clears working state; skill instructions do not leak into downstream stages.

---

## 5. Formal State Machine & DAG Lifecycle

```text
 Stage 1: Sanitize & Ground       (archetype:censor, model:flash)
              |
              v
 Stage 2: Model & Scope           (archetype:modeler, model:pro)
              |
              v
 Stage 3: Specify & Contract      (archetype:specifier, model:pro)
              |
              v
 Stage 4: Synthesize & Assemble   (archetype:synthesizer, model:pro)
              |
              v
 Stage 5: Adversarial Audit (DoD) (archetype:critic, model:pro) [MANDATORY GATE]
              |
              v (verdict == PASS)
 Stage 6: Compile & Persist       (role:factory-conductor, model:inherit)
```

### 5.1. Stage Transition & Circuit Breaker Logic
```text
attempt = 0
STAGE_LOOP:
  dispatch stage S with attempt:attempt
  await verdict
  IF verdict == PASS:
      advance to stage S+1
  ELSE IF verdict == FAIL:
      record defect trace to agent-memory
      IF attempt < 2:
          attempt = attempt + 1
          escalate model tier if flash -> pro
          re-dispatch stage S with defect pointer attached
          CONTINUE STAGE_LOOP
      ELSE:
          status = BLOCKED
          blocker = {stage: S, attempts_exhausted: true}
          pause pipeline and report blocker to gateway
          HALT
```

---

## 6. Deterministic Step-by-Step Execution Algorithm

### Step 1: Intent Parsing
1. Tokenize the `/factory <verb> ...` or `/doc <verb> ...` command line into command, positional arguments, and flags.
2. Validate the command parameters against `AgentFactoryConductorInput`.
3. IF invalid, halt immediately with `status: "INPUT_INVALID"`.

### Step 2: Workspace Resolution
1. Resolve target and source paths to absolute filesystem paths.
2. Verify all read paths exist and are accessible.
3. Verify parent directories for all write paths exist and are writable.
4. IF path checks fail, halt with `status: "INPUT_INVALID"`.

### Step 3: Task Initialization
1. Generate unique work item ID: `FACT-<year>-<seq>`.
2. Register root task entry in `agent-memory` tagged `["work-item", "wi:<task_id>"]`.
3. Initialize empty execution trace: `stage_trace = []`.

### Step 4: Pipeline Assembly
1. Select the 6-stage universal DAG pipeline:
   - Stage 1: Sanitize & Ground (`archetype:censor`)
   - Stage 2: Model & Scope (`archetype:modeler`)
   - Stage 3: Specify & Contract (`archetype:specifier`)
   - Stage 4: Synthesize & Assemble (`archetype:synthesizer`)
   - Stage 5: Adversarial Audit (`archetype:critic`)
   - Stage 6: Compile & Persist (`factory-conductor`)

### Step 5: Stage Execution Loop (Stages 1 through 5)
1. For each stage S:
   - Resolve specialist subagent and allocate model tier.
   - Resolve authorized skills for target role per Section 4.4 and populate `assigned_skills` in `PointerDispatch`.
   - Dispatch pointer record to `agent-memory`.
   - Target subagent loads only `assigned_skills` into working context.
   - Await returned verdict (`PASS` or `FAIL`).
   - IF pro-tier, validate structural envelopes (`<scratchpad>`, `<decision_log>`, `<handoff_payload>`).
   - IF PASS, append record to `stage_trace` and advance to next stage.
   - IF FAIL, handle retry or trip circuit breaker after 2 retries.

### Step 6: Pre-Write Quality Gate
1. Inspect `stage_trace` for Stage 5.
2. Confirm `verdict == PASS` for Stage 5.
3. If Stage 5 did not pass, disk write is strictly prohibited.

### Step 7: Compile & Persist (Stage 6)
1. Conductor writes validated artifacts (`SKILL.md`, `evals.json`, `AGENT.md`, docs) to disk.
2. Verify written files conform to 7-bit ASCII English.
3. Write completion handoff record to `agent-memory`.
4. Set `status = "SUCCESS"`.

### Step 8: Self-Verification & Return
1. Assert output structure matches `AgentFactoryConductorOutput`.
2. Return complete execution trace and output paths to caller.

---

## 7. Concrete Telemetry, Tags, and Defect Codes

### 7.1. Blackboard Tag Taxonomy
- `work-item`: Root work item marker.
- `handoff`: Subagent stage completion marker.
- `role:<role_name>`: Executing subagent role.
- `archetype:<archetype_name>`: Cognitive archetype (`censor`, `modeler`, `specifier`, `synthesizer`, `critic`, `conductor`).
- `wi:<task_id>`: Work item identifier linking all stage records.
- `attempt:<n>`: Attempt index (0, 1, 2).
- `verdict:PASS`: Passing quality check.
- `verdict:FAIL`: Defect detected.
- `catalog:skill`: Skill catalog index entry.
- `skill:<skill_name>`: Specific architectural skill identifier.

### 7.2. Defect Codes
- `INPUT_INVALID`: Command syntax or parameter validation failed.
- `PRECONDITION_PATH_UNAVAILABLE`: Target directory or source file inaccessible.
- `PRO_ENVELOPE_VALIDATION_FAILED`: Subagent omitted required pro-tier XML tags.
- `CIRCUIT_BREAKER_TRIPPED`: Maximum 2 retries exhausted on a single stage.
- `DISK_WRITE_FAILED`: I/O error while persisting compiled files.
- `ASCII_ENCODING_VIOLATION`: Artifact contains non-ASCII characters or prohibited typography.

---

## 8. Cognitive Archetypes & Team Roles

| Role Name | Cognitive Archetype | Default Tier | Primary Function |
|:---|:---|:---|:---|
| `factory-conductor` | `archetype:conductor` | `inherit` | Pipeline coordination, DAG execution, artifact persistence |
| `fidelity-skeptic` | `archetype:censor` | `flash` | Fluff removal, fact grounding against sources, claim verification |
| `domain-architect` | `archetype:modeler` | `pro` | Taxonomy extraction, capability mapping, problem space scoping |
| `contract-specifier`| `archetype:specifier`| `pro` | I/O JSON schemas, formal state machines, algorithm step definitions |
| `workflow-designer` | `archetype:synthesizer`| `pro` / `inherit` | AGENT.md prompt compilation, few-shot examples, cognitive loops |
| `executability-critic`| `archetype:critic` | `pro` | Autonomy stress-testing, edge case audits, Definition of Done, evals.json |

---

## 9. Definition of Done (DoD)

- [ ] Command parsed and validated against `AgentFactoryConductorInput`.
- [ ] Task root registered in `agent-memory` with `wi:<task_id>`.
- [ ] All 6 DAG stages executed in strict topological order.
- [ ] No stage exceeds 2 retries (attempt:0, attempt:1, attempt:2).
- [ ] Model escalation policy strictly observed (flash -> pro on retry).
- [ ] Stage 5 Adversarial Audit verified `PASS` before any disk mutation.
- [ ] All written artifacts verified 100% 7-bit ASCII English.
- [ ] Final output verified against `AgentFactoryConductorOutput`.
