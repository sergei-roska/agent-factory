---
name: cacheability-access-auditor
description: Audit Drupal custom modules, themes, and profiles for access decisions and rendered output whose cache contexts, tags, max-age, or cacheable dependencies do not match the data and request state they depend on. Use for security review of route or entity access, stale-permission or stale-content bugs, render-array cacheability review, excessive max-age zero usage, cache metadata regressions, and pre-release cache correctness audits.
---

# Drupal Cacheability and Access Auditor (`cacheability-access-auditor`)

## Overview
Perform static and structural auditing of Drupal 10.3+/11 access decisions and rendered output.
Enforces correct cache tags, cache contexts, max-age limits, and bubbleable metadata
propagation without mutating runtime state, using a named four-probe battery.

## Activation Triggers
Activate this skill when:
- Reviewing custom controllers, blocks, or plugins for missing `#cache` tags/contexts.
- Investigating stale content serving or permission bypasses caused by missing cache contexts.
- Auditing EntityQuery calls for mandatory explicit `accessCheck(TRUE|FALSE)`.

## Input Contract (Draft-07 JSON Schema)
```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "title": "CacheabilityAccessAuditorInput",
  "type": "object",
  "required": ["scope"],
  "additionalProperties": false,
  "properties": {
    "scope": {"type": "array", "items": {"type": "string"}}
  }
}
```

## Output Contract (Draft-07 JSON Schema)

*Synchronized with AGENTS.md ENV-4: Encapsulated within `<handoff_payload>` as the `DrupalStudioHandoffPayload.output` payload.*
```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "title": "CacheabilityAccessAuditorOutput",
  "type": "object",
  "required": ["defects"],
  "additionalProperties": false,
  "properties": {
    "defects": {"type": "array", "items": {"type": "string", "enum":
      ["MISSING_ACCESS_CHECK", "MISSING_CACHE_TAGS", "MISSING_CACHE_CONTEXTS",
       "MISSING_CACHE_MAX_AGE", "UNSAFE_TWIG_RAW", "STATIC_CONTAINER_ACCESS"]}}
  }
}
```

## Design-by-Contract (DbC)

### Preconditions (requires)
- `scope` is a non-empty set of file paths or an empty array meaning "entire custom
  codebase".

### Postconditions (ensures)
- Probe P4 (missing `#cache` metadata) is a static grep-based detector only; see Procedure
  step 4 for the reason `inspect_render_array` is not used.

### Invariants
- Every reported defect is one of the six enum values; no free-text defect category is ever
  emitted.

## Procedure
1. P1 Missing accessCheck:
   - Call `drupal-static:trace_code_references(symbol:"accessCheck", symbol_type:"auto")`
   - Call `drupal-static:find_plugin_classes()`
   - Call `drupal-static:find_controller_handlers()`
   - REASONING: apply SEC-1's PREDICATE over the returned file/line hits to detect
     MISSING_ACCESS_CHECK.
2. P2 Twig |raw:
   - Call `drupal-render:inspect_sdc_components()`
   - Call `drupal-render:inspect_template_suggestions()`
   - HOST: grep - apply SEC-4's PREDICATE over the enumerated .twig files to detect
     UNSAFE_TWIG_RAW.
3. P3 Static \Drupal:: in OOP classes:
   - Call `drupal-static:trace_code_references(symbol:"\\Drupal", symbol_type:"php_symbol")`
   - Call `drupal-static:find_plugin_classes()`
   - Call `drupal-static:find_service_definitions()`
   - REASONING: cross-reference the hits against OOP class files, applying the D-37/CS-2
     procedural carve-out exemption, to detect STATIC_CONTAINER_ACCESS.
4. P4 Missing #cache metadata:
   - Call `drupal-static:find_plugin_classes()`
   - Call `drupal-static:find_controller_handlers()`
   - HOST: grep - apply CACHE-1 / CACHE-4 / CACHE-5 PREDICATEs over those enumerated files to
     detect MISSING_CACHE_TAGS, MISSING_CACHE_CONTEXTS, and MISSING_CACHE_MAX_AGE.
   - REASONING: `inspect_render_array` CANNOT BE THE DETECTOR here because the server strips
     `#cache` and `#attached` from its output by design; only the static grep probe above is
     used.
5. Aggregate Defects:
   - REASONING: union the defect sets from P1-P4 into the `defects` output array.

## Failure Modes
| Code | Trigger | Detection | Recovery | Terminal? |
|------|---------|-----------|----------|-----------|
| MISSING_ACCESS_CHECK | P1 finds an EntityQuery with no accessCheck call | trace_code_references hit with no accessCheck sibling | Report defect, hand to backend-dev | no |
| UNSAFE_TWIG_RAW | P2 finds a `|raw` filter on non-literal Twig output | grep match in enumerated .twig files | Report defect, hand to themer | no |
| STATIC_CONTAINER_ACCESS | P3 finds \Drupal:: inside an OOP class without CS-2 exemption | trace_code_references cross-reference | Report defect, hand to backend-dev | no |
| CACHE_METADATA_INCOMPLETE | P4 grep finds a render array producer missing #cache tags/contexts/max-age | HOST grep match | Report MISSING_CACHE_TAGS/CONTEXTS/MAX_AGE, hand to backend-dev | no |
