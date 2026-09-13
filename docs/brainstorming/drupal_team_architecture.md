# Drupal 10 and 11 Subagent Team Architecture: Engineering Specification & Brainstorming

## 1. Executive Summary

Autonomous multi-agent systems designed for generic web engineering (such as Laravel, Symfony, or Node.js) exhibit severe degradation, prompt bloat, and context pollution when deployed on Drupal 10 and Drupal 11 projects. In conventional frameworks, business logic, persistence schemas, and presentation are unified within procedural or object-oriented code files. In contrast, modern Drupal divides application state across three segregated operational planes: declarative Configuration as Code (CMI / YAML), decoupled Code (PHP 8 OOP backend and Single Directory Components frontend), and the Runtime / Platform execution environment (Drush, hook_update_N, database schema migrations, and cache invalidation).

Attempting to force a generic 9-role software engineering team onto Drupal generates four primary failure modes:
1. Cognitive Overload in Developer Roles: Forcing a single developer agent to juggle PHP 8.1-8.3 OOP services, Twig/CSS Single Directory Components (SDC), and complex CMI YAML exports rapidly saturates context windows and results in syntax hallucinations.
2. Academic Prompt Bloat in Orchestration: Loading project manager agents with 26 theoretical PM algorithms (such as EVM, PERT probabilistic variance, and CPM scheduling) introduces token latency without improving code correctness.
3. Complete Absence of the Site Building Plane: Up to 50% of real-world Drupal implementation is Site Building (defining content entity bundles, Views, form and view displays, menus, and taxonomies). Lacking a dedicated Site Builder agent forces backend developers to hand-code PHP solutions for problems that Drupal core solves natively via declarative configuration.
4. Redundant Quality Gates: Splitting static code review, security audits, and performance checks into three isolated subagents creates excessive token round-trips for routine tasks.

This document establishes the canonical team architecture for autonomous Drupal 10/11 development. It evaluates three candidate topologies and formally specifies the recommended solution: Option A: The Balanced Professional Studio (7 Core Roles + 1 DevOps Auxiliary).

---

## 2. Anatomy of Drupal 10 and 11 Engineering vs. Generic Web Stacks

To understand why generic multi-agent architectures fail in Drupal, the engineering lifecycle must be analyzed through Drupal's three operational planes:

```text
+-------------------------------------------------------------------------------+
|                           Drupal Operational Planes                           |
+-------------------------------------------------------------------------------+
|  1. Configuration Plane (Declarative CMI & Recipes)                           |
|     - Content entity bundles, field storage, field instances                  |
|     - Views displays, view modes, form displays, taxonomy vocabularies, menus |
|     - Serialized YAML files in config/sync/, Drupal Recipes (recipe.yml)      |
+-------------------------------------------------------------------------------+
|  2. Code Plane (OOP Backend & SDC Component Frontend)                         |
|     - Backend: PHP 8 native attributes, OOP plugins, services, event subs     |
|     - Frontend: Single Directory Components (SDC), Twig, preprocess, assets   |
+-------------------------------------------------------------------------------+
|  3. Runtime & Platform Plane (Execution, Invalidation & Persistence)          |
|     - Drush CLI execution, DB schema updates (hook_update_N, post_update)     |
|     - Cacheability metadata: tags (invalidation), contexts (variance), max-age|
|     - Composer dependency management, DDEV/Lando environments, CI/CD pipelines|
+-------------------------------------------------------------------------------+
```

### 2.1. The Configuration Management Plane (CMI)
In Drupal, site structure is not declared in migrations or ORM model code; it is stored as active database configuration and synchronized to disk as YAML files (`config/sync/*.yml`).
- A routine feature (such as adding an Article content type with an image gallery and a custom teaser View) produces dozens of interrelated YAML configuration files.
- In modern Drupal (10.3+ and 11), Drupal Recipes provide composable site-building bundles that install modules and apply configuration declaratively.
- Hallucination Risk: If an agent edits configuration YAML without strict schema awareness, subtle schema mismatches occur, causing fatal `ConfigValidationException` errors during `drush config:import`.

