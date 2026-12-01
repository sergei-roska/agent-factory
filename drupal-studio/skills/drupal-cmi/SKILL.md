---
name: drupal-cmi
description: Drupal Configuration Management (CMI) and Drupal Recipes authoring skill for declarative site building, Views configuration, and schema validation in Drupal 10.3+ and 11, using drush-runner and drupal-config bindings.
---

# Drupal Configuration Management (CMI) & Recipes (`drupal-cmi`)

## Overview
Author, format, and validate declarative configuration YAML files under `config/sync/` and
Drupal Recipes (`recipe.yml`) for Drupal 10.3+ and 11 (Drush 13). Enforces strict schema
compliance, 7-bit ASCII formatting, and zero-PHP declarative features. All export/import/status
and recipe apply operations are bound exclusively through `drush-runner`; no bare `drush`
invocation is ever written into this skill.

## Activation Triggers
Activate this skill when:
- Creating content types, fields, displays, or Views via YAML configuration.
- Packaging reusable features into composable Drupal Recipes (`recipe.yml`).
- Validating configuration keys against Drupal Core schema definitions
  (`config/schema/*.schema.yml`).

## Input Contract (Draft-07 JSON Schema)
```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "title": "DrupalCmiInput",
  "type": "object",
  "required": ["operation"],
  "additionalProperties": false,
  "properties": {
    "operation": {"type": "string", "enum": ["export", "import", "status", "apply_recipe",
                   "inspect_config_object", "inspect_config_split_state", "inspect_recipe_state",
                   "find_config_owner"]},
    "recipe_path": {"type": "string"},
    "recipe_name": {"type": "string"},
    "config_name": {"type": "string"},
    "reason": {"type": "string"}
  }
}
```

## Output Contract (Draft-07 JSON Schema)

*Synchronized with AGENTS.md ENV-4: Encapsulated within `<handoff_payload>` as the `DrupalStudioHandoffPayload.output` payload.*
```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "title": "DrupalCmiOutput",
  "type": "object",
  "required": ["operation", "verdict"],
  "additionalProperties": false,
  "properties": {
    "operation": {"type": "string"},
    "verdict": {"type": "string", "enum": ["PASS", "FAIL"]},
    "config_status": {"type": "object"},
    "recipe_state": {"type": "object"},
    "config_owner": {"type": "string"}
  }
}
```

## Design-by-Contract (DbC)

### Preconditions (requires)
- Before any `apply_recipe`, `inspect_recipe_state` has been called on the same `recipe_path`
  and returned a resolvable recipe.
- `config_name` for `inspect_config_object`/`find_config_owner` matches an existing config
  object or a valid prefix.

### Postconditions (ensures)
- No configuration import or recipe apply is executed without an immediately preceding
  read-only drift check (`drush_exec_readonly(arguments:["config:status"])`).
- Every mutating call passes `confirm:true` and a non-empty `reason`.

### Invariants
- No bare `drush cex`, `drush cim`, `drush cst`, or `core/scripts/drupal` invocation ever
  appears in this skill; all Drush execution is channeled through `drush-runner`.

## Procedure
1. Check Drift Status:
   - Call `drush-runner:drush_exec_readonly(arguments:["config:status"])`
2. Export Configuration:
   - Call `drush-runner:drush_config_export(confirm: true, reason: <input.reason>)`
3. Import Configuration:
   - Call `drush-runner:drush_config_import(confirm: true, reason: <input.reason>)`
4. Inspect Config Object:
   - Call `drupal-config:inspect_config_object(config_name: <input.config_name>)`
5. Inspect Split State:
   - Call `drupal-config:inspect_config_split_state()`
6. Inspect Recipe State Before Apply:
   - Call `drupal-config:inspect_recipe_state(recipe_name: <input.recipe_name>)`
7. Apply Recipe:
   - Call `drush-runner:drush_exec_mutating(arguments:["recipe", <input.recipe_path>],
     confirm:true, reason: <input.reason>)`
8. Find Config Owner:
   - Call `drupal-config:find_config_owner(config_name: <input.config_name>)`

## Failure Modes
| Code | Trigger | Detection | Recovery | Terminal? |
|------|---------|-----------|----------|-----------|
| CONFIG_DRIFT_UNRESOLVED | config:status shows uncommitted drift before import | drush_exec_readonly output non-empty diff | Halt import, hand off to config-deploy-gate | yes |
| RECIPE_UNRESOLVABLE | inspect_recipe_state cannot resolve recipe_path | Tool returns error/empty state | Reject apply_recipe request | yes |
| MISSING_CONFIRM | Mutating call attempted without confirm:true | Precondition check before dispatch | Reject call, require explicit confirm | no |
| CONFIG_IMPORT_FAILURE | drush_config_import returns non-zero | Tool error result | Retry once, then escalate to circuit-breaker | no |
