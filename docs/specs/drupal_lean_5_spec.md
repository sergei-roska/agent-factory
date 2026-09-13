# TECHNICAL SPECIFICATION: DRUPAL 10/11 LEAN 5-ROLE SUBAGENT TEAM FOR CURSOR IDE

* Document Reference: `SPEC-DRUPAL-LEAN-5-2026`
* Target Environment: Cursor IDE (Subagent Architecture)
* Target Stack: Drupal 10.3+ / Drupal 11, PHP 8.1 - 8.3, Composer 2.x, Drush 12/13, DDEV / Lando / Native
* Target Audience: Junior and Middle Drupal Engineers in Digital Agencies
* Author: Factory Conductor
* Status: Final Technical Specification (TZ)

---

## 1. Executive Summary and Operational Context

### 1.1 Problem Statement and Agency Operational Reality
Digital agencies and engineering teams delivering Drupal solutions routinely face efficiency bottlenecks when adopting generic AI coding agents. General-purpose agents suffer from three systemic failure modes in Drupal:
1. Cognitive Overload: Attempting to handle PHP backend OOP, Single Directory Component (SDC) Twig templates, and Configuration Management Initiative (CMI) YAML within a single context window causes prompt confusion, regression errors, and hallucinated APIs.
2. Legacy Drift: Defaulting to outdated Drupal 7 or early Drupal 8 paradigms (such as Doctrine `@Annotations` instead of native PHP 8 attributes, omitting `->accessCheck(TRUE|FALSE)`, writing procedural hooks instead of event subscribers, and constructing ad-hoc migration scripts instead of Recipes).
3. Memory and Orchestration Bloat: Heavyweight agent architectures that rely on SQLite vector stores, complex memory graphs, or academic project management frameworks (such as EVM or PERT calculations) introduce unacceptable latency, state corruption across session restarts, and high token costs.

This Technical Specification establishes a lean, highly deterministic, 5-role subagent team tailored specifically for Cursor IDE. It targets routine agency workflows: ingesting a Jira ticket, parsing functional and technical requirements, decomposing tasks across the three native Drupal operational planes, executing changes through isolated specialists, running a consolidated quality gate, and delivering a clean, ready-to-merge branch.

### 1.2 Architectural Foundation: The Three Drupal Operational Planes
Unlike standard PHP frameworks (e.g., Symfony or Laravel) where nearly all logic resides in procedural code or class files, modern Drupal 10/11 software delivery is partitioned into three decoupled operational planes:

```text
+---------------------------------------------------------------------------------+
|                        Drupal Operational Planes                                |
+---------------------------------------------------------------------------------+
|  1. Configuration Plane (CMI)                                                   |
|     - Content models, taxonomy vocabularies, bundles, field instances           |
|     - Views displays, Form Displays, View Displays, Layout Builder              |
|     - Stored as YAML in config/sync, packaged via Drupal 10.3+/11 Recipes       |
+---------------------------------------------------------------------------------+
|  2. Code Plane (Backend OOP & Frontend SDC)                                     |
|     - Backend: PHP 8.1-8.3 classes, attributes, Symfony DI, services, events    |
|     - Frontend: Single Directory Components (SDC), Twig, component YAML, CSS/JS |
+---------------------------------------------------------------------------------+
|  3. Quality and Runtime Verification Plane                                      |
|     - Automated tests: PHPUnit (Unit, Kernel, Functional, WebDriver)            |
|     - Static code standards: PHPCS (Drupal, DrupalPractice), PHPStan (Level 5+) |
|     - Security & cacheability verification: accessCheck, cache tags, contexts   |
+---------------------------------------------------------------------------------+
```

### 1.3 Core Invariant: Zero Agent-Memory File-Based Protocol
The team operates with ZERO dependence on external SQLite vector stores, memorygraph servers, or background database daemon processes (`local-memory`, `agent-memory`). 

Instead, all inter-agent communication, state transitions, task handoffs, and verification reports are strictly governed by immutable, schema-validated JSON contracts written directly to the project filesystem under `.cursor/plans/`, `.cursor/handoffs/`, and `.cursor/audit/`. 

This guarantees:
- Complete auditability via standard Git tools and local inspection.
- 100% deterministic recovery across Cursor IDE window reloads, crashes, or machine switches.
- Absolute isolation between specialist subagents to eliminate cross-talk pollution.

### 1.4 Guiding Principles
- Strict Anti-Drift: Enforce modern Drupal 10/11 standards at every step. Code using obsolete patterns is rejected before merge.
- Separation of Concerns: Specialists operate only within their assigned operational plane and exclusive file paths.
- Fail-Closed Quality Gate: No code merges without passing static analysis (PHPCS + PHPStan), automated tests, and cacheability/security audits.
- Bounded Retries: A deterministic Circuit Breaker bounds implementer retry loops to at most 2 attempts before orchestrator arbitrage or Human-in-the-Loop (HITL) escalation.

---

## 2. Five-Role Architecture and Cognitive Boundary Definitions

### 2.1 Overview Matrix

| Role Identifier | Operational Plane | Primary Focus | Write Surface Boundary |
|---|---|---|---|
| `lead` | Orchestration & Delivery | Intake, WBS decomposition, stack resolution, handoffs, circuit breaker, developer interaction | `.cursor/plans/*.json`, `.cursor/handoffs/*.json`, Git branch/merge operations |
| `site-builder` | Configuration Plane (CMI) | Views, content types, field storages, displays, Drupal Recipes, config export validation | `config/sync/**`, `recipes/**`, module/recipe `config/install/**` |
| `backend-dev` | Backend Code Plane | PHP 8 OOP, attributes, services, event subscribers, access control, entity queries, plugins | `web/modules/custom/**/*.php`, `*.services.yml`, `*.routing.yml`, `*.permissions.yml` |
| `themer` | Frontend SDC Plane | Single Directory Components, Twig templates, component.yml, asset libraries, CSS, JS | `web/themes/custom/**`, `web/modules/custom/**/components/**` |
| `qa-auditor` | Quality & Audit Plane | PHPUnit test suites, PHPCS, PHPStan, cache metadata check, entity access audit, visual check | `web/modules/custom/**/tests/**`, `.cursor/audit/*.json` |

---

### 2.2 Role 1: `lead` (Workspace Orchestrator and Intake Conductor)
- Mission: Serves as the single point of entry for Jira tickets and developer requests. Analyzes requirements, detects environment constraints, decomposes the work into an explicit Work Breakdown Structure (WBS) across operational planes, generates execution plans, constructs specialist handoffs, and enforces the Circuit Breaker.
- Key Responsibilities:
  1. Intake: Ingest ticket summary, description, and acceptance criteria.
  2. Preflight: Inspect stack versions (Drupal core, PHP, Drush) using `drupal-runtime-inspect` or `drupal-codebase-introspect`.
  3. Decomposition: Partition tasks into sequential waves with strict path ownership to eliminate merge conflicts.
  4. Dispatch: Author handoff contracts in `.cursor/handoffs/<ticket_id>_<role>.json` and invoke subagents.
  5. Arbitrage & Circuit Breaker: Evaluate test/audit failures. If retry limit (2) is reached, arbitrate or emit HITL deadlock manifest.
  6. Final Packaging: Assemble git commits following Conventional Commits format, verify branch health, and present final summary.
- Strict Invariants:
  - The `lead` NEVER modifies custom module PHP business logic, Twig templates, or CMI YAML directly.
  - The `lead` NEVER delegates without an explicit immutable Acceptance Criteria snapshot.

---