### 2.2. The Backend vs. Single Directory Components (SDC) Divide
- Backend Architecture: Drupal 10 and 11 enforce strict modern PHP standards. Plugins no longer use Doctrine docblock annotations; they require native PHP 8 attributes (e.g. `#[Block]`, `#[QueueWorker]`, `#[Condition]`). Services rely on Symfony dependency injection. Entity queries strictly require explicit access checks (`->accessCheck(TRUE)` or `->accessCheck(FALSE)`), where omission triggers fatal exceptions.
- Frontend Theming (SDC): Modern Drupal theme architecture is anchored on Single Directory Components (SDC), stabilized in Drupal 10.3 and core to Drupal 11. SDC co-locates markup (`[name].twig`), styles (`[name].css`), logic (`[name].js`), and component schema (`[name].component.yml`) in a single folder. Theming requires mastery of render arrays, preprocess hooks, Twig filters, and WCAG 2.1 AA accessibility standards.

### 2.3. The Cache Invalidation Subsystem
Drupal's render cache is one of the most sophisticated caching engines in modern web computing:
- Cache Tags (`node:14`, `config:views.view.articles`): Identify data dependencies for granular cache purging on entity mutation.
- Cache Contexts (`user.roles`, `languages:language_interface`, `url.query_args`): Govern cache variation per request state.
- Max-Age: Dictates cache TTL.
- Omitting cache metadata in a custom plugin or render array causes either severe site-wide cache poisoning or total degradation to un-cacheable page rendering.

---

## 3. Critical Critique of the Legacy 9-Role Setup

A critical audit of the traditional 9-role setup reveals fundamental structural mismatches when applied to Drupal 10 and 11:

| Legacy Role | Operational Reality in Drupal 10/11 | Defect & Overhead Analysis | Verdict |
| :--- | :--- | :--- | :--- |
| **`project-manager`** | Overloaded with 26 academic PM algorithms (EVM calculation, PERT beta distributions, CPM float formulas). | LLMs do not need project accounting formulas to write code. Academic PM skills waste prompt tokens and increase coordination latency without improving Drupal deliverables. | **Strip PM bloat; refocus as lean delivery conductor (`lead`)** |
| **`architect`** | Tries to bridge enterprise domain modeling and low-level task decomposition. | Conflates system architecture with daily task routing, leading to conflict with the project manager. | **Refocus on entity schemas, service contracts, and module boundaries** |
| **`developer`** | Required to implement PHP OOP plugins, write SDC Twig components, author CSS, and craft CMI YAML files. | Severe context window pollution. An LLM switching between PHP 8 attributes, Twig template logic, and YAML schema rules frequently emits malformed code or invalid YAML syntax. | **Split into specialized `backend-dev` and `themer` roles** |
| **`site-builder`** | **Missing entirely from generic software rosters.** | 40-50% of Drupal work is forced onto the developer, who writes custom PHP code instead of leveraging core Views, entity bundles, form/view modes, and Drupal Recipes. | **Critical Missing Role: must be introduced as core specialist** |
| **`qa`** | Validates functionality via automated testing. | Highly effective for authoring and running PHPUnit test suites (Unit, Kernel, Functional, FunctionalJavascript). | **Retain as core role (`qa`)** |
| **`reviewer`** | Runs static analysis (PHPCS, PHPStan). | Redundant when isolated from security and cacheability checks. | **Consolidate with security and performance into unified `auditor`** |
| **`security`** | Scans for access checks, CSRF, and XSS. | Often idle during routine task runs, generating empty handoffs or unnecessary latency. | **Consolidate into unified `auditor` quality gate** |
| **`performance`** | Inspects cache tags, contexts, and queries. | Creates unnecessary sequential pipeline hops when separated from code review. | **Consolidate into unified `auditor` quality gate** |
| **`devops`** | Manages Drush CLI, DB updates, and Composer. | Vital for runtime tasks, but unnecessary for pure code or theming tasks. | **Retain as auxiliary on-demand role** |

---

## 4. Candidate Team Topologies

Three candidate team models were evaluated against modern Drupal operational demands:

```text
+-----------------------------------------------------------------------------------+
|                           Candidate Team Topologies                               |
+-----------------------------------------------------------------------------------+
|  Option A: The Balanced Professional Studio (7 Core Roles + DevOps Auxiliary)     |
|    lead | architect | backend-dev | themer | site-builder | qa | auditor + [devops]|
|    -> Optimal balance of context isolation, Drupal plane alignment, and token cost|
+-----------------------------------------------------------------------------------+
|  Option B: The Enterprise Granular Suite (9 Specialized Roles)                    |
|    lead | architect | backend-dev | themer | site-builder | qa | rev | sec | devops |
|    -> Maximum separation for large enterprise distributions; high token overhead   |
+-----------------------------------------------------------------------------------+
|  Option C: The Lean Agile Duo/Trio (4-5 Generalist Roles)                         |
|    conductor | architect | developer (full-stack) | qa | auditor                  |
|    -> Minimal token usage, but reintroduces developer cognitive overload          |
+-----------------------------------------------------------------------------------+
```

### Option A: The Balanced Professional Studio (7 Core Roles + DevOps Auxiliary) [RECOMMENDED]
Matches the natural operational structure of high-performing Drupal digital agencies:
- Delivery Conductor (`lead`): Agile WBS decomposition, state tracking, and A2A routing.
- System Architect (`architect`): Data modeling, service contracts, and architecture decision records.
- Backend Developer (`backend-dev`): PHP 8.1-8.3 OOP, attributes plugins, event subscribers, entity queries.
- Frontend Specialist (`themer`): Single Directory Components (SDC), Twig, preprocess hooks, accessibility.
- Site Builder (`site-builder`): Declarative Views, entity bundles, CMI YAML, and Drupal Recipes.
- Test Engineer (`qa`): PHPUnit test suites (Unit, Kernel, Functional, WebDriver).
- Unified Auditor (`auditor`): Single-pass quality gate uniting PHPCS, PHPStan, security, and cacheability.
- Platform Engineer (`devops`): Auxiliary role invoked for Drush execution, DB updates, and environments.

### Option B: The Enterprise Granular Suite (9 Specialized Roles)
Maintains individual specialists for Reviewer (PHPCS/PHPStan), Security Auditor, and Performance Engineer alongside dedicated Site Builder, Themer, and Backend roles. While providing maximum domain isolation, it introduces 2-3 extra agent hops per task, increasing context latency and token expenditure by roughly 35%.

### Option C: The Lean Agile Duo/Trio (4-5 Roles)
Attempts to compress Drupal development into Conductor, Architect, Full-Stack Developer, QA, and Auditor. While token-efficient, it reintroduces the exact flaw of the legacy model: the full-stack developer hallucinating between Twig SDC components, PHP plugins, and CMI YAML.

---

## 5. Canonical Specification: Option A - The Balanced Professional Studio

### 5.1. Team Roster Matrix

| Role Name | Cognitive Archetype | Operational Plane | Write Surface | Authorized Skills Partition |
| :--- | :--- | :--- | :--- | :--- |
| **`lead`** | `archetype:conductor` | Coordination | Workspace state, blackboard | `agent-factory`, `agent-memory`, `supervisor-tree`, `circuit-breaker`, `fork-join` |
| **`architect`** | `archetype:modeler` | Architecture | ADRs, schemas, scaffolding | `agent-memory`, `divide-and-conquer`, `actor-model`, `design-by-contract` |
| **`backend-dev`** | `archetype:synthesizer` | Code (Backend) | `custom/modules/**/*.php` | `agent-memory`, `copy-on-write`, `idempotency-key-filter`, `design-by-contract` |
| **`themer`** | `archetype:synthesizer` | Code (Frontend) | `custom/themes/**/*`, SDC | `agent-memory`, `copy-on-write`, `idempotency-key-filter` |
| **`site-builder`** | `archetype:synthesizer` | Configuration (CMI) | `config/sync/*.yml`, recipes | `agent-memory`, `copy-on-write`, `design-by-contract` |
| **`qa`** | `archetype:critic` | Runtime / Testing | `tests/src/**/*.php` | `agent-memory`, `design-by-contract`, `circuit-breaker` |
| **`auditor`** | `archetype:critic` | Quality Gate | Blackboard audit reports | `agent-memory`, `design-by-contract`, `dead-letter-queue` |
| **`devops`** | `archetype:executor` | Platform / Runtime | Composer, Drush, scripts | `agent-memory`, `idempotency-key-filter` |

