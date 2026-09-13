# Requirements: Automated Evals Runner, Telemetry, and Dynamic Prompt Optimization

## Objective
Implement production-grade capabilities for .agents (.claude, .codex) runtimes:
1. Automated Evals Runner (CI/CD integration for evals.json, Pass@k, regression tracking).
2. Distributed Tracing and Telemetry (OpenTelemetry, Langfuse, Arize Phoenix for token usage, latency, and DAG step error heatmaps).
3. Dynamic Prompt Optimization (DSPy MIPROv2, BootstrapFewShot, G-Eval trajectory optimization).

## Scope & Requirements

### 1. Automated Evals Runner
- Ingest evals.json suites from skill catalogs.
- CI/CD runner executing test suites on every commit.
- Compute Pass@k statistical metrics over k runs.
- Detect accuracy degradation and regressions against baseline.
- Fast-fail CI pipeline on regression threshold violations.

### 2. Distributed Tracing & Telemetry
- OpenTelemetry GenAI semantic conventions instrumentation.
- Integration with Langfuse and Arize Phoenix backends.
- Monitor token consumption (prompt/completion), latency (p50/p95/p99) per DAG stage.
- Generate error heatmaps per pipeline step.

### 3. Dynamic Prompt Optimization
- Extract execution trajectories from tracing backends.
- Grade trajectories using G-Eval / LLM-as-a-judge rubrics.
- Apply DSPy optimization algorithms (MIPROv2, BootstrapFewShot) to mutate instructions and exemplars.
- Benchmark candidate prompts against evals baseline before promotion.

## Target Outputs
- Agent prompt for .agents/agents/eval-ops-optimizer.md
- Claude Code subagent for .claude/agents/eval-ops-optimizer.md
- OpenAI Codex subagent for .codex/agents/eval-ops-optimizer.toml
