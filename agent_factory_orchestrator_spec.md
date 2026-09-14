# Agent Factory and Semantic A2A Orchestrator Specification

## 1. Overview

This specification formalizes an integrated, multi-purpose engine for synthesizing autonomous AI agents, executable skills, system prompts, and technical documentation. Beyond software development, this subagent team operates across external projects, system audits, product architecture, technical prompt engineering, and structured brainstorming.

Inter-agent communication operates on a Semantic Agent-to-Agent (A2A) Blackboard Protocol backed by a Model Context Protocol (MCP) memory server (`agent-memory`). Instead of passing bloated context across LLM calls or polluting the user session, subagents exchange lightweight pointer references (`task_id`, `memory_id`). Shared working state, handoffs, and verification verdicts persist in a centralized or workspace-scoped SQLite database.

The user chat session acts strictly as a detached Thin Gateway.

```text
                  [Thin Gateway (User Chat)]
                              |
                              v
                     [Factory Conductor]
                     |                 ^
        store_memory |                 | get_memory (verdict)
                     v                 |
            +-----------------------------------+
            |       agent-memory (SQLite)       |
            |   Centralized or Workspace DB     |
            +-----------------------------------+
              ^                 ^             ^
   get/update |                 |             | get/update
              v                 v             v
      [Domain Architect]   [Specifier]   [Skeptic / Critic]
```

---

## 2. Directory Layout and Portability

The engine distinguishes between the Engine Runtime (where orchestrator tools, subagent definitions, and skills reside), the Clean-Slate Source Specifications (`sources/init/`), and Target Workspaces (arbitrary external directories receiving deployed agents, skills, documentation, or audits).

### 2.1. Engine Runtime Layout (`.agents/`)
```text
.agents/
|-- data/
|   \-- memory.db                       <- Blackboard SQLite state store
|-- plugins/
|   \-- agent-memory/
|       |-- plugin.json                 <- Plugin manifest
|       \-- mcp_config.json             <- MCP server configuration
|-- rules/
|   \-- operational_integrity.md        <- No-bypass orchestration mandate
|-- agents/                             <- Core Factory Team definitions
|   |-- factory-conductor.md
|   |-- domain-architect.md
|   |-- contract-specifier.md
|   |-- workflow-designer.md
|   |-- fidelity-skeptic.md
|   \-- executability-critic.md
\-- skills/                             <- Active compiled executable skills
    |-- actor-model/                    <- SKILL.md, evals.json
    |-- agent-factory/                  <- SKILL.md, evals.json, references/
    |-- agent-memory/                   <- SKILL.md
    |-- circuit-breaker/                <- SKILL.md, evals.json
    |-- copy-on-write/                  <- SKILL.md, evals.json
    |-- dead-letter-queue/              <- SKILL.md, evals.json
    |-- design-by-contract/             <- SKILL.md, evals.json
    |-- divide-and-conquer/             <- SKILL.md, evals.json
    |-- event-sourcing/                 <- SKILL.md, evals.json
    |-- finite-state-machine/           <- SKILL.md, evals.json
    |-- fork-join/                      <- SKILL.md, evals.json
    |-- idempotency-key-filter/         <- SKILL.md, evals.json
    |-- lru-context-pruner/             <- SKILL.md, evals.json
    |-- pipes-and-filters/              <- SKILL.md, evals.json
    |-- raft-quorum-consensus/          <- SKILL.md, evals.json
    |-- rate-limiter-throttler/         <- SKILL.md, evals.json
    |-- saga-transaction-manager/       <- SKILL.md, evals.json
    |-- serial-item-processor/          <- SKILL.md, evals.json
    |-- supervisor-tree/                <- SKILL.md, evals.json
    \-- two-phase-commit/               <- SKILL.md, evals.json
```