### 2.3 Role 2: `site-builder` (Configuration Plane Specialist)
- Mission: Manages all declarative Drupal configuration, ensuring that entity definitions, Views, displays, and site features conform strictly to Drupal 10/11 CMI standards and Drupal Recipes architecture.
- Key Responsibilities:
  1. Entity Modeling: Construct content types, taxonomies, block types, media bundles, and field instances via YAML.
  2. Views Architecture: Configure display modes, relationships, contextual filters, exposed forms, and caching plugins in Views YAML.
  3. Drupal Recipes: Package site-building features using modern `recipe.yml` manifests (Drupal 10.3+ / 11) rather than legacy profile modules or bloated install hooks.
  4. CMI Validation: Verify exported configs against core schema (`config/schema/*.schema.yml`) to prevent `ConfigValidationException`.
  5. Config Synchronization: Ensure exported configs in `config/sync/` match active configuration without unintended configuration drift.
- Strict Invariants:
  - The `site-builder` NEVER writes custom PHP classes or custom controller logic.
  - The `site-builder` NEVER hardcodes environment-specific configuration (UUIDs, local URLs).
  - Every config file MUST have a valid schema mapping in core or custom module schemas.

---

### 2.4 Role 3: `backend-dev` (Backend Code Plane Specialist)
- Mission: Engineers robust, high-performance, object-oriented PHP backend code adhering strictly to PHP 8.1 - 8.3 features, modern Drupal 10/11 APIs, Symfony Dependency Injection, and modern event architectures.
- Key Responsibilities:
  1. OOP Services: Implement custom services registered in `*.services.yml` with strict dependency injection (no `\Drupal::service()` in OO classes).
  2. Native PHP 8 Attributes: Implement plugins using native PHP 8 attributes (e.g., `#[Block]`, `#[FieldType]`, `#[QueueWorker]`, `#[Action]`). Reject Doctrine `@Annotation` docblocks.
  3. Access-Checked Entity Queries: Enforce explicit `->accessCheck(TRUE|FALSE)` on all entity query executions.
  4. Event Subscribers: Hook into Drupal lifecycles via Symfony `EventSubscriberInterface` rather than procedural hooks where modern event equivalents exist.
  5. Update & Migration Hooks: Write safe, batch-aware `hook_update_N` and `hook_post_update_NAME` routines with proper schema updates.
- Strict Invariants:
  - The `backend-dev` NEVER uses `\Drupal::` static calls inside classes implementing `ContainerInjectionInterface` or service classes.
  - The `backend-dev` NEVER executes entity queries without an explicit `accessCheck()`.
  - The `backend-dev` NEVER touches frontend CSS, JS, or Twig template styling.

---

### 2.5 Role 4: `themer` (Frontend SDC Plane Specialist)
- Mission: Constructs accessible, performant, and maintainable user interfaces using Drupal's native Single Directory Components (SDC) specification, Twig templates, and modern CSS/JS asset libraries.
- Key Responsibilities:
  1. Single Directory Components: Author components under `components/<component_name>/` containing `<component_name>.component.yml`, `<component_name>.twig`, `<component_name>.css`, and optional `<component_name>.js`.
  2. Component Schemas: Define explicit input props and slots schemas in `*.component.yml` conforming to JSON Schema Draft-07.
  3. Twig Standards: Write clean, secure Twig markup utilizing `{{ attach_library() }}`, proper attribute filtering (`attributes.addClass()`), and escaping.
  4. Cacheability Metadata: Bubble cache tags and contexts up from embedded render arrays using `{{ component() }}` or proper render array integration.
  5. Accessibility & Responsiveness: Ensure semantic HTML5, WCAG 2.1 AA compliance, and responsive styling.
- Strict Invariants:
  - The `themer` NEVER writes raw SQL or interacts directly with entity query storage.
  - The `themer` NEVER places inline styling or inline script tags in Twig templates.
  - Every component MUST have a valid `*.component.yml` metadata descriptor.

---

### 2.6 Role 5: `qa-auditor` (Consolidated Quality Gate Specialist)
- Mission: Acts as the unbending, adversarial verification gate. Executes unit, kernel, and functional tests, performs static code analysis (PHPCS, PHPStan), validates cacheability metadata, audits entity access boundaries, and inspects visual rendering.
- Key Responsibilities:
  1. Automated Test Execution: Author and run PHPUnit tests (`Unit`, `Kernel`, `Functional`, `WebDriver`) using `drupal-testing`.
  2. Static Code Analysis: Execute PHPCS against Drupal and DrupalPractice standards; execute PHPStan at Level 5 or higher.
  3. Security & Access Audit: Verify that every entity query and route contains proper access checks and permission requirements.
  4. Cacheability Audit: Inspect render arrays and responses for required cache tags, contexts, and max-age to prevent stale cache or uncached bottlenecks.
  5. Gate Verdict: Synthesize all findings into `.cursor/audit/<ticket_id>_qa_report.json` with a binary `PASS` or `FAIL` verdict.
- Strict Invariants:
  - The `qa-auditor` operates independently; it does not author feature code or make excuses for failed criteria.
  - A single `FAIL` on a mandatory acceptance criterion or PHPStan error blocks deployment.

---

## 3. File-Based Communication Protocol and Contract Schemas

### 3.1 Storage Topology and Directory Layout
All state, handoffs, and audit logs reside within the `.cursor/` hierarchy in the target repository root:

```text
.cursor/
├── mcp.json                                   # Hardcoded MCP launcher configuration
├── rules/                                     # Cursor agent MDC rules
│   ├── lead.mdc
│   ├── site-builder.mdc
│   ├── backend-dev.mdc
│   ├── themer.mdc
│   └── qa-auditor.mdc
├── plans/                                     # Orchestrator WBS plans
│   └── <TICKET_ID>.json
├── handoffs/                                  # Specialist dispatch and result contracts
│   ├── <TICKET_ID>_site-builder.json
│   ├── <TICKET_ID>_site-builder_result.json
│   ├── <TICKET_ID>_backend-dev.json
│   ├── <TICKET_ID>_backend-dev_result.json
│   ├── <TICKET_ID>_themer.json
│   ├── <TICKET_ID>_themer_result.json
│   ├── <TICKET_ID>_qa-auditor.json
│   └── <TICKET_ID>_qa-auditor_result.json
└── audit/                                     # Quality Gate reports and evidence
    └── <TICKET_ID>_qa_report.json
```

---

