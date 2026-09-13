---
name: factory
description: Project-local /factory dispatcher (subagents and skills) for the Agent Factory orchestration pack (.claude).
argument-hint: <init|create|skill|prompt|review|help> [arguments]
---

# `/factory` — local Agent Factory command (subagents and skills)

This command is available only when the current project contains this command file
at `.claude/commands/factory.md`, its sibling `.claude/commands/doc.md`, and the
matching skill at `.claude/skills/agent-factory/SKILL.md`. Treat the current project
root as the pack root; do not resolve this command from `.agents` or `.codex`, and do
not use their agent/skill definitions.

## Dispatch contract

1. Parse the first positional argument as one of `init`, `create`, `skill`,
   `prompt`, `review`, or `help`.
2. Load `.claude/skills/agent-factory/SKILL.md` and follow its pipeline for the
   selected subcommand.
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
/factory init <target_dir> [--profile core|full]
/factory create <name> --source <path> [--target-dir <path>]
/factory skill <name> --target <agent> --source <path> [--target-dir <path>]
/factory prompt <name> --reqs <path> [--output <path>]
/factory review <target_path> [--mode fidelity|executability|all] [--fix]
```

`review` also exists under `/doc review` (Section: see `.claude/commands/doc.md`) for
formal documentation and specs; both entry points dispatch the same underlying
`command: "review"` pipeline in `.claude/skills/agent-factory/SKILL.md` and differ only
in what `target_path` points at, not in any schema field.

## Scope and safety

- A missing or malformed subcommand returns usage text without dispatching work.
- The default target is the current project, with writes scoped to `.claude`.
- Explicit external `--target-dir` and `--output` paths are allowed only when the
  user supplied them; never silently redirect output elsewhere.
- Never write, delete, or refactor anything under this project's `.agents` or
  `.codex` trees. Both may be read as reference only; their SQLite database may be
  used because the MCP configuration intentionally shares it.
- `review --fix` may modify only the explicitly selected target, subject to the
  scope rule above; it does not modify the factory pack automatically.
