---
name: drupal-cli-scaffold
description: Scaffold Drupal module, controller, form, service, entity, plugin, and test boilerplate via non-interactive Drush 13 generators before hand-crafting files. Owned by site-builder and devops.
---

# Drupal CLI Scaffold (`drupal-cli-scaffold`)

## Overview
Generate canonical Drupal boilerplate using official Drush 13 generators
(`drush generate <colon-namespaced-id>`) non-interactively via `drush-runner`, and generate
test skeletons/fixtures via `drupal-testing`. Prevents hand-crafting error-prone skeletons or
misconfigured directory trees. Owned by `site-builder` and `devops`.

## Activation Triggers
Activate this skill when:
- Creating a new custom module from scratch.
- Scaffolding plugins, services, controllers, forms, entities, or test classes.
- When tempted to hand-write boilerplate skeleton files.

## Input Contract (Draft-07 JSON Schema)
```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "title": "DrupalCliScaffoldInput",
  "type": "object",
  "required": ["project_root", "generator_type", "reason", "module_name"],
  "additionalProperties": false,
  "properties": {
    "project_root": {"type": "string"},
    "generator_type": {"type": "string", "enum": ["form:simple", "plugin:block",
                         "entity:content", "service:custom", "controller",
                         "test:unit", "test:kernel", "test:browser",
                         "test:webdriver"]},
    "module_name": {"type": "string"},
    "class_name": {"type": "string"},
    "requirement": {"type": "string"},
    "entity_type": {"type": "string"},
    "reason": {"type": "string"}
  }
}
```

## Output Contract (Draft-07 JSON Schema)

*Synchronized with AGENTS.md ENV-4: Encapsulated within `<handoff_payload>` as the `DrupalStudioHandoffPayload.output` payload.*
```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "title": "DrupalCliScaffoldOutput",
  "type": "object",
  "required": ["generator_type", "generated_paths", "quality_verdict"],
  "additionalProperties": false,
  "properties": {
    "generator_type": {"type": "string"},
    "generated_paths": {"type": "array", "items": {"type": "string"}},
    "quality_verdict": {"type": "string", "enum": ["PASS", "FAIL"]}
  }
}
```

## Design-by-Contract (DbC)

### Preconditions (requires)
- `generator_type` is one of the valid Drush 13 generator ids (`form:simple`, `plugin:block`,
  `entity:content`, `service:custom`, `controller`, `test:unit`, `test:kernel`, `test:browser`,
  `test:webdriver`); hyphenated legacy ids (e.g. `form-simple`) are never accepted.
- Non-interactive execution is enforced with `--no-interaction` and answers provided via Drush arguments.

### Postconditions (ensures)
- After the normalization step, every generated PHP file contains the literal
  `declare(strict_types=1);` on the line immediately following `<?php`, and
  `run_quality_checks(project_root, checks:["phpcs"])` returns zero findings on the generated paths.

### Invariants
- Environment detection is performed by the MCP server layer (Lando probe, then DDEV probe,
  then `$PROJECT_ROOT/vendor/bin/drush`). This skill never selects a wrapper.

## Procedure
1. Generate Boilerplate:
   - Call `drush-runner:drush_exec_mutating(arguments:["generate", <input.generator_type>, "--no-interaction"], confirm:true, reason: <input.reason>)`
2. Generate Test Skeleton (test:* generator_type only):
   - Call `drupal-testing:scaffold_test_skeleton(project_root: <input.project_root>, requirement: <input.requirement>, level: "unit", module_name: <input.module_name>, class_name: <input.class_name>)`
3. Generate Test Fixtures (test:* generator_type only):
   - Call `drupal-testing:scaffold_test_fixtures(project_root: <input.project_root>, entity_type: <input.entity_type>)`
4. Normalize Generated Files:
   - HOST: edit - insert the literal line declare(strict_types=1); immediately after the <?php
     opening tag of every generated .php file
5. Verify Quality:
   - Call `drupal-testing:run_quality_checks(project_root: <input.project_root>, checks:["phpcs"])`
6. Set Quality Verdict:
   - REASONING: quality_verdict = PASS iff step 5 returns zero findings and every generated
     .php file contains declare(strict_types=1); immediately after <?php.

## Failure Modes
| Code | Trigger | Detection | Recovery | Terminal? |
|------|---------|-----------|----------|-----------|
| INVALID_GENERATOR_ID | generator_type not in the 9-member colon-namespaced enum | Precondition check | Reject request | yes |
| STRICT_TYPES_MISSING | A generated file lacks declare(strict_types=1) after step 4 | HOST grep of generated file | Re-run normalization step 4 | no |
| PHPCS_FINDINGS | run_quality_checks returns non-zero findings | Step 5 output | Report FAIL, hand to backend-dev for fix | no |
| GENERATOR_EXEC_FAILURE | drush_exec_mutating errors | Tool error | Retry once, then escalate to circuit-breaker | yes |
