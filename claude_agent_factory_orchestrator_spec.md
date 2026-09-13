# Claude Agent Factory and Semantic A2A Orchestrator Specification

This document is the Claude Code adaptation of `agent_factory_orchestrator_spec.md`. The original specification is preserved unchanged. This document is the authoritative clean-slate deployment specification for the Claude Code runtime in this workspace, grounded in the pack actually deployed under `.claude/`.

Where this document's mechanics diverge from `codex_agent_factory_orchestrator_spec.md` (the sibling Codex adaptation), the divergence is called out explicitly rather than silently copied, because the deployed `.claude` pack made independent, Claude Code-idiomatic design choices in a few places (Section 2.1). The command surface (Section 6.1) and the JIT `assigned_skills` mechanism (Section 4.1, Section 7.3) both match the generic/Codex specifications: `.claude/commands/` carries two native slash commands, `factory.md` and `doc.md`, not a single unified dispatcher, and every dispatch pointer carries a real, computed `assigned_skills` field that each subagent loads via the Skill tool.

## 1. Overview

This specification formalizes an integrated, multi-purpose engine for synthesizing autonomous AI agents, executable skills, system prompts, and technical documentation. Beyond software development, this subagent team operates across external projects, system audits, product architecture, technical prompt engineering, and structured brainstorming.

Inter-agent communication operates on a Semantic Agent-to-Agent (A2A) Blackboard Protocol backed by a Model Context Protocol (MCP) memory server (`agent-memory`). Instead of passing bloated context across LLM calls or polluting the user session, subagents exchange lightweight pointer references (`task_id`, `memory_id`). Shared working state, handoffs, and verification verdicts persist in a centralized or workspace-scoped SQLite database.

The user chat session acts strictly as a detached Thin Gateway. Claude Code remains the runtime coordinator and uses native Claude Code custom subagents (`.claude/agents/*.md`, dispatched through the Agent tool), a project skill catalog (`.claude/skills/*/SKILL.md`), two project slash commands (`.claude/commands/factory.md`, `.claude/commands/doc.md`), and MCP servers declared in `.mcp.json`.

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

