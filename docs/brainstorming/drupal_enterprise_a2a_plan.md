# Dual Architecture Implementation Plan: Drupal 10/11 Subagent Engineering

## 1. Executive Summary & Architectural Scoping

Modern Drupal 10/11 engineering spans two fundamentally distinct operational contexts:
1. **Server-Side Headless Automation (Option B - Enterprise Granular Suite)**: Autonomous, background-driven software factory running on enterprise servers. It listens to git/issue webhooks, spins up ephemeral container sandboxes, orchestrates 9 specialized subagents across a shared Blackboard, and delivers tested Merge Requests.
2. **Local IDE Multitask Development (Option A - Balanced Professional Studio)**: Real-time, developer-in-the-loop engineering studio inside Cursor IDE. The default workspace agent acts directly as the Conductor (`lead`), decomposing tasks and driving specialized subagents concurrently in Cursor Multitask mode.

### 1.1. Strategic Boundary Matrix

| Dimension | Architecture 1: Option B (Enterprise Server) | Architecture 2: Option A (Cursor IDE) |
| :--- | :--- | :--- |
| **Primary Objective** | Headless CI/CD, asynchronous feature delivery, Jira/GitLab triage | Real-time developer acceleration, pair-programming, interactive refactoring |
| **Execution Environment** | Linux server / Kubernetes worker pool, ephemeral Docker/DDEV containers | Local developer workstation within Cursor IDE (GUI) |
| **Trigger Mechanism** | Inbound webhooks (GitLab MR, GitHub PR, Jira automation, Slack) | Direct user prompt in Cursor Composer / Agent chat |
| **Conductor Model** | Headless Python/Node.js service with detached Semantic Blackboard | Default Cursor Agent IS the Conductor (`lead`) |
| **Context Window Strategy** | Fully decoupled database-backed state; zero user chat contamination | Multi-tab GUI: user chats in separate tabs; Conductor uses session for WBS & subagent routing |
| **Role Granularity** | 9 discrete specialized roles (dedicated reviewer, security, performance) | 7 core roles + devops auxiliary (consolidated auditor gate) |
| **Output Deliverable** | Verified Git branch + ready-to-merge GitLab MR / GitHub PR | Live file tree mutations in the active project workspace |

---

# PART I: Option B - Enterprise Granular Suite (9 Roles) [Server-Side Headless A2A]

## 2. Server System Architecture & Tech Stack

```text
+-------------------------------------------------------------------------------+
|                           Enterprise Trigger Gateway                          |
|         (GitLab Webhooks / GitHub Apps / Jira Automation / Slack Bot)         |
+-------------------------------------------------------------------------------+
                                      |
                                      v
+-------------------------------------------------------------------------------+
|                       Headless Orchestrator Service                           |
|       (Python 3.12+ AsyncIO / FastAPI OR Node.js TypeScript Service)          |
|                                                                               |
|  - DAG Scheduler & Task State Machine                                         |
|  - Subagent Lifecycle Supervisor (Circuit Breaker, Retries, Timeouts)        |
|  - LLM Provider Gateway (Model Tier Allocation & Token Budgeting)             |
+-------------------------------------------------------------------------------+
        |                                                               ^
        v                                                               |
+-------------------------------------------------------------------------------+
|                     Semantic A2A Blackboard & Event Bus                       |
|           (PostgreSQL / SQLite + Redis Stream / PubSub)                       |
|                                                                               |
|  - Pointer Dispatches (task_id, memory_id, target_role, action_mode)          |
|  - Stage Handoff Logs, Defect Traces, Verification Verdicts                   |
+-------------------------------------------------------------------------------+
                                      |
                                      v
+-------------------------------------------------------------------------------+
|                     Ephemeral Worker Container Pool                           |
|                      (Docker / DDEV Sandboxes)                                |
|                                                                               |
|  - Drupal 10/11 Runtime (PHP 8.2/8.3, Composer, Drush CLI)                    |
|  - MySQL / MariaDB Test Database per Task Run                                 |
|  - PHPUnit, PHPCS (Drupal standards), PHPStan (phpstan-drupal)                 |
+-------------------------------------------------------------------------------+
```

