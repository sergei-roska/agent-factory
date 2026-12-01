---
name: eval-ops
description: Comprehensive operational evaluation, distributed telemetry tracing, and dynamic prompt optimization skill for autonomous agents, implementing unbiased Pass@k calculation, OpenTelemetry GenAI semantic conventions, DAG error heatmaps, and DSPy MIPROv2 prompt refinement with regression rollback gating.
---

# Operational Evals, Distributed Tracing, and Dynamic Prompt Optimization (`eval-ops`)

## Overview
Unified, deterministic framework across three operational pillars: an automated evals runner
computing unbiased Pass@k metrics against `evals.json` suites; distributed OpenTelemetry
GenAI-convention tracing producing latency percentiles and DAG error heatmaps; and dynamic
prompt optimization via DSPy MIPROv2/BootstrapFewShot with zero-regression rollback gating.
This is the pack's sole genuinely host-bound skill: it drives four shipped Python scripts
directly via `HOST: bash`, which is the sole justification for its documentation-grade
`shell_allowlist`.

## Activation Triggers
Activate this skill when:
- Automated discovery and execution of `evals.json` test suites across the `.agents` and
  `.claude` catalogs and the `.cursor` port target emitted by `port.py`.
- Calculating unbiased statistical Pass@k metrics over repeated trials (k = 1, 3, 5, 10).
- Regression detection against historical performance baselines (`evals_baseline.json`).
- Collecting step-level latency percentiles (p50, p95, p99) and generating a DAG error heatmap.
- Optimizing system prompts using DSPy MIPROv2 or BootstrapFewShot with rollback gating.

## Input Contract (Draft-07 JSON Schema)
```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "title": "EvalOpsInput",
  "type": "object",
  "required": ["subcommand"],
  "additionalProperties": false,
  "properties": {
    "subcommand": {"type": "string", "enum": ["eval", "trace", "heatmap", "optimize"]},
    "suite_path": {"type": "string"},
    "baseline_path": {"type": "string"},
    "trials": {"type": "integer", "minimum": 1, "default": 5}
  }
}
```

## Output Contract (Draft-07 JSON Schema)

*Synchronized with AGENTS.md ENV-4: Encapsulated within `<handoff_payload>` as the `DrupalStudioHandoffPayload.output` payload.*
```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "title": "EvalOpsOutput",
  "type": "object",
  "required": ["subcommand", "verdict_marker"],
  "additionalProperties": false,
  "properties": {
    "subcommand": {"type": "string"},
    "verdict_marker": {"type": "string"},
    "heatmap_marker": {"type": "string"},
    "pass_at_k": {"type": "object"}
  }
}
```

## Design-by-Contract (DbC)

### Preconditions (requires)
- `suite_path` points to a JSON file conforming to EV-SCHEMA v2 (`grading`, `test_cases[].
  predicates` required).

### Postconditions (ensures)
- Step 2 gating: assert that every entry of the test case's `predicates` array evaluates to
  true. The `assertions` array is a natural-language rubric graded by an LLM judge under the
  `grading.judge` block; it contributes a score but DOES NOT GATE.
- The heatmap marker emitted is the literal shipped string
  `=== DAG Execution Latency & Error Heatmap ===`, never the undocumented
  "HEATMAP GENERATED" string, because code is ground truth and documentation is not.

### Invariants
- `eval_ops_cli.py` runs correctly from any current working directory: it bootstraps
  `sys.path` with its own directory before importing sibling modules.

## Procedure
1. Run Eval Suite:
   - HOST: bash - python3 skills/eval-ops/scripts/eval_runner.py --suite <suite_path>
     --baseline <baseline_path> --trials <trials> --self-check
2. Gate on Predicates:
   - REASONING: assert that every entry of the test case's `predicates` array evaluates to
     true; the `assertions` array is graded by an LLM judge as a non-gating secondary signal.
3. Collect Telemetry:
   - HOST: bash - python3 skills/eval-ops/scripts/telemetry_collector.py --collect
4. Generate Heatmap:
   - HOST: bash - python3 skills/eval-ops/scripts/telemetry_collector.py --heatmap
   - REASONING: the emitted marker is the literal shipped string
     `=== DAG Execution Latency & Error Heatmap ===`.
5. Optimize Prompt:
   - HOST: bash - python3 skills/eval-ops/scripts/prompt_optimizer.py --agent <agent_name>
     --prompt <prompt_path> --suite <suite_path> --optimize
6. Unified CLI Dispatch:
   - HOST: bash - python3 skills/eval-ops/scripts/eval_ops_cli.py <subcommand>
7. Emit Verdict:
   - REASONING: verdict_marker = === EVALUATION SUITE PASSED: <p>/<t> cases verified === if
     every predicate gate passed, else === EVALUATION SUITE FAILED: <n> regressions detected ===

## Failure Modes
| Code | Trigger | Detection | Recovery | Terminal? |
|------|---------|-----------|----------|-----------|
| PREDICATE_GATE_FAILURE | A test case predicate evaluates to false | eval_runner.py exit code / findings | Set verdict FAIL, report failing predicate ids | yes |
| REGRESSION_DETECTED | Pass@k drops below baseline | eval_runner.py regression comparison | Block prompt promotion, rollback to last checkpoint | yes |
| CLI_IMPORT_FAILURE | eval_ops_cli.py cannot import sibling scripts | PY_COMPILE / runtime ImportError | Verify sys.path bootstrap at top of eval_ops_cli.py | yes |
| TELEMETRY_COLLECTOR_ERROR | telemetry_collector.py raises during heatmap generation | Non-zero exit code | Retry once, then escalate to circuit-breaker | no |
