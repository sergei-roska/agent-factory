---
name: drupal-sdc
description: Drupal Single Directory Components (SDC) authoring skill for creating isolated, schema-validated, and accessible UI components in Drupal 10.3+ and 11.
---

# Drupal Single Directory Components (`drupal-sdc`)

## Overview
Author, structure, and validate modern Single Directory Components (SDC) for Drupal 10.3+ and
Drupal 11. Enforces strict component directory encapsulation, Draft-07 JSON Schema for props
and slots, modular CSS namespaces, and a mechanical four-check WCAG 2.1 AA battery.

Do not depend on or enable the `sdc` module; component discovery is provided by core itself (`Drupal\Core\Theme\ComponentPluginManager`).

## Activation Triggers
Activate this skill when:
- Creating reusable UI components (cards, accordions, modals, navigation bars) in custom themes
  or modules.
- Authoring `*.component.yml` component metadata and JSON Schema contracts.
- Refactoring legacy Twig templates into encapsulated components.

## Input Contract (Draft-07 JSON Schema)
```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "title": "DrupalSdcInput",
  "type": "object",
  "required": ["component_name", "session_id"],
  "additionalProperties": false,
  "properties": {
    "component_name": {"type": "string"},
    "session_id": {"type": "string"}
  }
}
```

## Output Contract (Draft-07 JSON Schema)

*Synchronized with AGENTS.md ENV-4: Encapsulated within `<handoff_payload>` as the `DrupalStudioHandoffPayload.output` payload.*
```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "title": "DrupalSdcOutput",
  "type": "object",
  "required": ["component_name", "wcag_verified"],
  "additionalProperties": false,
  "properties": {
    "component_name": {"type": "string"},
    "wcag_verified": {"type": "boolean"},
    "failing_checks": {"type": "array", "items": {"type": "string"}}
  }
}
```

## Design-by-Contract (DbC)

### Preconditions (requires)
- A `web-observe-capture` session (`session_id`) is open before any of W1-W4 is run.

### Postconditions (ensures)
- `wcag_verified` is TRUE iff ALL FOUR sub-checks (W1, W2, W3, W4) pass. It is never true by
  default; if any sub-check cannot be run, `wcag_verified` is FALSE and the failing sub-check
  id is reported in `failing_checks`.

### Invariants
- Every component directory is self-contained: no `*.component.yml`, `*.twig`, `*.css`, or
  `*.js` file is shared outside its own component directory.

## Procedure
1. Inspect SDC Components:
   - Call `drupal-render:inspect_sdc_components()`
2. Inspect Theme State:
   - Call `drupal-render:inspect_theme_state()`
3. Inspect Library Attachments:
   - Call `drupal-render:inspect_library_attachments()`
4. Author Component Files:
   - HOST: write - create/update *.component.yml, *.twig, *.css, *.js for
     <input.component_name>
5. W1 Alt Text:
   - Call `web-observe-capture:inspect_dom_excerpt(session_id: <input.session_id>,
     selector:"img")`
   - REASONING: PASS iff every <img> node carries a non-empty alt attribute.
6. W2 Heading Order:
   - Call `web-observe-capture:capture_page_snapshot(session_id: <input.session_id>,
     max_nodes:100)`
   - REASONING: PASS iff the sequence of h1..h6 levels never increases by more than 1.
7. W3 Label Binding:
   - Call `web-observe-capture:inspect_dom_excerpt(session_id: <input.session_id>,
     selector:"form")`
   - REASONING: PASS iff every input/select/textarea has a matching for/id pair or an
     aria-label.
8. W4 Contrast:
   - Call `web-observe-capture:inspect_layout(session_id: <input.session_id>,
     selectors:["body", ".<input.component_name>"])`
   - REASONING: PASS iff computed color/background-color contrast ratio is >= 4.5:1 for body
     text and >= 3.0:1 for text >= 24px or >= 19px bold (WCAG 2.1 AA).
9. Compute Verdict:
   - REASONING: wcag_verified = W1 AND W2 AND W3 AND W4

## Failure Modes
| Code | Trigger | Detection | Recovery | Terminal? |
|------|---------|-----------|----------|-----------|
| MISSING_ALT_TEXT | W1 finds an <img> without alt | inspect_dom_excerpt result | Report failing_checks:["W1"], hand to themer for fix | no |
| HEADING_ORDER_SKIP | W2 finds a heading level jump > 1 | capture_page_snapshot analysis | Report failing_checks:["W2"] | no |
| UNLABELED_FORM_CONTROL | W3 finds an input without for/id or aria-label | inspect_dom_excerpt result | Report failing_checks:["W3"] | no |
| CONTRAST_BELOW_AA | W4 computed ratio below WCAG 2.1 AA threshold | inspect_layout computed styles | Report failing_checks:["W4"] | no |
