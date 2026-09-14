# Agent Factory Test Deployment

This directory contains a standalone local deployment of the Agent Factory and Semantic A2A Orchestrator team based on [agent_factory_orchestrator_spec.md](file:///home/sr/Projects/Workspace/agent-factory/agent_factory_orchestrator_spec.md).

---

## 1. Directory Structure

```text
agent-factory/
|-- README.md
|-- agent_factory_orchestrator_spec.md
\-- .agents/
    |-- data/
    |   \-- memory.db                       <- Local SQLite blackboard storage
    |-- plugins/
    |   \-- agent-memory/
    |       |-- plugin.json                 <- MCP plugin manifest
    |       \-- mcp_config.json             <- MCP configuration
    |-- agents/                             <- Subagent team definitions
    |   |-- factory-conductor.md            <- Master orchestrator
    |   |-- domain-architect.md             <- Systems modeler and PRD/TZ boundary mapper
    |   |-- contract-specifier.md           <- Schema engineer and algorithm author
    |   |-- workflow-designer.md            <- Prompt architect and cognitive designer
    |   |-- fidelity-skeptic.md             <- Anti-hallucination and fluff auditor
    |   \-- executability-critic.md         <- Autonomy stress-tester and DoD verifier
    \-- skills/
        |-- agent-factory/
        |   |-- SKILL.md                    <- Main conductor execution runbook
        |   \-- references/
        |       |-- roles.md                <- Team roles and operational modes
        |       |-- archetypes.md           <- Heuristic role classification
        |       |-- model_policy.md         <- Dynamic model tier and reasoning policy
        |       |-- pipelines.md            <- Dynamic DAG pipeline algorithms
        |       \-- blackboard.md           <- Semantic A2A pointer protocol
        \-- agent-memory/
            \-- SKILL.md                    <- Subagent blackboard interaction instructions
```

---

## 2. Subagent Team Summary

| Subagent | Cognitive Archetype | Primary Role | Default Model |
| --- | --- | --- | --- |
| `factory-conductor` | `archetype:conductor` | Coordinates pipelines, routes commands, writes files | `inherit` |
| `fidelity-skeptic` | `archetype:censor` | Strips fluff, fact-checks against sources, emits PASS/FAIL | `flash` |
| `domain-architect` | `archetype:modeler` | Models domain boundaries, extracts skill taxonomies, scopes PRD | `pro` |
| `contract-specifier` | `archetype:specifier` | Authors strict I/O schemas, algorithms, and technical specs (TZ) | `pro` |
| `workflow-designer` | `archetype:synthesizer` | Authors production AGENT.md prompts and few-shot pairs | `inherit` / `pro` |
| `executability-critic`| `archetype:critic` | Autonomy stress-tester, edge cases, DoD, and evals.json | `pro` |

---

## 3. How to Test

### Test 1: Verify Memory MCP Server
Verify that the `memorygraph` CLI is available:
```bash
memorygraph --help
```

### Test 2: Test Command Execution
When running commands through the conductor:
```bash
# Factory Commands: Subagents and Skills
# 1. Synthesize a new agent into an external or local directory
/factory create drupal-architect --source <path_to_source> --target-dir /tmp/test-agent

# 2. Audit an existing agent, skill, or prompt
/factory review .agents/agents/fidelity-skeptic.md --mode all

# 3. Synthesize a zero-drift prompt
/factory prompt test-agent-prompt --reqs <path_to_reqs> --output prompts/test_agent.md

# Documentation Commands: Specs and Ideation
# 4. Generate a technical specification (TZ)
/doc tz "Semantic A2A Blackboard" --output docs/specs/blackboard_tz.md

# 5. Facilitate structured multi-agent brainstorming
/doc brainstorm "Centralized vs Distributed Blackboard Storage" --output docs/brainstorm/storage.md
```

### Test 3: Run Evals and Telemetry

The evaluation runner discovers suites from all three catalogs: `.agents`, `.claude`, and `.codex`.
Use `--dry-run` only to validate the suite harness. A real run requires an executor callable:

```bash
python3 scripts/evals_runner.py --runs 3 --executor my_evals:execute
```

The runner calculates unbiased Pass@k, checks per-case regressions, and writes JUnit and JSON reports.
For persisted traces, generate a stage heatmap with:

```bash
python3 scripts/telemetry_report.py --telemetry-dir telemetry_logs
```

Set `OTEL_EXPORTER_OTLP_ENDPOINT` for OTLP HTTP export, `LANGFUSE_HOST` with
`LANGFUSE_PUBLIC_KEY` and `LANGFUSE_SECRET_KEY` for Langfuse, or
`PHOENIX_COLLECTOR_ENDPOINT` for Arize Phoenix.

Prompt optimization accepts live G-Eval and DSPy adapters using `module:function` paths.
Pass `--use-dspy` when DSPy is installed and configured with a language model; otherwise the
optimizer uses its deterministic local fallback.
