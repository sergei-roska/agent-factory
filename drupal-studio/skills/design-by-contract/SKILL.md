---
name: design-by-contract
description: Enforces Bertrand Meyer's Design by Contract (DbC) principles for Drupal Studio subagents, custom services, plugins, and EntityQuery invocations, requiring explicit Preconditions (requires), Postconditions (ensures), and Invariants with fail-fast defect reporting.
---

# Design by Contract for Drupal (`design-by-contract`)

## Overview
Applies Bertrand Meyer's Design by Contract (DbC) principles to modern Drupal 10/11
development. Mandates explicit specification and verification of Preconditions (`requires`),
Postconditions (`ensures`), and Invariants across custom services, plugin classes, and subagent
handoffs. This is a CONTRACT-ONLY skill: it performs no HOST or MCP action; every step is
analytical.

## Activation Triggers
Activate this skill when:
- Authoring custom PHP service interfaces or plugin contracts.
- Defining subagent input and output contracts over the Blackboard.
- Reviewing entity query calls for mandatory explicit access checks and parameter validity.

## Input Contract (Draft-07 JSON Schema)
```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "title": "DesignByContractInput",
  "type": "object",
  "required": ["artifact_kind", "artifact_ref"],
  "additionalProperties": false,
  "properties": {
    "artifact_kind": {"type": "string", "enum": ["service", "plugin", "subagent_io",
                       "entity_query"]},
    "artifact_ref": {"type": "string"}
  }
}
```

## Output Contract (Draft-07 JSON Schema)

*Synchronized with AGENTS.md ENV-4: Encapsulated within `<handoff_payload>` as the `DrupalStudioHandoffPayload.output` payload.*
```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "title": "DesignByContractOutput",
  "type": "object",
  "required": ["artifact_ref", "requires", "ensures", "invariants", "verdict"],
  "additionalProperties": false,
  "properties": {
    "artifact_ref": {"type": "string"},
    "requires": {"type": "array", "items": {"type": "string"}},
    "ensures": {"type": "array", "items": {"type": "string"}},
    "invariants": {"type": "array", "items": {"type": "string"}},
    "verdict": {"type": "string", "enum": ["PASS", "FAIL"]}
  }
}
```

## Design-by-Contract (DbC)

### Preconditions (requires)
- The artifact under review is fully specified (no TODO placeholders in its signature).
- `artifact_kind` is one of the declared enum values.

### Postconditions (ensures)
- Every reviewed artifact has at least one non-empty `requires` entry, one non-empty `ensures`
  entry, and either a non-empty `invariants` entry or an explicit statement that no invariant
  applies.
- `verdict` is `FAIL` whenever any contract clause is missing or unverifiable.

### Invariants
- A contract clause is never inferred silently; every clause traces to an explicit statement in
  the reviewed artifact or its enclosing skill/agent file.

## Procedure
1. Classify Artifact:
   - REASONING: determine whether artifact_ref is a service interface, plugin class, subagent
     input/output boundary, or EntityQuery call site.
2. Extract Preconditions:
   - REASONING: enumerate every explicit `requires` clause already present; flag any implicit
     assumption (e.g. non-null argument) that is not written down.
3. Extract Postconditions:
   - REASONING: enumerate every explicit `ensures` clause; for EntityQuery call sites, verify an
     explicit `accessCheck(TRUE)` or `accessCheck(FALSE)` with a documented justification.
4. Extract Invariants:
   - REASONING: enumerate class- or contract-level invariants that must hold across every
     method call.
5. Fail Fast on Gaps:
   - REASONING: if any of requires/ensures/invariants is empty and no explicit "none apply"
     statement exists, set verdict = FAIL and list the missing clause as a defect.
6. Emit Verdict:
   - REASONING: emit verdict = PASS only if every clause set is populated or explicitly waived.

## Failure Modes
| Code | Trigger | Detection | Recovery | Terminal? |
|------|---------|-----------|----------|-----------|
| MISSING_PRECONDITION | No requires clause found and none waived | Empty requires array | Return FAIL with defect, request author to add clause | no |
| MISSING_POSTCONDITION | No ensures clause found and none waived | Empty ensures array | Return FAIL with defect | no |
| UNCHECKED_ACCESSCHECK | EntityQuery call has no explicit accessCheck | Static scan of artifact_ref | Return FAIL, cite SEC-1 | no |
| AMBIGUOUS_ARTIFACT_KIND | artifact_kind cannot be classified | Classification step yields no match | Return FAIL, request re-submission with explicit kind | yes |
