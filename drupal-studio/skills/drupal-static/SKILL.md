---
name: drupal-static
description: Perform rapid offline static analysis of a Drupal codebase using AST and YAML parsing without bootstrapping Drupal, connecting to a database, or running Drush. Use when locating hooks, services, plugins, preprocess functions, routes, forms, or reading sync configuration statically.
---

# Drupal Static Codebase Analysis (`drupal-static`)

## Overview
This skill is the usage doctrine for the MCP server of the same name. The name appears under
both `mcp_servers` and `authorized_skills` by design; see AGENTS.md rule 8. Analyze custom
modules, hooks, services, plugins, routes, forms, and preprocess functions statically and
instantly without runtime container dependencies or database bootstrapping.

## Activation Triggers
Activate this skill when:
- Locating hook implementations (`hook_node_insert`, `hook_form_alter`) in custom modules.
- Discovering service definitions (`*.services.yml`) or event subscribers.
- Identifying plugin classes utilizing native PHP 8 attributes (`#[Block]`, `#[FieldFormatter]`,
  `#[Action]`, `#[Condition]`, `#[QueueWorker]`).

## Input Contract (Draft-07 JSON Schema)
```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "title": "DrupalStaticInput",
  "type": "object",
  "required": ["operation"],
  "additionalProperties": false,
  "properties": {
    "operation": {"type": "string", "enum": [
      "list_custom_modules", "find_hook_implementations", "find_service_definitions",
      "find_event_subscribers", "find_plugin_classes", "find_form_classes",
      "find_controller_handlers", "find_preprocess_functions", "find_drush_commands",
      "trace_runtime_to_code", "summarize_code_inventory", "read_sync_config",
      "classify_changeset", "trace_code_references"]},
    "symbol": {"type": "string"},
    "config_name": {"type": "string"},
    "pattern": {"type": "string"}
  }
}
```

## Output Contract (Draft-07 JSON Schema)

*Synchronized with AGENTS.md ENV-4: Encapsulated within `<handoff_payload>` as the `DrupalStudioHandoffPayload.output` payload.*
```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "title": "DrupalStaticOutput",
  "type": "object",
  "required": ["operation", "result"],
  "additionalProperties": false,
  "properties": {
    "operation": {"type": "string"},
    "result": {"type": "object"}
  }
}
```

## Design-by-Contract (DbC)

### Preconditions (requires)
- `operation` is one of the 14 registered server tool names, never a hand-curated synonym.

### Postconditions (ensures)
- `read_sync_config` documents `config_name` as an exact name or prefix match and `pattern` as
  a separate substring filter; no glob wildcard semantics are claimed.

### Invariants
- No Drupal bootstrap, database connection, or Drush process is ever initiated by this skill.

## Procedure
1. List Custom Modules:
   - Call `drupal-static:list_custom_modules()`
2. Find Hook Implementations:
   - Call `drupal-static:find_hook_implementations(symbol: <input.symbol>)`
3. Find Service Definitions:
   - Call `drupal-static:find_service_definitions()`
4. Find Event Subscribers:
   - Call `drupal-static:find_event_subscribers()`
5. Find Plugin Classes:
   - Call `drupal-static:find_plugin_classes()`
6. Find Form Classes:
   - Call `drupal-static:find_form_classes()`
7. Find Controller Handlers:
   - Call `drupal-static:find_controller_handlers()`
8. Find Preprocess Functions:
   - Call `drupal-static:find_preprocess_functions()`
9. Find Drush Commands:
   - Call `drupal-static:find_drush_commands()`
10. Trace Runtime to Code:
    - Call `drupal-static:trace_runtime_to_code(symbol: <input.symbol>)`
11. Summarize Code Inventory:
    - Call `drupal-static:summarize_code_inventory()`
12. Read Sync Config:
    - Call `drupal-static:read_sync_config(config_name: <input.config_name>,
      pattern: <input.pattern>)`
13. Classify Changeset:
    - Call `drupal-static:classify_changeset()`
14. Trace Code References:
    - Call `drupal-static:trace_code_references(symbol: <input.symbol>, symbol_type:"auto")`

## Failure Modes
| Code | Trigger | Detection | Recovery | Terminal? |
|------|---------|-----------|----------|-----------|
| UNKNOWN_OPERATION | operation not in the 14-tool registry | Precondition check | Reject request | yes |
| PARSE_ERROR | AST or YAML parser fails on a malformed source file | Tool error result | Report file path and skip, continue scan | no |
| SYNC_CONFIG_NOT_FOUND | read_sync_config finds no match for config_name/pattern | Empty result set | Report empty result, not an error | no |
| STATIC_SERVER_UNAVAILABLE | drupal-static MCP server unreachable | Tool call error | Retry once, then escalate to circuit-breaker | yes |