### 2.2. Clean-Slate Source Specifications Layout (`sources/init/`)
To guarantee that the entire multi-agent system can be recovered, audited, and deterministically recompiled from a clean slate on any environment, all authoritative specifications reside in `sources/init/`:
```text
sources/
\-- init/
    |-- actor_model.md                  <- Spec: Concurrent Actor Model
    |-- agent_factory.md                <- Spec: Factory Conductor Orchestrator
    |-- agent_memory.md                 <- Spec: Semantic A2A Blackboard Protocol
    |-- circuit_breaker.md              <- Spec: Circuit Breaker & Fallback Diversion
    |-- copy_on_write.md                <- Spec: Copy-on-Write Sandbox Virtualization
    |-- dead_letter_queue.md            <- Spec: Dead-Letter Queue & Quarantine Isolation
    |-- design_by_contract.md           <- Spec: Bertrand Meyer Design by Contract
    |-- divide_and_conquer.md           <- Spec: Recursive Problem Decomposition
    |-- event_sourcing.md               <- Spec: Immutable Domain Event Sourcing
    |-- finite_state_machine.md         <- Spec: Deterministic Finite State Machine
    |-- fork_join.md                    <- Spec: Fork-Join Barrier Synchronization
    |-- idempotency_key_filter.md       <- Spec: Idempotency Key Journal Filter
    |-- lru_context_pruner.md           <- Spec: LRU Cache Context Pruner
    |-- pipes_and_filters.md            <- Spec: Decoupled Pipes-and-Filters Pipeline
    |-- raft_quorum_consensus.md        <- Spec: Raft-style Quorum Consensus
    |-- rate_limiter_throttler.md       <- Spec: Token Bucket Rate Limiter & Throttler
    |-- saga_transaction_manager.md     <- Spec: Distributed Saga & Compensating Actions
    |-- serial_item_processor.md        <- Spec: Strict Serial Item Processing
    |-- supervisor_tree.md              <- Spec: Erlang/OTP Actor Supervision Tree
    \-- two_phase_commit.md             <- Spec: Two-Phase Commit Consensus
```

### 2.3. Target Project Output Layout
All operations accept an explicit `--target-dir` or `--output` path. Target projects can be initialized with standard agent directories, individual skills, or documentation sets without requiring local installation of the factory runtime:
```text
<target-project-root>/
|-- .agents/
|   \-- agents/
|       \-- <agent-name>/
|           |-- AGENT.md
|           |-- agent.toml
|           |-- README.md
|           \-- skills/
|               \-- <skill-name>/
|                   |-- SKILL.md
|                   \-- evals.json
\-- docs/
    |-- prd/
    |-- specs/
    \-- prompts/
```

---

## 3. MCP Blackboard Infrastructure (agent-memory)

### 3.1. Server Installation
```bash
# Verify or install memorygraph CLI via pipx
command -v memorygraph &> /dev/null || pipx install memorygraphmcp

# Verify binary availability
memorygraph --help
```

### 3.2. Plugin Manifest: `.agents/plugins/agent-memory/plugin.json`
```json
{
  "name": "agent-memory",
  "version": "1.1.0",
  "description": "Semantic A2A Blackboard engine backed by SQLite for decoupled multi-agent coordination across workspaces."
}
```

### 3.3. Server Configuration: `.agents/plugins/agent-memory/mcp_config.json`
```json
{
  "mcpServers": {
    "agent-memory": {
      "command": "memorygraph",
      "args": ["--backend", "sqlite", "--profile", "extended"],
      "env": {
        "MEMORY_SQLITE_PATH": "${AGENT_MEMORY_DB_PATH:-${WORKSPACE_ROOT}/.agents/data/memory.db}",
        "MEMORY_LOG_LEVEL": "WARNING"
      }
    }
  }
}
```

### 3.4. Shared Database Path Mandate (Claude Code, OpenAI Codex, Antigravity Portability)

> [!IMPORTANT]
> **Single Shared Database Mandate across ALL Agent Runtimes**:
> When deploying or running the subagent pack under **Claude Code**, **OpenAI Codex**, **Antigravity**, or any external agent runtime, the SQLite database file MUST be configured to the exact single shared path:
> `${WORKSPACE_ROOT}/.agents/data/memory.db`.
>
> 1. **Zero Isolated Sandboxes**: DO NOT allocate per-agent, per-session, or ephemeral in-memory databases in temporary directories (`/tmp/` or private scratchpads).
> 2. **Shared State Access**: All 6 subagents (`factory-conductor`, `fidelity-skeptic`, `domain-architect`, `contract-specifier`, `workflow-designer`, `executability-critic`) must connect to this **exact identical database file**.
> 3. **Pointer Resolution**: If an agent runs against a separated or private database file, pointer dispatches (`memory_id`, `task_id`) will fail across agent boundaries, causing immediate pipeline stalls.
> 4. **Unique Task ID Allocation**: Every conductor MUST execute the check-and-reserve protocol (Section 3.6) before registering a new `work-item`. Self-assigned IDs without prior collision check are a protocol violation.

### 3.5. Tag Taxonomy
All calls to `store_memory` and `update_memory` attach standardized tags:

| Tag Pattern | Purpose |
|:---|:---|
| `work-item` | Root task item registered by the Lead Conductor |
| `handoff` | Intermediate or final task execution report |
| `role:<role_name>` | Target executing role (`role:domain-architect`, `role:fidelity-skeptic`, etc.) |
| `archetype:<archetype>` | Cognitive archetype (`archetype:censor`, `archetype:modeler`, `archetype:specifier`, etc.) |
| `wi:<task_id>` | Immutable work item identifier linking all attempts (e.g. `wi:FACT-2026-001`) |
| `attempt:<n>` | Zero-indexed attempt counter (`attempt:0`, `attempt:1`, `attempt:2`) |
| `verdict:PASS` | Verified passing gate or milestone check |
| `verdict:FAIL` | Failed verification run containing defect traces |
| `status:in_doubt` | Subagent connection drop or indeterminate state; blocks auto-retry |
| `scope:<context>` | Target execution context (e.g. `scope:skill-name`, `scope:doc`, `scope:prompt`) |
| `catalog:skill` | Skill catalog registration node in Blackboard |
| `skill:<name>` | Specific architectural skill identifier (e.g. `skill:two-phase-commit`) |

### 3.6. Task ID Reservation Protocol (Mandatory for Conductors)

Before registering any new root `work-item`, the conductor MUST execute the following check-and-reserve sequence to guarantee global uniqueness of `task_id` across all concurrent pipeline runs and projects sharing the same Blackboard database.

**Format**: `<PREFIX>-<YYYY>-<NNN>` where:
- `<PREFIX>`: uppercase project or team abbreviation (e.g. `FACT`, `DRUP`, `STUD`).
- `<YYYY>`: four-digit calendar year of task creation.
- `<NNN>`: zero-padded three-digit sequential number within the prefix-year namespace.

**Allocation Procedure**:
1. Choose a candidate `task_id` starting from `<PREFIX>-<YYYY>-001` (or the next logical increment if previous IDs are known).
2. Call `search_memories(tags:["wi:<candidate_id>"], limit:1)`.
3. If the result set is **empty**: the ID is free. Proceed to `store_memory` with `tags:["work-item", "wi:<candidate_id>", ...]`.
4. If the result set is **non-empty**: increment `<NNN>` by 1 and go to step 2.
5. Repeat until a free ID is found. Maximum scan window: 50 increments; exceeding this is a fatal error requiring human intervention.

**Concurrent Safety**: Steps 2 and 3 are not atomic at the database level. A conductor losing a race will detect the collision on its next iteration and advance to the next candidate. This is acceptable because `memory_id` (UUID) is always unique server-side; only the `task_id` label is at risk of logical collision.

**Invariant**: `UNIQUE_TASK_ID_ALLOCATION = TRUE` - this protocol is non-optional. Any conductor that skips the check-and-reserve step produces a pipeline defect.

---

## 4. Semantic A2A Protocol

### 4.1. Pointer-Based Dispatch
Subagent dispatches transmit lightweight pointer references to avoid inline data duplication:
```json
{
  "task_id": "FACT-2026-001",
  "memory_id": "mem_01JH8Q72XYZ",
  "caller_role": "factory-conductor",
  "target_role": "domain-architect",
  "action_mode": "DECOMPOSE_ROLE",
  "target_dir": "/absolute/path/to/external/project",
  "assigned_skills": ["divide-and-conquer", "actor-model"]
}
```

### 4.2. Task Lifecycle State Machine
- `PENDING`: Task registered in Blackboard; awaiting role activation.
- `IN_PROGRESS`: Target subagent claimed pointer and executes work.
- `COMPLETED`: Work item satisfied; schemas and validation checks passed.
- `FAILED`: Validation gate failed; defect log recorded in SQLite; attempt counter incremented.
- `BLOCKED`: Circuit breaker tripped (max 2 retries exhausted) or external human intervention required.

---

## 5. Team Roles and Cognitive Archetypes

The factory categorizes all subagents into 6 cognitive archetypes. Each role dynamically adapts its responsibilities based on the active pipeline mode (`AGENT_SYNTHESIS`, `AGENT_AUDIT`, `DOC_GENERATION`, `PROMPT_ENGINEERING`, `BRAINSTORMING`).

### 5.1. Factory Conductor (`factory-conductor`, `archetype:conductor`)
- Primary Role: Master orchestrator, workflow coordinator, file compiler.
- Write Surfaces: Scoped target directory and local blackboard.
- Default Model: `inherit`.
- Authorized Skills: `agent-factory`, `agent-memory`, `serial-item-processor`, `supervisor-tree`, `rate-limiter-throttler`, `circuit-breaker`, `dead-letter-queue`, `fork-join`.
- Capabilities:
  - Ingests user instructions, decomposes goals into work items, and registers them in `agent-memory`.
  - Routes tasks across arbitrary target directories.
  - Enforces review gates and retry budgets (maximum 2 retries per step).
  - Compiles final verified artifacts into target locations.