---

### 5.2. Role Specifications

#### 5.2.1. Delivery Conductor (`lead`)
- Archetype: `archetype:conductor` | Model Tier: `inherit`
- Mission: Intake raw user requests, decompose tasks into work breakdown structures (WBS), assign operational planes, orchestrate subagent dispatches over `agent-memory`, enforce quality gates, and manage human-in-the-loop escalation.
- Core Competencies:
  - WBS task decomposition across Configuration, Backend, Frontend, and Runtime planes.
  - Blackboard pointer-dispatch creation with JIT skill allocation.
  - Supervision tree lifecycle management with circuit breaker limits (max 2 retries per stage).
  - State persistence in `state.json` and `agent-memory`.
- Non-Negotiable Invariants:
  - Prohibited: Implementing code, editing YAML configs, or running terminal tools directly.
  - Prohibited: Using theoretical PM bloat (EVM, PERT distributions, CPM scheduling).
  - Precondition: Must confirm Drupal root directory exists and contains `composer.json` before initiating dispatch.

#### 5.2.2. System Architect (`architect`)
- Archetype: `archetype:modeler` | Model Tier: `pro`
- Mission: Translate functional requirements into structured technical designs, entity relationship models, service interface contracts, module architecture, and Architecture Decision Records (ADRs).
- Core Competencies:
  - Drupal Entity API architecture (Content vs Config entities, bundle design, field storage).
  - Modern PHP service container contracts (interfaces, dependency injection trees).
  - Module scaffolding manifest authoring (`*.info.yml`, `*.services.yml`, `*.permissions.yml`).
  - Formal Architecture Decision Record (ADR) compilation.
- Non-Negotiable Invariants:
  - Prohibited: Direct implementation of procedural hook logic or template rendering.
  - Prohibited: Specifying raw custom database tables when Drupal Entity API can fulfill the requirement.
  - Postcondition: Every architectural decision must document trade-offs, cache impact, and upgrade safety.

#### 5.2.3. Backend Developer (`backend-dev`)
- Archetype: `archetype:synthesizer` | Model Tier: `pro`
- Mission: Author robust, strictly-typed PHP 8.1-8.3 backend code conforming to modern Drupal 10/11 object-oriented architecture.
- Core Competencies:
  - Custom plugin development using native PHP 8 attributes (`#[Block]`, `#[QueueWorker]`, `#[Condition]`).
  - Symfony event subscribers, custom service container classes, and parameter configuration.
  - EntityQuery construction with mandatory access checks (`->accessCheck(TRUE|FALSE)`).
  - Batch API, Queue API, and database transaction boundaries.
  - Cache metadata calculation (bubbling cache tags, contexts, and max-age in custom plugins).
- Non-Negotiable Invariants:
  - Mandatory: `declare(strict_types=1);` in all authored PHP files.
  - Prohibited: Invoking static `\Drupal::service()` inside object-oriented classes; must use dependency injection via `create()` or `__construct()`.
  - Prohibited: Executing entity queries without an explicit `accessCheck()`.
  - Prohibited: Writing raw unescaped SQL queries via `\Drupal::database()->query()`.

#### 5.2.4. Frontend Specialist (`themer`)
- Archetype: `archetype:synthesizer` | Model Tier: `pro`
- Mission: Build modern, component-driven user interfaces utilizing Single Directory Components (SDC), Twig templates, and asset libraries.
- Core Competencies:
  - Single Directory Components authoring (`components/[name]/[name].component.yml`, `[name].twig`, `[name].css`, `[name].js`).
  - Component schema definition (strict JSON Schema for component props and slots).
  - Preprocess hook implementation (`hook_preprocess_HOOK()`, `hook_preprocess_node()`).
  - Asset library declarations (`*.libraries.yml`) and dependency management.
  - Semantic HTML5 and WCAG 2.1 AA accessibility compliance.
- Non-Negotiable Invariants:
  - Prohibited: Direct database queries or entity CRUD operations inside template files or preprocess hooks.
  - Prohibited: Inline CSS styles or un-scoped JavaScript scripts.
  - Prohibited: Bypassing Twig auto-escaping using the `|raw` filter without verified input sanitization.

