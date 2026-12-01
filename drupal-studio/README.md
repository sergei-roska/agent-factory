# Drupal Studio

Drupal Studio is a 9-agent autonomous multi-agent engineering collective and skill pack purpose-built for Drupal 10 and Drupal 11 development. It provides deterministic lifecycle orchestration, Design-by-Contract tool execution, automated quality gates, and seamless cross-host portability.

## Supported Host Targets

Drupal Studio exports cleanly to three AI development environments:

1. **Claude Code** (`--format claude`):
   - Agents in `.claude/agents/*.md`
   - Modular skills in `.claude/skills/`
   - Host tool allowlists and deny rules in `.claude/settings.json`
   - Entry point guidelines in `CLAUDE.md`
2. **Cursor** (`--format cursor`):
   - Subagents in `.cursor/agents/`
   - Skills in `.cursor/skills/`
   - Targeted rules in `.cursor/rules/*.mdc` (with `alwaysApply: false`)
   - Tool configuration in `.cursor/mcp.json`
3. **Antigravity** (`--format antigravity`):
   - Agents in `.agents/agents/*.md`
   - Skills in `.agents/skills/`
   - Glob-triggered rules in `.agents/rules/*.md`
   - Tool configuration in `.agents/mcp_config.json`

## Quick Start

### 1. Build and Probe MCP Servers

Build the bundled standalone ESM Node servers and PHP path repositories, then run the live JSON-RPC stdio probe:

```bash
cd drupal-studio
bash mcp/build.sh
```

Verification output should confirm:
- 14/14 servers operational
- 157 registered tools in `mcp/tool-registry.json`

### 2. Verify Pack Integrity (Static Linter)

Run the static linter to verify tool calls, schemas, parameter bindings, write scopes, and 7-bit ASCII conformance:

```bash
python3 scripts/lint_pack.py
python3 scripts/lint_pack.py --test
```

### 3. Port to a Drupal Project

Export Drupal Studio into your Drupal project repository:

```bash
python3 port.py --target /path/to/drupal/project --format claude --bundle-mcp
```

Flags:
- `--target PATH`: Root directory of the Drupal project (must contain `composer.json` with `drupal/core*`).
- `--format {claude,cursor,antigravity,all}`: Target host runtime format (default: `claude`).
- `--bundle-mcp`: Copy self-contained MCP bundles into the target repository (`.agents/mcp/bundle/`).
- `--dry-run`: Preview file copy actions and manifest diffs without modifying files.
- `--force`: Overwrite modified target files or bypass Drupal core validation.
- `--skip-probe`: Skip live MCP JSON-RPC probe after writing config.

## Multi-Agent Architecture

The 9 agents are organized into a 3-phase delivery lifecycle governed by `lead` (main-session conductor):

```
                       [ lead ] (Conductor)
                          |
    +---------------------+---------------------+
    | Phase 1: Foundation                       |
    |   [ architect ] -> [ site-builder ]       |
    +---------------------+---------------------+
                          |
    +---------------------+---------------------+
    | Phase 2: Implementation (Parallel)        |
    |   [ backend-dev ]   [ themer ]  [ devops ]|
    +---------------------+---------------------+
                          |
    +---------------------+---------------------+
    | Phase 3: Verification & Quality Gate      |
    |   [ qa ] -> [ auditor ]                   |
    +---------------------+---------------------+
                          |
                      (Pass/Fail)
```

- **`lead`**: Main-session conductor (`subagent: false`). Manages native parallel dispatch, blackboard pointers, and retry circuit breaker.
- **`architect`**: Systems design, ADRs, module skeletons, service definitions, schema modeling.
- **`site-builder`**: Configuration management, recipe authoring, field and display modeling.
- **`backend-dev`**: Object-oriented PHP 8.2+ services, plugins, strict access checks, typed ReAct contracts.
- **`themer`**: Twig templates, SDC (Single Directory Components), CSS namespaces, WCAG AA compliance.
- **`devops`**: Environment probing (Lando/DDEV), updates, migrations, sandbox snapshots and rollbacks.
- **`qa`**: PHPUnit test scaffolding, unit/kernel/browser test execution, changeset test selection.
- **`auditor`**: Absolute adversarial gate. PHPCS (Drupal/DrupalPractice), PHPStan (level 5+), accessCheck audit, security invariants.
- **`eval-ops-optimizer`**: Evaluation suite runner (Pass@k), OpenTelemetry GenAI spans, DAG heatmaps, candidate prompt tuning.

## Communication and Envelope Contracts

All inter-agent data exchanges conform to the strict ENV-1..ENV-7 XML envelope:

```xml
<scratchpad>
Step-by-step reasoning, preconditions check, and observation analysis.
</scratchpad>
<decision_log>
- Recorded decision points, verified invariants, and actions taken.
</decision_log>
<handoff_payload>
{
  "task_id": "TASK-101",
  "role": "backend-dev",
  "stage": "synthesize_assemble",
  "attempt": 0,
  "verdict": "PASS",
  "output": {
    "files_written": ["web/modules/custom/my_mod/src/MyService.php"]
  }
}
</handoff_payload>
```

- Outside the JSON payload, verdicts are strictly formatted as unspaced tokens: `verdict:PASS` or `verdict:FAIL`.

## Environment Prerequisites and Limitations

- **PHP**: PHP 8.2+ CLI with `pdo`, `mbstring`, `json`, and `tokenizer` extensions.
- **Node.js**: Node.js 18+ and npm for building ESM MCP bundles.
- **Drush Runner**: Probes `.lando.yml` and `.ddev/` automatically; falls back to local vendor Drush. Requires project-level container daemon active if containerized.
- **Sandbox Operations**: Snapshots and disposable clones require `.drupal-sandbox.json` opt-in configuration.
- **Language & Encoding**: Strictly 100% 7-bit ASCII English across all source, documentation, and prompt files.
