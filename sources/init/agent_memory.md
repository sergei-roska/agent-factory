# Specification: Semantic A2A Blackboard Protocol (agent-memory)

## 1. Domain Problem & Scope

### 1.1. Context & Architectural Failure Modes
In complex multi-agent workflows, agents frequently need to pass state, intermediate deliverables, audit reports, and quality gate verdicts between one another. When agents communicate via inline chat prompts or serialized filesystem dumps, the system suffers from severe failure modes:
1. **Context Bloat & Token Degradation**: Serializing full source files, schema definitions, and conversation histories into agent prompt windows wastes LLM context budgets and impairs reasoning accuracy.
2. **Coupled Agent Lifecycles**: Subagents that depend on active parent context or live process pipes cannot operate asynchronously or be audited independently.
3. **Loss of Audit Trail**: Inter-agent exchanges that occur strictly in volatile working memory vanish after session completion, making post-mortem analysis impossible.
4. **State Desynchronization**: Multiple agents mutating local workspace files directly without centralized locking or staging lead to dirty writes and corrupt intermediate states.

### 1.2. Scope & Behavioral Boundaries
The `agent-memory` pattern establishes a decoupled Semantic Agent-to-Agent (A2A) Blackboard Protocol backed by Model Context Protocol (MCP) and SQLite storage:
- Serves as the centralized, immutable persistence layer for all inter-agent task coordinates, specifications, stage handoffs, and verification verdicts.
- Enforces pointer-based dispatches (`task_id`, `memory_id`), ensuring subagent prompt windows receive only lightweight references.
- Standardizes reading, writing, and updating protocols across all cognitive archetypes.
- Mandates a rigid tagging taxonomy for deterministic queryability and lineage tracking.
- Provides durable persistence in a workspace-scoped SQLite database (`.agents/data/memory.db`).

---

## 2. Infrastructure & Server Architecture

### 2.1. Plugin Configuration & Engine Layout
The Blackboard service is configured as an MCP server under the engine runtime:
- Plugin Manifest: `.agents/plugins/agent-memory/plugin.json`
  ```json
  {
    "name": "agent-memory",
    "version": "1.1.0",
    "description": "Semantic A2A Blackboard engine backed by SQLite for decoupled multi-agent coordination across workspaces."
  }
  ```
- Server Configuration: `.agents/plugins/agent-memory/mcp_config.json`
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

### 2.2. Persistent Storage Layer
- Database File: `.agents/data/memory.db`
- Backing Engine: `memorygraph` SQLite provider.
- All records are indexed by unique UUID `memory_id`, entity type, semantic tags, and timestamp.

---

## 3. Invariants & Non-Negotiable Rules

1. **POINTER_REFERENCE_TRANSPORT = TRUE**: Multi-agent communication across pipeline stages must pass pointer references (`task_id`, `memory_id`) rather than raw inline file content.
2. **STANDARDIZED_TAG_TAXONOMY = TRUE**: Every stored memory must contain mandatory tags: category (`work-item` or `handoff`), role (`role:<name>`), work-item ID (`wi:<task_id>`), and verdict (`verdict:PASS` or `verdict:FAIL`).
3. **AUDITABILITY_BEFORE_CONCLUSION = TRUE**: A subagent must persist its complete stage output and decision log to `agent-memory` before returning its status to the orchestrator.
4. **FAIL_TRACE_ATTACHMENT = TRUE**: Any failing audit check must store explicit defect traces and failure codes in the handoff memory record.
5. **IMMUTABLE_ROOT_TASK = TRUE**: The root `work-item` record initialized by `factory-conductor` defines the immutable contract for that task execution.
6. **SHARED_DATABASE_LOCATION_MANDATE = TRUE**: Across all agent execution runtimes (Claude Code, OpenAI Codex, Antigravity), the SQLite database file MUST be centralized at `${WORKSPACE_ROOT}/.agents/data/memory.db`. Per-agent or per-session ephemeral sandboxes are strictly prohibited; all subagents must access this identical database file to resolve pointer dispatches.
7. **UNIQUE_TASK_ID_ALLOCATION = TRUE**: A conductor MUST execute the check-and-reserve protocol (Section 5.0) before registering any new `work-item`. Self-assignment of a `task_id` without prior collision check is a protocol violation and constitutes a pipeline defect.

