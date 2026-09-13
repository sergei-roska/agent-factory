---
name: agent-memory
description: Blackboard interaction protocol for .claude subagents using the agent-memory MCP server (mcp__agent-memory__*), shared with .agents and .codex via the same SQLite database.
---

# Skill: Agent Memory Blackboard Interaction

## 1. Objective
Provides standardized instructions for reading, storing, and updating task state on the Semantic A2A Blackboard (`agent-memory`), exposed to this project's subagents as the `mcp__agent-memory__*` tool family (configured in `.mcp.json`).

---

## 2. Reading Input
When receiving a dispatch pointer `{ "memory_id": "<id>", ... }`:
1. Call `mcp__agent-memory__get_memory(memory_id)`.
2. Parse the stored state, source references, and constraints.
3. If the record has `verdict:FAIL`, inspect the attached defect traces to prioritize fixes.

---

## 3. Writing Output (Handoff)
Before concluding execution:
1. Format output following the strict contract of the active stage.
2. Call `mcp__agent-memory__store_memory` with:
   - Content: Structured artifact or audit report.
   - Tags:
     - `handoff`
     - `role:<your_role>`
     - `archetype:<your_archetype>`
     - `wi:<task_id>`
     - `attempt:<n>`
     - `verdict:PASS` (or `verdict:FAIL` if defects were identified).

## 4. Shared Database
This MCP server points at `/home/sr/Projects/Workspace/agent-factory/.agents/data/memory.db` — the same file used by the `.agents` and `.codex` packs. Work items registered by any pack are visible to all. Do not assume isolation between packs at the data layer, only at the definition-file layer.
