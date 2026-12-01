# Model Selection and Reasoning Depth Policy

Reference for `agent-factory` (`factory-conductor`). Loaded by SKILL.md at Execution Algorithm Step 5 (Stage Execution Loop) to resolve which model and reasoning depth a dispatch uses.

## Allocation Basis

Every subagent in this pack declares `model: inherit` in its frontmatter (see `.claude/agents/*.md`): by default it runs at the model of the session that invokes it, with no override. The conductor only ever overrides this per dispatch when a user `--model` flag is present, or when a stage escalates after a failed attempt.

## Model Allocation Table

| Archetype | Default | Rationale | Reasoning Depth |
| --- | --- | --- | --- |
| `archetype:censor` | inherit | Pattern matching, fluff removal, token-level grounding | Low / standard scratchpad |
| `archetype:modeler` | inherit, escalate to `opus` on retry | High-dimensional reasoning, domain abstraction | High / multi-step decomposition |
| `archetype:creative` | inherit, escalate to `opus` on retry | Divergent search, forced reframing, structural option generation | High / multi-option exploration |
| `archetype:specifier` | inherit, escalate to `opus` on retry | Rigid schema correctness, zero-drift algorithmic logic | High / explicit boundary validation |
| `archetype:synthesizer` | inherit, escalate to `opus` on retry | Production prompt synthesis, cognitive workflow structure | Medium / structured few-shot crafting |
| `archetype:critic` | `opus` | Adversarial edge-case discovery, stress-testing | High / extended adversarial critique |
| `archetype:executor` | inherit | Deterministic tool execution and status checking | Minimal / direct execution |

`opus` here is the `model` override value passed to the Agent tool for that dispatch (see the tool's `model` parameter: `sonnet | opus | haiku | fable`); it is never a value written into the target subagent's own frontmatter.

## Policy Rules

1. **User Flag Override**: An explicit CLI flag on the invoking `/factory` or `/doc` command overrides all default allocations for every stage of that invocation, at every attempt:
   - `--model pro` -> override every dispatch to `opus`.
   - `--model fast` -> override every dispatch to `haiku`.
   - No flag -> no override; each stage follows the Model Allocation Table above.
   - This rule takes precedence over Rule 2 (Escalation on Failure): while a `--model` override is active, the overridden value is held fixed across all attempts.
2. **Escalation on Failure**: If a stage fails verification on `attempt:0` running at `inherit`, the retry (`attempt:1`) escalates to `opus`. A stage already at `opus` on a failed attempt holds at `opus` for the next retry (no tier above `opus` is used by this pack).
3. **Reasoning Enforcement**: Every subagent dispatched at `opus` (whether by default per the table or by escalation) must structure its response using mandatory tags:
   - `<scratchpad>`: internal trade-off analysis and validation.
   - `<decision_log>`: frozen choices made during execution.
   - `<handoff_payload>`: final structured output stored to Blackboard.

## Reasoning Tag Enforcement Specification

### Emission Template (`opus`-tier dispatches only)

Tags MUST appear exactly once each, in this fixed order, with no other content before, between, or after them:

```
<scratchpad>
CONTEXT: <one-line restatement of task_id + action_mode being executed>
OPTIONS_CONSIDERED:
  1. <option> - TRADE-OFF: <cost/benefit statement>
  2. <option> - TRADE-OFF: <cost/benefit statement>
VALIDATION_CHECKS:
  - <check-name>: PASS|FAIL - <one-line evidence>
</scratchpad>
<decision_log>
DECISION-1: <frozen choice> | RATIONALE: <why> | REVERSIBLE: yes|no
</decision_log>
<handoff_payload>
{
  "task_id": "<string>",
  "role": "<subagent name>",
  "archetype": "<archetype:type>",
  "attempt": <n>,
  "verdict": "PASS" | "FAIL",
  "scope": "<context>",
  "output": { "<action_mode-specific structured result>": "..." }
}
</handoff_payload>
```

### Conductor-Side Validation Procedure

```
VALIDATE_OPUS_RESPONSE(response_text):
1. Count occurrences of "<scratchpad>", "<decision_log>", "<handoff_payload>".
   IF any count != 1 -> verdict:FAIL ("tag cardinality violation").
2. Confirm the three opening tags appear in the order scratchpad, decision_log,
   handoff_payload.
   IF out of order -> verdict:FAIL ("tag order violation").
3. Confirm every opened tag has a matching closing tag.
   IF any tag unclosed -> verdict:FAIL ("unclosed tag").
4. Confirm no non-whitespace content exists before <scratchpad> or after
   </handoff_payload>.
   IF stray content found -> verdict:FAIL ("content outside mandated tags").
5. Parse the <handoff_payload> block content as JSON.
   IF parse fails -> verdict:FAIL ("handoff_payload not valid JSON").
6. Confirm the parsed JSON has keys: task_id, role, archetype, attempt, verdict, scope.
   IF any key missing -> verdict:FAIL ("incomplete handoff_payload schema").
7. IF all checks 1-6 pass -> ACCEPT; conductor persists the handoff_payload to
   Blackboard per blackboard.md, deriving the mandatory tags from its fields.
8. IF any check fails -> the dispatch attempt is recorded as verdict:FAIL
   regardless of any verdict value claimed inside the payload, and is routed
   through the Circuit Breaker and Retry Protocol in pipelines.md.
```

### When the Tag Format Is NOT Required

```
IF resolved model (after Policy Rules 1 and 2) != "opus":
    the mandatory tag format is NOT required.
    The subagent's entire response body IS the handoff_payload JSON object alone
    (same six required keys as validation step 6), with no wrapper tags.
ELSE:
    the mandatory tag format IS required, per the Emission Template above.
```

A consequence, not a matter of judgment: an `attempt:0` dispatch running at `inherit` that fails and escalates to `opus` per Policy Rule 2 flips from tag-exempt to tag-required for the retry at `attempt:1`, for that same `task_id`.

## Cross-References

- Which archetype a subagent maps to: `archetypes.md`.
- Where dispatches and their verdicts are recorded: `blackboard.md`.
- Circuit breaker behavior when an `opus`-tier attempt still fails: `pipelines.md`.