---

## 4. MCP Tool Interface & Contracts

The `agent-memory` server exposes standard MCP tools for blackboard manipulation:

### 4.1. Core Storage Tools
- `store_memory(type, title, content, tags, importance, context)`:
  - `type`: Category enum (`task`, `workflow`, `solution`, `problem`, `code_pattern`, `decision`, `general`).
  - `title`: Non-empty descriptive string (max 500 characters).
  - `content`: Complete structured artifact, specification, or report (max 50KB).
  - `tags`: Array of taxonomy tags (max 50 tags).
  - `importance`: Float between 0.0 and 1.0.
  - Returns: Generated `memory_id`.

- `get_memory(memory_id)`:
  - Retrieves full stored record, metadata, tags, and timestamps by memory identifier.

- `update_memory(memory_id, content, tags, metadata)`:
  - Updates an existing memory record while preserving lineage.

- `delete_memory(memory_id)`:
  - Removes a memory record if required during rollback or cleanup.

### 4.2. Retrieval & Query Tools
- `recall_memories(query)`: High-relevance semantic and keyword search across stored memories.
- `search_memories(query, tags, limit)`: Tag-filtered query returning matching memory summaries.
- `get_recent_activity(limit)`: Chronological summary of recent blackboard operations.
- `create_relationship(source_id, target_id, relationship_type)`: Explicit semantic linkage between memories (`leads_to`, `depends_on`, `related_to`).
- `get_related_memories(memory_id)`: Graph traversal of linked memory dependencies.

---

## 5. Interaction Protocols

### 5.0. Task ID Reservation Protocol (Mandatory for Conductors)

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
5. Repeat steps 2-4 until a free ID is found. The maximum scan window is 50 increments; exceeding this limit is a fatal pipeline error requiring human intervention.

**Constraint**: Steps 2 and 3 are NOT atomic at the database level. In environments where two conductors may run concurrently against the same DB, the conductor that loses the race will detect a non-empty result on its next search iteration (step 4) and advance to the next candidate. This eventual-consistency window is acceptable because `store_memory` assigns a unique `memory_id` (UUID) server-side; `task_id` collision simply means one conductor will allocate the next available slot.

**Example**:
```
Candidate: FACT-2026-001
-> search_memories(tags:["wi:FACT-2026-001"]) -> non-empty (collision)
Candidate: FACT-2026-002
-> search_memories(tags:["wi:FACT-2026-002"]) -> empty (free)
-> store_memory(..., tags:["work-item", "wi:FACT-2026-002", ...])
```

### 5.1. Protocol for Reading Input
When any subagent receives a dispatch pointer `{ "task_id": "...", "memory_id": "...", ... }`:
1. Subagent executes MCP tool call: `get_memory(memory_id)`.
2. Inspects and parses stored state, input parameters, source references, and constraints.
3. If the record contains `verdict:FAIL`, inspects attached defect traces to prioritize required corrections.
4. Inspects the `assigned_skills` array from the dispatch pointer.
5. Loads ONLY the specified assigned skill definitions into working memory. If `assigned_skills` is omitted, the subagent may query Blackboard for skills tagged `catalog:skill` and `role:<your_role>`. Global directory traversal of `.agents/skills/` is strictly prohibited.

### 5.2. Protocol for Writing Output (Handoff)
Before concluding execution, the specialist subagent:
1. Formats output artifact according to the active stage contract.
2. If running on `pro` tier, envelopes payload with `<scratchpad>`, `<decision_log>`, and `<handoff_payload>`.
3. Invokes MCP tool call `store_memory` with:
   - `type`: `task` or `workflow`.
   - `title`: `[task_id]: Stage [N] Handoff ([role_name])`.
   - `content`: Complete serialized deliverable or audit evaluation.
   - `tags`:
     - `handoff`
     - `role:<your_role>`
     - `archetype:<your_archetype>`
     - `wi:<task_id>`
     - `attempt:<n>`
     - `verdict:PASS` (or `verdict:FAIL` if defects were found).
     - `scope:<context_name>`

