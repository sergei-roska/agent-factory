# Operational Guidelines & Rules (Claude Code)

This file is the Claude Code auto-loaded equivalent of `.agents/rules/operational_integrity.md` and `AGENTS.md`. Claude Code loads `CLAUDE.md` automatically at session start for this workspace; it does not automatically load `AGENTS.md`. See `claude_agent_factory_orchestrator_spec.md` Section 2.1.1 for why this file exists alongside `AGENTS.md`.

## Operational Integrity & No-Bypass Mandate

1. **Strict Prohibition of Pipeline Bypasses**:
   - Never bypass the `/factory`- or `/doc`-orchestrated workflow, a subagent, or a quality gate under the pretext of "keeping momentum" or "not stopping the pipeline".
   - Never manually simulate a specialized subagent role (`fidelity-skeptic`, `domain-architect`, `contract-specifier`, `workflow-designer`, `executability-critic`) when the designated autonomous subagent exists at `.claude/agents/`. Dispatch it via the Agent tool instead.
   - Any failure or error in an infrastructure component, manifest, or tool must be investigated and resolved at the root cause immediately before proceeding.

2. **Architectural Grounding & Quality Gates**:
   - Adhere strictly to the multi-agent DAG execution lifecycle (Sanitize & Ground -> Model & Scope -> Specify & Contract -> Synthesize & Assemble -> Adversarial Audit -> Compile & Persist) described in `.claude/skills/agent-factory/SKILL.md`.
   - Never skip Stage 5 Adversarial Audit or Definition of Done verification.
   - All inter-agent data exchanges must flow exclusively through the Semantic Blackboard (`agent-memory` MCP server) using standardized pointer dispatches and tagging schemas.

3. **Protected Sibling Runtime Trees**:
   - `.agents/` and `.codex/` are sibling agent-runtime packs sharing this workspace's `agent-memory` Blackboard database. The `.claude` pack may read either tree as reference only. Never write, delete, or refactor anything under `.agents/` or `.codex/` from a `.claude`-pack-routed action.
   - The shared database at `.agents/data/memory.db` is accessed only through the `agent-memory` MCP server declared in `.mcp.json`; never allocate a separate or in-memory database for `.claude`-pack work.

4. **Language & Encoding Isolation**:
   - Strictly 7-bit ASCII English in all repository and project files (code, comments, docs, commit messages, schemas).
   - Absolutely no Cyrillic text or book typography (no em-dashes, en-dashes, typographic curly quotes, or ellipsis glyphs) in repository files.
