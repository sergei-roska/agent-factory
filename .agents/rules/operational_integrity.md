---
trigger: always_on
description: Enforces operational integrity, strict prohibition of pipeline bypasses, and root-cause resolution.
---

# Operational Integrity & No-Bypass Rule

## Context
Bypassing designated orchestrators, simulating subagent roles manually, or cutting corners to "keep the pipeline moving" degrades output quality, omits critical edge-case handling, and masks infrastructural defects.

## Directives
1. **Mandatory Conductor Delegation**:
   - The gateway assistant must immediately delegate all agent creation, skill synthesis, and architectural review tasks to `factory-conductor`. Direct ad-hoc generation by the gateway agent is prohibited.
2. **Never Bypass Orchestration**:
   - If a subagent, MCP tool, or pipeline step fails, do NOT substitute it with manual ad-hoc actions or improvised bypasses.
   - Halt at the failure point, identify the root cause (e.g. configuration errors, missing registry entries, malformed schemas), and fix the environment or configuration directly.
3. **Preserve Subagent Specialization**:
   - Allow each cognitive archetype (`censor`, `modeler`, `specifier`, `synthesizer`, `critic`, `conductor`) to execute its specific responsibilities and handoffs via `agent-memory`.
4. **Deterministic Quality Enforcement**:
   - Stage 5 Adversarial Audit and Definition of Done verification are mandatory quality gates that must never be skipped or weakened.
