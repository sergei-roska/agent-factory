---
name: doc
description: Project-local /doc dispatcher (documentation and ideation) for the Agent Factory orchestration pack (.claude).
argument-hint: <prd|tz|adr|task|brainstorm|review|help> [arguments]
---

# `/doc` — local Agent Factory command (documentation and ideation)

This command is available only when the current project contains this command file
at `.claude/commands/doc.md`, its sibling `.claude/commands/factory.md`, and the
matching skill at `.claude/skills/agent-factory/SKILL.md`. Treat the current project
root as the pack root; do not resolve this command from `.agents` or `.codex`, and do
not use their agent/skill definitions.

## Dispatch contract

1. Parse the first positional argument. `prd`, `tz`, `adr`, and `task` are document
   types, dispatched internally as `command: "doc"` with `doc_type` set to the
   argument; `brainstorm` and `review` are dispatched as their own `command` values;
   `help` prints usage without dispatching.
2. Load `.claude/skills/agent-factory/SKILL.md` and follow its pipeline for the
   selected subcommand. For `brainstorm`, pass `--method` as `brainstorm_method`
   and preserve the dedicated divergence route.
3. Route orchestration to the `factory-conductor` subagent (`.claude/agents/factory-conductor.md`,
   invoked via the Agent tool). The conductor may use only the role definitions
   under `.claude/agents/` for this invocation.
4. Use the `agent-memory` MCP server declared in this project's `.mcp.json`; all
   Blackboard state must remain in the shared SQLite database configured there
   (`.agents/data/memory.db`).
5. Pass pointer payloads (`task_id`, `memory_id`, `caller_role`, `target_role`,
   `action_mode`, `target_dir`, `assigned_skills`) between stages. Do not inline
   large artifacts. `assigned_skills` is computed per
   `.claude/skills/agent-factory/references/skill_access_matrix.md`; the receiving
   subagent loads only those skills via the Skill tool.

## Supported forms

```text
/doc <type> <subject> [--source <path>] [--output <path>]
/doc brainstorm <topic> [--source <path>] [--output <path>] [--method inversion|constraint_injection|scamper|first_principles]
/doc review <target_path> [--mode fidelity|executability|all] [--fix]
```

`<type>` is one of `prd`, `tz`, `adr`, `task`. `review` also exists under
`/factory review` (see `.claude/commands/factory.md`) for agents, skills, and prompts;
both entry points dispatch the same underlying `command: "review"` pipeline in
`.claude/skills/agent-factory/SKILL.md` and differ only in what `target_path` points
at, not in any schema field.

## Scope and safety

- A missing or malformed subcommand returns usage text without dispatching work.
- The default target is the current project, with writes scoped to `.claude` or
  `docs/` as appropriate to the route.
- Explicit external `--source` and `--output` paths are allowed only when the
  user supplied them; never silently redirect output elsewhere.
- Never write, delete, or refactor anything under this project's `.agents` or
  `.codex` trees. Both may be read as reference only; their SQLite database may be
  used because the MCP configuration intentionally shares it.
- `review --fix` may modify only the explicitly selected target, subject to the
  scope rule above; it does not modify the factory pack automatically.