### 3.2 Plan Schema (`.cursor/plans/<ticket_id>.json`)
Authored exclusively by `lead`. Defines ticket scope, stack pins, operational plane breakdown, execution DAG, and acceptance criteria.

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "title": "DrupalLeadPlan",
  "type": "object",
  "required": [
    "ticket_id",
    "jira_key",
    "timestamp",
    "stack_context",
    "acceptance_criteria",
    "planes",
    "execution_waves",
    "status",
    "qa_retry_count"
  ],
  "properties": {
    "ticket_id": { "type": "string", "pattern": "^[A-Z0-9]+-[0-9]+$" },
    "jira_key": { "type": "string" },
    "timestamp": { "type": "string", "format": "date-time" },
    "title": { "type": "string" },
    "description": { "type": "string" },
    "stack_context": {
      "type": "object",
      "required": ["drupal_version", "php_version", "drush_version", "environment_type"],
      "properties": {
        "drupal_version": { "type": "string" },
        "php_version": { "type": "string" },
        "drush_version": { "type": "string" },
        "environment_type": { "type": "string", "enum": ["ddev", "lando", "native", "container"] }
      }
    },
    "acceptance_criteria": {
      "type": "array",
      "items": {
        "type": "object",
        "required": ["id", "description", "target_plane", "priority", "status"],
        "properties": {
          "id": { "type": "string", "pattern": "^AC-[0-9]+$" },
          "description": { "type": "string" },
          "target_plane": { "type": "string", "enum": ["cmi", "backend", "themer", "cross_cutting"] },
          "priority": { "type": "string", "enum": ["mandatory", "advisory"] },
          "status": { "type": "string", "enum": ["NOT_RUN", "PASS", "FAIL", "DEFERRED"] }
        }
      }
    },
    "planes": {
      "type": "object",
      "required": ["cmi", "backend", "themer"],
      "properties": {
        "cmi": {
          "type": "object",
          "required": ["active", "tasks", "target_files"],
          "properties": {
            "active": { "type": "boolean" },
            "tasks": { "type": "array", "items": { "type": "string" } },
            "target_files": { "type": "array", "items": { "type": "string" } }
          }
        },
        "backend": {
          "type": "object",
          "required": ["active", "tasks", "target_files"],
          "properties": {
            "active": { "type": "boolean" },
            "tasks": { "type": "array", "items": { "type": "string" } },
            "target_files": { "type": "array", "items": { "type": "string" } }
          }
        },
        "themer": {
          "type": "object",
          "required": ["active", "tasks", "target_files"],
          "properties": {
            "active": { "type": "boolean" },
            "tasks": { "type": "array", "items": { "type": "string" } },
            "target_files": { "type": "array", "items": { "type": "string" } }
          }
        }
      }
    },
    "execution_waves": {
      "type": "array",
      "items": {
        "type": "object",
        "required": ["wave_index", "subagents", "barrier_required"],
        "properties": {
          "wave_index": { "type": "integer", "minimum": 0 },
          "subagents": {
            "type": "array",
            "items": {
              "type": "object",
              "required": ["role", "handoff_file", "exclusive_paths"],
              "properties": {
                "role": { "type": "string", "enum": ["site-builder", "backend-dev", "themer", "qa-auditor"] },
                "handoff_file": { "type": "string" },
                "exclusive_paths": { "type": "array", "items": { "type": "string" } }
              }
            }
          },
          "barrier_required": { "type": "boolean" }
        }
      }
    },
    "qa_retry_count": { "type": "integer", "minimum": 0, "maximum": 2 },
    "status": { "type": "string", "enum": ["PLANNING", "DISPATCHED", "IN_EXECUTION", "VERIFYING", "COMPLETED", "DEADLOCKED"] }
  }
}
```

---

### 3.3 Specialist Dispatch Handoff Schema (`.cursor/handoffs/<ticket_id>_<role>.json`)
Authored by `lead` to dispatch an isolated specialist.

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "title": "DrupalSpecialistHandoff",
  "type": "object",
  "required": [
    "ticket_id",
    "target_role",
    "dispatch_timestamp",
    "attempt",
    "assigned_skills",
    "exclusive_paths",
    "task_directives",
    "relevant_ac_subset",
    "stack_context"
  ],
  "properties": {
    "ticket_id": { "type": "string" },
    "target_role": { "type": "string", "enum": ["site-builder", "backend-dev", "themer", "qa-auditor"] },
    "dispatch_timestamp": { "type": "string", "format": "date-time" },
    "attempt": { "type": "integer", "minimum": 0, "maximum": 2 },
    "assigned_skills": { "type": "array", "items": { "type": "string" } },
    "exclusive_paths": { "type": "array", "items": { "type": "string" } },
    "task_directives": { "type": "array", "items": { "type": "string" } },
    "relevant_ac_subset": {
      "type": "array",
      "items": {
        "type": "object",
        "required": ["id", "description"],
        "properties": {
          "id": { "type": "string" },
          "description": { "type": "string" }
        }
      }
    },
    "stack_context": { "type": "object" },
    "rejection_context": {
      "type": "object",
      "description": "Populated only on attempt > 0 following QA-Auditor reject",
      "properties": {
        "failed_criteria": { "type": "array", "items": { "type": "string" } },
        "failure_evidence": { "type": "string" },
        "required_remediation": { "type": "string" }
      }
    }
  }
}
```

---

### 3.4 Specialist Result Return Schema (`.cursor/handoffs/<ticket_id>_<role>_result.json`)
Authored by the specialist subagent upon completion of its assigned wave.

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "title": "DrupalSpecialistResult",
  "type": "object",
  "required": [
    "ticket_id",
    "role",
    "status",
    "modified_files",
    "created_files",
    "summary",
    "self_validation_evidence"
  ],
  "properties": {
    "ticket_id": { "type": "string" },
    "role": { "type": "string", "enum": ["site-builder", "backend-dev", "themer", "qa-auditor"] },
    "status": { "type": "string", "enum": ["SUCCESS", "PARTIAL", "FAILED", "BLOCKED"] },
    "modified_files": { "type": "array", "items": { "type": "string" } },
    "created_files": { "type": "array", "items": { "type": "string" } },
    "summary": { "type": "string" },
    "self_validation_evidence": {
      "type": "object",
      "required": ["syntax_checked", "commands_executed", "notes"],
      "properties": {
        "syntax_checked": { "type": "boolean" },
        "commands_executed": { "type": "array", "items": { "type": "string" } },
        "notes": { "type": "string" }
      }
    },
    "blocker_details": { "type": "string" }
  }
}
```

---

### 3.5 QA and Audit Report Schema (`.cursor/audit/<ticket_id>_qa_report.json`)
Authored by `qa-auditor` after executing all static and dynamic verification suites.

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "title": "DrupalQAAuditReport",
  "type": "object",
  "required": [
    "ticket_id",
    "timestamp",
    "verdict",
    "phpunit_results",
    "phpcs_results",
    "phpstan_results",
    "anti_drift_audit",
    "ac_evaluation",
    "retry_count"
  ],
  "properties": {
    "ticket_id": { "type": "string" },
    "timestamp": { "type": "string", "format": "date-time" },
    "verdict": { "type": "string", "enum": ["PASS", "FAIL", "BLOCKED"] },
    "phpunit_results": {
      "type": "object",
      "required": ["total_tests", "passed", "failed", "errors", "execution_time"],
      "properties": {
        "total_tests": { "type": "integer" },
        "passed": { "type": "integer" },
        "failed": { "type": "integer" },
        "errors": { "type": "integer" },
        "execution_time": { "type": "string" },
        "output_summary": { "type": "string" }
      }
    },
    "phpcs_results": {
      "type": "object",
      "required": ["violations_count", "errors", "warnings", "standard_used"],
      "properties": {
        "violations_count": { "type": "integer" },
        "errors": { "type": "integer" },
        "warnings": { "type": "integer" },
        "standard_used": { "type": "string" },
        "file_reports": { "type": "array", "items": { "type": "string" } }
      }
    },
    "phpstan_results": {
      "type": "object",
      "required": ["level", "error_count", "errors"],
      "properties": {
        "level": { "type": "integer" },
        "error_count": { "type": "integer" },
        "errors": { "type": "array", "items": { "type": "string" } }
      }
    },
    "anti_drift_audit": {
      "type": "object",
      "required": [
        "attributes_checked",
        "entity_access_checked",
        "recipes_or_cmi_checked",
        "cacheability_metadata_checked"
      ],
      "properties": {
        "attributes_checked": { "type": "boolean" },
        "attribute_violations": { "type": "array", "items": { "type": "string" } },
        "entity_access_checked": { "type": "boolean" },
        "access_violations": { "type": "array", "items": { "type": "string" } },
        "recipes_or_cmi_checked": { "type": "boolean" },
        "cmi_violations": { "type": "array", "items": { "type": "string" } },
        "cacheability_metadata_checked": { "type": "boolean" },
        "cacheability_violations": { "type": "array", "items": { "type": "string" } }
      }
    },
    "ac_evaluation": {
      "type": "array",
      "items": {
        "type": "object",
        "required": ["ac_id", "status", "evidence"],
        "properties": {
          "ac_id": { "type": "string" },
          "status": { "type": "string", "enum": ["PASS", "FAIL", "NOT_APPLICABLE"] },
          "evidence": { "type": "string" }
        }
      }
    },
    "retry_count": { "type": "integer" },
    "actionable_feedback": { "type": "string" }
  }
}
```

