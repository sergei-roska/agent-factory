# Drupal 10 and 11 Subagent Team Architecture: Research and Recommendations

## 1. Executive Summary

The current subagent role roster was drafted conceptually based on traditional generic software teams. However, Drupal 10 and 11 possess unique architectural paradigms that differ sharply from generic frameworks (such as Laravel, Symfony, or Node.js).

This research evaluates:
1. The fundamental technical realities of Drupal 10/11 engineering.
2. The mismatch between generic roles and Drupal-specific tasks.
3. The bottlenecks and bloat in the current 9-role setup.
4. Three distinct candidate team topologies with trade-off analysis.

---

## 2. Anatomy of Drupal 10/11 Engineering vs. Generic Web Stacks

In generic frameworks, nearly all functionality is expressed as source code (PHP, JS, Python). In Drupal, software delivery is divided into three distinct operational planes:

```text
+-------------------------------------------------------------------------+
|                        Drupal Operational Planes                         |
+-------------------------------------------------------------------------+
|  1. Configuration Plane (CMI)                                            |
|     - Content models, Views, Form/View Displays, Layout Builder, Roles   |
|     - Stored as YAML in config/sync, packaged via Drupal Recipes        |
+-------------------------------------------------------------------------+
|  2. Code Plane (OOP Backend & SDC Frontend)                              |
|     - Backend: Plugins (PHP 8 attributes), Services, Event Subscribers   |
|     - Frontend: Single Directory Components (SDC), Twig, Preprocess, CSS |
+-------------------------------------------------------------------------+
|  3. Runtime & Platform Plane                                            |
|     - Drush CLI, DB updates (hook_update_N), Cache tags/contexts         |
|     - DDEV/Lando environments, Composer dependencies, CI/CD pipelines    |
+-------------------------------------------------------------------------+
```

### Key Drupal-Specific Realities:
1. **Configuration as Code (CMI) & Site Building**:
   - More than 40-50% of Drupal work is Site Building: defining entity bundles, setting up Views, configuring display modes, block placement, and managing exported YAML files (`config/sync/*.yml`).
   - In modern Drupal (10.3+ and 11), Drupal Recipes offer composable site-building bundles.
   - **Current Gap**: Neither `architect` nor `developer` is primed for CMI/Site Building. `developer.md` focuses heavily on PHP code.
2. **The Backend vs. Frontend/SDC Divide**:
   - Drupal 10.1+ and 11 standardize on Single Directory Components (SDC).
   - Frontend theming involves Twig templates, SDC component YAMLs, asset libraries, preprocess hooks, and WCAG accessibility.
   - Backend engineering involves OOP architecture, PHP 8 attributes, service container injection, event dispatching, entity query optimization, and transactions.
   - Combining both into a single `developer` leads to prompt confusion and degraded output quality.
3. **Complex Caching Subsystem**:
   - Drupal cache invalidation is tag- and context-driven. Missing cache tags or improper contexts can break entire production sites or introduce severe performance degradation.
4. **Data Migrations (ETL)**:
   - The Drupal Migrate API (`migrate_plus`, `migrate_tools`) is a major specialized sub-discipline required for data imports, content migrations, and legacy upgrades.

---

## 3. Critical Critique of the Current 9-Role Setup

| Current Role | Reality Check & Gaps | Verdict |
| :--- | :--- | :--- |
| **`project-manager.md`** | Overloaded with 26 academic PM skills (EVM, PERT probabilistic distributions, CPM, WSJF/RICE). In an LLM agent workflow, this consumes tokens and causes orchestration latency without improving code correctness. What is actually needed is clean task decomposition, state tracking, and routing. | **Over-engineered / Needs streamlining** |
| **`architect.md`** | Tries to handle both high-level system architecture and low-level task decomposition, conflicting with the Project Manager. | **Refocus on System Architecture & Contracts** |
| **`developer.md`** | Suffers from cognitive overload: tasked with PHP backend (plugins, services, queries) AND theming (SDC, Twig, CSS) AND site building configs. | **Split into Backend Developer and Themer/SDC** |
| **`site-builder`** | **Missing entirely**. No agent is specialized in Views, content types, display modes, taxonomy, menus, or CMI YAML configs. | **Critical Missing Role** |
| **`qa.md`** | Solid focus on PHPUnit and test execution. | **Keep** |
| **`reviewer.md`** | Solid focus on PHPCS (Drupal/DrupalPractice) and PHPStan. | **Keep** |
| **`security.md`** | Useful for access control (`accessCheck`), permission matrix, CSRF/XSS, but often idle for routine tasks. | **Retain as on-demand quality gate** |
| **`performance.md`** | Focuses on cache metadata and query profiling. Important, but can be integrated into the audit gate. | **Retain as on-demand quality gate** |
| **`devops.md`** | Necessary for Drush, DB updates, composer, and environment handling. | **Keep** |
| **`tech-writer.md`** | Handles READMEs, ADRs, and hook_help. Useful for formal projects. | **Keep or make optional** |

---

## 4. Proposed Team Composition Options

