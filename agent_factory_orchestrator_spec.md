# Agent Factory and Semantic A2A Orchestrator Specification

## 1. Overview

This specification formalizes an integrated, multi-purpose engine for synthesizing autonomous AI agents, executable skills, system prompts, and technical documentation. Beyond software development, this subagent team operates across external projects, system audits, product architecture, technical prompt engineering, and structured brainstorming.

Inter-agent communication operates on a Semantic Agent-to-Agent (A2A) Blackboard Protocol backed by a Model Context Protocol (MCP) memory server (`agent-memory`). Instead of passing bloated context across LLM calls or polluting the user session, subagents exchange lightweight pointer references (`task_id`, `memory_id`). The Blackboard is an append-preferred, auditable SQLite memory graph: historical dispatches and intermediate handoffs form immutable audit logs, while active lifecycle transitions and record retractions execute via controlled tag updates (`update_memory`) under the Retract-Then-Supersede protocol.

The user chat session acts strictly as a detached Thin Gateway (Intake Gateway and User Relay). The interactive assistant is strictly prohibited from directly synthesizing or modifying agent definitions, skills, evaluation suites, or architectural documents. All agent creation, skill synthesis, and architectural review requests must immediately be delegated to `factory-conductor`. Direct edits by the gateway assistant are restricted to the Minor Fix Exception (strictly tactical correction, single artifact, no new behavior synthesized, and explicit user instruction).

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

The engine distinguishes between the Engine Runtime (where orchestrator tools, subagent definitions, and skills reside), the Clean-Slate Source Specifications (`sources/init/` and `sources/`), and Target Workspaces (arbitrary external directories receiving deployed agents, skills, documentation, or audits).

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
|   |-- mandatory_conductor_delegation.md <- Conductor delegation mandate & minor fix exception
|   \-- operational_integrity.md        <- No-bypass orchestration mandate
|-- agents/                             <- Core Factory Team definitions
|   |-- factory-conductor.md
|   |-- domain-architect.md
|   |-- contract-specifier.md
|   |-- workflow-designer.md
|   |-- fidelity-skeptic.md
|   |-- executability-critic.md
|   \-- eval-ops-optimizer.md           <- Evals runner, telemetry, prompt optimizer
\-- skills/                             <- Active compiled executable skills
    |-- actor-model/                    <- SKILL.md, evals.json
    |-- agent-factory/                  <- SKILL.md, evals.json, references/
    |-- agent-memory/                   <- SKILL.md
    |-- circuit-breaker/                <- SKILL.md, evals.json
    |-- copy-on-write/                  <- SKILL.md, evals.json
    |-- dead-letter-queue/              <- SKILL.md, evals.json
    |-- design-by-contract/             <- SKILL.md, evals.json
    |-- divide-and-conquer/             <- SKILL.md, evals.json
    |-- eval-ops/                       <- SKILL.md, evals.json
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
To guarantee that the entire multi-agent system can be recovered, audited, and deterministically recompiled from a clean slate on any environment, all authoritative specifications reside in `sources/init/` and `sources/`:
```text
sources/
|-- eval_telemetry_optimizer_reqs.md    <- Spec: Automated Evals, Telemetry & DSPy Optimizer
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
# Option A: pipx isolated binary installation (interactive environments)
command -v memorygraph &> /dev/null || pipx install memorygraphmcp

# Option B: pip virtualenv / container installation (OpenAI Codex, headless CI/CD)
python3 -m pip install memorygraphmcp

# Verify binary availability or python module entry point
memorygraph --help || python3 -m memorygraph.server --help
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
        "MEMORY_SQLITE_PATH": "${AGENT_MEMORY_DB_PATH:-.agents/data/memory.db}",
        "MEMORY_LOG_LEVEL": "WARNING"
      }
    }
  }
}
```

### 3.4. Deterministic Database Path Resolution Hierarchy

To guarantee deterministic operation across diverse environments (Claude Code, OpenAI Codex, Antigravity, Cursor, and external target workspaces) where environment variables like `${WORKSPACE_ROOT}` are not universally defined, the conductor and all subagents resolve the SQLite database path according to a strict 4-level precedence hierarchy:

1. **Level 1: Explicit Environment Override (`AGENT_MEMORY_DB_PATH`)**:
   - If the `AGENT_MEMORY_DB_PATH` environment variable is set to a non-empty string, it takes absolute precedence. All agents bind to this explicit filesystem path.
2. **Level 2: Repository-Scoped In-Tree Resolution (`<repo_root>/.agents/data/memory.db`)**:
   - When executing inside the agent-factory repository or an initialized project workspace, `<repo_root>` is resolved dynamically:
     - Check `git rev-parse --show-toplevel`.
     - If Git is not available, traverse upwards from current working directory until locating a directory containing `.agents/`.
     - Bind to `<repo_root>/.agents/data/memory.db`.
3. **Level 3: Target Workspace Operations (`--target-dir <path>`)**:
   - When the factory conductor operates on an external target workspace (`--target-dir <path>` or `/factory init <target_dir>`):
     - **Host Conductor State**: The factory conductor records the master task dispatch, work-item, and orchestration trace in the host's own database (`<host_repo>/.agents/data/memory.db`).
     - **Target Runtime State**: When scaffolding or deploying into `<target_dir>`, the orchestrator provisions `<target_dir>/.agents/data/memory.db` for the target project's internal subagents, ensuring clean isolation between the orchestrator engine and the target application.
4. **Level 4: Fallback Local Directory**:
   - If no repository root or Git tree is detected, resolve relative to current working directory: `${PWD}/.agents/data/memory.db`.

