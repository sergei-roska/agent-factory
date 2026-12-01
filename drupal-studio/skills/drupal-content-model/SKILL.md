---
name: drupal-content-model
description: Content architecture and entity model introspection skill using the drupal-content MCP server. Inspects entity types, bundles, fields, entity reference graphs, and display modes for Drupal 10.3+ and 11.
---

# Drupal Content Model Introspection (`drupal-content-model`)

## Overview
Inspect, map, and validate Drupal content architectures, entity types, bundle structures, field
definitions, and entity reference graphs in read-only mode using `drupal-content`.

## Activation Triggers
Activate this skill when:
- Discovering existing entity types, bundles, or field machine names before authoring custom
  code or views.
- Validating entity reference graphs to prevent circular dependencies.
- Inspecting form and view display modes for SDC component integration.

## Input Contract (Draft-07 JSON Schema)
```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "title": "DrupalContentModelInput",
  "type": "object",
  "required": ["operation"],
  "additionalProperties": false,
  "properties": {
    "operation": {"type": "string", "enum": ["inspect_content_types", "inspect_bundles",
                   "inspect_fields", "inspect_field_usage", "inspect_reference_graph",
                   "inspect_taxonomy_models", "summarize_editorial_model"]},
    "entity_type_id": {"type": "string"},
    "bundle": {"type": "string"}
  }
}
```

## Output Contract (Draft-07 JSON Schema)

*Synchronized with AGENTS.md ENV-4: Encapsulated within `<handoff_payload>` as the `DrupalStudioHandoffPayload.output` payload.*
```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "title": "DrupalContentModelOutput",
  "type": "object",
  "required": ["operation", "result"],
  "additionalProperties": false,
  "properties": {
    "operation": {"type": "string"},
    "result": {"type": "object"},
    "reference_graph_filtered": {"type": "boolean"}
  }
}
```

## Design-by-Contract (DbC)

### Preconditions (requires)
- `entity_type_id` and `bundle`, when supplied, refer to entity types/bundles already returned
  by `inspect_content_types`/`inspect_bundles` in the same session.

### Postconditions (ensures)
- `inspect_reference_graph` is always called with zero arguments, since the server tool accepts
  none; any narrowing to a specific entity type or bundle is performed by a REASONING filter
  step over the full returned graph, or by delegating the scoped question to
  `inspect_field_usage`.

### Invariants
- No call ever passes a `query` argument to `inspect_reference_graph`; the tool has no
  inputSchema and accepts zero arguments.

## Procedure
1. Inspect Content Types:
   - Call `drupal-content:inspect_content_types()`
2. Inspect Bundles:
   - Call `drupal-content:inspect_bundles(entity_type_id: <input.entity_type_id>)`
3. Inspect Fields:
   - Call `drupal-content:inspect_fields(entity_type_id: <input.entity_type_id>,
     bundle: <input.bundle>)`
4. Inspect Field Usage (scoped):
   - Call `drupal-content:inspect_field_usage(entity_type_id: <input.entity_type_id>,
     bundle: <input.bundle>)`
5. Inspect Full Reference Graph:
   - Call `drupal-content:inspect_reference_graph(entity_type_id: <input.entity_type_id>)`
   - REASONING: filter the returned graph to the requested entity type per
     `<input.entity_type_id>` and `<input.bundle>`; when a scoped answer is wanted, prefer
     step 4 (`inspect_field_usage`) instead of filtering the full graph.
6. Inspect Taxonomy Models:
   - Call `drupal-content:inspect_taxonomy_models()`
7. Summarize Editorial Model:
   - Call `drupal-content:summarize_editorial_model(entity_type_id: <input.entity_type_id>)`
8. Dispatch by Operation:
   - REASONING: route to the step matching `<input.operation>` and return that step's result
     as `result`, with `reference_graph_filtered` set true only when step 5 applied a filter.

## Failure Modes
| Code | Trigger | Detection | Recovery | Terminal? |
|------|---------|-----------|----------|-----------|
| UNKNOWN_ENTITY_TYPE | entity_type_id not present in inspect_content_types result | Cross-check against step 1 output | Reject request, list valid entity types | no |
| REFERENCE_GRAPH_PHANTOM_ARG | A caller attempts to pass query/entity_type_id to inspect_reference_graph | Static review of Call line | Strip arguments, call with zero arguments | no |
| BUNDLE_NOT_FOUND | bundle not present in inspect_bundles result | Cross-check against step 2 output | Reject request, list valid bundles | no |
| CONTENT_SERVER_UNAVAILABLE | drupal-content MCP server unreachable | Tool call error | Retry once, then escalate to circuit-breaker | yes |