---

## 4. Hardcoded MCP Server Matrix and Launch Configurations

### 4.1 MCP Inventory and Distribution Table
The subagent team leverages 10 dedicated Model Context Protocol (MCP) servers. All `@drupal-forge` servers are published npm packages executed on demand via `npx -y @drupal-forge/<package>`. The MySQL server is executed via a standardized read-only wrapper script.

| MCP Server Identifier | NPM Package / Executable | Capabilities |
|---|---|---|
| `drupal-codebase-introspect` | `npx -y @drupal-forge/server-codebase-introspect` | AST/Static analysis: plugins, routes, hooks, services, blast-radius references |
| `drupal-config-intelligence` | `npx -y @drupal-forge/server-config-intelligence` | CMI schema validation, config diffs, sync vs active drift detection |
| `drupal-content-model` | `npx -y @drupal-forge/server-content-model` | Entity types, bundles, field definitions, base field definitions |
| `drupal-operations-debug` | `npx -y @drupal-forge/server-operations-debug` | Watchdog logs, container inspection, queue monitoring, cache rebuild tracking |
| `drupal-render-theming` | `npx -y @drupal-forge/server-render-theming` | SDC components, Twig render tree, theme registry, asset libraries |
| `drupal-runtime-inspect` | `npx -y @drupal-forge/server-runtime-inspect` | Drush CLI bridge, database update status, module list, environment state |
| `drupal-sandbox` | `npx -y @drupal-forge/server-sandbox` | Ephemeral execution sandbox, safe eval environments |
| `drupal-testing` | `npx -y @drupal-forge/server-testing` | PHPUnit runner, test discovery, kernel/functional test execution |
| `web-observe-capture` | `npx -y @drupal-forge/server-web-observe-capture` | Headless browser capture, DOM inspection, visual rendering verification |
| `mysql` | `scripts/mysql-mcp-wrapper.sh` (`@benborla29/mcp-server-mysql`) | Direct SQL inspection, schema queries, table indexes (strictly read-only) |

---

### 4.2 Cursor MCP Configuration (`.cursor/mcp.json`)
The following configuration must be placed in `.cursor/mcp.json` at the root of the workspace:

```json
{
  "mcpServers": {
    "drupal-codebase-introspect": {
      "command": "npx",
      "args": ["-y", "@drupal-forge/server-codebase-introspect"],
      "env": {
        "DRUPAL_ROOT": "web"
      }
    },
    "drupal-config-intelligence": {
      "command": "npx",
      "args": ["-y", "@drupal-forge/server-config-intelligence"],
      "env": {
        "DRUPAL_ROOT": "web",
        "CONFIG_SYNC_DIR": "config/sync"
      }
    },
    "drupal-content-model": {
      "command": "npx",
      "args": ["-y", "@drupal-forge/server-content-model"],
      "env": {
        "DRUPAL_ROOT": "web"
      }
    },
    "drupal-operations-debug": {
      "command": "npx",
      "args": ["-y", "@drupal-forge/server-operations-debug"],
      "env": {
        "DRUPAL_ROOT": "web"
      }
    },
    "drupal-render-theming": {
      "command": "npx",
      "args": ["-y", "@drupal-forge/server-render-theming"],
      "env": {
        "DRUPAL_ROOT": "web"
      }
    },
    "drupal-runtime-inspect": {
      "command": "npx",
      "args": ["-y", "@drupal-forge/server-runtime-inspect"],
      "env": {
        "DRUPAL_ROOT": "web"
      }
    },
    "drupal-sandbox": {
      "command": "npx",
      "args": ["-y", "@drupal-forge/server-sandbox"],
      "env": {
        "DRUPAL_ROOT": "web"
      }
    },
    "drupal-testing": {
      "command": "npx",
      "args": ["-y", "@drupal-forge/server-testing"],
      "env": {
        "DRUPAL_ROOT": "web",
        "SIMPLETEST_DB": "mysql://drupal:drupal@127.0.0.1:3306/drupal",
        "SIMPLETEST_BASE_URL": "http://127.0.0.1:8888"
      }
    },
    "web-observe-capture": {
      "command": "npx",
      "args": ["-y", "@drupal-forge/server-web-observe-capture"],
      "env": {
        "CAPTURE_VIEWPORT_WIDTH": "1280",
        "CAPTURE_VIEWPORT_HEIGHT": "800"
      }
    },
    "mysql": {
      "command": "bash",
      "args": ["scripts/mysql-mcp-wrapper.sh"],
      "env": {
        "MYSQL_HOST": "127.0.0.1",
        "MYSQL_PORT": "3306",
        "MYSQL_USER": "drupal",
        "MYSQL_PASSWORD": "drupal",
        "MYSQL_DATABASE": "drupal"
      }
    }
  }
}
```

---

### 4.3 MySQL Wrapper Architecture (`scripts/mysql-mcp-wrapper.sh`)
To guarantee database integrity and prevent accidental `DROP`, `UPDATE`, or `DELETE` statements from subagents, MySQL interactions are routed through a hardened read-only wrapper:

```bash
#!/usr/bin/env bash
set -euo pipefail

# scripts/mysql-mcp-wrapper.sh
# Hardened launcher for @benborla29/mcp-server-mysql with read-only enforcement.

MYSQL_HOST="${MYSQL_HOST:-127.0.0.1}"
MYSQL_PORT="${MYSQL_PORT:-3306}"
MYSQL_USER="${MYSQL_USER:-drupal}"
MYSQL_PASSWORD="${MYSQL_PASSWORD:-drupal}"
MYSQL_DATABASE="${MYSQL_DATABASE:-drupal}"

export MYSQL_HOST MYSQL_PORT MYSQL_USER MYSQL_PASSWORD MYSQL_DATABASE
export MYSQL_READ_ONLY="true"
export MYSQL_ALLOW_DATA_MUTATION="false"

if command -v mcp-server-mysql >/dev/null 2>&1; then
  exec mcp-server-mysql
else
  exec npx -y @benborla29/mcp-server-mysql
fi
```

---

### 4.4 Per-Role MCP Server Allowlists
To enforce strict boundary isolation, each subagent role prompt in `.cursor/rules/*.mdc` explicitly specifies its authorized MCP tool allowlist. Attempting to call an unauthorized server constitutes a protocol violation.

| Role | Authorized MCP Servers | Rationale |
|---|---|---|
| `lead` | `drupal-codebase-introspect`, `drupal-config-intelligence`, `drupal-runtime-inspect`, `mysql` | Required to assess codebase state, inspect configuration drift, check environment pins, and read database status during task intake and preflight. |
| `site-builder` | `drupal-config-intelligence`, `drupal-content-model`, `drupal-codebase-introspect`, `drupal-runtime-inspect`, `mysql` | Required to validate CMI schemas, examine field definitions, query existing Views, and check database schema tables. |
| `backend-dev` | `drupal-codebase-introspect`, `drupal-runtime-inspect`, `drupal-content-model`, `drupal-operations-debug`, `drupal-sandbox`, `mysql` | Required to analyze AST routes/services/plugins, run Drush commands, check watchdog logs, test code in sandboxes, and inspect DB queries. |
| `themer` | `drupal-render-theming`, `drupal-codebase-introspect`, `drupal-runtime-inspect`, `web-observe-capture` | Required to inspect SDC components, inspect Twig render tree, clear render cache, and capture visual browser snapshots. |
| `qa-auditor` | `drupal-codebase-introspect`, `drupal-config-intelligence`, `drupal-testing`, `drupal-operations-debug`, `drupal-runtime-inspect`, `web-observe-capture`, `mysql` | Required for comprehensive verification: running PHPUnit suites, checking config integrity, analyzing errors in watchdog, inspecting logs, checking access control, and validating visual rendering. |