#### Multi-Runtime Co-Existence Mandate
- All subagents in the same pipeline run (`factory-conductor`, `fidelity-skeptic`, `domain-architect`, `contract-specifier`, `workflow-designer`, `executability-critic`, `eval-ops-optimizer`) must connect to the exact same resolved database file.
- Zero private ephemeral databases: Never allocate in-memory SQLite (`:memory:`) or disconnected private temporary databases in `/tmp/` during pipeline runs.
- Unique Task ID Allocation: Every conductor MUST execute the check-and-reserve protocol (Section 3.6) before registering a new `work-item`. Self-assigned IDs without prior collision check are a protocol violation.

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
| `stage:<name>` | Pipeline stage that produced this handoff (e.g. `stage:sanitize_ground`) |
| `pipeline-state` | Authoritative pipeline execution state record per task |
| `status:running` | Active pipeline execution state marker |
| `status:paused` | Paused state marker at budget boundary or user intervention point |
| `status:resumed` | Resumed state marker continuing from a paused checkpoint |
| `status:success` | Terminal successful execution marker on root work-item and pipeline-state |
| `status:blocked` | Terminal blocked marker on root work-item and pipeline-state |
| `status:obsolete` | Retracted/superseded record marked no longer authoritative |
| `status:in_doubt` | Subagent connection drop or indeterminate state; blocks auto-retry |
| `scope:<context>` | Target execution context (e.g. `scope:skill-name`, `scope:doc`, `scope:prompt`) |
| `catalog:skill` | Skill catalog registration node in Blackboard |
| `skill:<name>` | Specific architectural skill identifier (e.g. `skill:two-phase-commit`) |
| `preflight:probe` | Ephemeral test record tag used during fail-fast preflight checks |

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

### 3.7. Handoff Conflict Resolution Protocol (Retract-Then-Supersede & Latest-Attempt-Wins)

While the Semantic Blackboard preserves historical dispatches as an append-preferred audit log, retrying stage S (`attempt:0`, `attempt:1`, `attempt:2`) produces multiple handoff records under the identical `wi:<task_id>` + `stage:<S>` tag pair. Without deterministic resolution, downstream readers cannot identify the authoritative outcome.

#### Write Protocol: Retract-Then-Supersede
Before persisting a retry handoff record (`attempt > 0` for stage S within the same work item), the conductor MUST execute:
1. **Lookup**: Call `search_memories(tags:["handoff", "wi:<task_id>", "stage:<S>"])`. Discard any result already tagged `status:obsolete`. Identify the remaining record with the highest `attempt` index as `prev_memory_id`.
2. **Retract**: Call `update_memory(memory_id=prev_memory_id, tags=[...existing_tags..., "status:obsolete"])`. If this update fails, do NOT write the replacement record; treat the failure as an unrecoverable stage execution error routed through the circuit-breaker logic.
3. **Write**: Store the new handoff record with mandatory tags and `supersedes:<prev_memory_id>` included in payload metadata.

#### Read Rule: Latest-Attempt-Wins
To determine the authoritative verdict for stage S of task `wi:<task_id>`:
1. Call `search_memories(tags:["handoff", "wi:<task_id>", "stage:<S>"])`.
2. Discard all records carrying `status:obsolete`.
3. From the remaining records, select the record with the maximum `attempt` integer.
4. The selected record's `verdict` (PASS or FAIL) is the sole authoritative outcome.
5. If step 3 yields zero records: the Blackboard is in a corrupt state; halt as `BLOCKED`.
6. If step 3 yields multiple records sharing the maximum `attempt` index: duplicate-write defect; halt as `BLOCKED`.

### 3.8. Pipeline-State Record Protocol

To provide an unambiguous single source of truth for the active lifecycle status of a work item across pauses, resumes, and completions:

#### Write Protocol: Retract-Then-Supersede for Pipeline-State
Whenever the conductor updates the execution state (e.g. `status:running`, `status:paused`, `status:resumed`, `status:success`, `status:blocked`):
1. **Lookup**: Call `search_memories(tags:["pipeline-state", "wi:<task_id>"])` and filter out records tagged `status:obsolete`.
2. **Retract**: For each active record found, call `update_memory(memory_id=<id>, tags=[...existing_tags..., "status:obsolete"])`.
3. **Write**: Store a single new `pipeline-state` record tagged `[pipeline-state, wi:<task_id>, status:<state>]`, recording `supersedes:[<retracted_ids>]`.

#### Terminal Transition (SUCCESS or BLOCKED)
Immediately before returning the output object on terminal completion:
1. Apply the retract-then-supersede protocol to write the terminal `pipeline-state` record tagged `status:success` or `status:blocked`.
2. Apply the Work-Item Terminal-State Protocol to mark the root work item.

#### Read Rule: Single Non-Obsolete Record
1. Call `search_memories(tags:["pipeline-state", "wi:<task_id>"])`.
2. Discard records tagged `status:obsolete`.
3. Exactly one active record must remain; its `status:*` tag defines the authoritative pipeline state.

### 3.9. Work-Item Terminal-State Protocol

The root `work-item` entry is minted once during Task Initialization and is never deleted or superseded. Upon reaching a terminal outcome:
- **On SUCCESS**: Conductor calls `update_memory(memory_id=<root_id>, tags=[...existing_tags..., "status:success"])`.
- **On BLOCKED**: Conductor calls `update_memory(memory_id=<root_id>, tags=[...existing_tags..., "status:blocked"])`.
- Exactly one terminal status tag is stamped; multiple terminal tags on a root entry are prohibited.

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
- `IN_PROGRESS` / `RUNNING`: Target subagent claimed pointer and actively executes work.
- `PAUSED`: Pipeline paused at budget boundary or user intervention point; checkpoint persisted.
- `RESUMED`: Execution re-activated from checkpoint.
- `COMPLETED` / `SUCCESS`: Work item satisfied; schemas and validation checks passed.
- `FAILED`: Validation gate failed; defect log recorded in SQLite; attempt counter incremented.
- `BLOCKED`: Circuit breaker tripped (max 2 retries exhausted) or unrecoverable error.

### 4.3. Transport Adapter Hierarchy for Subagent Delegation

In environments like OpenAI Codex, Cursor, or headless CI/CD, provider-native recursive subagent spawning (`Agent` tool) is not guaranteed. To achieve seamless cross-platform portability without modifying subagent prompts or violating operational integrity rules, the engine formalizes four standard Transport Adapters:

| Transport Adapter | Runtime Environments | Delegation Mechanism | Conductor Operational Behavior |
|:---|:---|:---|:---|
| **Adapter A: Native Recursive Dispatch** | Claude Code, Multi-Agent Platforms | Provider-native child subagent tool (`Agent`) | Conductor invokes child agent directly with pointer dispatch JSON; awaits verdict synchronously. |
| **Adapter B: Pointer Transport Router (`ROUTE_REQUIRED`)** | OpenAI Codex, Strict Thin Gateways | Non-terminal pointer handoff back to root session | Conductor emits schema-valid `{ status: "ROUTE_REQUIRED", memory_pointers: [...] }`. Root session relays pointer to child agent and feeds result handoff back to conductor. |
| **Adapter C: In-Process Role Partitioning** | Cursor, Standalone Interactive Sessions | Sequential role instruction ingestion | Conductor sequentially ingests `.agents/agents/<role>.md` prompt into isolated scratchpad context; executes stages strictly in order. |
| **Adapter D: Standalone CLI Driver** | Headless CI/CD, Scripted Workflows | Python / Node CLI wrapper | Driver scripts coordinate stage dispatches sequentially via SQLite Blackboard without interactive chat gateway. |

#### Preflight Transport Assertion
Preflight Check 2 asserts that at least one of the four transport adapters is verified as functional before proceeding with task initialization.

---

## 5. Team Roles and Cognitive Archetypes

The factory categorizes subagents into 6 cognitive archetypes across 7 specialized roles. Each role dynamically adapts its responsibilities based on the active pipeline mode (`AGENT_SYNTHESIS`, `AGENT_AUDIT`, `DOC_GENERATION`, `PROMPT_ENGINEERING`, `BRAINSTORMING`, `EVAL_OPS`).

### 5.0. Provider-Neutral Cognitive Tiers
To guarantee seamless portability across LLM providers and runtime environments (Anthropic Claude, OpenAI, Google Gemini, open-weight models), the orchestrator defines universal cognitive tiers rather than vendor-specific model strings:

| Cognitive Tier | Abstract Capability Profile | Typical Workloads | Provider Reference Examples |
|:---|:---|:---|:---|
| `high` | Advanced reasoning, high-dimensional abstraction, rigid schema adherence, extended adversarial stress-testing | Domain modeling, schema contracts, few-shot compilation, adversarial critique | Claude Opus / Sonnet, OpenAI o-series / GPT-4o, Gemini Pro |
| `fast` | Low-latency, high-throughput pattern matching, token-level fluff filtering, deterministic rule checks | Ground-truth fact-checking, fluff censorship, lightweight tool checks | Claude Haiku, OpenAI GPT-4o-mini, Gemini Flash |
| `inherit` | Preserves invoking environment/session model configuration | Master orchestration, file compilation, transparent coordination | Session default model without per-dispatch override |

#### 5.0.1. Model Allocation, Override, and Escalation Rules
The orchestrator resolves model tier and reasoning depth according to the following deterministic precedence hierarchy:
1. **Explicit User Override (`--model <tier>`)**:
   - An explicit invocation flag (e.g. `--model high` or `--model fast`) overrides all default assignments.
   - When `--model` is specified, the exact tier is held fixed across all stages and all retry attempts (`attempt:0`, `attempt:1`, `attempt:2`). Automatic model escalation is strictly prohibited under an active user override (`NO_AUTO_ESCALATION_ON_OVERRIDE = TRUE`).
2. **Autonomous Escalation Policy (Default Pipeline)**:
   - When running without an explicit `--model` override:
     - If a dispatch fails verification on `attempt:0` while running on `fast` (such as Stage 1 `fidelity-skeptic`), the retry (`attempt:1`) automatically escalates to `high` to break reasoning failure loops.
     - Dispatches already running at `high` (Stages 2 through 5) hold at `high` on retries (`attempt:1` and `attempt:2`); self-escalation beyond `high` is strictly prohibited because no higher tier exists in the cognitive model.
     - If `attempt:1` fails, `attempt:2` holds at `high`.
3. **Strict Governance & Explicit-Consent Mode**:
   - In constrained runtime environments requiring strict cost governance (e.g. OpenAI Codex or when running under strict governance policies), verification failures never trigger automatic model escalation.
   - All retries preserve the exact model tier and reasoning depth of the failed attempt unless explicit user consent is requested and granted prior to dispatch.

### 5.1. Factory Conductor (`factory-conductor`, `archetype:conductor`)
- Primary Role: Master orchestrator, workflow coordinator, file compiler.
- Write Surfaces: Scoped target directory and local blackboard.
- Default Model Tier: `inherit`.
- Authorized Skills: `agent-factory`, `agent-memory`, `serial-item-processor`, `supervisor-tree`, `rate-limiter-throttler`, `circuit-breaker`, `dead-letter-queue`, `fork-join`.
- Capabilities:
  - Ingests user instructions, decomposes goals into work items, and registers them in `agent-memory`.
  - Routes tasks across arbitrary target directories.
  - Enforces review gates and retry budgets (maximum 2 retries per step).
  - Compiles final verified artifacts into target locations.

### 5.2. Fidelity & Fluff Skeptic (`fidelity-skeptic`, `archetype:censor`)
- Primary Role: Anti-hallucination auditor, ground-truth fact checker, fluff censor.
- Default Model Tier: `fast`.
- Authorized Skills: `agent-memory`, `design-by-contract`.
- Capabilities:
  - Agent & Skill Audit: Inspects existing external agents for ungrounded tools, vague instructions, and fluff.
  - Document & PRD Audit: Cross-examines requirements against source constraints, flagging ungrounded claims, marketing buzzwords, and hand-waving.
  - Tags items deterministically: `[grounded]`, `[extrapolated]`, `[unverified]`.
  - Emits `verdict:FAIL` when ungrounded parameters, impossible requirements, or fluff remain.

### 5.3. Domain & Knowledge Architect (`domain-architect`, `archetype:modeler`)
- Primary Role: Systems analyst, domain modeler, business strategist.
- Default Model Tier: `high`.
- Authorized Skills: `agent-memory`, `divide-and-conquer`, `actor-model`, `finite-state-machine`, `raft-quorum-consensus`, `fork-join`.
- Capabilities:
  - Agent Synthesis: Extracts taxonomies, capability maps, and atomic skill scopes from raw training or source data.
  - PRD / TZ: Formulates business requirements, user persona boundaries, operational contexts, and functional scope.
  - Brainstorming: Maps conceptual problem spaces, architectural trade-offs, and requirement matrices.
  - Strips fluff, irrelevant chatter, and unsupported assumptions before structuring domain boundaries.