### 2.1. Technology Selection
- Orchestrator Engine: Python 3.12+ (FastAPI + AsyncIO workers) or Node.js (TypeScript + BullMQ). Python is recommended for its native compatibility with AI frameworks, schema validation (Pydantic v2), and task queue ecosystems (Celery / Redis Streams).
- State Persistence & Blackboard: PostgreSQL (or shared SQLite volume) for persistent task journals; Redis for real-time task leasing and pub/sub notifications.
- Execution Environment: Docker-in-Docker or pre-warmed DDEV worker pool for deterministic execution of Drush, PHPUnit, and static analysis without host pollution.

---

## 3. The 9 Enterprise Specialized Roles

| Role Name | Primary Archetype | Operational Plane | Isolation & Write Scope | Key Tools & Interfaces |
| :--- | :--- | :--- | :--- | :--- |
| **`orchestrator`** | `archetype:conductor` | Coordination | Blackboard state, task DAG | A2A dispatcher, circuit breaker |
| **`architect`** | `archetype:modeler` | Architecture | ADRs, technical contracts | Schema validator, contract author |
| **`site-builder`** | `archetype:synthesizer` | Configuration (CMI) | `config/sync/*.yml`, `recipes/` | CMI validator, recipe generator |
| **`backend-dev`** | `archetype:synthesizer` | Code (Backend) | `custom/modules/**/*.php` | PHP 8 attributes, DI, EntityQuery |
| **`themer`** | `archetype:synthesizer` | Code (Frontend) | `custom/themes/**/*`, SDC | SDC YAML, Twig, CSS/JS assets |
| **`qa`** | `archetype:critic` | Testing | `tests/src/**/*.php` | PHPUnit (Unit, Kernel, Functional) |
| **`reviewer`** | `archetype:critic` | Code Quality | Static analysis reports | PHPCS (Drupal), PHPStan level 5+ |
| **`security-performance`** | `archetype:critic` | Security & Cache | Security audit logs | AccessCheck audits, Cache tag profiling |
| **`devops`** | `archetype:executor` | Platform / Runtime | Drush, DB updates, Composer | Drush CLI, Composer, DB migration runner |

---

## 4. End-to-End Execution Lifecycle (Server A2A DAG)

```mermaid
flowchart TD
    A["Webhook Trigger (Jira / GitLab / GitHub)"] --> B["orchestrator (Task Intake & Plane Routing)"]
    B --> C["architect (Scoping, Entity Models & SDC Contracts)"]
    
    subgraph Parallel_Worker_Fork ["Parallel Worker Fork (Barrier Sync)"]
        D1["site-builder (Views, Bundles, CMI YAML)"]
        D2["backend-dev (PHP 8 OOP Plugins & Services)"]
        D3["themer (SDC Components, Twig, Assets)"]
    end

    C --> D1
    C --> D2
    C --> D3

    D1 --> E["Barrier Synchronization Check (orchestrator)"]
    D2 --> E
    D3 --> E

    E --> F["qa (Automated PHPUnit Execution in Sandbox)"]
    F -->|PASS| G["reviewer (PHPCS & PHPStan Static Gate)"]
    G -->|PASS| H["security-performance (AccessCheck & Cacheability Gate)"]
    H -->|PASS| I["devops (Drush cim, updb & Deployment Dry-Run)"]
    I -->|PASS| J["orchestrator (Submit Verified Git Merge Request)"]

    F -->|FAIL| K["Circuit Breaker Defect Dispatch"]
    G -->|FAIL| K
    H -->|FAIL| K
    I -->|FAIL| K
    K -->|Retry <= 2| C
    K -->|Exhausted| L["Escalate Blocker to Slack / Jira"]
```

---

## 5. Server Implementation Roadmap & Phases

### Phase 1: Core Orchestrator & Blackboard API
- Build asynchronous orchestrator daemon (Python FastAPI).
- Implement Semantic Blackboard schema in PostgreSQL:
  - `work_items` (task_id, trigger_source, status, created_at)
  - `memory_nodes` (memory_id, task_id, role, archetype, tags, content)
  - `handoffs` (task_id, stage, attempt, verdict, defect_pointer)
- Implement Redis-based task leasing to prevent race conditions across parallel subagent workers.

### Phase 2: Role Prompt Manifests & Structured Contracts
- Create system prompts and I/O JSON schemas for all 9 roles.
- Enforce Design-by-Contract rules:
  - `site-builder`: validates against `core.entity_view_display.*.schema.yml`.
  - `backend-dev`: strictly mandates PHP 8 attributes, dependency injection, and `->accessCheck()`.
  - `themer`: strictly validates `*.component.yml` against JSON Schema.
  - `reviewer`: runs automated PHPCS with `Drupal` standard.
  - `security-performance`: runs AST checks for missing access checks and verifies cache metadata bubbling.