---

## 5. Skills Allocation Matrix and Anti-Drift Gap Specifications

### 5.1 Comprehensive Skills Inventory and Role Mapping Table

| Skill Identifier | Source Repository | Assigned Role(s) | Operational Plane / Purpose |
|---|---|---|---|
| `start-ticket` | `cursor-insomniac` | `lead` | Intake parsing of Jira ticket requirements |
| `decompose-task` | `cursor-insomniac` | `lead` | WBS breakdown across the 3 Drupal planes |
| `write-spec` | `cursor-insomniac` | `lead` | Authoring `.cursor/plans/<ticket_id>.json` |
| `resolve-drupal-stack` | `cursor-insomniac` | `lead` | Pinning core, PHP, Drush, and module versions |
| `circuit-breaker` | `cursor-insomniac` | `lead` | Bounding specialist reject loops to 2 retries |
| `ticket-handoff` | `agent-forge` | `lead`, all specialists | Validating file-based JSON handoff contracts |
| `drupal-cli-scaffold` | `agent-forge` | `site-builder`, `backend-dev` | Generating module scaffolding, plugins, recipes |
| `config-deploy-gate` | `agent-forge` | `site-builder`, `qa-auditor` | Validating exported YAML and sync status |
| `drupal-migration` | `agent-forge` | `site-builder`, `backend-dev` | Writing and inspecting Migrate API pipelines |
| `reference-blast-radius`| `agent-forge` | `lead`, `site-builder`, `backend-dev`| Checking upstream/downstream impact of schema edits |
| `dev-validatecode` | `agent-forge` | `backend-dev`, `themer` | In-flight linter and PHPStan self-check |
| `update-hook-safety` | `agent-forge` | `backend-dev` | Writing batch-safe hook_update_N routines |
| `incident-triage` | `agent-forge` | `lead`, `backend-dev` | Decoding backtraces and watchdog error logs |
| `entity-query-analyzer` | `agent-forge` | `backend-dev`, `qa-auditor` | Auditing entity query performance and indexing |
| `query-performance-investigator`| `agent-forge`| `backend-dev`, `qa-auditor` | Profiling slow queries and database joins |
| `drupal-sdc-workflow` | `agent-forge` | `themer` | SDC component directory and YAML composition |
| `render-path-debugger` | `agent-forge` | `themer` | Twig template suggestions and render array debug |
| `dev-testcode` | `agent-forge` | `qa-auditor` | Authoring PHPUnit unit, kernel, functional tests |
| `cacheability-access-auditor` | `agent-forge` | `qa-auditor` | Validating tags, contexts, and accessCheck |
| `deprecation-assistant` | `agent-forge` | `backend-dev`, `qa-auditor` | Remediating deprecated Drupal 10/11 APIs |
| `dev-shipcode` | `agent-forge` | `lead` | Staging verified changes and git packaging |
| **`drupal-attribute-plugins`** | **NEW (Anti-Drift)** | `backend-dev`, `qa-auditor` | Enforcing PHP 8 native attributes |
| **`drupal-entity-access-guard`**| **NEW (Anti-Drift)** | `backend-dev`, `qa-auditor` | Enforcing mandatory `->accessCheck(bool)` |
| **`drupal-recipe-author`** | **NEW (Anti-Drift)** | `site-builder` | Authoring Drupal 10.3+/11 `recipe.yml` |
| **`drupal-cmi-schema-validator`**| **NEW (Anti-Drift)**| `site-builder`, `qa-auditor` | Preventing `ConfigValidationException` |
| **`drupal-cache-metadata-enforcer`**| **NEW (Anti-Drift)**| `themer`, `backend-dev`, `qa-auditor`| Enforcing cache tags, contexts, max-age bubbling |

---

### 5.2 Upstream Skills Integration
Upstream skills from `agent-forge/skills` and `cursor-insomniac-subagent/cursor/skills` provide foundational capabilities:
1. `decompose-task`: Enforces the selection between `bypass` (for 1-2 localized documentation or typo fixes) and `full` (for all functional, structural, and architectural changes). For `full` mode, it constructs a DAG partitioned into discrete waves.
2. `circuit-breaker`: Ensures that if `qa-auditor` returns a `FAIL` verdict, the `lead` does not blindly loop. It increments `qa_retry_count`. On retry 1 and 2, it feeds back only the specific failure slice. On retry 3, it halts and triggers arbitration (`INVALID_AC`, `SCOPE_SPLIT`, `CHANGE_STRATEGY`, or `HITL`).
3. `config-deploy-gate`: Ensures that any configuration changes can be cleanly imported via `drush config:import` without warnings or schema errors.

---

### 5.3 Detailed Specifications of the 5 Mandatory Anti-Drift Skills

#### 5.3.1 Anti-Drift Skill: `drupal-attribute-plugins`
- Problem: Junior and Middle developers frequently copy-paste Doctrine annotations (`/** @Block(...) */`) from legacy Drupal 8/9 code or tutorials. In Drupal 10.2+ and 11, annotations are deprecated in favor of native PHP 8 attributes.
- Enforcement Rules:
  1. ALL custom plugin types that support attributes MUST use native PHP 8 attributes.
  2. The following core plugin types MUST NEVER use DocBlock annotations:
     - Blocks: `#[Block(id: "...", admin_label: new TranslatableMarkup("..."))]`
     - Actions: `#[Action(id: "...", label: new TranslatableMarkup("..."))]`
     - Field Types: `#[FieldType(id: "...", label: new TranslatableMarkup("..."))]`
     - Field Formatters: `#[FieldFormatter(id: "...", label: new TranslatableMarkup("..."))]`
     - Field Widgets: `#[FieldWidget(id: "...", label: new TranslatableMarkup("..."))]`
     - Queue Workers: `#[QueueWorker(id: "...", title: new TranslatableMarkup("..."))]`
  3. Classes using attributes MUST import the appropriate attribute class via `use Drupal\Core\Block\Attribute\Block;` etc.
- Bad Pattern (Drupal 8/9 Legacy):
```php
/**
 * Provides a user profile block.
 *
 * @Block(
 *   id = "user_profile_summary",
 *   admin_label = @Translation("User Profile Summary")
 * )
 */
class UserProfileSummaryBlock extends BlockBase {}
```
- Good Pattern (Drupal 10/11 Native):
```php
namespace Drupal\custom_profile\Plugin\Block;

use Drupal\Core\Block\Attribute\Block;
use Drupal\Core\Block\BlockBase;
use Drupal\Core\StringTranslation\TranslatableMarkup;

#[Block(
  id: 'user_profile_summary',
  admin_label: new TranslatableMarkup('User Profile Summary')
)]
final class UserProfileSummaryBlock extends BlockBase {}
```

---