### 5.2. Fidelity & Fluff Skeptic (`fidelity-skeptic`, `archetype:censor`)
- Primary Role: Anti-hallucination auditor, ground-truth fact checker, fluff censor.
- Default Model: `flash`.
- Authorized Skills: `agent-memory`, `design-by-contract`.
- Capabilities:
  - Agent & Skill Audit: Inspects existing external agents for ungrounded tools, vague instructions, and fluff.
  - Document & PRD Audit: Cross-examines requirements against source constraints, flagging ungrounded claims, marketing buzzwords, and hand-waving.
  - Tags items deterministically: `[grounded]`, `[extrapolated]`, `[unverified]`.
  - Emits `verdict:FAIL` when ungrounded parameters, impossible requirements, or fluff remain.

### 5.3. Domain & Knowledge Architect (`domain-architect`, `archetype:modeler`)
- Primary Role: Systems analyst, domain modeler, business strategist.
- Default Model: `pro`.
- Authorized Skills: `agent-memory`, `divide-and-conquer`, `actor-model`, `finite-state-machine`, `raft-quorum-consensus`, `fork-join`.
- Capabilities:
  - Agent Synthesis: Extracts taxonomies, capability maps, and atomic skill scopes from raw training or source data.
  - PRD / TZ: Formulates business requirements, user persona boundaries, operational contexts, and functional scope.
  - Brainstorming: Maps conceptual problem spaces, architectural trade-offs, and requirement matrices.
  - Strips fluff, irrelevant chatter, and unsupported assumptions before structuring domain boundaries.

### 5.4. Contract & Data Specifier (`contract-specifier`, `archetype:specifier`)
- Primary Role: Deterministic schema engineer and technical requirements author.
- Default Model: `pro`.
- Authorized Skills: `agent-memory`, `design-by-contract`, `finite-state-machine`, `pipes-and-filters`, `actor-model`.
- Capabilities:
  - Agent Synthesis: Authors input/output JSON schemas, state machine transitions, and step-by-step algorithms.
  - Technical Specifications (TZ): Authors formal functional requirements, data schemas, API contracts, and non-functional constraints.
  - Technical Prompts: Defines structural prompt input/output contracts, parsing rules, and negative constraints.
  - Strictly prohibits vague directives (e.g. "analyze carefully", "act appropriately").

### 5.5. Workflow & Prompt Designer (`workflow-designer`, `archetype:synthesizer`)
- Primary Role: Cognitive workflow engineer and lead prompt architect.
- Default Model: `pro` / `inherit`.
- Authorized Skills: `agent-memory`, `two-phase-commit`, `saga-transaction-manager`, `copy-on-write`, `idempotency-key-filter`, `event-sourcing`, `lru-context-pruner`.
- Capabilities:
  - System Prompts: Designs production-grade system prompts for any domain using structured scratchpads and chain-of-thought protocols.
  - Few-Shot Compilation: Crafts realistic positive and edge-case negative few-shot examples.
  - Cognitive Scaffolding: Formulates execution loops, tool calling protocols, and fallback strategies.

### 5.6. Feasibility & Executability Critic (`executability-critic`, `archetype:critic`)
- Primary Role: Autonomous execution stress-tester and quality assurance lead.
- Default Model: `pro`.
- Authorized Skills: `agent-memory`, `design-by-contract`, `dead-letter-queue`, `circuit-breaker`.
- Capabilities:
  - Stress-Testing: Evaluates whether agent skills, technical specifications, or prompts can be executed autonomously by an LLM or software system without hidden human intuition.
  - Edge Cases: Uncovers circular dependencies, race conditions, unhandled failure states, and missing recovery branches.
  - Quality Contracts: Compiles binary pass/fail Definition of Done (DoD) checklists and test suites (`evals.json`).

---

## 6. Execution Pipelines and Routing Commands

### 6.1. Pipeline Routing Commands

The factory conductor orchestrates workflows via two dedicated command categories: `/factory` for subagents and skills, and `/doc` for documentation and specifications.

#### 6.1.1. Factory Commands (`/factory`) - Subagents and Skills

