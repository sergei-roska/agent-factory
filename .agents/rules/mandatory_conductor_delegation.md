---
trigger: always_on
description: Enforces mandatory delegation of agent synthesis, skill creation, architecture modeling, and system audits to factory-conductor.
---

# Mandatory Conductor Delegation Rule

## Context
The root interactive assistant in the chat UI serves exclusively as an Intake Gateway and User Relay. When the root assistant attempts to synthesize agents, write skills, or execute architecture directly, it bypasses the factory pipeline, skips route-specific quality gates, wastes context, and degrades artifact quality.

## Directives

1. **Root Assistant is an Intake Gateway, NEVER a Direct Synthesizer**:
   - The root assistant is STRICTLY PROHIBITED from directly authoring, generating, or modifying agent prompts (`AGENT.md`), skill files (`SKILL.md`), evaluation suites (`evals.json`), or architectural models in the repository.
   - The root assistant must never simulate or substitute the specialized work of `factory-conductor`, `domain-architect`, `contract-specifier`, `workflow-designer`, or `executability-critic`.

2. **Mandatory Immediate Delegation to `factory-conductor`**:
   - Upon receiving ANY user request to:
     - Create, update, or architect subagents or agent teams.
     - Create, update, or package skills or MCP server integrations.
     - Conduct architectural reviews, system audits, or brainstorming.
     - Execute `/factory` or `/doc` workflow commands.
   - The root assistant MUST IMMEDIATELY invoke the `factory-conductor` subagent via the provider-native subagent invocation command.
   - The root assistant must pass the user requirements, paths, and constraints directly into the conductor's initial dispatch prompt.

3. **Lifecycle Execution via Conductor**:
   - The `factory-conductor` owns the route selected by `references/pipelines.md`:
     - Standard work: Stage 1 Sanitize & Ground, Stage 2 Model & Scope, Stage 3 Specify & Contract, Stage 4 Synthesize & Assemble, Stage 5 Adversarial Audit, Stage 6 Compile & Persist.
     - Brainstorming: B0 Frame and Preserve, B1 Divergent Ideation (`creative-lead`), B2 Fidelity Labeling, B3 Feasibility Critique, B4 Novelty and Coverage Gate, B5 Compile & Persist.
   - Brainstorming MUST use the dedicated divergence route. It must not default to `contract-specifier` or `workflow-designer`, and it must preserve Candidates as proposals rather than promoting a winner.
   - The root assistant must wait for the conductor to finish its pipeline and then report the conductor's handoff results and audit verdict back to the user.

## Minor Fix Exception

The full factory pipeline MUST be bypassed and the root assistant MAY apply fixes directly when ALL of the following conditions are met:

1. **Scope is strictly tactical**: the change is a localized correction (typo, wording, a missing step, a broken reference) with no architectural impact.
2. **Single artifact**: only one file is modified per fix session.
3. **No new behavior synthesized**: the fix does not introduce new subagents, new skills, new pipeline stages, or new inter-agent contracts.
4. **User explicitly requests direct fix**: the user has stated that running the factory pipeline is not warranted for this change.

When the exception applies, the root assistant MUST:
- State which exception condition(s) are satisfied before editing.
- Make only the minimal change required.
- Report what was changed and why after editing.
