# Operational Guidelines & Rules (Claude Code)

This file is the Claude Code auto-loaded equivalent of `.agents/rules/operational_integrity.md` and `AGENTS.md`. Claude Code loads `CLAUDE.md` automatically at session start for this workspace; it does not automatically load `AGENTS.md`. Unlike the Codex pack, which relies on `AGENTS.md` auto-loading, the Claude pack keeps this root `CLAUDE.md` so the operational-integrity mandate is loaded for every session regardless of which top-level memory file a given provider reads; the two files are kept in sync item-for-item, wording adapted only where a rule is provider-specific (see Rule 1's Codex-adapter note). Rule 4 below and `AGENTS.md`'s own Rule 4 are each other's mirror: this pack protects `.agents`/`.codex` from `.claude`-routed writes, `AGENTS.md` protects `.claude` from `.agents`/`.codex`-routed writes.

## Operational Integrity & No-Bypass Mandate

1. **Mandatory Root Delegation to `factory-conductor`**:
   - The root interactive assistant (this Claude Code session) serves exclusively as an Intake Gateway and User Relay for any request to create, update, package, or review agents, skills, evaluation suites, or architectural documents.
   - The root assistant is STRICTLY PROHIBITED from directly writing, modifying, or synthesizing agent definitions, skills, evaluation suites, or architectural documents outside of a mechanical, already-diagnosed, single-purpose fix. Any such request MUST immediately be delegated to `factory-conductor` via the Agent tool instead.
   - `.claude`'s Agent tool dispatch has no provider-side capability gap (unlike the Codex pack's `ROUTE_REQUIRED` transport-router exception), so this delegation is direct: dispatch `factory-conductor`, do not simulate its role or any of its subagents.

2. **Strict Prohibition of Pipeline Bypasses**:
   - Never bypass the `/factory`- or `/doc`-orchestrated workflow, a subagent, or a quality gate under the pretext of "keeping momentum" or "not stopping the pipeline".
   - Never manually simulate a specialized subagent role (`fidelity-skeptic`, `domain-architect`, `contract-specifier`, `workflow-designer`, `executability-critic`) when the designated autonomous subagent exists at `.claude/agents/`. Dispatch it via the Agent tool instead.
   - Any failure or error in an infrastructure component, manifest, or tool must be investigated and resolved at the root cause immediately before proceeding.

3. **Architectural Grounding & Quality Gates**:
   - Adhere strictly to the multi-agent DAG execution lifecycle (Sanitize & Ground -> Model & Scope -> Specify & Contract -> Synthesize & Assemble -> Adversarial Audit -> Compile & Persist) described in `.claude/skills/agent-factory/SKILL.md`.
   - Never skip Stage 5 Adversarial Audit or Definition of Done verification.
   - All inter-agent data exchanges must flow exclusively through the Semantic Blackboard (`agent-memory` MCP server) using standardized pointer dispatches and tagging schemas.

4. **Protected Sibling Runtime Trees**:
   - `.agents/` and `.codex/` are sibling agent-runtime packs sharing this workspace's `agent-memory` Blackboard database. The `.claude` pack may read either tree as reference only. Never write, delete, or refactor anything under `.agents/` or `.codex/` from a `.claude`-pack-routed action.
   - The shared database at `.agents/data/memory.db` is accessed only through the `agent-memory` MCP server declared in `.mcp.json`; never allocate a separate or in-memory database for `.claude`-pack work.

5. **Language & Encoding Isolation**:
   - Strictly 7-bit ASCII English in all repository and project files (code, comments, docs, commit messages, schemas).
   - Absolutely no Cyrillic text or book typography (no em-dashes, en-dashes, typographic curly quotes, or ellipsis glyphs) in repository files.