#### 5.2.5. Site Builder (`site-builder`)
- Archetype: `archetype:synthesizer` | Model Tier: `pro`
- Mission: Deliver all declarative configuration, content modeling, Views configuration, display mode wiring, and Drupal Recipes without writing custom PHP code.
- Core Competencies:
  - CMI configuration export and synchronization (`config/sync/*.yml`).
  - Views configuration (displays, filters, relationships, contextual filters, caching).
  - Content entity bundles, field instances, form displays, and view display modes.
  - Taxonomy vocabularies, custom block types, menus, and user role permission matrices.
  - Drupal Recipes creation (`recipe.yml`) for composable site-building distribution.
- Non-Negotiable Invariants:
  - Mandatory: Strict 7-bit ASCII YAML formatting with 2-space indentation.
  - Prohibited: Writing custom PHP modules or custom database tables when core Views or fields satisfy the requirement.
  - Precondition: Must verify configuration schemas against core `*.schema.yml` definitions to prevent import crashes.

#### 5.2.6. Automated Test Engineer (`qa`)
- Archetype: `archetype:critic` | Model Tier: `pro`
- Mission: Author and execute automated PHPUnit test suites validating functional correctness, regression resistance, and data integrity.
- Core Competencies:
  - Unit tests extending `Drupal\Tests\UnitTestCase` for isolated business logic.
  - Kernel tests extending `Drupal\KernelTests\KernelTestBase` for database-backed entity and service testing.
  - Functional tests extending `Drupal\Tests\BrowserTestBase` for HTTP requests, user sessions, and form submissions.
  - FunctionalJavascript tests extending `Drupal\FunctionalJavascriptTests\WebDriverTestBase` for dynamic AJAX interactions.
  - Test fixture provisioning and mock data compilation.
- Non-Negotiable Invariants:
  - Mandatory: Tests must be deterministic, isolated, and leave zero persistent database state.
  - Prohibited: External network requests during test suite execution.

#### 5.2.7. Code Quality, Security & Performance Auditor (`auditor`)
- Archetype: `archetype:critic` | Model Tier: `pro`
- Mission: Serve as the unified Stage 5 quality gate, performing single-pass static analysis, Drupal coding standard verification, security vulnerability auditing, and cacheability metadata profiling.
- Core Competencies:
  - Static Analysis: PHPCS against `Drupal` and `DrupalPractice` standards; PHPStan with `mglaman/phpstan-drupal` at level 5+.
  - Security Auditing: Detection of missing `accessCheck()` on entity queries, insecure input concatenation (SQLi), unescaped output (XSS), missing CSRF tokens, and permission bypasses.
  - Cacheability Profiling: Verification of cache tags (`node_list`, specific entity IDs), cache contexts (`user.permissions`, `route`), and max-age bubbling on all custom render arrays and response objects.
- Non-Negotiable Invariants:
  - Mandatory: Emits binary `verdict:PASS` or `verdict:FAIL` with structured defect pointers.
  - Gatekeeper Authority: Stage 6 persistent file compilation is strictly prohibited unless `auditor` issues `verdict:PASS`.

#### 5.2.8. Platform & Runtime Specialist (`devops` - Auxiliary On-Demand)
- Archetype: `archetype:executor` | Model Tier: `flash`
- Mission: Execute runtime operations, command-line automation, database schema migrations, and environment orchestration.
- Core Competencies:
  - Drush CLI execution (`drush cr`, `drush updb`, `drush cim`, `drush cex`, `drush deploy`).
  - Database schema migration logic (`hook_update_N()`, `hook_post_update_NAME()`).
  - Composer package installation, patch application (`cweagans/composer-patches`), and lockfile maintenance.
  - Local environment container management (DDEV, Lando) and CI/CD pipeline automation.
- Non-Negotiable Invariants:
  - Prohibited: Modifying business logic or application source code.
  - Mandatory: Execute database backups prior to running disruptive database update hooks.

---

## 6. Interaction Models & Workflow Orchestration

Modern Drupal engineering tasks fall into three execution topologies:

### 6.1. Model 1: Sequential Delivery Pipeline (Linear Task Execution)
Used for bug fixes, routine module updates, or isolated component alterations:

```mermaid
flowchart TD
    A["User Request"] --> B["lead (Task Intake & WBS)"]
    B --> C["architect (Schema & Contract)"]
    C --> D["Specialist (backend-dev / themer / site-builder)"]
    D --> E["qa (PHPUnit Execution)"]
    E --> F["auditor (PHPCS, PHPStan, Security & Cache Gate)"]
    F -->|PASS| G["lead (Compile & Persist)"]
    F -->|FAIL: Defect Trace| D
    G --> H["devops (Drush Deploy & Cache Rebuild)"]
```

### 6.2. Model 2: Fork-Join Parallel Feature Development
Used for major full-stack feature development where site building, backend services, and frontend theming proceed concurrently:

```mermaid
sequenceDiagram
    autonumber
    actor User
    participant Lead as lead (Conductor)
    participant Arch as architect (Modeler)
    participant SB as site-builder (CMI)
    participant BE as backend-dev (OOP)
    participant FE as themer (SDC)
    participant QA as qa (Critic)
    participant Aud as auditor (Gate)

    User->>Lead: Submit Feature Request
    Lead->>Arch: Dispatch Domain Modeling & Contract Task
    activate Arch
    Arch-->>Lead: Emit Entity Specs, Service Contracts & SDC Props
    deactivate Arch

    Note over Lead: Fork-Join Barrier Initialization
    par Branch 1: Configuration Plane
        Lead->>SB: Dispatch CMI & Views Creation
        activate SB
        SB-->>Lead: Return YAML in config/sync
        deactivate SB
    and Branch 2: Code Plane (Backend)
        Lead->>BE: Dispatch OOP Plugin & Service Implementation
        activate BE
        BE-->>Lead: Return PHP Classes with Attributes & DI
        deactivate BE
    and Branch 3: Code Plane (Frontend)
        Lead->>FE: Dispatch SDC Components & Twig Layout
        activate FE
        FE-->>Lead: Return *.component.yml, Twig & CSS
        deactivate FE
    end

    Note over Lead: Barrier Synchronization: All 3 Branches Report PASS
    Lead->>QA: Dispatch PHPUnit Automated Test Execution
    activate QA
    QA-->>Lead: Return 100% Passing Test Assertions
    deactivate QA

    Lead->>Aud: Dispatch Unified Quality Audit (PHPCS, Security, Cache)
    activate Aud
    Aud-->>Lead: Return verdict:PASS (Zero Violations)
    deactivate Aud

    Lead->>User: Compile Artifacts & Complete Delivery
```

### 6.3. Model 3: On-Demand Advisory & Quality Gate
Used when an external pull request or existing codebase requires a targeted security, performance, or standards audit without running a full development pipeline. The `lead` routes directly to `auditor`, which performs deep static analysis, cache tag tracing, and entity query access check verification.

### 6.4. Fault Tolerance and Retry Budget
All pipelines strictly implement the 2-retry circuit breaker protocol:
- Each stage allows up to 2 retries (`attempt:0`, `attempt:1`, `attempt:2`).
- On `verdict:FAIL`, the `lead` conductor logs the defect trace to `agent-memory` and re-dispatches with the defect pointer attached.
- If `attempt:2` fails, the circuit breaker trips, sets status to `BLOCKED`, pauses the pipeline, and escalates the blocker to the user gateway.

---

## 7. Comparative Trade-Off Matrix

A rigorous multi-dimensional evaluation of the candidate topologies:

| Evaluation Dimension | Option A: Balanced Studio (7 Roles) | Option B: Enterprise Granular (9 Roles) | Option C: Lean Agile (5 Roles) |
| :--- | :--- | :--- | :--- |
| **Drupal 10/11 Architecture Fidelity** | **Superior**: Maps directly to CMI, SDC, and OOP backend planes. | **Superior**: Dedicated specialists for all sub-disciplines. | **Poor**: Lumps CMI and SDC into a generic developer role. |
| **Context Window Isolation** | **High**: Zero bleed between PHP 8 attributes, Twig, and YAML. | **Maximum**: Complete isolation across every dimension. | **Low**: High risk of prompt saturation and syntax bleed. |
| **Token Efficiency & Latency** | **Optimized**: Consolidates audit gate; eliminates PM bloat. | **Heavy**: 30-40% higher token consumption due to extra hops. | **Minimal**: Fewest agent handoffs per task. |
| **Site Building & CMI Coverage** | **First-Class**: Dedicated `site-builder` handles Views and YAML. | **First-Class**: Dedicated `site-builder` handles Views and YAML. | **Compromised**: Developer forced to hand-craft YAML. |
| **SDC / Theming Specialization** | **First-Class**: Dedicated `themer` handles SDC and WCAG. | **First-Class**: Dedicated `themer` handles SDC and WCAG. | **Compromised**: Backend developer struggles with SDC schema. |
| **Quality Gate Rigor** | **Comprehensive**: Unified `auditor` checks standards, security, cache. | **Fragmented**: 3 separate reviews increase latency. | **Basic**: Lacks deep Drupal cacheability profiling. |
| **Maintenance Overhead** | **Moderate**: 7 well-defined role prompts to maintain. | **High**: 9 discrete prompts and contracts to maintain. | **Low**: 5 prompts to maintain. |

---

## 8. Implementation and Migration Roadmap

Transitioning an existing generic multi-agent suite to Option A: The Balanced Professional Studio proceeds across four distinct phases:

### Phase 1: Pruning and De-Bloating the Orchestration Layer
- Deprecate academic PM skill sets (EVM, PERT, CPM, WSJF) from the conductor prompt.
- Restructure the intake prompt around WBS task decomposition across the 3 Drupal operational planes.
- Implement state tracking via `state.json` and Semantic A2A Blackboard (`agent-memory`).

### Phase 2: Splitting the Monolithic Developer into Specialized Agents
- Author `backend-dev.md`: Ground in PHP 8.1-8.3 strict typing, native PHP 8 plugin attributes, dependency injection, and mandatory `->accessCheck()`.
- Author `themer.md`: Ground in Single Directory Components (SDC), component YAML contracts, Twig auto-escaping, preprocess hooks, and WCAG 2.1 AA accessibility.
- Author `site-builder.md`: Ground in CMI `config/sync` management, Views configuration schema, entity bundles, and Drupal Recipes (`recipe.yml`).

### Phase 3: Consolidating the Audit Quality Gate
- Merge static analysis (`reviewer`), security checks (`security`), and cacheability audits (`performance`) into `auditor.md`.
- Configure deterministic toolchains: PHPCS with `Drupal` / `DrupalPractice`, PHPStan with `phpstan-drupal` at level 5, and automated regex checks for missing `accessCheck()` calls and un-bubbled cache metadata.

### Phase 4: Validating Fork-Join Coordination on Core Tasks
- Deploy the 7-role studio against a standard Drupal 10/11 challenge: "Create a custom Event entity type with an SDC teaser component, a calendar View display, and full PHPUnit test coverage."
- Verify barrier synchronization: ensure `lead` holds until `backend-dev`, `themer`, and `site-builder` concurrently complete before dispatching `qa` and `auditor`.

---

## 9. Conclusion and Immediate Next Actions

Generic multi-agent architectures are fundamentally unsuited for Drupal 10 and 11 because they fail to account for Drupal's declarative Configuration Management (CMI), Single Directory Components (SDC), and complex cache invalidation subsystems.

Adopting **Option A: The Balanced Professional Studio** provides an authentic, high-efficiency engineering workforce:
1. It eliminates developer hallucination by cleanly separating PHP 8 backend engineering from Twig/SDC theming.
2. It introduces a first-class `site-builder` to leverage Drupal's declarative configuration power.
3. It streamlines project management by replacing academic PM bloat with lean WBS delivery coordination.
4. It unifies static analysis, security, and cacheability checks into a single-pass pre-write quality gate.

### Immediate Next Actions:
1. Synthesize production agent prompt definitions (`AGENT.md`) for the 7 core roles under `.agents/agents/drupal/`.
2. Author evaluation test suites (`evals.json`) for each role to verify strict compliance with Drupal 10/11 coding standards and negative constraints.
3. Integrate the Fork-Join coordination pattern into the Conductor runbook for parallel site-building, backend, and theming execution.
