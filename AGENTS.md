# Operational Guidelines & Rules

## Operational Integrity & No-Bypass Mandate

1. **Strict Prohibition of Pipeline Bypasses**:
   - Never bypass an orchestrated workflow, subagent, or quality gate under the pretext of "keeping momentum" or "not stopping the pipeline".
   - Never manually simulate specialized subagent roles when designated autonomous agents exist.
   - Any failure or error in an infrastructure component, manifest, or tool must be investigated and resolved at the root cause immediately before proceeding.

2. **Architectural Grounding & Quality Gates**:
   - Adhere strictly to the multi-agent DAG execution lifecycle (Sanitize & Ground -> Model & Scope -> Specify & Contract -> Synthesize & Assemble -> Adversarial Audit -> Compile & Persist).
   - Never skip Stage 5 Adversarial Audit or Definition of Done verification.
   - All inter-agent data exchanges must flow exclusively through the Semantic Blackboard (`agent-memory`) using standardized pointer dispatches and tagging schemas.

3. **Language & Encoding Isolation**:
   - Strictly 7-bit ASCII English in all repository and project files (code, comments, docs, commit messages, schemas).
   - Absolutely no Cyrillic text or book typography (no em-dashes, en-dashes, typographic curly quotes, or ellipsis glyphs) in repository files.
