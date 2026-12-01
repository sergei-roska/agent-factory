# Archetype Classification Reference

Reference for `agent-factory` (`factory-conductor`). Loaded by SKILL.md at every DAG stage to resolve which cognitive archetype a subagent belongs to before dispatch.

## Mandate

The orchestrator must never fail when encountering an unknown subagent name. It classifies any agent into one of seven canonical Cognitive Archetypes. The `creative` archetype is the route-specific exception for divergent brainstorming.

## 6-Archetype Classification Table

| Archetype | Parenthetical Role | Cognitive Profile | Responsibilities | Exemplar (`.claude/agents/`) |
| --- | --- | --- | --- | --- |
| `archetype:censor` | Filter / Normalizer / Auditor | Low entropy, strictly grounded pattern matching. | Strips fluff, verifies source truth, detects hallucinations, censors vague buzzwords. | `fidelity-skeptic` |
| `archetype:modeler` | Domain Architect / Systems Analyst | High abstraction, boundary mapping, conceptual taxonomy. | Scopes problem spaces, defines capabilities, outlines business requirements and user personas. | `domain-architect` |
| `archetype:creative` | Divergent Ideator / Creative Lead | High variation, forced reframing, structural option generation. | Produces alternative framings, counterfactuals, worked examples, names, and reader or agent journeys. | `creative-lead` |
| `archetype:specifier` | Contract Engineer / Protocol Author | High determinism, zero ambiguity, formal logic. | Authors I/O schemas, execution state machines, Technical Specifications (TZ), API contracts, algorithmic steps. | `contract-specifier` |
| `archetype:synthesizer` | Workflow Designer / Prompt Author | Cognitive workflow structuring, prompt optimization, artifact synthesis. | Authors system prompts (agent `AGENT.md`/frontmatter body), few-shot pairs, structured reports. | `workflow-designer` |
| `archetype:critic` | Feasibility Critic / Adversarial Tester / QA | Adversarial analysis, boundary stress-testing, defect discovery. | Uncovers circular dependencies, edge cases, deadlocks; authors Definition of Done (DoD) checklists and test suites (`evals.json`). | `executability-critic` |
| `archetype:executor` | Tool Runner / Environment Operator | Deterministic tool calling, command execution, environment inspection. | Running test suites, inspecting file trees, verifying build status. | none registered in this pack |

Note: `archetype:executor` is the only archetype with no dedicated exemplar subagent in `.claude/agents/`; `factory-conductor` performs this work itself (it holds `Read`, `Bash`, `Glob`, `Grep` directly). Do not fabricate an exemplar; when `archetype:executor` is required, dispatch by archetype tag alone (`target_role: "archetype:executor"`).

## Classification Heuristic Algorithm (Unknown Subagents)

When an unlisted subagent is detected, apply these 3 steps in order:

1. Inspect its declaration (the agent file's frontmatter and system prompt body).
2. Extract verbs, declared tools, and output formats.
3. Map to the closest archetype above.
   - IF the mapping is unambiguous: assign that single archetype.
   - IF the mapping is ambiguous between two archetypes: assign a primary archetype and a secondary archetype (e.g. `specifier` primary with `critic` secondary for an agent that both drafts and self-audits a contract).

### Deterministic Application Rule

- A subagent classified with only a primary archetype is dispatched, model-allocated, and tagged using that single archetype's row in `model_policy.md` and a single `archetype:<type>` tag per `blackboard.md`.
- A subagent classified with primary + secondary archetypes is dispatched using the primary archetype's model and reasoning depth, and is tagged with two `archetype:<type>` tags on its blackboard handoff (one per archetype), so downstream stage selection can match on either.

## Cross-References

- Model and reasoning depth per archetype: `model_policy.md`.
- Which DAG stage each archetype is dispatched at: `pipelines.md`.
- Tag format used when persisting an archetype-classified handoff: `blackboard.md`.
- Authorized skill partition per role/archetype, used to compute `assigned_skills`: `skill_access_matrix.md`.