### 5.4. Contract & Data Specifier (`contract-specifier`, `archetype:specifier`)
- Primary Role: Deterministic schema engineer and technical requirements author.
- Default Model Tier: `high`.
- Authorized Skills: `agent-memory`, `design-by-contract`, `finite-state-machine`, `pipes-and-filters`, `actor-model`.
- Capabilities:
  - Agent Synthesis: Authors input/output JSON schemas, state machine transitions, and step-by-step algorithms.
  - Technical Specifications (TZ): Authors formal functional requirements, data schemas, API contracts, and non-functional constraints.
  - Technical Prompts: Defines structural prompt input/output contracts, parsing rules, and negative constraints.
  - Strictly prohibits vague directives (e.g. "analyze carefully", "act appropriately").

### 5.5. Workflow & Prompt Designer (`workflow-designer`, `archetype:synthesizer`)
- Primary Role: Cognitive workflow engineer and lead prompt architect.
- Default Model Tier: `high` / `inherit`.
- Authorized Skills: `agent-memory`, `two-phase-commit`, `saga-transaction-manager`, `copy-on-write`, `idempotency-key-filter`, `event-sourcing`, `lru-context-pruner`.
- Capabilities:
  - System Prompts: Designs production-grade system prompts for any domain using structured scratchpads and chain-of-thought protocols.
  - Few-Shot Compilation: Crafts realistic positive and edge-case negative few-shot examples.
  - Cognitive Scaffolding: Formulates execution loops, tool calling protocols, and fallback strategies.

### 5.6. Feasibility & Executability Critic (`executability-critic`, `archetype:critic`)
- Primary Role: Autonomous execution stress-tester and quality assurance lead.
- Default Model Tier: `high`.
- Authorized Skills: `agent-memory`, `design-by-contract`, `dead-letter-queue`, `circuit-breaker`.
- Capabilities:
  - Stress-Testing: Evaluates whether agent skills, technical specifications, or prompts can be executed autonomously by an LLM or software system without hidden human intuition.
  - Edge Cases: Uncovers circular dependencies, race conditions, unhandled failure states, and missing recovery branches.
  - Quality Contracts: Compiles binary pass/fail Definition of Done (DoD) checklists and test suites (`evals.json`).

### 5.7. Evaluation & Telemetry Optimizer (`eval-ops-optimizer`, `archetype:synthesizer`)
- Primary Role: Autonomous evaluation runner, distributed tracing telemetry analyzer, and dynamic prompt optimization specialist.
- Default Model Tier: `high` / `inherit`.
- Authorized Skills: `agent-memory`, `circuit-breaker`, `dead-letter-queue`, `rate-limiter-throttler`, `design-by-contract`, `pipes-and-filters`, `eval-ops`.
- Capabilities:
  - Automated Evals Runner: Ingests `evals.json` test suites across `.agents`, `.claude`, and `.codex` catalogs; executes test cases in CI/CD pipeline per commit; computes Pass@k statistical metrics over k sample runs using unbiased hypergeometric estimator `Pass@k = 1 - [comb(n - c, k) / comb(n, k)]`; detects accuracy degradation and regressions against baseline; fast-fails CI pipeline on regression threshold violations.
  - Distributed Tracing & Telemetry: Instruments OpenTelemetry GenAI semantic conventions; integrates with Langfuse and Arize Phoenix backends; tracks prompt tokens, completion tokens, total cost, and latency percentiles (p50, p95, p99) per DAG stage; generates step-level error heatmaps and failure distribution profiles.
  - Dynamic Prompt Optimization: Extracts execution trajectories from tracing backends; grades trajectories using G-Eval / LLM-as-a-judge rubrics evaluating factual accuracy, format compliance, and constraint adherence; applies DSPy optimization algorithms (MIPROv2 Bayesian instruction proposal and BootstrapFewShot exemplar compilation); benchmarks candidate prompts against baseline evals before promotion.
  - Quality Gating & Rollback: Strictly prohibits promoting candidate prompts that exhibit lower Pass@1 or higher p95 latency than baseline; enforces rollback checkpoints prior to any prompt mutation.
  - Persists evaluation reports, telemetry digests, and optimization artifacts to `agent-memory` tagged `["handoff", "role:eval-ops-optimizer", "archetype:synthesizer", "wi:<task_id>", "verdict:PASS"]`.

---

## 6. Execution Pipelines and Routing Commands

### 6.1. Pipeline Routing Commands

The factory conductor orchestrates workflows via two dedicated command categories: `/factory` for subagents and skills, and `/doc` for documentation and specifications.

#### 6.1.1. Factory Commands (`/factory`) - Subagents and Skills

| Command | Objective | Output Location |
|:---|:---|:---|
| `/factory init <target_dir> [--profile <core\|full>]` | Deploy foundational subagent pack into target external workspace | `<target_dir>/.agents/` |
| `/factory create <name> --source <path> [--target-dir <path>] [--fast-path]` | Synthesize new autonomous agent with full skills from source | `<target_dir>/.agents/agents/<name>/` |
| `/factory skill <name> --target <agent> --source <path> [--target-dir <path>] [--fast-path]` | Extract and attach atomic skill to an agent in any project | `<target_dir>/.agents/skills/<name>/` |
| `/factory prompt <name> --reqs <path> [--output <path>] [--fast-path]` | Engineer deterministic technical prompt from complex requirements | `<output>` or `prompts/<name>.md` |
| `/factory spike <name> --goal <str> [--target-dir <path>]` | Rapid unconstrained exploratory prototyping before formalization | `<target_dir>/.agents/spikes/<name>/` |
| `/factory review <target_path> [--mode fidelity\|executability\|all] [--fix]` | Audit, stress-test, or refactor an existing agent, skill, or prompt | In-place or audit report |

#### 6.1.2. Documentation Commands (`/doc`) - Specifications and Ideation

| Command | Objective | Output Location |
|:---|:---|:---|
| `/doc <type> <subject> [--source <path>] [--output <path>] [--fast-path]` | Generate formal documentation (`prd`, `tz`, `adr`, `task`) | `<output>` or `docs/<type>/` |
| `/doc brainstorm <topic> [--source <path>] [--output <path>]` | Run multi-agent structured ideation and trade-off analysis | `<output>` or `docs/brainstorming/` |
| `/doc review <target_path> [--mode fidelity\|executability\|all] [--fix]` | Audit, stress-test, or refactor formal documentation and specs | In-place or audit report |

#### 6.1.3. Command Normalization and Grammar Specification