### 5.3. Protocol for Skill Catalog Indexing & JIT Resolution
1. **Catalog Registration**: Each architectural skill is registered in `agent-memory` with:
   - `type`: `code_pattern`
   - `title`: `Skill Catalog: <skill_name>`
   - `content`: 1-line capability summary and reference path.
   - `tags`: `["catalog:skill", "skill:<skill_name>", "role:<authorized_role>", "archetype:<authorized_archetype>"]`
2. **JIT Resolution**: Subagents query or read only the skills allocated to their role. This prevents context exhaustion as the catalog scales to 50 or 100+ skills.

---

## 6. Standardized Tag Taxonomy

| Tag Pattern | Purpose |
|:---|:---|
| `work-item` | Root task item registered by the Lead Conductor |
| `handoff` | Intermediate or final stage deliverable report |
| `role:<role_name>` | Executing subagent role (`role:domain-architect`, `role:fidelity-skeptic`, etc.) |
| `archetype:<type>` | Cognitive archetype (`archetype:censor`, `archetype:modeler`, `archetype:specifier`, etc.) |
| `wi:<task_id>` | Immutable work item identifier linking all attempts across the task |
| `attempt:<n>` | Zero-indexed attempt counter (`attempt:0`, `attempt:1`, `attempt:2`) |
| `verdict:PASS` | Passing gate or verified milestone check |
| `verdict:FAIL` | Failed verification run containing defect traces |
| `scope:<context>` | Target execution context (e.g., `scope:skill-name`, `scope:external-project`) |
| `catalog:skill` | Skill catalog registration node in Blackboard |
| `skill:<name>` | Specific skill identifier (e.g., `skill:two-phase-commit`) |

---

## 7. Few-Shot Operational Walkthroughs

### 7.1. Scenario 1: Root Task Registration
1. Conductor receives `/factory skill circuit-breaker --target factory-conductor --source sources/init/circuit_breaker.md`.
2. Generates task ID `FACT-2026-001`.
3. Calls `store_memory`:
   - `type`: `task`
   - `title`: `FACT-2026-001: Root Task - /factory skill circuit-breaker`
   - `content`: JSON payload with command parameters and paths.
   - `tags`: `["work-item", "wi:FACT-2026-001", "scope:skill-circuit-breaker"]`
4. Receives `memory_id: 11111111-aaaa-bbbb-cccc-dddddddddddd`.

### 7.2. Scenario 2: Subagent Handoff and Defect Logging
1. `fidelity-skeptic` inspects input specification from memory.
2. Identifies ungrounded parameter and emits defect.
3. Calls `store_memory`:
   - `type`: `task`
   - `title`: `FACT-2026-001: Stage 1 Handoff (fidelity-skeptic)`
   - `content`: Audit report detailing ungrounded terms.
   - `tags`: `["handoff", "role:fidelity-skeptic", "archetype:censor", "wi:FACT-2026-001", "attempt:0", "verdict:FAIL"]`
4. Conductor reads failure verdict, logs defect pointer, and triggers retry at `attempt:1`.

---

## 8. Definition of Done (DoD)

- [ ] All inter-agent data exchanges flow through `agent-memory` via `store_memory` and `get_memory`.
- [ ] No raw file dumps or serialized multi-kilobyte documents passed in prompt parameters.
- [ ] Every stored record contains mandatory taxonomy tags (`handoff`/`work-item`, `role:*`, `wi:*`, `verdict:*`).
- [ ] SQLite database file `.agents/data/memory.db` maintains consistent schema and foreign keys.
- [ ] Subagent completion reports include memory IDs for every pipeline stage.
- [ ] All written documentation and schemas strictly conform to 7-bit ASCII English.