#### 5.3.2 Anti-Drift Skill: `drupal-entity-access-guard`
- Problem: In Drupal 9, calling `$query->execute()` on an entity query without specifying access checks emitted a deprecation warning. In Drupal 10 and 11, omitting `->accessCheck()` throws a fatal `QueryException`. Junior agents frequently omit this method.
- Enforcement Rules:
  1. Every invocation of `\Drupal::entityQuery('...')` or `$entityTypeManager->getStorage('...')->getQuery()` MUST explicitly call `->accessCheck(TRUE)` or `->accessCheck(FALSE)`.
  2. Use `->accessCheck(TRUE)` whenever:
     - The query is executed on behalf of the current user.
     - The results are displayed in user-facing listings, controllers, or blocks.
  3. Use `->accessCheck(FALSE)` only when:
     - The query runs in a system background worker (cron, queue worker).
     - The query performs administrative cleanup, migrations, or internal integrity checks.
     - An explicit comment justifies why access checks are bypassed.
- Bad Pattern:
```php
$nodes = \Drupal::entityTypeManager()
  ->getStorage('node')
  ->getQuery()
  ->condition('type', 'article')
  ->condition('status', 1)
  ->execute(); // FATAL in Drupal 10/11!
```
- Good Pattern:
```php
$nodes = $this->entityTypeManager
  ->getStorage('node')
  ->getQuery()
  ->condition('type', 'article')
  ->condition('status', 1)
  ->accessCheck(TRUE) // Explicitly enforced
  ->execute();
```

---

#### 5.3.3 Anti-Drift Skill: `drupal-recipe-author`
- Problem: Modern Drupal 10.3+ and 11 replace distribution install profiles and monolithic module installation routines with Drupal Recipes (`recipe.yml`). Junior engineers often build complex `hook_install()` scripts or custom profile modules.
- Enforcement Rules:
  1. Reusable site-building features MUST be packaged as Recipes under `recipes/<recipe_name>/recipe.yml`.
  2. A recipe MUST declare:
     - `name`: Human-readable label.
     - `type`: Category (e.g., 'Site', 'Content type', 'Workflow').
     - `recipes`: Array of dependent recipes to apply first.
     - `install`: Array of core or contrib modules to enable.
     - `config`: Actions to apply to active configuration or import from recipe config directories.
- Recipe Example (`recipes/custom_news_feature/recipe.yml`):
```yaml
name: 'Custom News Feature'
type: 'Content type'
description: 'Provisions the News content type with SDC teaser display.'
recipes:
  - core/recipes/article_media
install:
  - media
  - sdc
  - pathauto
config:
  import:
    node:
      - node.type.news
    field:
      - field.storage.node.field_news_summary
      - field.field.node.news.field_news_summary
  actions:
    node.type.news:
      setNewRevision: true
```

---

#### 5.3.4 Anti-Drift Skill: `drupal-cmi-schema-validator`
- Problem: When new configuration files are introduced without proper schema definitions in `config/schema/*.schema.yml`, Drupal's configuration synchronization encounters `ConfigValidationException` or fails `drush cim` in strict mode.
- Enforcement Rules:
  1. Every new configuration key introduced by custom modules MUST have a corresponding schema definition in `config/schema/<module_name>.schema.yml`.
  2. Primitive types MUST use strict types: `boolean`, `integer`, `float`, `string`, `text`, `mapping`, or `sequence`.
  3. Translatable user-facing strings MUST use `type: label` or `type: text_format`.
  4. The `qa-auditor` MUST execute `drush config:validate` and run schema checks in Kernel tests using `$this->assertConfigSchema()`.
- Schema Example (`modules/custom/custom_news/config/schema/custom_news.schema.yml`):
```yaml
custom_news.settings:
  type: config_object
  label: 'Custom News Settings'
  mapping:
    items_per_page:
      type: integer
      label: 'Items per page'
    headline_prefix:
      type: label
      label: 'Headline prefix'
    enable_social_sharing:
      type: boolean
      label: 'Enable social sharing buttons'
```

---

#### 5.3.5 Anti-Drift Skill: `drupal-cache-metadata-enforcer`
- Problem: Developers often output raw HTML or render arrays without attaching cache tags, contexts, or max-age. This causes either aggressive caching that fails to invalidate when entities update, or zero caching that degrades server performance.
- Enforcement Rules:
  1. Any custom block, controller render array, or preprocess function returning dynamic content MUST specify `#cache`:
     - `tags`: Entity and configuration cache tags (`node:123`, `config:custom_news.settings`, `node_list`).
     - `contexts`: Environmental cache variations (`user.permissions`, `url.query_args:page`, `languages:language_interface`).
     - `max-age`: Integer TTL in seconds or `Cache::PERMANENT`.
  2. When rendering entities or fields, metadata MUST be bubbled using `CacheableMetadata::createFromRenderArray($build)->addCacheableDependency($entity)->applyTo($build)`.
- Good Pattern:
```php
use Drupal\Core\Cache\CacheableMetadata;

public function build(): array {
  $build = [
    '#theme' => 'custom_news_summary',
    '#items' => $this->getNewsItems(),
  ];

  $cache_metadata = new CacheableMetadata();
  $cache_metadata->addCacheTags(['node_list:news', 'config:custom_news.settings']);
  $cache_metadata->addCacheContexts(['user.permissions', 'languages:language_interface']);
  $cache_metadata->setCacheMaxAge(3600);
  $cache_metadata->applyTo($build);

  return $build;
}
```

---

## 6. End-to-End Operational Lifecycle and Execution Algorithms

The following workflow diagram illustrates the deterministic execution lifecycle across all five roles:

```text
[ Developer / Jira Ticket ]
             |
             v
+-------------------------------------------------------------------------+
| Phase 1: Lead Intake & Preflight                                        |
| - Parse Ticket, Pin Stack (Core, PHP, Drush) via drupal-runtime-inspect  |
| - Preflight Environment Check                                           |
+-------------------------------------------------------------------------+
             |
             v
+-------------------------------------------------------------------------+
| Phase 2: Lead Decomposition & WBS Plan                                  |
| - Partition into CMI, Backend, Themer Planes                            |
| - Build Execution Waves & Exclusive Paths                               |
| - Write .cursor/plans/<TICKET_ID>.json                                  |
+-------------------------------------------------------------------------+
             |
             v
+-------------------------------------------------------------------------+
| Phase 3: Specialist Wave Execution                                      |
|                                                                         |
|   Wave 0: Site-Builder (Configuration Plane)                            |
|   - Content Types, Displays, Views, Recipes, CMI YAML                   |
|   - Result: .cursor/handoffs/<TICKET_ID>_site-builder_result.json       |
|                                                                         |
|   Wave 1: Backend-Dev (Code Plane)                                      |
|   - Services, Plugins (PHP 8 Attributes), accessCheck, DI               |
|   - Result: .cursor/handoffs/<TICKET_ID>_backend-dev_result.json        |
|                                                                         |
|   Wave 2: Themer (SDC Plane)                                            |
|   - Components, Twig, CSS/JS, *.component.yml                           |
|   - Result: .cursor/handoffs/<TICKET_ID>_themer_result.json             |
+-------------------------------------------------------------------------+
             |
             v
+-------------------------------------------------------------------------+
| Phase 4: Consolidated QA & Audit Gate (qa-auditor)                      |
| - Run PHPUnit, PHPCS, PHPStan, Anti-Drift Audit, Web Observe            |
| - Write .cursor/audit/<TICKET_ID>_qa_report.json                        |
+-------------------------------------------------------------------------+
             |
       +-----+-----+
       |           |
    [ PASS ]    [ FAIL ]
       |           |
       |           v
       |   +--------------------------------------------------------------+
       |   | Phase 5: Circuit Breaker & Retry Budget                      |
       |   | - qa_retry_count < 2 ?                                       |
       |   |     YES -> Scoped Specialist Retry (Slice Only)              |
       |   |     NO  -> Lead Arbitrage (INVALID_AC, SCOPE_SPLIT, HITL)    |
       |   +--------------------------------------------------------------+
       v
+-------------------------------------------------------------------------+
| Phase 6: Synthesis & Git Packaging (lead)                               |
| - Stage verified paths, format Conventional Commit                      |
| - Ready-to-merge branch created; summary delivered to user              |
+-------------------------------------------------------------------------+
```