| Command | Objective | Output Location |
|:---|:---|:---|
| `/factory init <target_dir> [--profile <core\|full>]` | Deploy foundational subagent pack into target external workspace | `<target_dir>/.agents/` |
| `/factory create <name> --source <path> [--target-dir <path>]` | Synthesize new autonomous agent with full skills from source | `<target_dir>/.agents/agents/<name>/` |
| `/factory skill <name> --target <agent> --source <path> [--target-dir <path>]` | Extract and attach atomic skill to an agent in any project | `<target_dir>/.agents/skills/<name>/` |
| `/factory prompt <name> --reqs <path> [--output <path>]` | Engineer deterministic technical prompt from complex requirements | `<output>` or `prompts/<name>.md` |
| `/factory review <target_path> [--mode fidelity\|executability\|all] [--fix]` | Audit, stress-test, or refactor an existing agent, skill, or prompt | In-place or audit report |

#### 6.1.2. Documentation Commands (`/doc`) - Specifications and Ideation

| Command | Objective | Output Location |
|:---|:---|:---|
| `/doc <type> <subject> [--source <path>] [--output <path>]` | Generate formal documentation (`prd`, `tz`, `adr`, `task`) | `<output>` or `docs/<type>/` |
| `/doc brainstorm <topic> [--source <path>] [--output <path>]` | Run multi-agent structured ideation and trade-off analysis | `<output>` or `docs/brainstorming/` |
| `/doc review <target_path> [--mode fidelity\|executability\|all] [--fix]` | Audit, stress-test, or refactor formal documentation and specs | In-place or audit report |

---

### 6.2. Universal 6-Stage DAG Pipeline (`/factory skill`, `/factory create`, `/doc`)

All analytical and synthesis tasks execute the universal 6-stage lifecycle:

```text
 Stage 1: Sanitize & Ground       (fidelity-skeptic, censor, flash)
              |
              v
 Stage 2: Model & Scope           (domain-architect, modeler, pro)
              |
              v
 Stage 3: Specify & Contract      (contract-specifier, specifier, pro)
              |
              v
 Stage 4: Synthesize & Assemble   (workflow-designer, synthesizer, pro)
              |
              v
 Stage 5: Adversarial Audit (DoD) (executability-critic, critic, pro) [MANDATORY GATE]
              |
              v (verdict: PASS)
 Stage 6: Compile & Persist       (factory-conductor, conductor, inherit)
```

#### Circuit Breaker & Retry Protocol
- Each stage S runs with `attempt:0`.
- If stage S returns `verdict:FAIL`, defect traces are recorded in `agent-memory`.
- If `attempt < 2`:
  - `attempt = attempt + 1`.
  - If previous attempt was on `flash`, automatically escalate model tier to `pro`.
  - Re-dispatch stage S with defect pointer attached.
- If `attempt == 2` fails:
  - Trip circuit breaker: set status to `BLOCKED`.
  - Pause pipeline immediately and report exact blocker to user gateway.
  - Zero disk writes authorized.

---

### 6.3. Topological Bootstrapping Order (`/factory init`)

When initializing a new workspace, restoring from scratch, or deploying a multi-agent pack, the orchestrator executes a strict 4-phase topological bootstrapping sequence to prevent dependency deadlocks and avoid context pollution:

```text
Phase 1: Deploy Core Subagents & Rules
         (.agents/agents/, .agents/rules/)
                       |
                       v
Phase 2: Deploy System & Orchestration Skills
         (agent-memory -> agent-factory)
                       |
                       v
Phase 3: Deploy Sequential Execution Driver
         (serial-item-processor)
                       |
                       v
Phase 4: Serially Drive Remaining 17 Skills
         (strictly step-by-step via serial-item-processor)
```

1. **Phase 1: Core Subagents & Rules Deployment**:
   - Scaffolds `.agents/agents/` and `.agents/rules/`.
   - Deploys the 6 specialized subagent persona prompts (`factory-conductor.md`, `fidelity-skeptic.md`, `domain-architect.md`, `contract-specifier.md`, `workflow-designer.md`, `executability-critic.md`).
   - Deploys `.agents/rules/operational_integrity.md` enforcing the no-bypass mandate.

2. **Phase 2: System Infrastructure & Orchestrator Meta-Skills**:
   - Deploys `.agents/skills/agent-memory/SKILL.md` (the Semantic Blackboard MCP protocol).
   - Deploys `.agents/skills/agent-factory/SKILL.md` and `references/` (the master orchestrator runbook and policies).
   - These two skills enable multi-agent A2A pointer coordination and DAG execution.

3. **Phase 3: Sequential Execution Driver Skill**:
   - Compiles `.agents/skills/serial-item-processor/` from `sources/init/serial_item_processor.md`.
   - This skill is established prior to any batch or domain skill operations to provide strict single-item isolation semantics.