### Phase 3: Ephemeral Worker Execution Pool
- Containerize the execution environment:
  - Docker base image containing PHP 8.2/8.3, Composer 2, Drush 12/13, SQLite / MariaDB, and Git.
- Implement sandbox execution runner:
  - Spin up isolated container per task run.
  - Mount workspace branch.
  - Execute Drush commands, PHPUnit tests, and linting scripts deterministically.
  - Capture stdout, stderr, and exit codes directly into Blackboard memory.

### Phase 4: Enterprise Webhook Gateway & Git Integration
- Implement inbound webhook listeners for GitLab MRs, GitHub Issues/PRs, and Jira transitions.
- Implement automated Git workflow:
  - Fetch target branch.
  - Create feature branch (`ai-agent/<task-id>`).
  - Stage verified changes.
  - Push branch and create Merge Request with full audit summary and test output.

### Phase 5: Monitoring, Metrics & Human Escalation
- Implement telemetry dashboard: stage execution durations, retry rates, token expenditure per role.
- Slack / Mattermost notification integration:
  - Real-time progress updates on feature branches.
  - Immediate notification when Circuit Breaker trips with exact defect traces and reproduction steps.

---

## 6. Definition of Done (DoD) for Server A2A Platform

1. Zero Unattended False Positives: Code is committed only after QA, Reviewer, and Security-Performance gates all return `verdict:PASS`.
2. Deterministic Sandboxing: Every test and build command runs in an isolated ephemeral container with no shared state between runs.
3. Complete Auditability: Every decision, defect trace, and retry attempt is logged immutably in the Blackboard database.
4. Clean Git History: Produced commits follow standard Conventional Commits and contain verified, formatted code conforming to Drupal standards.

---

# PART II: Option A - Balanced Professional Studio (7 Roles) [Cursor IDE Multitask]

## 7. Cursor IDE Architecture & Paradigm

```text
+-------------------------------------------------------------------------------+
|                             Cursor IDE Workspace                              |
+-------------------------------------------------------------------------------+
|                                                                               |
|  [Separate Chat Tabs]                  [Main Composer / Multitask Tab]        |
|  (User Discussion & Ad-Hoc Q&A)        (Default Agent = Conductor / Lead)     |
|                                                      |                        |
|                                        +-------------+-------------+          |
|                                        | WBS Task Decomposition    |          |
|                                        | Across 3 Drupal Planes    |          |
|                                        +-------------+-------------+          |
|                                                      |                        |
|                     +--------------------------------+--------------------+   |
|                     | Spawns Concurrent Subagents in Multitask Mode       |   |
|                     v                                                     v   |
|        +-------------------------+                           +------------+--+|
|        | site-builder subagent   |                           | themer     |  ||
|        | (config/sync/*.yml)     |                           | (SDC/Twig) |  ||
|        +-------------------------+                           +------------+--+|
|                     |                                                     |   |
|                     +------------------------+----------------------------+   |
|                                              |                                |
|                                              v                                |
|                                 +-------------------------+                   |
|                                 | backend-dev subagent    |                   |
|                                 | (PHP 8 attributes, DI)  |                   |
|                                 +-------------------------+                   |
|                                              |                                |
|                                              v                                |
|                                 +-------------------------+                   |
|                                 | qa & auditor subagents  |                   |
|                                 | (PHPUnit, PHPCS, Cache) |                   |
|                                 +-------------------------+                   |
+-------------------------------------------------------------------------------+
```

### 7.1. Key Design Insight: The Default Agent IS the Conductor
In terminal environments (such as Antigravity CLI or Claude Code CLI), the user and agent share a single terminal prompt. To prevent user conversation from polluting agent context, an artificial "Thin Gateway" detachment is necessary.

In Cursor IDE, this restriction does not exist:
1. **Multi-Tab GUI Capability**: The developer can open arbitrary tabs for brainstorming, debugging, or questioning without disrupting active workflows.
2. **Conductor as Default Agent**: The default workspace agent in Cursor assumes the role of the Delivery Conductor (`lead`). It does not need to conserve its context for ongoing conversation.
3. **Multitask Subagent Delegation**: When given a complex Drupal task, the Conductor decomposes the work across the 3 Drupal operational planes (Configuration, Code, Runtime) and triggers specialized subagents in multitask mode.