The conductor accepts commands either from chat slash syntax (`/factory ...`, `/doc ...`) or CLI invocations. Raw invocations are deterministically parsed and normalized into the canonical JSON Input Contract:

| Invocation Syntax | Normalized `command` | Mandatory Extracted Parameters | Optional Flags & Defaults |
|:---|:---|:---|:---|
| `/factory init <target_dir> [--profile <core\|full>]` | `"init"` | `target_dir: <path>` | `profile: "core"` (default: `"core"`) |
| `/factory create <name> --source <path> [--target-dir <path>] [--fast-path]` | `"create"` | `name: <str>`, `source: <path>` | `target_dir: <path>` (default: `"."`), `fast_path: false` |
| `/factory skill <name> --target <agent> --source <path> [--target-dir <path>] [--fast-path]` | `"skill"` | `name: <str>`, `target: <str>`, `source: <path>` | `target_dir: <path>` (default: `"."`), `fast_path: false` |
| `/factory prompt <name> --reqs <path> [--output <path>] [--fast-path]` | `"prompt"` | `name: <str>`, `reqs: <path>` | `output: <path>` (default: `prompts/<name>.md`), `fast_path: false` |
| `/factory spike <name> --goal <str> [--target-dir <path>]` | `"spike"` | `name: <str>`, `goal: <str>` | `target_dir: <path>` (default: `"."`) |
| `/factory review <target_path> [--mode <mode>] [--fix]` | `"review"` | `target_path: <path>` | `mode: "all"`, `fix: false` |
| `/doc <type> <subject> [--source <path>] [--output <path>] [--fast-path]` | `"doc"` | `doc_type: "<type>"`, `subject: <str>` | `source: <path>`, `output: <path>`, `fast_path: false` |
| `/doc brainstorm <topic> [--source <path>] [--output <path>]` | `"brainstorm"` | `topic: <str>` | `source: <path>`, `output: <path>` |
| `/doc review <target_path> [--mode <mode>] [--fix]` | `"review"` | `target_path: <path>` | `mode: "all"`, `fix: false` |

##### Grammar Normalization Rules
1. **Positional Arguments**: Positional values are assigned strictly in the sequence declared in the syntax table.
2. **Flag Extraction**: Key-value pairs (`--flag value`) and boolean switches (`--fix`, `--fast-path`) are stripped and mapped to corresponding JSON properties.
3. **Enum Validation**:
   - `doc_type`: Must be one of `["prd", "tz", "adr", "task"]`.
   - `profile`: Must be one of `["core", "full"]` (defaults to `"core"`).
   - `mode`: Must be one of `["fidelity", "executability", "all"]` (defaults to `"all"`).
4. **Syntax Fault Handling**: Unrecognized verbs, missing required positional arguments, or invalid enum values halt execution immediately at Step 1.3 with `status = "INPUT_INVALID"` and an explanatory blocker object, before any task ID is minted.

---

### 6.2. Universal 6-Stage DAG Pipeline (`/factory skill`, `/factory create`, `/doc`)

All analytical and synthesis tasks execute the universal 6-stage lifecycle:

```text
 Stage 1: Sanitize & Ground       (fidelity-skeptic, censor, tier:fast)
              |
              v
 Stage 2: Model & Scope           (domain-architect, modeler, tier:high)
              |
              v
 Stage 3: Specify & Contract      (contract-specifier, specifier, tier:high)
              |
              v
 Stage 4: Synthesize & Assemble   (workflow-designer, synthesizer, tier:high)
              |
              v
 Stage 5: Adversarial Audit (DoD) (executability-critic, critic, tier:high) [MANDATORY GATE]
              |
              v (verdict: PASS)
 Stage 6: Compile & Persist       (factory-conductor, conductor, tier:inherit)
```

#### Preflight Checks (Fail-Fast)
Before allocating state, creating work-item records, or dispatching specialists, the conductor executes three preflight assertions. If any assertion fails, the conductor halts immediately with `status = "PREFLIGHT_FAILED"`, sets `blocker = { check: "<name>", detail: "<reason>" }`, `task_id = null`, and `stage_trace = []`:
1. **Blackboard Probe**: Issues an ephemeral test record with tag `preflight:probe` and confirms successful read, then immediately soft-retracts it via `update_memory(..., "status:obsolete")` (or invokes `delete_memory`). If `agent-memory` is unreachable, locked, or misconfigured, halts with `check = "blackboard"`.
2. **Transport Adapter Assertion**: Verifies that at least one viable transport adapter from Section 4.3 (Native Dispatch, Pointer Transport Router, In-Process Partitioning, or CLI Driver) is functional in the current runtime environment. If no delegation mechanism is available, halts with `check = "subagent_dispatch"`.
3. **Target Path Hygiene**: Validates that target directory paths resolve to writable locations, have existing parent directories, and do not collide with forbidden root paths. If unwritable, halts with `check = "target_path"`.

#### Circuit Breaker & Retry Protocol
- Each stage S runs with `attempt:0`.
- If stage S returns `verdict:FAIL`, defect traces are recorded in `agent-memory`.
- If `attempt < 2`:
  - `attempt = attempt + 1`.
  - Resolve retry cognitive tier per Section 5.0.1:
    - If an explicit `--model` override was supplied: hold that exact tier fixed across all retries; automatic escalation is strictly prohibited (`NO_AUTO_ESCALATION_ON_OVERRIDE = TRUE`).
    - In strict-governance / explicit-consent mode: preserve the exact model tier of the failed attempt; escalation requires explicit user approval.
    - In default autonomous mode: if the previous attempt ran on `fast`, escalate to `high` for `attempt:1`; dispatches already at `high` hold at `high` without further escalation.
  - Re-dispatch stage S with defect pointer attached.
- If `attempt == 2` fails:
  - Trip circuit breaker: set status to `BLOCKED`.
  - Pause pipeline immediately and report exact blocker to user gateway.
  - Zero disk writes authorized.

### 6.2.1. Stage 6 (Compile & Persist) Conductor-Native Execution Contract

Stage 6 (`compile_persist`) is an in-process operation executed directly by `factory-conductor`. It is NOT delegated to an external subagent, and no child dispatch pointer is emitted.

