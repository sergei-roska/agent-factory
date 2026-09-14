# Operational Guidelines & Rules

## Operational Integrity & No-Bypass Mandate

1. **Mandatory Root Delegation to `factory-conductor`**:
   - The root interactive assistant serves exclusively as an Intake Gateway and User Relay.
   - The root assistant is STRICTLY PROHIBITED from directly writing, modifying, or synthesizing agent definitions, skills, evaluation suites, or architectural documents.
   - Any request to create, update, package, or review agents or skills MUST immediately be delegated to `factory-conductor` via the provider-native subagent invocation command.
   - Provider adapter exception: if the provider exposes subagent invocation only to the root runtime, the root may act only as a pointer-only transport router for `factory-conductor` directives. It may invoke, wait for, resume, or close the named specialist and relay Blackboard pointers, but it must not perform specialist synthesis or bypass any quality gate.

2. **Strict Prohibition of Pipeline Bypasses**:
   - Never bypass an orchestrated workflow, subagent, or quality gate under the pretext of "keeping momentum" or "not stopping the pipeline".
   - Never manually simulate specialized subagent roles when designated autonomous agents exist.
   - Any failure or error in an infrastructure component, manifest, or tool must be investigated and resolved at the root cause immediately before proceeding.

3. **Architectural Grounding & Quality Gates**:
   - Adhere strictly to the multi-agent DAG execution lifecycle (Sanitize & Ground -> Model & Scope -> Specify & Contract -> Synthesize & Assemble -> Adversarial Audit -> Compile & Persist).
   - Never skip Stage 5 Adversarial Audit or Definition of Done verification.
   - All inter-agent data exchanges must flow exclusively through the Semantic Blackboard (`agent-memory`) using standardized pointer dispatches and tagging schemas.

4. **Protected Sibling Runtime Tree**:
   - `.claude/` is a sibling agent-runtime pack sharing this workspace's `agent-memory` Blackboard database. The `.agents` and `.codex` packs may read `.claude/` as reference only. Never write, delete, or refactor anything under `.claude/` from an `.agents`- or `.codex`-pack-routed action.
   - The shared database at `.agents/data/memory.db` is accessed only through the `agent-memory` MCP server; never allocate a separate or in-memory database for `.agents`- or `.codex`-pack work.

5. **Language & Encoding Isolation**:
   - Strictly 7-bit ASCII English in all repository and project files (code, comments, docs, commit messages, schemas).
   - Absolutely no Cyrillic text or book typography (no em-dashes, en-dashes, typographic curly quotes, or ellipsis glyphs) in repository files.