4. **Phase 4: Serial Execution of All Remaining Skills**:
   - All subsequent compilation, synthesis, and upgrade operations MUST be driven strictly through the `serial-item-processor` skill.
   - Iterates through the remaining 17 architectural skills from `sources/init/` one by one, executing the full 6-stage DAG pipeline with zero lookahead, isolated working context, and verified Stage 5 DoD gates.

---

### 6.4. Pack Deployment Profiles & Conflict Handling

When deploying into target external workspaces via `/factory init <target_dir> [--profile <core|full>]`:

#### 6.4.1. Profile Definitions
- **`core` Profile (Default)**:
  - Deploys `.agents/` runtime layout, `.agents/agents/` (6 core subagents), `.agents/rules/` (`operational_integrity.md`).
  - Configures `.agents/plugins/agent-memory/` and initializes `.agents/data/memory.db`.
  - Deploys foundational operational skills: `agent-memory`, `agent-factory`, and `serial-item-processor`.
  - Seeds the Role-Based Skill Access Control Matrix into the Blackboard database.
- **`full` Profile**:
  - Deploys all items from the `core` profile.
  - Deploys the full precompiled catalog of all 20 foundational architectural pattern skills into `<target_dir>/.agents/skills/`.
  - Indexes all 20 skills in Blackboard tagged `catalog:skill`, `skill:<name>`, `role:<authorized_role>`, and `archetype:<authorized_archetype>`.

#### 6.4.2. Conflict Resolution & Pre-Existing Subagents
- **Non-Destructive Merge**: If the target workspace already contains an `.agents/` directory with existing custom subagents or custom skills, the factory never wipes or drops the directory. Existing custom agents and skills remain untouched.
- **Core Component Collision Policy**:
  - If a core file (e.g. `domain-architect.md` or foundational `SKILL.md`) already exists in the target directory and differs from the pack version, the orchestrator creates a timestamped backup before updating: `<filename>.bak.<YYYYMMDD-HHMMSS>`.
  - Emits a non-blocking informational warning detailing the backed-up collision.
- **Database Non-Destruction**:
  - If `.agents/data/memory.db` already exists, the database is preserved. Schema migrations and skill catalog index registrations run idempotently.
  - Historical task records, work items, and memories are retained without truncation.

#### 6.4.3. JIT Skill Access Matrix Activation
- Subagents deployed to the target workspace execute under the Role-Based Skill Access Control Matrix (Section 7.2).
- When target subagents receive tasks, the orchestrator passes relevant skills via `assigned_skills` in the pointer dispatch.
- Deployed subagents load only assigned skills for their current task, ensuring context efficiency regardless of how many custom skills are subsequently added to the target project.

---

## 7. Architectural Skill Catalog & Access Matrix

### 7.1. Complete Architectural Skill Catalog

The factory includes 20 foundational architectural pattern skills in `.agents/skills/`. Their canonical specifications reside in `sources/init/<skill_name>.md`:

| Skill Identifier | Source Specification | Core Responsibility | Primary Archetype | Authorized Roles |
|:---|:---|:---|:---|:---|
| `actor-model` | `sources/init/actor_model.md` | Isolated mailboxes, typed message passing, zero shared mutable state | `modeler`, `specifier` | `domain-architect`, `contract-specifier` |
| `agent-factory` | `sources/init/agent_factory.md` | Master runbook orchestrator, 6-stage DAG driver, model allocation | `conductor` | `factory-conductor` |
| `agent-memory` | `sources/init/agent_memory.md` | Semantic A2A Blackboard protocol, pointer dispatching, SQLite storage | `universal` | All Subagents |
| `circuit-breaker` | `sources/init/circuit_breaker.md` | Failure threshold tripping, canary cooldown probes, fallback diversion | `conductor`, `critic` | `factory-conductor`, `executability-critic` |
| `copy-on-write` | `sources/init/copy_on_write.md` | Lazy file duplication, shadow staging sandboxes, hypothesis gating | `synthesizer` | `workflow-designer` |
| `dead-letter-queue` | `sources/init/dead_letter_queue.md` | Non-blocking quarantine buffers, poison pill isolation, diagnostics | `conductor`, `critic` | `factory-conductor`, `executability-critic` |
| `design-by-contract` | `sources/init/design_by_contract.md` | Bertrand Meyer DbC, explicit requires/ensures/invariants, defect reporting | `specifier`, `censor`, `critic` | `contract-specifier`, `fidelity-skeptic`, `executability-critic` |
| `divide-and-conquer` | `sources/init/divide_and_conquer.md` | Recursive problem decomposition to atomic threshold, bottom-up merge | `modeler` | `domain-architect` |
| `event-sourcing` | `sources/init/event_sourcing.md` | Append-only domain event log, deterministic state replay, audit trails | `synthesizer` | `workflow-designer` |
| `finite-state-machine` | `sources/init/finite_state_machine.md` | Deterministic FSM transition tables, state entry/exit guards | `modeler`, `specifier` | `domain-architect`, `contract-specifier` |
| `fork-join` | `sources/init/fork_join.md` | Parallel branch execution, barrier synchronization, deterministic merge | `conductor`, `modeler` | `factory-conductor`, `domain-architect` |
| `idempotency-key-filter` | `sources/init/idempotency_key_filter.md` | Idempotency keys, duplicate mutation suppression, journaled cache | `synthesizer` | `workflow-designer` |
| `lru-context-pruner` | `sources/init/lru_context_pruner.md` | Least-recently-used cache eviction, token budget optimization | `synthesizer` | `workflow-designer` |
| `pipes-and-filters` | `sources/init/pipes_and_filters.md` | Stateless decoupled filter stages, typed JSON pipes, schema boundaries | `specifier` | `contract-specifier` |
| `raft-quorum-consensus` | `sources/init/raft_quorum_consensus.md` | Raft-style quorum consensus, leader election, verdict arbitration | `modeler` | `domain-architect` |
| `rate-limiter-throttler` | `sources/init/rate_limiter_throttler.md` | Token bucket & leaky bucket rate limiting, operational throttling | `conductor` | `factory-conductor` |
| `saga-transaction-manager` | `sources/init/saga_transaction_manager.md` | Distributed Saga transactions, paired compensating rollbacks, journal | `synthesizer` | `workflow-designer` |
| `serial-item-processor` | `sources/init/serial_item_processor.md` | Strict sequential item iteration, zero lookahead/batching | `conductor` | `factory-conductor` |
| `supervisor-tree` | `sources/init/supervisor_tree.md` | Erlang/OTP actor supervision trees, one-for-one restart strategies | `conductor` | `factory-conductor` |
| `two-phase-commit` | `sources/init/two_phase_commit.md` | 2PC atomic multi-resource mutations, prepare/commit phases | `synthesizer` | `workflow-designer` |

---

### 7.2. Role-Based Skill Access Control Matrix

To prevent prompt bloat, attention dilution, and invalid tool invocation, subagents are strictly prohibited from ingesting the entire skill catalog. Each subagent role is restricted to its authorized skill partition:

| Subagent Role | Primary Archetype | Authorized Skills Partition |
|:---|:---|:---|
| `factory-conductor` | `archetype:conductor` | `agent-factory`, `agent-memory`, `serial-item-processor`, `supervisor-tree`, `rate-limiter-throttler`, `circuit-breaker`, `dead-letter-queue`, `fork-join` |
| `fidelity-skeptic` | `archetype:censor` | `agent-memory`, `design-by-contract` |
| `domain-architect` | `archetype:modeler` | `agent-memory`, `divide-and-conquer`, `actor-model`, `finite-state-machine`, `raft-quorum-consensus`, `fork-join` |
| `contract-specifier` | `archetype:specifier` | `agent-memory`, `design-by-contract`, `finite-state-machine`, `pipes-and-filters`, `actor-model` |
| `workflow-designer` | `archetype:synthesizer` | `agent-memory`, `two-phase-commit`, `saga-transaction-manager`, `copy-on-write`, `idempotency-key-filter`, `event-sourcing`, `lru-context-pruner` |
| `executability-critic` | `archetype:critic` | `agent-memory`, `design-by-contract`, `dead-letter-queue`, `circuit-breaker` |

---

### 7.3. Just-in-Time (JIT) Skill Allocation Protocol via Semantic Blackboard

When scaling to 50 or 100+ skills, loading all skill descriptions into context windows causes catastrophic token consumption and hallucination. The factory implements Just-in-Time (JIT) skill allocation:

1. **Centralized Skill Index in Blackboard (`agent-memory`)**:
   - Skills are registered as nodes with entity type `skill` and tags: `catalog:skill`, `skill:<skill_name>`, `role:<authorized_role>`, `archetype:<authorized_archetype>`.
   - The catalog index stores only title and 1-line description.

2. **Pointer Dispatch with Skill Allotment (`assigned_skills`)**:
   - When `factory-conductor` dispatches a subagent to execute a stage, it passes an explicit list of authorized skills relevant to that specific task:
     ```json
     {
       "task_id": "FACT-2026-001",
       "memory_id": "mem_01JH8Q72XYZ",
       "caller_role": "factory-conductor",
       "target_role": "workflow-designer",
       "action_mode": "SYNTHESIZE_CODE",
       "target_dir": "/home/sr/Projects/Workspace/target-repo",
       "assigned_skills": ["two-phase-commit", "idempotency-key-filter"]
     }
     ```
   - If `assigned_skills` is omitted, the subagent falls back to querying the Blackboard for skills tagged with its own `role:<name>`.