#### Preconditions (Requires)
1. **Stage 5 Adversarial Audit Passed**: Stage 5 (`executability-critic`) must have returned `verdict:PASS` and satisfied `pro_validated == true`.
2. **Zero Prior Disk Writes**: The conductor strictly enforces that zero destination files have been created or modified prior to Stage 6 execution.
3. **Verified Handoff Payloads**: Validated output payloads from Stage 4 (`workflow-designer`) and Stage 5 must be present in Blackboard memory.

#### Execution Procedure
1. **Payload Ingestion**: Conductor retrieves verified artifact payloads from Stage 4 and Stage 5 via Blackboard memory pointers.
2. **Two-Phase Atomic Staging**: Conductor executes file writes through the Atomic Staging and Compensating Rollback Protocol (Section 6.2.2).
3. **Blackboard Terminal Transition**:
   - Applies the Retract-Then-Supersede write protocol to transition `pipeline-state` to `status:success`.
   - Stamps the root `work-item` entry with `status:success` via `update_memory`.
4. **Handoff & Trace Recording**:
   - Appends completion entry to `stage_trace`:
     ```json
     {
       "stage": "compile_persist",
       "archetype": null,
       "secondary_archetype": null,
       "attempt": 0,
       "model_used": "n/a",
       "verdict": "PASS",
       "pro_validated": false
     }
     ```
   - Sets terminal status to `SUCCESS` and populates `output_paths` with the absolute paths of all persisted files.

### 6.2.2. Atomic Staging, Idempotency, and Compensating Rollback Protocol

To prevent dirty partial writes, broken states, and half-committed files on disk failure or unexpected interruption during Stage 6 persistence:

#### Phase 1: Isolated Staging
- The conductor writes all generated artifacts into an isolated staging directory:
  `<target_dir>/.agents/staging/<task_id>/`
- Destination files remain untouched while staging writes occur.

#### Phase 2: Pre-Commit Verification Gate
Before any file is promoted to its final destination, the conductor runs three validation checks on staged files:
1. **Completeness & Non-Empty**: All required output files exist and file size > 0 bytes.
2. **7-Bit ASCII Cleanliness**: Asserts zero non-ASCII bytes and zero book typography across all generated source code, schemas, and markdown files.
3. **Syntax & Schema Conformance**: JSON files must parse cleanly; YAML configurations must validate against declared schemas.

#### Phase 3: Atomic Promotion
- If all staged files pass verification, the conductor promotes files from staging to target paths using atomic move / rename operations.
- If overwriting pre-existing files, the conductor first journals original copies into `<target_dir>/.agents/staging/<task_id>/backup/`.
- Once all files are promoted, the staging directory is cleanly unlinked.

#### Compensating Rollback Procedure (On Write Failure)
If any disk error, permissions fault, or verification check fails during Phase 1, 2, or 3:
1. **LIFO Rollback**: Conductor restores any overwritten files from the backup journal.
2. **Staging Cleanup**: Purges the staging directory to leave the target workspace completely clean.
3. **Defect Logging**: Records an unrecoverable defect trace in `agent-memory` with tags `[defect, wi:<task_id>, stage:compile_persist]`.
4. **Terminal Blocker Transition**:
   - Retracts `pipeline-state` and marks it `status:blocked`.
   - Stamps root `work-item` as `status:blocked`.
   - Halts with `status = "BLOCKED"` and `blocker = { stage: "compile_persist", attempts_exhausted: false, defect_trace_memory_id: "<id>" }`.

#### Idempotency Key Semantics
Every execution generates a deterministic idempotency key from `hash(command, target_dir, name, source_hash)`. If a command is re-run with the same key on a previously successful task, the conductor returns the existing cached result without re-executing mutations.

### 6.2.3. Hybrid Orchestration: Fast-Path vs Full-DAG Routing

To balance deterministic rigor against token latency and iteration velocity, the orchestrator implements a dual-mode routing classifier:

1. **Routing Classification Matrix**:
   - **Full-DAG Execution (Default)**:
     - *Triggers*: New agent/skill synthesis (`create`, `skill`), architectural specifications (`doc tz`, `doc prd`), cross-module refactors, or operations without the `--fast-path` flag.
     - *Pipeline*: Full 6-stage lifecycle (Stages 1 -> 2 -> 3 -> 4 -> 5 -> 6).
   - **Fast-Path Execution (`--fast-path` flag or Tactical Invocations)**:
     - *Triggers*: Explicit `--fast-path` flag, bounded single-function fixes, prompt wording adjustments, or minor documentation errata.
     - *Pipeline*: Bypasses Stages 1-3 (Sanitize & Ground, Model & Scope, Specify & Contract); dispatches directly to Stage 4 (Synthesize & Assemble).
     - *Non-Negotiable Quality Gate Invariant*: **Stage 5 (Adversarial Audit / DoD verification by `executability-critic`) is NEVER skipped**. Regardless of whether synthesis took 5 seconds on Fast-Path or 5 minutes on Full-DAG, no artifact may be promoted to Stage 6 persistence without an independent `verdict:PASS` from Stage 5.

2. **Fast-Path State and Blackboard Stamping**:
   - On Fast-Path runs, the conductor registers the task in Blackboard tagged `wi:<task_id>`, `mode:fast-path`.
   - `stage_trace` records `{ stage: "sanitize_ground", status: "SKIPPED" }`, `{ stage: "model_scope", status: "SKIPPED" }`, `{ stage: "specify_contract", status: "SKIPPED" }` with `model_used: "n/a"`, `verdict: "PASS"`, `pro_validated: false`.

### 6.2.4. Stage 4 Micro-Subagent Delegation Protocol (On-the-Fly Workers)

During Stage 4 (Synthesize & Assemble), the designated synthesizer (`workflow-designer` or domain specialist) is authorized to spawn ephemeral micro-subagents on-the-fly to decompose complex synthesis tasks into atomic units without polluting the macro DAG:

1. **Micro-Worker Archetypes & Capabilities**:
   - `worker:search` (`tier:fast`): Explores local code repositories, reads documentation, or traces symbol definitions.
   - `worker:draft` (`tier:inherit`): Generates candidate code or text blocks against schemas provided by Stage 3.
   - `worker:linter-fixer` (`tier:fast`): Applies deterministic formatting, fixes syntax errors, and validates 7-bit ASCII constraints.
