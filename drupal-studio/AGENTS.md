# Drupal Studio Multi-Agent Architecture

## Operational Integrity & No-Bypass Mandate

1. **Strict Prohibition of Pipeline Bypasses**:
   - Never bypass an orchestrated workflow, subagent, or quality gate under the pretext of keeping momentum.
   - Never manually simulate specialized subagent roles when designated autonomous agents exist.
   - All inter-agent data exchanges must flow through pointer-only dispatches over MCP `agent-memory` with strict typing and schema validation.

2. **Five-Plane Operational Separation (9 Autonomous Specialist Roles)**:
   - **Orchestration Plane (`lead`)**: Owns task decomposition into Work Breakdown Structures (WBS), phased fork-join barrier synchronization, and end-to-end quality gate enforcement. Model tier: `pro` / `opus`.
   - **Configuration Plane (`site-builder`)**: Owns `config/sync/**/*.yml` and `recipes/**/*.yml`. Strictly prohibited from writing custom PHP logic. Model tier: `fast` (Haiku / Flash / GPT-4o-mini).
   - **Backend Code Plane (`architect`, `backend-dev`)**: Owns entity models, service interfaces, dependency injection containers, and `web/modules/custom/**/*.php`. Enforces PHP 8.3-8.4 OOP, native PHP attributes (`#[Block]`, `#[FieldFormatter]`), PSR-4 namespacing, and EntityQuery access checks. Target platform baseline: Drupal 10.3+ and 11, PHP 8.3-8.4, Drush 13. Model tiers: `architect` (`pro`), `backend-dev` (`fast` / `inherit`).
   - **Frontend Code Plane (`themer`)**: Owns `web/themes/custom/**/*` and Single Directory Components (`components/{name}/*.component.yml`, `*.twig`, `*.css`, `*.js`). Strictly prohibited from running direct entity queries or SQL. Model tier: `fast`.
   - **Runtime and Quality Plane (`qa`, `auditor`, `devops`, `eval-ops-optimizer`)**:
     * `qa`: Authors and executes PHPUnit Unit, Kernel, Functional, and WebDriver test suites. Model tier: `fast`.
     * `auditor`: Pre-commit Stage 5 Adversarial Audit quality gate verifying PHPCS Drupal standards, PHPStan level 5+, security access checks, and cache metadata. Model tier: `pro`.
     * `devops`: Platform execution of Drush CLI (Drush 13.x, minimum 13.0), Composer dependency updates, and database update hooks across DDEV, Lando, and native CLI environments.
     * `eval-ops-optimizer`: Closed-loop LLMOps / AgentOps optimization, automated evaluation runner (unbiased hypergeometric Pass@k), OpenTelemetry GenAI semantic tracing, DAG error heatmaps, and DSPy prompt tuning with zero-regression rollback gating.
   - Partition: 1 + 1 + 2 + 1 + 4 = 9. No agent belongs to two planes; no agent is unassigned.
   - **Phased Dependency Execution**: Pure flat concurrent execution across Configuration, Backend, and Frontend is prohibited due to hard dependencies (Views and SDC depend on entity fields/plugins). Execution flows in sequential phases: Phase 1 (Backend Foundations) -> Phase 2 (Concurrent Configuration & Frontend SDC) -> Phase 3 (Quality Gates).

3. **Mandatory Cognitive XML Reasoning Envelope**:
   This agent emits the canonical envelope defined in `AGENTS.md` section 3
   (`ENV-1` .. `ENV-7`). No local variation, extension, or omission is permitted.
   Role-specific payload fields are declared under `output` only.

   ENV-1 STRUCTURE & RESILIENT PARSING. Every agent response must contain exactly three
         top-level XML blocks in this order:
           <scratchpad> ... </scratchpad>
           <decision_log> ... </decision_log>
           <handoff_payload> ... </handoff_payload>
         PARSING GRAMMAR: Host parsers extract blocks using regex anchors (e.g.
         `(?s)<scratchpad>(.*?)</scratchpad>`). Conversational preambles ("Here is the solution..."),
         trailing commentary, or markdown fences emitted by fast/small models (Haiku, Flash,
         GPT-4o-mini) are cleanly tolerated and ignored.
   ENV-2 SCRATCHPAD CONTENT. Open for natural Chain-of-Thought and native reasoning. Use this
         space freely to explore the problem space, enumerate options, trace dependencies, and plan
         execution steps without rigid structural or prefix constraints.
   ENV-3 DECISION_LOG CONTENT. A natural language bulleted list summarizing the key architectural,
         design, and implementation decisions made during this turn, along with their rationale.
   ENV-4 HANDOFF_PAYLOAD CONTENT. Exactly one JSON object inside `<handoff_payload>`. This is the
         sole rigid contract boundary. Markdown fences (such as ```json ... ```) inside the tags
         are automatically stripped before validation. Its schema:
           {
             "$schema": "http://json-schema.org/draft-07/schema#",
             "title": "DrupalStudioHandoffPayload",
             "type": "object",
             "required": ["task_id","role","stage","attempt","verdict","output"],
             "additionalProperties": false,
             "properties": {
               "task_id":  {"type":"string","pattern":"^[A-Z]+-[0-9]{4}-[0-9]{3}$"},
               "role":     {"type":"string","enum":["lead","architect","backend-dev","themer",
                            "site-builder","qa","auditor","devops","eval-ops-optimizer"]},
               "stage":    {"type":"string"},
               "attempt":  {"type":"integer","minimum":0,"maximum":2},
               "verdict":  {"type":"string","enum":["PASS","FAIL"]},
               "output":   {"type":"object"}
             }
           }
   ENV-5 FAILURE EMISSION. On any failure the envelope is STILL emitted in full, with
         verdict "FAIL" and `output.defects` = a non-empty array of
         {"defect_id","file","line","rule_id","remediation"}. Silent abort is prohibited.
   ENV-6 CARDINALITY. Exactly one envelope per agent turn. Nested envelopes are prohibited.
   ENV-7 VERDICT TOKEN. Outside JSON, the verdict is always written as the unspaced token
         `verdict:PASS` or `verdict:FAIL` (marker MK-6). The spaced form `verdict: PASS` is
         non-conformant everywhere in the pack.

   As a narrowly scoped exception to ENV-1, the `auditor` role may emit exactly one trailing
   marker line, `=== DRUPAL QUALITY GATE VERDICT: PASS ===` or
   `=== DRUPAL QUALITY GATE VERDICT: FAIL ===`, after the closing `</handoff_payload>`. No
   other agent and no other trailing content is permitted.

