# Divergent Brainstorming Contract

This reference applies only to the `brainstorm` command. It is intentionally
different from the production synthesis pipeline. Brainstorming maximizes
structural diversity first, then labels uncertainty and feasibility.

## Route

```text
B0 Frame and Preserve       (factory-conductor, deterministic)
             |
             v
B1 Divergent Ideation       (archetype:creative, creative-lead)
             |
             v
B2 Fidelity Labeling        (archetype:censor, fidelity-skeptic)
             |
             v
B3 Feasibility Critique     (archetype:critic, executability-critic)
             |
             v
B4 Novelty and Coverage Gate (factory-conductor, deterministic)
             |
             v
B5 Compile and Persist      (factory-conductor)
```

The universal six-stage pipeline MUST NOT be used for `brainstorm`. In
particular, `contract-specifier` and `workflow-designer` are not default
brainstorm stages. They may be used later after the user promotes a Candidate.

## Forcing methods

`brainstorm_method` MUST be present in the context packet. If the user did not
choose one, the conductor selects one from the iteration goal and records the
choice before B1.

| Method | Required move |
| --- | --- |
| `inversion` | Describe how the subject fails, collapses, or becomes harmful, then derive alternatives that prevent or exploit that failure. |
| `constraint_injection` | Forbid the default resource, dependency, sequence, or assumption before generating alternatives. |
| `scamper` | Apply Substitute, Combine, Adapt, Modify, Put to another use, Eliminate, and Reverse to the source idea. |
| `first_principles` | Decompose the subject into atomic operations, discard inherited patterns, and rebuild at least three different structures. |

For an open brainstorm, the conductor MAY select two methods. Each Candidate
MUST record the method that produced it.

## Candidate schema

Every new Candidate MUST have this shape:

```yaml
id: C-001
title: Short distinctive name
idea: One concrete alternative, not a restatement of the source
method: inversion | constraint_injection | scamper | first_principles
delta_from_baseline: What changes relative to the user's starting idea
divergence_axis: entry_point | routing | allocation | ownership | artifact | failure_policy | reader_experience | other
rationale: Why this alternative follows from the method
expected_benefit: What it could make possible
downside: Cost, risk, or sacrificed property
source_refs:
  - source block, question, or Candidate id used
grounding: grounded | unverified | not_a_factual_claim
critic_note: Added by B3; null during B1
status: proposed
```

Candidates are not scope and are not frozen decisions. The conductor MUST NOT
promote, delete, or silently collapse them into one winner.

## Divergence rules for B1

1. Produce at least 3 new Candidates per fresh brainstorm run.
2. Do not repeat an open or rejected Candidate unless named new evidence is
   present in the packet.
3. Each Candidate MUST name a `delta_from_baseline` and a
   `divergence_axis`.
4. A Candidate that only renames, summarizes, or paraphrases the source is
   invalid and MUST be replaced.
5. At least two Candidates MUST differ on a structural axis, not only in
   wording or examples.
6. Keep bold or speculative ideas as `unverified` Candidates. Do not convert
   uncertainty into a factual claim and do not discard an idea merely because
   it is risky.
7. Return alternatives, not a selected architecture, implementation plan, or
   production contract.

## Fidelity behavior

For this route, the Fidelity Skeptic labels claims. `unverified` is an allowed
Candidate state and is not by itself a failure. `FAIL` is reserved for a direct
contradiction of an approved source, a violation of a frozen decision, a
missing required Candidate field, or a factual claim presented as grounded
without an approved source.

## Deterministic B4 gate

The gate MUST fail closed unless all checks pass:

1. The packet contains a source reference or an explicit topic-only marker,
   plus a source hash when a file source exists.
2. The ideation handoff contains at least 3 new Candidate blocks.
3. Candidate IDs are unique and stable within the document.
4. Every Candidate contains all required schema fields.
5. Every Candidate has a method, delta, divergence axis, and source reference.
6. At least two Candidates differ by `divergence_axis` or by a materially
   different routing, ownership, allocation, artifact, or failure policy.
7. No Candidate is written into Decisions or committed scope.
8. The final artifact preserves Open Questions and unverified labels.
9. No named SKU, price, latency, API, package, or vendor capability is
   presented as grounded without an approved source.

The gate checks artifact content, not only stage verdicts. A fluent document
with zero Candidate blocks is a failed brainstorm.