### 2.1. Claude Engine Runtime Layout (`.claude/`)
```text
.claude/
|-- settings.local.json                 <- Enables the agent-memory MCP server for this project
|-- commands/
|   |-- factory.md                      <- Native Claude Code slash command: /factory dispatcher
|   \-- doc.md                          <- Native Claude Code slash command: /doc dispatcher
|-- agents/                             <- Native Claude Code custom subagent definitions
|   |-- factory-conductor.md
|   |-- domain-architect.md
|   |-- contract-specifier.md
|   |-- workflow-designer.md
|   |-- fidelity-skeptic.md
|   \-- executability-critic.md
\-- skills/                             <- Active Claude Code skills (SKILL.md discovered via the Skill tool)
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

The shared Blackboard database is not part of the Claude runtime directory. Claude Code connects to the pre-existing exact path `.agents/data/memory.db` through the `agent-memory` MCP server declared in the project's `.mcp.json` (Section 3.2), enabled per-project in `.claude/settings.local.json`.

**Two commands, one shared engine.** Unlike a design that would give `doc`/`brainstorm` their own independent orchestration logic, `.claude/commands/factory.md` and `.claude/commands/doc.md` are two thin entry points that both load the same `.claude/skills/agent-factory/SKILL.md` runbook and drive the same universal 6-stage DAG (Section 6). They differ only in which subset of the `command` enum each one is allowed to dispatch (Section 6.1); `review` is reachable from both, since a review is a review regardless of whether the target is an agent/skill/prompt or a document.

**Governance loading differs from Codex.** Codex auto-loads project governance from `AGENTS.md` files in its instruction hierarchy (see `codex_agent_factory_orchestrator_spec.md` Section 2.1). Claude Code's native auto-loaded project memory file is `CLAUDE.md`, not `AGENTS.md` — this project's root `AGENTS.md` is not automatically read by a Claude Code session. The `.claude` pack therefore does not depend on `AGENTS.md` auto-loading: the no-bypass mandate, the retry/circuit-breaker budget, and the protected-`.agents`/`.codex` rule are embedded directly in `.claude/commands/factory.md` and `.claude/commands/doc.md` ("Scope and safety"), in each `.claude/agents/*.md`'s "Operational Boundaries" section, and in `.claude/skills/agent-factory/SKILL.md`'s "Rules" section, so the pack is self-governing regardless of which top-level memory file a given session loaded. A root `CLAUDE.md` (Section 2.1.1) additionally mirrors this governance for session-wide auto-load, for parity with `.agents/rules/operational_integrity.md`.

#### 2.1.1. Root Governance File (`CLAUDE.md`)

Unlike the Codex pack, which relies on `AGENTS.md` auto-loading, the Claude pack keeps a root `CLAUDE.md` that Claude Code auto-loads for every session in this workspace. It restates the operational-integrity mandate from `.agents/rules/operational_integrity.md` in Claude Code terms (no bypassing `/factory`- or `/doc`-routed subagents, no recursive dispatch fabrication, 7-bit ASCII / no Cyrillic in repository files, `.agents`/`.codex` are read-only reference trees from `.claude`'s perspective). This file is workspace-wide, not `.claude`-pack-scoped, matching the fact that `.agents/rules/operational_integrity.md` is also workspace-wide guidance rather than a per-pack file.

Each file in `.claude/agents/` is a native Claude Code subagent definition: YAML frontmatter with required `name` and `description` fields, an explicit `tools` allowlist (comma-separated tool names, including the `mcp__agent-memory__*` tool family), and a `model` field. The current pack baseline is `model: inherit` for all 6 roles — every subagent runs at the invoking session's model by default, with per-dispatch overrides resolved dynamically (Section 6.2, `references/model_policy.md`) rather than fixed per role in frontmatter. This is a deliberate difference from the generic specification's fixed `flash`/`pro`/`inherit` defaults per role (Section 5 below).

**Dispatch topology constraint.** None of the 6 subagent frontmatter files grant the Agent/Task tool, and `factory-conductor`'s own tool list (`mcp__agent-memory__*`, `Read`, `Write`, `Edit`, `Glob`, `Grep`, `Bash`) does not include it either. Claude Code subagents cannot recursively dispatch other subagents. In practice this means the actual fan-out described in Section 5-6 (the top-level session invoking `domain-architect`, `contract-specifier`, `workflow-designer`, `fidelity-skeptic`, `executability-critic` one stage at a time) is performed by the **top-level Claude Code session** reading `.claude/commands/factory.md` or `.claude/commands/doc.md` and `.claude/skills/agent-factory/SKILL.md`, not by a recursively-dispatched `factory-conductor` subagent. `factory-conductor`'s own direct file/Bash/Blackboard actions (Stage 6 Compile & Persist, and any `archetype:executor`-class work, which has no dedicated exemplar per `references/archetypes.md`) are likewise performed at the top level or via a single non-recursive `factory-conductor` dispatch, never via a subagent that then tries to call the Agent tool itself.

The six required core agent files are `.claude/agents/factory-conductor.md`, `.claude/agents/fidelity-skeptic.md`, `.claude/agents/domain-architect.md`, `.claude/agents/contract-specifier.md`, `.claude/agents/workflow-designer.md`, and `.claude/agents/executability-critic.md`.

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

### 2.3. Target Project Output Layout for Claude Code
All operations accept an explicit `--target-dir` or `--output` path. Target projects can be initialized with standard agent directories, individual skills, or documentation sets without requiring local installation of the factory runtime:
```text
<target-project-root>/
|-- .claude/
|   |-- settings.local.json
|   |-- commands/
|   |   |-- factory.md
|   |   \-- doc.md
|   |-- agents/
|   |   \-- <agent-name>.md
|   \-- skills/
|       \-- <skill-name>/
|           |-- SKILL.md
|           \-- evals.json
|-- .agents/
|   \-- data/
|       \-- memory.db                  <- existing shared Blackboard database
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

### 3.2. Claude Code MCP Server Configuration: `.mcp.json` (project root)
```json
{
  "mcpServers": {
    "agent-memory": {
      "command": "memorygraph",
      "args": ["--backend", "sqlite", "--profile", "extended"],
      "env": {
        "MEMORY_SQLITE_PATH": "/absolute/path/to/workspace/.agents/data/memory.db",
        "MEMORY_LOG_LEVEL": "WARNING"
      }
    }
  }
}
```

Replace `/absolute/path/to/workspace` with the actual workspace path. Do not use `/tmp`, an in-memory backend, a per-agent path, or a per-session path.

Claude Code does not enable project-declared MCP servers by default; `.claude/settings.local.json` must opt in:
```json
{
  "enableAllProjectMcpServers": true,
  "enabledMcpjsonServers": ["agent-memory"]
}
```
Without this file (or an equivalent explicit approval), the `agent-memory` tools declared in `.mcp.json` are not exposed to the session, and every subagent's `mcp__agent-memory__*` tool grant is inert.

### 3.4. Shared Database Path Mandate (Claude Code, OpenAI Codex, Antigravity Portability)

> [!IMPORTANT]
> **Single Shared Database Mandate across ALL Agent Runtimes**:
> When deploying or running the subagent pack under **Claude Code**, **OpenAI Codex**, **Antigravity**, or any external agent runtime, the SQLite database file MUST be configured to the exact single shared path:
> `${WORKSPACE_ROOT}/.agents/data/memory.db`.
>
> 1. **Zero Isolated Sandboxes**: DO NOT allocate per-agent, per-session, or ephemeral in-memory databases in temporary directories (`/tmp/` or private scratchpads).
> 2. **Shared State Access**: All 6 subagents (`factory-conductor`, `fidelity-skeptic`, `domain-architect`, `contract-specifier`, `workflow-designer`, `executability-critic`) must connect to this **exact identical database file**.
> 3. **Pointer Resolution**: If an agent runs against a separated or private database file, pointer dispatches (`memory_id`, `task_id`) will fail across agent boundaries, causing immediate pipeline stalls.

Claude runtime protection rule: the `.claude` pack MUST NOT create, copy, move, delete, migrate, or rewrite anything under `.agents/` or `.codex/`. It may connect to `.agents/data/memory.db` only through the `agent-memory` MCP server declared in `.mcp.json`; both `.agents/agents/` and `.codex/agents/` may be read as reference only (this specification itself was authored by reading, never writing, those two trees). If the database is missing or inaccessible, deployment stops with `BLOCKED` and requests external provisioning; it must not create a replacement database elsewhere. `.claude/commands/factory.md` and `.claude/commands/doc.md` ("Scope and safety") and `.claude/skills/agent-factory/SKILL.md` (Execution Algorithm Step 2.2-2.3) enforce this at the input-validation layer: any resolved write target under `.agents` or `.codex` fails with `status = "INPUT_INVALID"` before any dispatch occurs.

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

---

## 4. Semantic A2A Protocol

### 4.1. Pointer-Based Dispatch
Subagent dispatches transmit lightweight pointer references to avoid inline data duplication. This is the exact field set the deployed `.claude` pack uses (`.claude/skills/agent-factory/references/blackboard.md`), including the `assigned_skills` JIT allotment field (Section 7.3):
```json
{
  "task_id": "FACT-2026-001",
  "memory_id": "mem_01JH8Q72XYZ",
  "caller_role": "factory-conductor",
  "target_role": "domain-architect",
  "action_mode": "DECOMPOSE_DOMAIN",
  "target_dir": "/absolute/path/to/external/project",
  "assigned_skills": ["agent-memory", "divide-and-conquer"]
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
- Base Claude configuration: `model: inherit` in `.claude/agents/factory-conductor.md`; per-dispatch overrides resolved via `--model pro|fast` (Agent-tool `opus`/`haiku`) or escalation-on-failure, per `references/model_policy.md`.
- Authorized Skills (Section 7.2 row, real `assigned_skills` per Section 7.3): `agent-factory`, `agent-memory`, `serial-item-processor`, `supervisor-tree`, `rate-limiter-throttler`, `circuit-breaker`, `dead-letter-queue`, `fork-join`.
- Capabilities:
  - Ingests user instructions, decomposes goals into work items, and registers them in `agent-memory`.
  - Routes tasks across arbitrary target directories.
  - Enforces review gates and retry budgets (maximum 2 retries per step).
  - Compiles final verified artifacts into target locations.
  - Performs `archetype:executor`-class direct work itself (no dedicated exemplar subagent exists for that archetype in this pack).

### 5.2. Fidelity & Fluff Skeptic (`fidelity-skeptic`, `archetype:censor`)
- Primary Role: Anti-hallucination auditor, ground-truth fact checker, fluff censor.
- Base Claude configuration: `model: inherit` in `.claude/agents/fidelity-skeptic.md`, escalating to `opus` on a failed `attempt:0` per `references/model_policy.md`.
- Authorized Skills: `agent-memory`, `design-by-contract`.
- Capabilities:
  - Agent & Skill Audit: Inspects existing external agents for ungrounded tools, vague instructions, and fluff.
  - Document & PRD Audit: Cross-examines requirements against source constraints, flagging ungrounded claims, marketing buzzwords, and hand-waving.
  - Tags items deterministically: `[grounded]`, `[extrapolated]`, `[unverified]`.
  - Emits `verdict:FAIL` when ungrounded parameters, impossible requirements, or fluff remain.

### 5.3. Domain & Knowledge Architect (`domain-architect`, `archetype:modeler`)
- Primary Role: Systems analyst, domain modeler, business strategist.
- Base Claude configuration: `model: inherit` in `.claude/agents/domain-architect.md`, escalating to `opus` on a failed `attempt:0` per `references/model_policy.md`.
- Authorized Skills: `agent-memory`, `divide-and-conquer`, `actor-model`, `finite-state-machine`, `raft-quorum-consensus`, `fork-join`.
- Capabilities:
  - Agent Synthesis: Extracts taxonomies, capability maps, and atomic skill scopes from raw training or source data.
  - PRD / TZ: Formulates business requirements, user persona boundaries, operational contexts, and functional scope.
  - Brainstorming: Maps conceptual problem spaces, architectural trade-offs, and requirement matrices.
  - Strips fluff, irrelevant chatter, and unsupported assumptions before structuring domain boundaries.

### 5.4. Contract & Data Specifier (`contract-specifier`, `archetype:specifier`)
- Primary Role: Deterministic schema engineer and technical requirements author.
- Base Claude configuration: `model: inherit` in `.claude/agents/contract-specifier.md`, escalating to `opus` on a failed `attempt:0` per `references/model_policy.md`.
- Authorized Skills: `agent-memory`, `design-by-contract`, `finite-state-machine`, `pipes-and-filters`, `actor-model`.
- Capabilities:
  - Agent Synthesis: Authors input/output JSON schemas, state machine transitions, and step-by-step algorithms.
  - Technical Specifications (TZ): Authors formal functional requirements, data schemas, API contracts, and non-functional constraints.
  - Technical Prompts: Defines structural prompt input/output contracts, parsing rules, and negative constraints.
  - Strictly prohibits vague directives (e.g. "analyze carefully", "act appropriately").

### 5.5. Workflow & Prompt Designer (`workflow-designer`, `archetype:synthesizer`)
- Primary Role: Cognitive workflow engineer and lead prompt architect.
- Base Claude configuration: `model: inherit` in `.claude/agents/workflow-designer.md`, escalating to `opus` on a failed `attempt:0` per `references/model_policy.md`.
- Authorized Skills: `agent-memory`, `two-phase-commit`, `saga-transaction-manager`, `copy-on-write`, `idempotency-key-filter`, `event-sourcing`, `lru-context-pruner`.
- Capabilities:
  - System Prompts: Designs production-grade system prompts for any domain using structured scratchpads and chain-of-thought protocols.
  - Few-Shot Compilation: Crafts realistic positive and edge-case negative few-shot examples.
  - Cognitive Scaffolding: Formulates execution loops, tool calling protocols, and fallback strategies.

### 5.6. Feasibility & Executability Critic (`executability-critic`, `archetype:critic`)
- Primary Role: Autonomous execution stress-tester and quality assurance lead.
- Base Claude configuration: `model: inherit` in `.claude/agents/executability-critic.md`; this archetype defaults to `opus` (Agent-tool `model: opus`) rather than `inherit`, per `references/model_policy.md`'s Model Allocation Table, reflecting the higher reasoning depth this mandatory pre-write gate requires.
- Authorized Skills: `agent-memory`, `design-by-contract`, `dead-letter-queue`, `circuit-breaker`.
- Capabilities:
  - Stress-Testing: Evaluates whether agent skills, technical specifications, or prompts can be executed autonomously by an LLM or software system without hidden human intuition.
  - Edge Cases: Uncovers circular dependencies, race conditions, unhandled failure states, and missing recovery branches.
  - Quality Contracts: Compiles binary pass/fail Definition of Done (DoD) checklists and test suites (`evals.json`).

---

## 6. Execution Pipelines and Routing Commands

### 6.1. Pipeline Routing Commands

The factory conductor orchestrates workflows via two dedicated native Claude Code slash commands: `/factory` for subagents and skills, and `/doc` for documentation and specifications. Both load the same `.claude/skills/agent-factory/SKILL.md` runbook (Section 2.1).

#### 6.1.1. Factory Commands (`/factory`) — Subagents and Skills

| Command | Objective | Output Location |
|:---|:---|:---|
| `/factory init <target_dir> [--profile core\|full]` | Deploy foundational Claude subagent pack into target external workspace | `<target_dir>/.claude/` |
| `/factory create <name> --source <path> [--target-dir <path>]` | Synthesize new Claude Code subagent with full skills from source | `<target_dir>/.claude/agents/<name>.md` |
| `/factory skill <name> --target <agent> --source <path> [--target-dir <path>]` | Extract and attach atomic Claude Code skill to an agent in any project | `<target_dir>/.claude/skills/<name>/` |
| `/factory prompt <name> --reqs <path> [--output <path>]` | Engineer deterministic technical prompt from complex requirements | `<output>` or `prompts/<name>.md` |
| `/factory review <target_path> [--mode fidelity\|executability\|all] [--fix]` | Audit, stress-test, or refactor an existing agent, skill, or prompt | In-place or audit report |

#### 6.1.2. Documentation Commands (`/doc`) — Specifications and Ideation

| Command | Objective | Output Location |
|:---|:---|:---|
| `/doc <type> <subject> [--source <path>] [--output <path>]` | Generate formal documentation (`prd`, `tz`, `adr`, `task`) | `<output>` or `docs/<type>/` |
| `/doc brainstorm <topic> [--source <path>] [--output <path>]` | Run multi-agent structured ideation and trade-off analysis | `<output>` or `docs/brainstorm/` |
| `/doc review <target_path> [--mode fidelity\|executability\|all] [--fix]` | Audit, stress-test, or refactor formal documentation and specs | In-place or audit report |

`review` is reachable from both `/factory` and `/doc`: both entry points dispatch the identical underlying `command: "review"` path in `.claude/skills/agent-factory/SKILL.md`, differing only in what kind of `target_path` is passed, not in any schema field. Both commands are available only when the current project root contains their respective `.claude/commands/*.md` file and `.claude/skills/agent-factory/SKILL.md`; neither resolves work through `.agents` or `.codex` role definitions.

---

### 6.2. Universal 6-Stage DAG Pipeline (`/factory skill`, `/factory create`, `/doc`)

All analytical and synthesis tasks execute the universal 6-stage lifecycle:

```text
 Stage 1: Sanitize & Ground       (fidelity-skeptic, archetype:censor)
              |
              v
 Stage 2: Model & Scope           (domain-architect, archetype:modeler)
              |
              v
 Stage 3: Specify & Contract      (contract-specifier, archetype:specifier)
              |
              v
 Stage 4: Synthesize & Assemble   (workflow-designer, archetype:synthesizer)
              |
              v
 Stage 5: Adversarial Audit (DoD) (executability-critic, archetype:critic) [MANDATORY GATE]
              |
              v (verdict: PASS)
 Stage 6: Compile & Persist       (factory-conductor)
```

Stage 6 is performed by `factory-conductor` itself (or, given the dispatch-topology constraint in Section 2.1.1, by the top-level session acting under `factory-conductor`'s rules), not an archetype-classified subagent, and carries `role:factory-conductor` with no `archetype:<type>` tag on the Blackboard.

#### Circuit Breaker & Retry Protocol
- Each stage S runs with `attempt:0`.
- If stage S returns `verdict:FAIL`, defect traces are recorded in `agent-memory`.
- If `attempt < 2`:
  - `attempt = attempt + 1`.
  - If the previous attempt ran at `inherit`, the retry automatically escalates to `opus` (the Agent-tool `model: opus` override) per `references/model_policy.md` Policy Rule 2 — no explicit user consent gate exists for this escalation in the deployed pack, unlike the Codex adaptation's consent-gated model governance.
  - A stage already at `opus` on a failed attempt holds at `opus` for the retry (no tier above `opus` is used by this pack).
  - An explicit `--model pro|fast` flag on the invoking `/factory` or `/doc` command overrides every dispatch for every attempt of that invocation and takes precedence over automatic escalation.
  - Every subagent dispatched at `opus` (by default per archetype, or by escalation) must structure its response with `<scratchpad>`, `<decision_log>`, `<handoff_payload>`, validated by the deterministic procedure in `references/model_policy.md`; a validation failure is treated as `verdict:FAIL` regardless of any verdict claimed inside a malformed payload.
  - Re-dispatch stage S with the defect pointer attached.
- If `attempt == 2` fails:
  - Trip circuit breaker: set status to `BLOCKED`.
  - Pause pipeline immediately and report exact blocker to user gateway.
  - Zero disk writes authorized.

---

### 6.3. Topological Bootstrapping Order (`/factory init`)

When initializing a new workspace, restoring from scratch, or deploying a multi-agent pack, the orchestrator executes a strict 4-phase topological bootstrapping sequence to prevent dependency deadlocks and avoid context pollution:

```text
Phase 1: Deploy Core Subagents & Commands
         (.claude/agents/, .claude/commands/factory.md, .claude/commands/doc.md)
                       |
                       v
Phase 2: Deploy System & Orchestration Skills
         (agent-memory -> agent-factory)
                       |
                       v
Phase 3: Verify MCP Blackboard Wiring
         (.mcp.json, .claude/settings.local.json)
                       |
                       v
Phase 4: Deploy Precompiled Architectural Skill Catalog
         (full profile only; copy, not re-synthesize, the 18 remaining skills,
          after a mandatory evals.json schema-mapping fix pass, Section 6.3.1)
```

1. **Phase 1: Core Subagents & Commands Deployment**:
   - Scaffolds `.claude/agents/` and `.claude/commands/`.
   - Deploys the 6 specialized subagent persona files (`factory-conductor.md`, `fidelity-skeptic.md`, `domain-architect.md`, `contract-specifier.md`, `workflow-designer.md`, `executability-critic.md`) and both `factory.md` and `doc.md` commands.
   - Does not create or modify `.agents/` or `.codex/`.

2. **Phase 2: System Infrastructure & Orchestrator Meta-Skills**:
   - Deploys `.claude/skills/agent-memory/SKILL.md` (the Semantic Blackboard MCP protocol, Claude-specific: documents the `mcp__agent-memory__*` tool family).
   - Deploys `.claude/skills/agent-factory/SKILL.md` and `references/` (the master orchestrator runbook, archetype table, model policy, pipeline state machine, and blackboard protocol).
   - These two skills enable multi-agent A2A pointer coordination and DAG execution.

3. **Phase 3: MCP Blackboard Wiring Verification**:
   - Confirms `.mcp.json` declares the `agent-memory` server pointed at `${WORKSPACE_ROOT}/.agents/data/memory.db`, and `.claude/settings.local.json` enables it (`enabledMcpjsonServers: ["agent-memory"]`).
   - Confirms the `memorygraph` binary is installed and the database file is reachable (Section 3.1). If the database is missing or unreachable, deployment halts `BLOCKED`; it is never created fresh by the `.claude` pack (Section 3.4).
   - Unlike the generic specification's Phase 3 (`serial-item-processor` skill compilation), the deployed `.claude` pack's own `agent-factory/SKILL.md` does not depend on a `serial-item-processor` bootstrap skill to drive Phase 4; Phase 4 is a direct deploy step (below), and `serial-item-processor` is deployed alongside the other 17 architectural pattern skills in Phase 4 as ordinary full-profile catalog content, not as a load-bearing bootstrap dependency.

4. **Phase 4: Deploy Precompiled Architectural Skill Catalog** (`--profile full` only):
   - The 20 architectural pattern skills (Section 7.1) are **precompiled, runtime-agnostic artifacts**: their `SKILL.md` content already exists, already audited, in the sibling `.agents/skills/` and `.codex/skills/` engine-runtime trees (both compiled from the same `sources/init/*.md` specs and already verified byte-identical or corrected-equivalent across those two runtimes).
   - Deploying them into `.claude/skills/` is therefore a grounding-check-and-copy operation for `SKILL.md` (Stage 1 + Stage 5 + Stage 6 of the universal pipeline), not an 18-way re-synthesis (Stages 2-4 have no new domain modeling, contract, or prompt work to perform against content that already exists and already passed an audit gate in a sibling runtime). `evals.json` is a partial exception: see Section 6.3.1.
   - `fidelity-skeptic` (Stage 1) verifies the deploy source has no drift against `sources/init/<skill_name>.md` and no corrupted JSON; `executability-critic` (Stage 5) re-runs the DoD gate against the Claude-target copy before any file is written; `factory-conductor` (Stage 6) performs the copy and records the Blackboard handoff.

#### 6.3.1. Known `evals.json` Schema Mismatch (must fix before deploy)

A real Stage 5 audit of the 18 skills (work item FACT-2026-020, `attempt:0`, `verdict:FAIL`) found that `.agents/skills/<name>/evals.json` and `.codex/skills/<name>/evals.json` use a different container schema than the one already established in this pack's own `.claude/skills/agent-factory/evals.json`:

- `.claude`-established schema: top-level `skill_name`, `version`, `description`, `evals[]`; each entry has `id`, `description`, `eval_type`, `input` (object), `expected_output` (object), `assertions` (array).
- `.agents`/`.codex` actual schema (all 18, no exceptions): top-level `test_suite`, `test_cases[]`; each entry has `name`, `description`, `input` (freeform prose string), `expected_output_patterns`, `prohibited_output_patterns`.

The test *content* is not defective (concrete, non-vague, grounded in each skill's own declared behavior); only the container keys differ. Deploying `evals.json` verbatim would therefore violate this pack's own established skill-eval convention. The required mechanical mapping, applied once per skill before the Stage 6 copy:
1. `test_suite: "<name>-evals"` -> split into `skill_name: "<name>"`, a new `version: "1.0.0"`, and a new `description` field (authored, not present in the source).
2. `test_cases` -> renamed to `evals`.
3. Per entry: `name` -> `id` (short code, e.g. `EVAL-<ABBR>-001`); the old descriptive slug folds into `description`.
4. Per entry: classify and add `eval_type` (`happy_path` / `invalid_input` / `boundary_case` / `edge_case`) from the existing test content.
5. Per entry: `input` (prose string) -> a structured `input` object.
6. Per entry: merge `expected_output_patterns` + `prohibited_output_patterns` into a structured `expected_output` object plus an `assertions` array of literal checkable predicate strings.

This is a Stage 1-flagged, Stage 5-blocking defect specific to `evals.json`; `SKILL.md` for all 18 skills passed Stage 5 as-is (frontmatter and description style already match this pack's convention).

---

### 6.4. Pack Deployment Profiles & Conflict Handling

When deploying into target external workspaces via `/factory init <target_dir> [--profile <core|full>]`:

#### 6.4.1. Profile Definitions
- **`core` Profile (Default)**:
  - Deploys `.claude/` runtime layout, `.claude/agents/` (6 core subagents), `.claude/commands/factory.md`, `.claude/commands/doc.md`.
  - Verifies access to the existing `.agents/data/memory.db` through the configured `agent-memory` MCP server. It does not initialize, migrate, or replace the database.
  - Deploys foundational operational skills: `agent-memory`, `agent-factory`.
  - Seeds the Role-Based Skill Access Control Matrix (Section 7.2) into the Blackboard database as catalog metadata.
- **`full` Profile**:
  - Deploys all items from the `core` profile.
  - Deploys the full precompiled catalog of all 20 foundational architectural pattern skills into `<target_dir>/.claude/skills/`, per Section 6.3 Phase 4 (including the Section 6.3.1 `evals.json` schema-mapping fix pass).
  - Indexes all 20 skills in Blackboard tagged `catalog:skill`, `skill:<name>`, `role:<authorized_role>`, and `archetype:<authorized_archetype>`.

#### 6.4.2. Conflict Resolution & Pre-Existing Subagents
- **Non-Destructive Merge**: If the target workspace already contains a `.claude/` directory with existing custom subagents, commands, or skills, the factory never wipes or drops the directory. Existing custom agents and skills remain untouched.
- **Protected Blackboard Directory**: The factory never writes to `.agents/` or `.codex/`. The existing `.agents/data/memory.db` is accessed only through the `agent-memory` MCP server.
- **Core Component Collision Policy**:
  - If a core file (e.g. `domain-architect.md` or foundational `SKILL.md`) already exists in the target directory and differs from the pack version, the orchestrator creates a timestamped backup before updating: `<filename>.bak.<YYYYMMDD-HHMMSS>`.
  - Emits a non-blocking informational warning detailing the backed-up collision.
- **Database Non-Destruction**:
  - If `.agents/data/memory.db` already exists, the database is preserved and used as-is. No schema migration is performed by the Claude bootstrap.
  - Historical task records, work items, and memories are retained without truncation, and are visible to `.agents` and `.codex` packs sharing the same file (Section 3.4).

#### 6.4.3. Skill Access Matrix as Live JIT Wiring

Matching the generic specification's Section 7.3, the deployed `.claude` pack's pointer-dispatch payload (Section 4.1) carries a real `assigned_skills` field, computed by `factory-conductor` (in practice, the top-level session acting under its rules per Section 2.1.1) from the target role's row in `.claude/skills/agent-factory/references/skill_access_matrix.md`, narrowed to the current `action_mode`. All 6 `.claude/agents/*.md` subagents grant the Skill tool and are instructed to load only their `assigned_skills`, never the full `.claude/skills/` catalog. See Section 7.3 below for the full mechanism.

---

## 7. Architectural Skill Catalog & Access Matrix

### 7.1. Complete Architectural Skill Catalog

The factory includes 20 foundational architectural pattern skills in `.claude/skills/`. Their canonical specifications reside in `sources/init/<skill_name>.md`:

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

This matrix is the live authorization source for `assigned_skills` (Section 7.3): it is compiled into `.claude/skills/agent-factory/references/skill_access_matrix.md` and every dispatch's `assigned_skills` is validated to be a subset of the dispatched role's row.

---

### 7.3. Just-in-Time (JIT) Skill Allocation Protocol via the Skill Tool

The deployed `.claude` pack implements real JIT skill allocation, matching the generic/Codex mechanism's intent but expressed through Claude Code's native primitives rather than a bespoke loader:

- `.claude/skills/agent-factory/references/skill_access_matrix.md` holds the Role-Based Skill Access Control Matrix (identical to Section 7.2 above) plus the computation and fallback rules.
- `.claude/skills/agent-factory/references/blackboard.md`'s pointer-dispatch format (Section 4.1) carries a real `assigned_skills` field: an array of skill names, always a subset of the dispatched role's matrix row, narrowed by `factory-conductor` (in practice, the top-level session acting under its rules per Section 2.1.1) to what the specific `action_mode` needs.
- All 6 files in `.claude/agents/` grant the `Skill` tool in their `tools:` frontmatter and are instructed, as the first step of their Operational Rules, to inspect `assigned_skills` on their dispatch pointer and load only those `.claude/skills/<name>/SKILL.md` files via the Skill tool — never scanning or loading the full 20-skill catalog.
- IF `assigned_skills` is missing or empty on a dispatch (a malformed or legacy pointer): the receiving subagent falls back to its own full authorized partition row rather than failing the dispatch.
- `.claude/skills/agent-factory/SKILL.md` Execution Algorithm Step 5.4 owns the computation; Step 5.6's `stage_trace` entries and the Output Schema both carry `assigned_skills` for auditability; the DoD checklist asserts every non-`compile_persist` entry's `assigned_skills` is a subset of its role's authorized partition.

This differs from Claude Code's purely contextual, description-matched skill self-activation (still how any skill outside this pipeline — e.g. a human typing a request that happens to match a skill's `description` — gets discovered) only in that, for `/factory`/`/doc`-routed dispatches specifically, the skill list is explicitly computed and attached rather than left to description-matching alone; this avoids a specialist subagent's context window being polluted by irrelevant catalog entries during a scoped pipeline stage.

---

## 8. Clean-Slate Restoration & Usage Guide

### 8.1. Restoring the Entire System from Scratch (Topological Bootstrap)
If starting with a clean repository containing only `sources/init/`:

#### Step 1: Install Blackboard MCP Engine
```bash
pipx install memorygraphmcp
```

#### Step 2: Initialize Claude Code Runtime Layout and Configure MCP
```bash
mkdir -p .claude/agents .claude/commands .claude/skills
```
Create `.mcp.json` (project root) per Section 3.2, and `.claude/settings.local.json` enabling the `agent-memory` server. Verify that `${WORKSPACE_ROOT}/.agents/data/memory.db` already exists and is readable through `memorygraph`.
Do not create, copy, move, delete, migrate, or rewrite anything under `.agents/` or `.codex/`. If the shared database is missing, stop with `BLOCKED` and provision it outside this Claude bootstrap before continuing.

#### Step 3 (Phase 1): Deploy Core Claude Subagents and Commands
Populate `.claude/agents/` with `factory-conductor.md`, `fidelity-skeptic.md`, `domain-architect.md`, `contract-specifier.md`, `workflow-designer.md`, and `executability-critic.md`. Deploy `.claude/commands/factory.md` and `.claude/commands/doc.md`. Deploy the root `CLAUDE.md` governance file (Section 2.1.1).

#### Step 4 (Phase 2): Deploy Foundation System & Orchestrator Skills
Deploy foundational operational skills:
1. `agent-memory`: Compile from `sources/init/agent_memory.md` into `.claude/skills/agent-memory/SKILL.md`, documenting the `mcp__agent-memory__*` tool family.
2. `agent-factory`: Compile from `sources/init/agent_factory.md` into `.claude/skills/agent-factory/SKILL.md` and deploy its `references/` modules (`archetypes.md`, `model_policy.md`, `pipelines.md`, `blackboard.md`, `skill_access_matrix.md`).

#### Step 5 (Phase 3): Verify MCP Blackboard Wiring
Confirm `.mcp.json` and `.claude/settings.local.json` are correctly wired (Section 6.3 Phase 3) before any skill deployment or dispatch is attempted.

#### Step 6 (Phase 4): Deploy the Precompiled Architectural Skill Catalog (`--profile full`)
Ground-check and copy the 18 remaining architectural pattern skills from the already-verified `.agents/skills/` or `.codex/skills/` engine-runtime trees (both compiled from `sources/init/*.md` and cross-verified identical, Section 6.3 Phase 4) into `.claude/skills/`, applying the Section 6.3.1 `evals.json` schema-mapping fix before each write:
```bash
# Example deploy step (grounding + audit precede the copy; see Section 6.3 Phase 4):
/factory skill <skill_name> \
  --target factory-conductor \
  --source sources/init/<skill_spec_name>.md \
  --target-dir .
```
Each item's deploy-copy is preceded by a Stage 1 grounding check and a Stage 5 Adversarial Audit against the precompiled source, verifies 7-bit ASCII compliance, and commits artifacts before proceeding to the next skill; this differs from an 18-way from-scratch Stage 2-4 re-synthesis, per Section 6.3 Phase 4's rationale.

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

# 5. Audit and refactor an existing external Claude Code agent, skill, or prompt
/factory review /home/sr/Projects/client-repo/.claude/agents/qa-engineer.md --fix

# Documentation Commands: Specs and Ideation
# 6. Generate a formal Technical Specification (TZ)
/doc tz "Authentication Subsystem" --source notes/auth_reqs.txt --output docs/specs/auth_tz.md

# 7. Run structured multi-agent brainstorming
/doc brainstorm "Event-Driven vs Direct RPC Architecture" --output docs/brainstorm/billing_arch.md

# 8. Audit formal documentation
/doc review docs/specs/auth_tz.md --mode fidelity
```
