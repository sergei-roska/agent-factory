# Drupal Studio Multi-Agent Architecture

## Operational Integrity & No-Bypass Mandate

1. **Strict Prohibition of Pipeline Bypasses**:
   - Never bypass an orchestrated workflow, subagent, or quality gate under the pretext of keeping momentum.
   - Never manually simulate specialized subagent roles when designated autonomous agents exist.
   - Control flows through the host's native subagent invocations; all inter-agent data exchanges flow through pointer-only dispatches over MCP `agent-memory` with strict typing and schema validation.

2. **Five-Plane Operational Separation (9 Autonomous Specialist Roles)**:
   - **Orchestration Plane (`lead`)**: Owns task decomposition into Work Breakdown Structures (WBS), phased fork-join barrier synchronization, and end-to-end quality gate enforcement. Model tier: `pro` / `opus`.
   - **Configuration Plane (`site-builder`)**: Owns `config/sync/**/*.yml` and `recipes/**/*.yml`. Strictly prohibited from writing custom PHP logic. Model tier: `sonnet`.
   - **Backend Code Plane (`architect`, `backend-dev`)**: Owns entity models, service interfaces, dependency injection containers, and `web/modules/custom/**/*.php`. Enforces PHP 8.3-8.4 OOP, native PHP attributes (`#[Block]`, `#[FieldFormatter]`), PSR-4 namespacing, and EntityQuery access checks. Target platform baseline: Drupal 10.3+ and 11, PHP 8.3-8.4, Drush 13. Model tiers: `architect` (`opus`), `backend-dev` (`sonnet`).
   - **Frontend Code Plane (`themer`)**: Owns `web/themes/custom/**/*`, module templates, and Single Directory Components (`components/{name}/*.component.yml`, `*.twig`, `*.css`, `*.js`). Strictly prohibited from running direct entity queries or SQL. Model tier: `sonnet`.
   - **Runtime and Quality Plane (`qa`, `auditor`, `devops`, `eval-ops-optimizer`)**:
     * `qa`: Authors and executes PHPUnit Unit, Kernel, Functional, and WebDriver test suites. Model tier: `sonnet`.
     * `auditor`: Pre-commit Phase 3 Adversarial Audit quality gate verifying PHPCS Drupal standards, PHPStan level 5+, security access checks, and cache metadata. Model tier: `opus`.
     * `devops`: Platform execution of Drush CLI (Drush 13.x, minimum 13.0), Composer dependency updates, schema migrations, and database update hooks across DDEV, Lando, and native CLI environments. Model tier: `sonnet`.
     * `eval-ops-optimizer`: Offline LLMOps / AgentOps evaluation runner (unbiased hypergeometric Pass@k), span metric collection, and static pack linting. Model tier: `sonnet`.
   - Partition: 1 + 1 + 2 + 1 + 4 = 9. No agent belongs to two planes; no agent is unassigned.
   - **Phased Dependency Execution**: Pure flat concurrent execution across Configuration, Backend, and Frontend is prohibited due to hard dependencies (Views and SDC depend on entity fields/plugins). Execution flows in sequential phases: Phase 1 (Backend Foundations) -> Phase 2 (Concurrent Configuration & Frontend SDC) -> Phase 3 (Quality Gates).

### Authoritative Write Scope Matrix

| Role | Allowed Write Scope | Explicit Exclusions / Prohibitions |
| --- | --- | --- |
| `lead` | none | Strictly prohibited from authoring or editing project files directly |
| `architect` | `web/modules/custom/**/*.info.yml`, `web/modules/custom/**/*.services.yml`, `config/schema/**/*.yml`, `docs/adr/**/*.md` | Executable PHP class files, Twig, templates, styles |
| `backend-dev` | `web/modules/custom/**/*.php` | Excludes `**/tests/src/**`, `*.install`, `*.info.yml`, `*.services.yml` |
| `site-builder` | `config/sync/**/*.yml`, `recipes/**/*.yml` | Custom PHP logic, theme templates, styles |
| `themer` | `web/themes/custom/**/*`, `web/modules/custom/*/templates/**/*.html.twig`, `web/modules/custom/*/components/**/*` | Backend PHP classes, SQL queries, entity queries |
| `qa` | `web/modules/custom/*/tests/src/**/*.php`, `tests/src/**/*.php` | Production module or theme code |
| `auditor` | none | Strictly read-only gate |
| `devops` | `*.install`, `*.post_update.php`, `*.deploy.php`, `composer.json`, `composer.lock`, `phpunit.xml*` | Custom business logic classes outside hooks |
| `eval-ops-optimizer` | `evals/candidates/**/*.md`, `evals/reports/**/*.json` | Canonical agent prompts in `agents/*.md` |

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
         trailing commentary, or markdown fences emitted by models are cleanly tolerated and ignored.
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

5. **Offline Evaluation and Quality Operations**:
   - Continuous Evaluation: Automated test runner executing test suites (`evals.json`) computing exact unbiased hypergeometric Pass@k metrics.
   - Telemetry Collection: Telemetry span analysis capturing latency metrics and execution errors.
   - Static Linter: Deterministic linting of tool names, schemas, parameters, and write scopes across all agent and skill files.

6. **Mandatory Quality Gates**:
   - Phase 3 Adversarial Audit (`auditor`) is an absolute barrier. No code or configuration is committed or deployed without `verdict:PASS` from PHPCS (Drupal / DrupalPractice), PHPStan (level 5+), security audits (`accessCheck`), and cacheability validation.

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
    future OpenAI-format port target.

12. `host_tools` and `shell_allowlist` define authorized execution capabilities.

13. **Fast-Path Routing for Localized Fixes**:
    - For localized changes (1-2 files confined to a single plane, e.g. a typo in Twig, a single config key, or a localized bug fix), agents and the delivery conductor may invoke Fast-Path execution (`--fast-path`).
    - Fast-Path bypasses Phase 1 (Backend foundations) and Phase 2 (Heavy multi-phase planning) macro-orchestration overhead.
    - Lead dispatches directly to designated workers (`themer`, `backend-dev`, `site-builder`) for atomic synthesis.
    - **Quality Gate Invariant**: Fast-Path executes `qa` for changeset-scoped test execution, followed by `auditor` for static analysis and security verification. Quality gates are NEVER bypassed.