2. **Context and Boundary Isolation**:
   - Micro-workers execute in transient context windows. They receive only the specific leaf-task instruction and reference snippets.
   - Micro-workers MUST NOT write directly to the target destination workspace or mutate the Blackboard's root work-item.
   - All micro-worker outputs return to the Stage 4 synthesizer in-session.
3. **Consolidation and Stage Handoff**:
   - The Stage 4 synthesizer reviews, verifies, and consolidates micro-worker outputs into the final staged artifact.
   - Synthesizer persists a single coherent handoff record to `agent-memory` tagged `[handoff, role:workflow-designer, wi:<task_id>, stage:synthesize_assemble, verdict:PASS]`. The macro DAG sees only a clean, unified Stage 4 outcome.

### 6.2.5. Spike-to-Formalize Lifecycle (`/factory spike`)

For exploratory discovery when requirements are underspecified and formal sources of truth do not yet exist:

1. **Phase 1: Exploratory Spike (`/factory spike <name> --goal <str>`)**:
   - Conductor launches an unconstrained ephemeral agent in an isolated scratchpad workspace (`<target_dir>/.agents/spikes/<name>/`).
   - The agent rapidly experiments, tests libraries, crafts mockups, and validates technical feasibility with zero gate friction (bypassing `fidelity-skeptic` and schema checks).
   - The output of Phase 1 is a working prototype accompanied by a `SPIKE_SUMMARY.md` documenting discovered constraints, APIs, and edge cases.
2. **Phase 2: Formalization Pipeline**:
   - Once the spike is validated, the developer or conductor feeds the spike directory into the formal factory pipeline:
     ```bash
     /factory create <name> --source <target_dir>/.agents/spikes/<name>/ --target-dir <target_dir>
     ```
   - The factory treats the spike artifacts as raw source material: `fidelity-skeptic` strips hacks, `domain-architect` models formal boundaries, `contract-specifier` authors rigid schemas, and `executability-critic` authors regression evals.

### 6.2.6. Hierarchical OpenTelemetry Tracing for Dynamic Subagents

To maintain complete observability across both macro DAG stages and micro-worker invocations:

1. **Span Hierarchy**:
   - **Root Span**: Encompasses the entire work item (`task_id: FACT-YYYY-NNN`).
   - **Stage Spans**: Child spans corresponding to Stages 1 through 6 (`stage:sanitize_ground`, `stage:synthesize_assemble`, etc.).
   - **Micro-Worker Spans**: Internal child spans (`span_kind: "internal"`) nested under Stage 4, tagged with `worker_role`, `worker_archetype`, prompt tokens, completion tokens, and latency.
2. **Telemetry Export**:
   - Spans are written to local JSONL logs (`telemetry_logs/`) and exported via OTLP / Langfuse / Phoenix.
   - `telemetry_report.py` visualizes both DAG stage latency and micro-worker token consumption in the stage error and latency heatmap.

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
Phase 4: Serially Drive Remaining 18 Skills
         (strictly step-by-step via serial-item-processor)