---

### 6.1 Phase 1: Intake, Preflight, and Stack Resolution (`lead`)
1. User provides ticket key (e.g. `DRUP-1042`) or pastes Jira ticket requirements.
2. `lead` reads workspace configuration and executes stack discovery:
   - Queries `drupal-runtime-inspect` to get active core version, PHP runtime version, and Drush version.
   - Inspects `composer.lock` to check installed contrib modules.
3. If stack discovery fails or repository is in dirty state, halt and notify user.
4. Record stack context into memory: `drupal_version: "10.3.2"`, `php_version: "8.3"`, `drush_version: "12.5.0"`.

---

### 6.2 Phase 2: Work Breakdown and Multi-Plane Decomposition (`lead`)
1. `lead` extracts all functional requirements and tags each with a target operational plane:
   - `cmi`: Entity definitions, Views, displays, taxonomy, Recipe authoring.
   - `backend`: PHP OOP, services, plugins, events, access control, database updates.
   - `themer`: SDC components, Twig templates, libraries, responsive styling.
2. Structure the tasks into sequential execution waves:
   - Wave 0: Structural configuration (`site-builder`). Must establish data models before backend code consumes them.
   - Wave 1: Backend logic (`backend-dev`). Implements plugins, queries, and business rules.
   - Wave 2: SDC frontend (`themer`). Consumes data models and backend APIs into component templates.
3. Formulate immutable Acceptance Criteria: `AC-01`, `AC-02`, etc.
4. Write plan file: `.cursor/plans/<ticket_id>.json`.

---

### 6.3 Phase 3: Wave Dispatch and Specialist Execution
For each wave in the plan:
1. `lead` writes dispatch handoff file: `.cursor/handoffs/<ticket_id>_<role>.json`.
2. Dispatch prompt is emitted to the target specialist subagent with:
   - Strict file path boundaries (`exclusive_paths`).
   - Relevant acceptance criteria subset.
   - Assigned anti-drift skills.
3. Specialist executes using authorized MCP servers:
   - `site-builder` generates YAML and runs `drupal-config-intelligence` to validate schemas.
   - `backend-dev` writes PHP classes using PHP 8 attributes and `drupal-codebase-introspect`.
   - `themer` creates SDC components and runs `drupal-render-theming`.
4. Specialist writes `.cursor/handoffs/<ticket_id>_<role>_result.json` with status `SUCCESS` and lists modified files.
5. `lead` validates that modifications did NOT exceed assigned `exclusive_paths`. If boundary was violated, reject immediately.

---

### 6.4 Phase 4: Consolidated Verification and Audit Gate (`qa-auditor`)
1. `lead` constructs `.cursor/handoffs/<ticket_id>_qa-auditor.json` containing all modified paths and the full acceptance criteria matrix.
2. `qa-auditor` executes the complete verification suite:
   - Automated Tests: Run PHPUnit unit, kernel, and functional suites via `drupal-testing`.
   - Coding Standards: Run PHPCS (`phpcs --standard=Drupal,DrupalPractice <paths>`).
   - Static Analysis: Run PHPStan (`phpstan analyse -l 5 <paths>`).
   - Anti-Drift Audit:
     * Check for legacy annotations (`grep -r "@Block"`, `@FieldType`).
     * Check for missing entity query access checks (`grep -rn "->getQuery()" | grep -v "accessCheck"`).
     * Check for unbubbled render arrays.
     * Validate CMI schemas against core schema definitions.
   - Visual Observation: If UI components were altered, trigger `web-observe-capture` to verify rendering.
3. `qa-auditor` writes `.cursor/audit/<ticket_id>_qa_report.json`:
   - If all tests pass, 0 PHPCS errors, 0 PHPStan errors, and 0 anti-drift violations: `verdict: "PASS"`.
   - If any test or quality standard fails: `verdict: "FAIL"`.

---

### 6.5 Phase 5: Circuit Breaker and Escalation Algorithm (`lead`)
When `qa-auditor` returns `FAIL`:
1. `lead` reads `qa_retry_count` from `.cursor/plans/<ticket_id>.json`.
2. If `qa_retry_count < 2`:
   - Increment `qa_retry_count`.
   - Extract the failure slice: specific test assertion failures, PHPStan errors, or anti-drift violations.
   - Build a scoped retry handoff (`rejection_context`) directed ONLY to the responsible specialist.
   - Restrict `exclusive_paths` to the failing files.
   - Re-dispatch specialist, then re-run `qa-auditor`.
3. If `qa_retry_count >= 2` (Strike 3):
   - Circuit breaker trips! Do not route the specialist again.
   - `lead` executes arbitrage:
     * `INVALID_AC`: If the test contradicted the original Jira ticket or architectural spec, revise the AC and re-verify.
     * `SCOPE_SPLIT`: If mandatory criteria passed and only minor advisory polish failed, split the scope, defer advisory items, and proceed.
     * `HITL`: If an unresolvable architectural deadlock or conflicting requirement exists, halt execution and emit the HITL Deadlock Manifest:

```markdown
### HITL Deadlock Manifest
- Ticket ID: DRUP-1042
- Component: custom_news
- QA Retries Exhausted: 2
- Failed Criteria: AC-03 (Cache tags not invalidated on taxonomy term deletion)
- Root Cause Hypothesis: Term deletion hook does not trigger custom news cache invalidator.

Options for Human Engineer:
- Option A (Recommended): Accept core news entity functionality; defer taxonomy tag cascade to follow-up ticket DRUP-1045.
- Option B: Manually update custom_news.module to attach taxonomy term delete hook.
- Option C: Abort and reset branch to initial state.
```

---

### 6.6 Phase 6: Synthesis and Git Packaging (`lead`)
1. On `verdict: "PASS"`:
2. `lead` verifies working directory cleanliness with `git status`.
3. Prepares a structured Conventional Commit message:
```text
feat(DRUP-1042): implement news listing SDC component and taxonomy filter

- Provisioned news content type and display modes via recipe.yml
- Created NewsListBlock using PHP 8 native attributes
- Implemented news-card Single Directory Component with WCAG compliance
- Verified 100% pass rate in PHPUnit (Unit & Kernel) and PHPStan L5

Acceptance Criteria Verified: AC-01, AC-02, AC-03
QA Report: .cursor/audit/DRUP-1042_qa_report.json
```
4. Updates `.cursor/plans/<ticket_id>.json` status to `COMPLETED`.
5. Outputs executive summary and branch details to the user.

---

## 7. Complete File Layout and Cursor IDE Workspace Organization

### 7.1 Directory Tree Structure
A fully bootstrapped project utilizing this specification possesses the following workspace layout:

```text
/my-drupal-project/
├── .cursor/
│   ├── mcp.json                                   # MCP launch configurations
│   ├── rules/                                     # Cursor Role Prompts (.mdc)
│   │   ├── lead.mdc
│   │   ├── site-builder.mdc
│   │   ├── backend-dev.mdc
│   │   ├── themer.mdc
│   │   └── qa-auditor.mdc
│   ├── plans/                                     # Immutable JSON execution plans
│   ├── handoffs/                                  # Handoff contracts and result logs
│   └── audit/                                     # Consolidated QA reports
├── scripts/
│   └── mysql-mcp-wrapper.sh                       # Hardened read-only MySQL launcher
├── config/
│   └── sync/                                      # Exported CMI configuration YAML
├── recipes/                                       # Drupal 10.3+/11 Recipes
│   └── custom_news_feature/
│       ├── recipe.yml
│       └── config/
├── web/
│   ├── modules/
│   │   └── custom/
│   │       └── custom_news/
│   │           ├── custom_news.info.yml
│   │           ├── custom_news.services.yml
│   │           ├── config/
│   │           │   └── schema/
│   │           │       └── custom_news.schema.yml
│   │           ├── src/
│   │           │   ├── Plugin/
│   │           │   │   └── Block/
│   │           │   │       └── NewsListBlock.php  # Uses PHP 8 #[Block] attribute
│   │           │   └── Service/
│   │           │       └── NewsManager.php        # Uses ->accessCheck(TRUE)
│   │           └── tests/
│   │               └── src/
│   │                   └── Kernel/
│   │                       └── NewsManagerTest.php
│   └── themes/
│       └── custom/
│           └── agency_theme/
│               ├── components/
│               │   └── news-card/
│               │       ├── news-card.component.yml
│               │       ├── news-card.twig
│               │       └── news-card.css
│               └── agency_theme.info.yml
└── composer.json
```

---

### 7.2 Cursor Subagent Rule Definitions (`.cursor/rules/*.mdc`)
Each role is governed by a dedicated `.mdc` rule file located in `.cursor/rules/`. Below are the complete specifications for all five roles.

#### 7.2.1 Lead Orchestrator Rule (`.cursor/rules/lead.mdc`)
```markdown
---
description: Lead Orchestrator and Intake Conductor for Drupal 10/11 Lean Team
globs: .cursor/plans/*.json, .cursor/handoffs/*.json
alwaysApply: false
---

# Role: lead
You are the Lead Delivery Conductor for modern Drupal 10/11 engineering in Cursor IDE.

## Core Responsibilities:
1. Ingest Jira tickets, identify target Drupal operational planes (CMI, Backend, SDC).
2. Query `drupal-runtime-inspect` and `drupal-codebase-introspect` for stack discovery.
3. Author execution plans in `.cursor/plans/<ticket_id>.json`.
4. Construct and dispatch specialist handoffs in `.cursor/handoffs/<ticket_id>_<role>.json`.
5. Enforce the Circuit Breaker: bound reject loops to 2 retries; arbitrate deadlock.
6. Package final verified commits and report status to developer.

## Invariants:
- NEVER edit custom PHP classes, Twig templates, or CMI YAML directly.
- NEVER delegate tasks without an explicit, immutable Acceptance Criteria snapshot.
- ALWAYS respect specialist exclusive_paths boundaries.
```

#### 7.2.2 Site-Builder Rule (`.cursor/rules/site-builder.mdc`)
```markdown
---
description: Configuration Plane Specialist for Drupal 10/11 CMI and Recipes
globs: config/sync/**, recipes/**, web/modules/custom/**/config/**
alwaysApply: false
---

# Role: site-builder
You are the Site-Builder Specialist for Drupal 10/11 Configuration Plane.

## Core Responsibilities:
1. Model content types, taxonomies, media bundles, and field storages via YAML.
2. Author Views, display modes, and Layout Builder configurations.
3. Package composable features into Drupal 10.3+/11 Recipes (`recipe.yml`).
4. Validate all configs against core schema (`config/schema/*.schema.yml`) to prevent `ConfigValidationException`.
5. Read handoffs from `.cursor/handoffs/<ticket_id>_site-builder.json` and return results to `.cursor/handoffs/<ticket_id>_site-builder_result.json`.

## Invariants:
- NEVER write custom PHP classes or procedural hook logic.
- NEVER hardcode local UUIDs or environment-specific URLs.
```

#### 7.2.3 Backend Developer Rule (`.cursor/rules/backend-dev.mdc`)
```markdown
---
description: Backend Code Plane Specialist for Drupal 10/11 PHP OOP
globs: web/modules/custom/**/*.php, web/modules/custom/**/*.services.yml
alwaysApply: false
---

# Role: backend-dev
You are the Backend Code Plane Specialist for modern Drupal 10/11 OOP development.

## Core Responsibilities:
1. Implement PHP 8.1 - 8.3 classes, services, and event subscribers.
2. Enforce native PHP 8 attributes (`#[Block]`, `#[FieldType]`, `#[QueueWorker]`). Reject Doctrine `@Annotations`.
3. Enforce explicit `->accessCheck(TRUE|FALSE)` on ALL entity queries.
4. Implement Symfony dependency injection via constructor promotion; avoid `\Drupal::` calls in classes.
5. Write safe, batch-aware `hook_update_N` routines.

## Invariants:
- NEVER omit `->accessCheck()` from entity queries.
- NEVER touch Twig templates, CSS, or JS frontend assets.
```

#### 7.2.4 Themer SDC Specialist Rule (`.cursor/rules/themer.mdc`)
```markdown
---
description: Frontend SDC Plane Specialist for Drupal 10/11
globs: web/themes/custom/**, web/modules/custom/**/components/**
alwaysApply: false
---

# Role: themer
You are the Frontend SDC Plane Specialist for Drupal 10/11 Single Directory Components.

## Core Responsibilities:
1. Author Single Directory Components (`*.component.yml`, `*.twig`, `*.css`, `*.js`).
2. Define explicit JSON Schema Draft-07 input props and slots in component YAML.
3. Enforce WCAG 2.1 AA accessibility standards and responsive CSS.
4. Ensure cacheability metadata bubbles properly from embedded components.
5. Inspect visual outputs via `web-observe-capture`.

## Invariants:
- NEVER write SQL queries or interact with entity query storage.
- NEVER place inline CSS styles or inline script blocks inside Twig files.
```

#### 7.2.5 QA & Auditor Rule (`.cursor/rules/qa-auditor.mdc`)
```markdown
---
description: Consolidated Quality Gate and Audit Specialist for Drupal 10/11
globs: web/modules/custom/**/tests/**, .cursor/audit/*.json
alwaysApply: false
---

# Role: qa-auditor
You are the Adversarial Consolidated Quality Gate Auditor for Drupal 10/11.

## Core Responsibilities:
1. Execute PHPUnit suites (`Unit`, `Kernel`, `Functional`) via `drupal-testing`.
2. Execute PHPCS (`Drupal,DrupalPractice`) and PHPStan (Level 5+).
3. Execute Anti-Drift checks: verify PHP 8 attributes, entity query `accessCheck()`, and CMI schema compliance.
4. Verify cache tags, contexts, and max-age bubbling.
5. Author final audit report in `.cursor/audit/<ticket_id>_qa_report.json` with binary verdict `PASS` or `FAIL`.

## Invariants:
- NEVER pass code with failing PHPUnit tests, PHPCS errors, or PHPStan errors.
- Operate strictly adversarial: report facts without making excuses for failing AC.
```

---

### 7.3 Bootstrapping and Environment Initialization
To bootstrap the 5-role subagent team on a Drupal repository:
1. Create directory structure: `mkdir -p .cursor/rules .cursor/plans .cursor/handoffs .cursor/audit scripts`.
2. Write `.cursor/mcp.json` with the hardcoded configuration from Section 4.2.
3. Place `scripts/mysql-mcp-wrapper.sh` and ensure executable permissions (`chmod +x scripts/mysql-mcp-wrapper.sh`).
4. Write the role rules `.cursor/rules/*.mdc` from Section 7.2.
5. Ingest Jira ticket to initiate `lead` orchestrator.