4. **Environment Portability**:
   - Runtime detection is performed by the MCP server layer and is not an agent decision.
     The shipped adapter probes, in order: `.lando.yml` present AND `lando version` exits 0
     -> Lando; else `.ddev/` present AND `ddev --version` exits 0 -> DDEV; else
     `$PROJECT_ROOT/vendor/bin/drush`. Hardcoding a single container runtime in any agent,
     skill, or exemplar is prohibited. All drush effects are reached through MCP tools; a
     bare `drush`, `ddev drush` or `lando drush` string is a defect outside a captioned
     negative counter-example.

5. **Closed-Loop AgentOps Self-Optimization**:
   - Continuous Evaluation: Automated execution of test suites (`evals.json`) computing exact unbiased hypergeometric Pass@k metrics.
   - Distributed Tracing: End-to-end OpenTelemetry GenAI telemetry spans capturing token consumption, p50/p95/p99 latency percentiles, and DAG error heatmaps.
   - Dynamic Optimization: Trajectory extraction and G-Eval reasoning evaluation feeding DSPy BootstrapFewShot exemplar compilation and MIPROv2 Bayesian instruction proposal.
   - Zero-Regression Rollback Safeguard: Mandatory pre-mutation rollback checkpoints (`.checkpoint`). Candidate prompts are promoted only upon achieving performance parity or improvement; regressions trigger automatic immediate rollback.

6. **Mandatory Quality Gates**:
   - Stage 5 Adversarial Audit (`auditor`) is an absolute barrier. No code or configuration is committed or deployed without `verdict:PASS` from PHPCS (Drupal / DrupalPractice), PHPStan (level 5+), security audits (`accessCheck`), and cacheability validation.

7. **Language & Encoding Isolation**:
   - Strictly 100% 7-bit ASCII English in all repository and project files.
   - Absolutely no Cyrillic text, book typography (no em-dashes, en-dashes, typographic curly quotes, or ellipsis glyphs) in project files. Use straight quotes ("), hyphens (-), and dots (...).

8. **Namespace Resolution By Key**: A bare name is never globally resolved. A name under
   `mcp_servers:` resolves ONLY against `mcp/mcp-servers.json#/mcpServers`. A name under
   `authorized_skills:` resolves ONLY against `skills/<name>/SKILL.md`. The two namespaces are
   separate BY KEY. `drupal-static` and `web-observe-capture` deliberately appear in both
   lists on the same agent: each such skill is the usage doctrine for the MCP server of the
   same name, and the shared name is the intended signal of that 1:1 pairing. A loader that
   flattens the two keys into one namespace is non-conformant.

9. **Qualified Tool Calls**: Every MCP tool invocation written in any `SKILL.md` uses the
   fully-qualified form `server:tool(...)`. A procedure action line that names no server is
   either a host-tool step prefixed `HOST:` or a reasoning step prefixed `REASONING:`. No
   other action-line form is permitted.

10. **No Phantom Parameter**: Every parameter named in a `SKILL.md` procedure must appear
    in the registered `inputSchema` of the named server tool. Every tool named must be
    registered in the named server. Both are mechanically checkable against the server
    registries and are checked at audit.

11. `skills/<name>/agents/openai.yaml` is an OPTIONAL per-skill export descriptor. It is
    not consumed by `port.py` or by any agent in the current pipeline and is reserved for a
    future OpenAI-format port target. Eight of twenty skills ship one; completing the set is
    explicitly out of scope, and none is removed.

12. `host_tools` and `shell_allowlist` are DOCUMENTATION-GRADE declarations. They are an
    auditable capability contract only. No runtime enforcer exists, and none is specified.
    Their sole mechanical consumers are `evals.json` lint cases and human review.

13. **Fast-Path Routing for Localized Fixes**:
    - For localized changes (1-2 files confined to a single plane, e.g. a typo in Twig, a single config key, or a localized bug fix), agents and the delivery conductor may invoke Fast-Path execution (`--fast-path`).
    - Fast-Path bypasses Phase 1 (Backend foundations) and Phase 2 (Heavy multi-phase planning) macro-orchestration overhead.
    - Lead dispatches directly to designated Stage 4 micro-workers (`worker:themer`, `worker:backend`, `worker:site-builder`) for atomic synthesis.
    - **Quality Gate Invariant**: Stage 5 Adversarial Audit (`auditor`) is NEVER bypassed under Fast-Path. Every change must pass quality checks before completion.