```

1. **Phase 1: Core Subagents & Rules Deployment**:
   - Scaffolds `.agents/agents/` and `.agents/rules/`.
   - Deploys the specialized subagent persona prompts (`factory-conductor.md`, `fidelity-skeptic.md`, `domain-architect.md`, `contract-specifier.md`, `workflow-designer.md`, `executability-critic.md`, `eval-ops-optimizer.md`).
   - Deploys `.agents/rules/operational_integrity.md` and `.agents/rules/mandatory_conductor_delegation.md` enforcing the no-bypass mandate.

2. **Phase 2: System Infrastructure & Orchestrator Meta-Skills**:
   - Deploys `.agents/skills/agent-memory/SKILL.md` (the Semantic Blackboard MCP protocol).
   - Deploys `.agents/skills/agent-factory/SKILL.md` and `references/` (the master orchestrator runbook and policies).
   - These two skills enable multi-agent A2A pointer coordination and DAG execution.

3. **Phase 3: Sequential Execution Driver Skill**:
   - Compiles `.agents/skills/serial-item-processor/` from `sources/init/serial_item_processor.md`.
   - This skill is established prior to any batch or domain skill operations to provide strict single-item isolation semantics.

4. **Phase 4: Serial Execution of All Remaining Skills**:
   - All subsequent compilation, synthesis, and upgrade operations MUST be driven strictly through the `serial-item-processor` skill.
   - Iterates through the remaining 18 architectural and operational skills from `sources/init/` and `sources/` one by one, executing the full 6-stage DAG pipeline with zero lookahead, isolated working context, and verified Stage 5 DoD gates.

---

### 6.4. Pack Deployment Profiles & Conflict Handling

When deploying into target external workspaces via `/factory init <target_dir> [--profile <core|full>]`:

#### 6.4.1. Profile Definitions
- **`core` Profile (Default)**:
  - Deploys `.agents/` runtime layout, `.agents/agents/` (core subagents), `.agents/rules/` (`operational_integrity.md`, `mandatory_conductor_delegation.md`).
  - Configures `.agents/plugins/agent-memory/` and initializes `.agents/data/memory.db`.
  - Deploys foundational operational skills: `agent-memory`, `agent-factory`, and `serial-item-processor`.
  - Seeds the Role-Based Skill Access Control Matrix into the Blackboard database.
- **`full` Profile**:
  - Deploys all items from the `core` profile.
  - Deploys the full precompiled catalog of all 21 foundational and operational pattern skills into `<target_dir>/.agents/skills/`.
  - Indexes all 21 skills in Blackboard tagged `catalog:skill`, `skill:<name>`, `role:<authorized_role>`, and `archetype:<authorized_archetype>`.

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

### 6.5. Conductor Input and Output Schema Contracts

#### 6.5.1. Input Contract Schema (`AgentFactoryConductorInput`)
```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "title": "AgentFactoryConductorInput",
  "type": "object",
  "required": ["command"],
  "additionalProperties": false,
  "properties": {
    "command": {
      "type": "string",
      "enum": ["init", "create", "skill", "review", "doc", "prompt", "brainstorm", "spike"]
    },
    "target_dir": { "type": "string", "minLength": 1 },
    "profile": { "type": "string", "enum": ["core", "full"] },
    "name": { "type": "string", "minLength": 1 },
    "goal": { "type": "string", "minLength": 1 },
    "source": { "type": "string", "minLength": 1 },
    "target": { "type": "string", "minLength": 1 },
    "target_path": { "type": "string", "minLength": 1 },
    "mode": { "type": "string", "enum": ["fidelity", "executability", "all"] },
    "fix": { "type": "boolean", "default": false },
    "fast_path": { "type": "boolean", "default": false },
    "doc_type": { "type": "string", "enum": ["prd", "tz", "adr", "task"] },
    "subject": { "type": "string", "minLength": 1 },
    "output": { "type": "string", "minLength": 1 },
    "reqs": { "type": "string", "minLength": 1 },
    "topic": { "type": "string", "minLength": 1 },
    "model": { "type": "string", "enum": ["high", "fast"] }
  },
  "allOf": [
    { "if": { "properties": { "command": { "const": "init" } } }, "then": { "required": ["target_dir"] } },
    { "if": { "properties": { "command": { "const": "create" } } }, "then": { "required": ["name", "source"] } },
    { "if": { "properties": { "command": { "const": "skill" } } }, "then": { "required": ["name", "target", "source"] } },
    { "if": { "properties": { "command": { "const": "review" } } }, "then": { "required": ["target_path"] } },
    { "if": { "properties": { "command": { "const": "doc" } } }, "then": { "required": ["doc_type", "subject"] } },
    { "if": { "properties": { "command": { "const": "prompt" } } }, "then": { "required": ["name", "reqs"] } },
    { "if": { "properties": { "command": { "const": "brainstorm" } } }, "then": { "required": ["topic"] } },
    { "if": { "properties": { "command": { "const": "spike" } } }, "then": { "required": ["name", "goal"] } }
  ]
}
```

#### 6.5.2. Output Contract Schema (`AgentFactoryConductorOutput`)
```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "title": "AgentFactoryConductorOutput",
  "type": "object",
  "required": ["status"],
  "properties": {
    "status": {
      "type": "string",
      "enum": ["SUCCESS", "BLOCKED", "INPUT_INVALID", "PREFLIGHT_FAILED", "ROUTE_REQUIRED"]
    },
    "command": {
      "type": "string",
      "enum": ["init", "create", "skill", "review", "doc", "prompt", "brainstorm", "spike"]
    },
    "task_id": { "type": ["string", "null"] },
    "stage_trace": {
      "type": "array",
      "items": {
        "type": "object",
        "required": ["stage", "archetype", "secondary_archetype", "attempt", "model_used", "verdict", "pro_validated"],
        "properties": {
          "stage": {
            "type": "string",
            "enum": ["sanitize_ground", "model_scope", "specify_contract", "synthesize_assemble", "adversarial_audit", "compile_persist"]
          },
          "archetype": { "type": ["string", "null"], "enum": ["censor", "modeler", "specifier", "synthesizer", "critic", "executor", null] },
          "secondary_archetype": { "type": ["string", "null"], "enum": ["censor", "modeler", "specifier", "synthesizer", "critic", "executor", null] },
          "attempt": { "type": "integer", "minimum": 0, "maximum": 2 },
          "model_used": { "type": "string" },
          "verdict": { "type": "string", "enum": ["PASS", "FAIL"] },
          "status": { "type": "string", "enum": ["EXECUTED", "SKIPPED"] },
          "pro_validated": { "type": "boolean" }
        }
      }
    },
    "blocker": {
      "type": ["object", "null"],
      "properties": {
        "stage": { "type": "string" },
        "check": { "type": "string" },
        "attempts_exhausted": { "type": "boolean" },
        "defect_trace_memory_id": { "type": ["string", "null"] },
        "detail": { "type": "string" }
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
    {
      "if": { "properties": { "status": { "enum": ["INPUT_INVALID", "PREFLIGHT_FAILED"] } } },
      "then": {
        "properties": {
          "task_id": { "const": null },
          "stage_trace": { "type": "array", "maxItems": 0 }
        },
        "required": ["status", "blocker"]
      }
    },
    {
      "if": { "properties": { "status": { "enum": ["SUCCESS", "BLOCKED"] } } },
      "then": { "required": ["task_id", "stage_trace"] }
    },
    {
      "if": { "properties": { "status": { "const": "ROUTE_REQUIRED" } } },
      "then": { "required": ["task_id", "memory_pointers"] }
    }
  ]
}
```

---

## 7. Architectural Skill Catalog & Access Matrix

### 7.1. Complete Architectural & Operational Skill Catalog

The factory includes 21 foundational and operational pattern skills in `.agents/skills/`. Their canonical specifications reside in `sources/init/<skill_name>.md` and `sources/`:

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
| `eval-ops` | `sources/eval_telemetry_optimizer_reqs.md` | Unbiased Pass@k calculation, OpenTelemetry GenAI tracing, latency percentiles, error heatmaps, DSPy MIPROv2 prompt optimization, regression rollback gating | `synthesizer` | `eval-ops-optimizer` |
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
| `eval-ops-optimizer` | `archetype:synthesizer` | `agent-memory`, `circuit-breaker`, `dead-letter-queue`, `rate-limiter-throttler`, `design-by-contract`, `pipes-and-filters`, `eval-ops` |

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
Populate `.agents/agents/` with definitions for `factory-conductor.md`, `fidelity-skeptic.md`, `domain-architect.md`, `contract-specifier.md`, `workflow-designer.md`, `executability-critic.md`, and `eval-ops-optimizer.md`. Deploy `.agents/rules/operational_integrity.md` and `.agents/rules/mandatory_conductor_delegation.md`.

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
Activate the `serial-item-processor` skill to iterate over the remaining 18 specifications in `sources/init/` and `sources/` in strict sequence (`STRICT_SERIAL`, `NO_LOOKAHEAD`, `NO_BATCHING`):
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

# Operational Evals, Telemetry, and Dynamic Optimization
# 9. Execute automated evaluation suites across catalogs with regression tracking
python3 scripts/evals_runner.py --runs 3 --executor my_evals:execute

# 10. Generate DAG stage latency percentiles and error heatmap from telemetry traces
python3 scripts/telemetry_report.py --telemetry-dir telemetry_logs

# 11. Run dynamic prompt optimization with DSPy MIPROv2 and safe rollback
python3 scripts/prompt_optimizer.py --agent eval-ops-optimizer --use-dspy
```
