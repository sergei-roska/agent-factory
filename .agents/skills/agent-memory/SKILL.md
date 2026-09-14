---
name: agent-memory
description: Blackboard interaction protocol for subagents using the agent-memory MCP server.
---

# Skill: Agent Memory Blackboard Interaction

## 1. Objective
Provides standardized instructions for reading, storing, and updating task state on the Semantic A2A Blackboard (`agent-memory`).

---

## 2. Reading Input
When receiving a dispatch pointer `{ "memory_id": "<id>", ... }`:
1. Call `get_memory(memory_id)`.
2. Parse the stored state, source references, and constraints.
3. If the record has `verdict:FAIL`, inspect the attached defect traces to prioritize fixes.
4. Inspect the `assigned_skills` array from the dispatch pointer.
5. Load ONLY the specified assigned skill definitions into working memory. If `assigned_skills` is omitted, query Blackboard for skills tagged `catalog:skill` and `role:<your_role>`. Global directory traversal of `.agents/skills/` is strictly prohibited.

---

## 3. Writing Output (Handoff)
Before concluding execution:
1. Format output following the strict contract of the active stage.
2. If executing on `pro`, include `<scratchpad>` and `<decision_log>`.
3. Call `store_memory` with:
   - Content: Structured artifact or audit report.
   - Tags:
     - `handoff`
     - `role:<your_role>`
     - `archetype:<your_archetype>`
     - `wi:<task_id>`
     - `attempt:<n>`
     - `verdict:PASS` (or `verdict:FAIL` if defects were identified).

---

## 4. Task ID Reservation (Conductors Only)

Before writing any new `work-item` to Blackboard, the conductor MUST reserve a unique `task_id`:

1. Choose candidate: `<PREFIX>-<YYYY>-001` (or next logical increment).
2. Call `agent-memory:search_memories(tags:["wi:<candidate_id>"], limit:1)`.
3. Empty result -> ID is free. Write `store_memory` with `tags:["work-item", "wi:<candidate_id>", ...]`.
4. Non-empty result -> increment `<NNN>` by 1, go to step 2.
5. Maximum 50 iterations; exceeding this requires human intervention.

Skipping this check is a protocol violation (`UNIQUE_TASK_ID_ALLOCATION = TRUE`).

---

## 5. JIT Skill Resolution & Catalog Tagging
1. Skills are registered in Blackboard with tags `catalog:skill`, `skill:<name>`, `role:<role>`, and `archetype:<type>`.
2. Subagents must never ingest the entire skill repository; only stage-assigned skills are loaded into active context to prevent context window saturation.