### Option A: The Balanced Professional Studio (7 Core Roles - Recommended)
Directly mirrors professional Drupal agency structures and Drupal 10/11 architectural planes:

1. **`lead`** (Delivery Conductor):
   - Scope: Fast-track and conceptual intake, task decomposition (WBS), subagent routing, state tracking (`state.json`), quality gate enforcement, and human escalation.
   - Streamlined: Discards academic PM bloat (EVM, PERT); focuses on pragmatic execution.
2. **`architect`** (System Architect):
   - Scope: System architecture, entity modeling, service contracts, schema definitions, module scaffolding, and arbitration.
3. **`backend-dev`** (Drupal Backend Engineer):
   - Scope: Custom modules, PHP 8.1-8.3 plugins (attributes), services, event subscribers, entity queries, batch/queue workers, hook implementations.
4. **`themer`** (Frontend & SDC Specialist):
   - Scope: Single Directory Components (SDC), Twig templates, preprocess functions, CSS/JS asset libraries, responsive markup, WCAG accessibility.
5. **`site-builder`** (CMI & Configuration Specialist):
   - Scope: Views creation, entity bundles, form/view displays, taxonomy, menus, blocks, CMI exports/imports (`config/sync`), Drupal Recipes, and config drift detection.
6. **`qa`** (Automated Test Engineer):
   - Scope: PHPUnit test suites (Unit, Kernel, Functional, WebDriver), test fixtures, regression testing, adversarial verification.
7. **`auditor`** (Code Quality, Security & Performance):
   - Scope: Unifies static analysis: PHPCS (Drupal/DrupalPractice), PHPStan, security audits (`accessCheck`, CSRF, XSS), and cacheability audits (tags, contexts, max-age).
   - Note: Can also support specialized standalone invocation for deep security or performance audits.

*Auxiliary role on-demand:* `devops` (Drush deployments, environment provisioning, Composer management).

---

### Option B: The Enterprise Granular Suite (8-9 Roles - Specialized)
Maintains full separation for high-concurrency, enterprise Drupal distributions:

1. `orchestrator` (Streamlined Project Manager / Conductor)
2. `architect` (System Architect & Technical Lead)
3. `backend-dev` (PHP Backend & API Specialist)
4. `themer` (Frontend, Twig & SDC Specialist)
5. `site-builder` (CMI, Views, Recipes, Content Models)
6. `qa` (PHPUnit, Functional & Regression Testing)
7. `reviewer` (PHPCS, PHPStan, Architectural Hygiene)
8. `security-performance` (Access Control, SA advisories, Cache & Query Profiling)
9. `devops` (Drush CLI, Platform Provisioning, Database Updates)

---

### Option C: The Lean Agile Duo/Trio (4-5 Roles - Minimal Token Overhead)
Optimized for single-developer workflows with minimal token overhead:

1. `conductor` (Intake, decomposition, routing, verification gate)
2. `architect` (Scaffolding, schemas, specs)
3. `developer` (Full-stack Drupal: Backend + Frontend + Site Building)
4. `qa` (PHPUnit dynamic test runner)
5. `reviewer` (Unified static review: PHPCS, PHPStan, security, cache)

---

## 5. Comparative Trade-off Matrix

| Metric | Option A: Studio (7 Roles) | Option B: Enterprise (9 Roles) | Option C: Lean (5 Roles) |
| :--- | :--- | :--- | :--- |
| **Drupal 10/11 Specificity** | High (Addresses CMI, SDC, Backend) | Very High (Full specialization) | Medium (Lumps CMI into Developer) |
| **Token Efficiency** | Balanced | Higher token consumption | Best (Minimal handoffs) |
| **Context Window Isolation** | High | Maximum | Moderate |
| **Maintenance Burden** | Moderate | High (9 role prompts to maintain) | Low |
| **Site Building / CMI Coverage** | Dedicated First-Class Role | Dedicated First-Class Role | Shared / Weak |
| **SDC / Theming Fidelity** | Dedicated Specialist | Dedicated Specialist | Mixed with PHP Backend |

---

## 6. Recommendation

**Adopt Option A (The Balanced Professional Studio - 7 Roles)** with `devops` as an operational support specialist.

Key wins:
1. Introduces **`site-builder`** to handle Drupal's massive Configuration/Views layer.
2. Separates **`backend-dev`** (PHP OOP) from **`themer`** (SDC/Twig/CSS).
3. Strips the 26 academic PM skills down to an agile, deterministic **`lead`** conductor.
4. Consolidates the audit gate into a robust **`auditor`** that enforces standards, security, and cacheability without requiring 3 separate subagent calls for routine tasks.

---

## 7. Operational Prompt

FINAL_PROMPT:
Conduct research and engineer an optimal set of subagent roles for a default AI agent forming a professional team to solve arbitrary development tasks in Drupal (10/11). Propose a roster of roles with their areas of responsibility, competencies, and interaction models required to establish a complete engineering team. Expected result: a structured roster of roles with justification of necessity for each within the Drupal (10/11) ecosystem.
