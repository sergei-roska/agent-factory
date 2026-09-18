---
name: render-path-debugger
description: Diagnose why a Drupal route renders the wrong template, wrong markup, missing libraries, invisible elements, or no markup. Use for theme suggestion failures, preprocess order issues, block placement problems, Twig debug mismatches, and read-only render-path diagnosis before handing a fix to the themer agent.
---

# Drupal Render Path Debugger (`render-path-debugger`)

## Overview
Inspect and diagnose Drupal 10.3+/11 rendering pipelines. Resolves template inheritance chains,
preprocess hook sequences, render array structures, and asset library attachments in read-only
mode, handing off actionable diagnosis to the `themer` agent.

## Activation Triggers
Activate this skill when:
- A page or block renders unexpected HTML or blank content.
- A Twig template override or theme suggestion is not being picked up by Drupal.
- CSS/JS asset libraries declared in `*.libraries.yml` fail to load on target routes.

## Input Contract (Draft-07 JSON Schema)
```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "title": "RenderPathDebuggerInput",
  "type": "object",
  "required": ["target_type", "target_id"],
  "additionalProperties": false,
  "properties": {
    "target_type": {"type": "string", "enum": ["node", "block"]},
    "target_id": {"type": "string"},
    "view_mode": {"type": "string", "default": "full"},
    "active_theme_hook": {"type": "string"}
  }
}
```

## Output Contract (Draft-07 JSON Schema)

*Synchronized with AGENTS.md ENV-4: Encapsulated within `<handoff_payload>` as the `DrupalStudioHandoffPayload.output` payload.*
```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "title": "RenderPathDebuggerOutput",
  "type": "object",
  "required": ["active_template", "suggestions", "preprocess_functions_run",
               "attached_libraries", "diagnosis"],
  "additionalProperties": false,
  "properties": {
    "active_template": {"type": "string"},
    "suggestions": {"type": "array", "items": {"type": "string"}},
    "preprocess_functions_run": {"type": "array", "items": {"type": "string"}},
    "attached_libraries": {"type": "array", "items": {"type": "string"}},
    "diagnosis": {"type": "string"}
  }
}
```

## Design-by-Contract (DbC)

### Preconditions (requires)
- `target_type` is `node` or `block`; `target_id` resolves to an existing entity or block
  instance.

### Postconditions (ensures)
- Every declared output field has a producing Procedure step: `preprocess_functions_run` from
  `find_preprocess_chain`, `suggestions` from `inspect_template_suggestions`,
  `attached_libraries` from `inspect_library_attachments`, `active_template` from
  `trace_template_resolution`.

### Invariants
- `inspect_render_array` strips `#cache` and `#attached` from its output by design; it is never
  used as a cacheability-metadata detector.

## Procedure
1. Trace Template Resolution:
   - Call `drupal-render:trace_template_resolution(target_type: <input.target_type>,
     target_id: <input.target_id>, view_mode: <input.view_mode>)`
2. Inspect Template Suggestions:
   - Call `drupal-render:inspect_template_suggestions(target_type: <input.target_type>,
     target_id: <input.target_id>, view_mode: <input.view_mode>)`
3. Trace Preprocess Execution:
   - Call `drupal-render:find_preprocess_chain(theme_hook: <active_theme_hook>)`
4. Inspect Render Array:
   - Call `drupal-render:inspect_render_array(target_type: <input.target_type>,
     target_id: <input.target_id>, view_mode: <input.view_mode>, max_depth: 3)`
   - REASONING: inspect_render_array strips `#cache` and `#attached` from its output; it never
     substitutes for a cacheability check.
5. Inspect Library Attachments:
   - Call `drupal-render:inspect_library_attachments(target_type: <input.target_type>,
     target_id: <input.target_id>)`
6. Synthesize Diagnosis:
   - REASONING: cross-reference active_template, suggestions, preprocess_functions_run, and
     attached_libraries to produce a single-sentence diagnosis for the themer agent.

## Failure Modes
| Code | Trigger | Detection | Recovery | Terminal? |
|------|---------|-----------|----------|-----------|
| TARGET_NOT_FOUND | target_id does not resolve to an entity/block | Precondition check | Reject request | yes |
| NO_TEMPLATE_MATCH | trace_template_resolution returns no active template | Empty result | Report diagnosis: theme suggestion never registered | no |
| MISSING_LIBRARY_ATTACHMENT | inspect_library_attachments returns empty for a declared library | Cross-check against *.libraries.yml | Report diagnosis: library not attached, hand to themer | no |
| RENDER_SERVER_UNAVAILABLE | drupal-render MCP server unreachable | Tool call error | Retry once, then escalate to circuit-breaker | yes |