3. **Just-in-Time Retrieval by Subagent**:
   - The subagent NEVER scans or loads `.agents/skills/` globally.
   - The subagent inspects `assigned_skills` from the dispatch pointer.
   - The subagent loads ONLY the designated 1-2 `SKILL.md` files (or reads their memory nodes) into its working context for that step.
   - Upon stage completion, the subagent outputs its handoff and purges working memory, guaranteeing zero cross-stage skill pollution.

---

## 8. Clean-Slate Restoration & Usage Guide

### 8.1. Restoring the Entire System from Scratch (Topological Bootstrap)
If starting with a clean repository containing only `sources/init/`:

#### Step 1: Install Blackboard MCP Engine
```bash
pipx install memorygraphmcp
```

#### Step 2: Initialize Runtime Layout & Deploy Plugin
```bash
mkdir -p .agents/data .agents/plugins/agent-memory .agents/agents .agents/rules .agents/skills
```
Create `.agents/plugins/agent-memory/plugin.json` and `.agents/plugins/agent-memory/mcp_config.json` per Section 3.
Ensure `MEMORY_SQLITE_PATH` points strictly to `${WORKSPACE_ROOT}/.agents/data/memory.db`. All subagents across Claude Code, Codex, and Antigravity must share this exact database file.

#### Step 3 (Phase 1): Deploy Core Subagents & Rules
Populate `.agents/agents/` with definitions for `factory-conductor.md`, `fidelity-skeptic.md`, `domain-architect.md`, `contract-specifier.md`, `workflow-designer.md`, and `executability-critic.md`. Deploy `.agents/rules/operational_integrity.md`.

#### Step 4 (Phase 2): Deploy Foundation System & Orchestrator Skills
Deploy foundational operational skills:
1. `agent-memory`: Copy or compile from `sources/init/agent_memory.md` into `.agents/skills/agent-memory/SKILL.md`.
2. `agent-factory`: Compile from `sources/init/agent_factory.md` into `.agents/skills/agent-factory/SKILL.md` and deploy its `references/` modules.

#### Step 5 (Phase 3): Compile Sequential Execution Driver (`serial-item-processor`)
Compile the sequential processing driver before executing any batch compilation:
```bash
/factory skill serial-item-processor \
  --target factory-conductor \
  --source sources/init/serial_item_processor.md \
  --target-dir .
```

#### Step 6 (Phase 4): Serially Compile All Remaining Architectural Skills
Activate the `serial-item-processor` skill to iterate over the remaining 17 specifications in `sources/init/` in strict sequence (`STRICT_SERIAL`, `NO_LOOKAHEAD`, `NO_BATCHING`):
```bash
# Example serial step:
/factory skill <skill_name> \
  --target factory-conductor \
  --source sources/init/<skill_spec_name>.md \
  --target-dir .
```
Each item completes Stage 1 through Stage 6, validates Stage 5 Adversarial Audit, verifies 7-bit ASCII compliance, and commits artifacts before proceeding to the next specification.

---

### 8.2. Operational Usage Examples

```bash
# Factory Commands: Subagents and Skills
# 1. Synthesize a skill from clean specification
/factory skill dead-letter-queue --target factory-conductor --source sources/init/dead_letter_queue.md --target-dir .

# 2. Deploy a subagent pack to an external project
/factory init /home/sr/Projects/backend-service --profile full

# 3. Synthesize an agent into an external project from domain notes
/factory create drupal-architect --source docs/drupal_course.txt --target-dir /home/sr/Projects/drupal-app

# 4. Synthesize a production-ready technical system prompt
/factory prompt sql-optimizer-prompt --reqs requirements/sql_tuner.md --output prompts/sql_optimizer.md

# 5. Audit and refactor an existing external agent, skill, or prompt
/factory review /home/sr/Projects/client-repo/.agents/agents/qa-engineer --fix

# Documentation Commands: Specs and Ideation
# 6. Generate a formal Technical Specification (TZ)
/doc tz "Authentication Subsystem" --source notes/auth_reqs.txt --output docs/specs/auth_tz.md

# 7. Run structured multi-agent brainstorming
/doc brainstorm "Event-Driven vs Direct RPC Architecture" --output docs/brainstorm/billing_arch.md

# 8. Audit formal documentation
/doc review docs/specs/auth_tz.md --mode fidelity
```