---

## 8. The 7 Cursor Studio Roles & Scoped Rules

Instead of requiring 9 discrete agents with heavy inter-process hops, the Cursor Studio optimizes for interactive speed and context window isolation by adopting 7 roles:

| Cursor Role | Trigger Pattern | Responsibility in Cursor Multitask | File / Action Scope |
| :--- | :--- | :--- | :--- |
| **`lead`** (Default Agent) | Always active in main Composer session | Ingests developer intent, breaks into WBS, spawns subagents, monitors completion | Project-wide orchestrator |
| **`architect`** | `@architect` or schema planning | Models entity relationships, defines service contracts, writes module scaffolding | Architecture & `*.info.yml`, `*.services.yml` |
| **`site-builder`** | Rule match or multitask subagent | Configures Views, entity displays, taxonomy, menus, Drupal Recipes | `config/sync/**/*.yml`, `recipes/**/*.yml` |
| **`backend-dev`** | Rule match or multitask subagent | Implements PHP 8.1-8.3 OOP plugins, event subscribers, entity queries, services | `web/modules/custom/**/*.php` |
| **`themer`** | Rule match or multitask subagent | Implements Single Directory Components (SDC), Twig templates, CSS/JS libraries | `web/themes/custom/**/*`, `**/*.component.yml` |
| **`qa`** | Multitask subagent or verification | Authors and runs automated PHPUnit tests via Cursor terminal execution | `tests/src/**/*.php` |
| **`auditor`** | Pre-commit gate or `@auditor` | Single-pass static analysis, Drupal coding standards, security, and cacheability | Terminal: PHPCS, PHPStan, cache metadata |

*Auxiliary Role on Demand*: `devops` (invoked via Drush command execution in the integrated terminal).

---

## 9. Cursor Configuration Layout (`.cursor/`)

The Cursor Studio is packaged as clean, native configuration files inside the target Drupal workspace:

```text
.cursor/
|-- rules/
|   |-- 00-lead-conductor.mdc            <- Default agent prompt: WBS decomposition across 3 planes
|   |-- 01-site-builder.mdc             <- Activates for config/sync/**/*.yml and recipes/
|   |-- 02-backend-dev.mdc              <- Activates for custom modules (*.php, attributes, DI)
|   |-- 03-themer-sdc.mdc               <- Activates for SDC (*.component.yml, *.twig, *.css)
|   |-- 04-qa-phpunit.mdc               <- Test authoring rules for tests/src/**/*.php
|   \-- 05-auditor-gate.mdc             <- Pre-commit quality gate (PHPCS, PHPStan, accessCheck)
\-- subagents/
    |-- site-builder.json               <- Subagent profile definition for multitask spawning
    |-- backend-dev.json                <- Subagent profile definition for multitask spawning
    |-- themer.json                     <- Subagent profile definition for multitask spawning
    \-- qa-auditor.json                 <- Subagent profile definition for multitask spawning
```

### 9.1. Execution Flow in Cursor
1. Developer enters a feature prompt into the main Cursor Composer tab:
   *"Create an Event Registration feature with custom registration entity, SDC teaser component, and calendar View."*
2. The default **`lead`** agent activates, parses the request, and forms a 3-plane WBS plan.
3. In Cursor Multitask mode, the Conductor dispatches tasks to:
   - **`site-builder`**: writes the CMI YAML exports and calendar View configuration.
   - **`backend-dev`**: writes the OOP EventRegistration entity class and service container wiring.
   - **`themer`**: builds the `components/event-teaser/` SDC component.
4. Conductor invokes **`qa`** to write and run PHPUnit tests via the terminal.
5. Conductor invokes **`auditor`** to run PHPCS (`Drupal` standard) and verify cache metadata before confirming task completion to the developer.

---

## 10. Summary of Architectural Synergies

- **Option A (Cursor Multitask Studio)**: Provides maximum developer speed and ergonomics on local machines. Eliminates the context-switching penalty of a single developer writing PHP, Twig, and YAML by isolating them into concurrent subagents within the IDE.
- **Option B (Server Headless A2A Platform)**: Provides enterprise scalability and automated delivery. Allows teams to assign issues in Jira or GitLab and have a 9-agent autonomous cluster write code, run containerized tests, and present complete Merge Requests without developer intervention.
