# Multi-Agent 4-Tier Model Hierarchy Strategy

## 1. Executive Architecture Summary & Core Thesis

The 4-Tier Model Hierarchy is a foundational architecture designed to optimize multi-agent pipelines for autonomous execution. The core thesis is that allocating discrete cognitive tiers (based on latency, cost, and reasoning depth) minimizes token waste, prevents circular reasoning loops, and ensures deterministic task execution.

By treating the lowest tiers as fast, stateless pipelines and the highest tiers as stateful, memory-bound DAG loops, the system effectively balances high throughput against high-fidelity architectural synthesis. All operations strictly adhere to Design by Contract (DbC) interfaces, with an absolute requirement that all outcomes pass Stage 5 Adversarial Audit before persistence or deployment.

## 2. The 4 Cognitive Tiers

* **Tier 1: Fast / Nano (Router / Parser)**
  * **Role:** Edge routers, fast parsers, guardrails, syntax normalization, and fluff filtering.
  * **Model Assignment:** Flash / Nano-class models (e.g. Gemini Flash, Claude Haiku).
  * **Capabilities:** Deterministic requirement extraction, token-level filtering, and template parsing. Stateless execution.
  * **Cost & Latency:** Ultra-low cost, sub-second (<1s) latency.

* **Tier 2: Micro / Worker (Specialist)**
  * **Role:** Specialized workers, single-skill executors, and atomic extractors. Technical specification authoring and JSON Schema compilation.
  * **Model Assignment:** Haiku / Micro-class models.
  * **Capabilities:** Schema-adherent extraction, validation, and contract compilation within a bounded context.
  * **Cost & Latency:** Low cost, ~2-5s latency.

* **Tier 3: Standard / Supervisor (Orchestrator)**
  * **Role:** Supervisors, choreographers, and code generators. Architectural topology planning, stack boundary definition, and invariant enforcement.
  * **Model Assignment:** Sonnet / Standard Pro-class models.
  * **Capabilities:** Stateful task management, DAG loop orchestration, blast radius analysis, and evaluating CAP trade-offs.
  * **Cost & Latency:** Moderate cost, 10-20s latency.

* **Tier 4: Frontier / Escalation Fallback (Architect / Strategist)**
  * **Role:** Domain architects, strategic planners, and complex conflict resolvers. Used strictly as an escalation gate.
  * **Model Assignment:** Opus / Frontier Pro-class models.
  * **Capabilities:** Deep-reasoning synthesis, edge-case coverage, contradiction resolution, and recovery synthesis with global context.
  * **Cost & Latency:** High cost, 30s+ latency.

## 3. Multi-Stage Pipeline Execution & Flow Diagram

```mermaid
stateDiagram-v2
    [*] --> INTAKE : Raw Input
    
    state INTAKE {
        [*] --> TIER_1 : Dispatch
    }
    
    TIER_1 --> SUCCESS : Validated / Routed
    TIER_1 --> FAILURE : Invalid syntax
    TIER_1 --> TIER_2 : Dispatched Basic Task
    
    TIER_2 --> SUCCESS : Task Completed
    TIER_2 --> TIER_3 : Escalate (Failure > 2 OR Risk Detected)
    
    TIER_3 --> SUCCESS : Coordination Complete
    TIER_3 --> TIER_2 : Delegate Task
    TIER_3 --> TIER_4 : Escalate (High Entropy OR Unresolved Architecture)
    
    TIER_4 --> SUCCESS : Synthesis Resolved
    TIER_4 --> TIER_3 : Delegate Strategy Execution
    TIER_4 --> CIRCUIT_BREAKER_TRIPPED : Depth / TTL / Context Exceeded (Human-in-the-Loop)
```

## 4. Inter-Tier Contracts & Data Schemas

Communications across boundaries use standardized schemas and strict DbC validations to prevent cascading failures.

### TaskDispatch Schema (Request)

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "title": "TaskDispatch",
  "type": "object",
  "properties": {
    "correlation_id": { "type": "string", "format": "uuid" },
    "source_tier": { "type": "integer", "enum": [0, 1, 2, 3, 4] },
    "target_tier": { "type": "integer", "enum": [1, 2, 3, 4] },
    "action_mode": { "type": "string" },
    "payload": { "type": "object" },
    "is_escalation": { "type": "boolean", "default": false },
    "escalation_context": {
      "type": "object",
      "properties": {
        "previous_failures": { "type": "integer" },
        "reason": { "type": "string" },
        "escalation_depth": { "type": "integer", "default": 0 },
        "workflow_ttl_hops": { "type": "integer", "default": 10 }
      },
      "required": ["previous_failures", "reason"]
    }
  },
  "required": ["correlation_id", "source_tier", "target_tier", "action_mode", "payload"],
  "allOf": [
    {
      "if": {
        "properties": {
          "is_escalation": { "const": true }
        }
      },
      "then": {
        "required": ["escalation_context"]
      }
    }
  ]
}
```

### TaskResult Schema (Response)

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "title": "TaskResult",
  "type": "object",
  "properties": {
    "correlation_id": { "type": "string", "format": "uuid" },
    "executing_tier": { "type": "integer", "enum": [1, 2, 3, 4] },
    "status": { "type": "string", "enum": ["SUCCESS", "FAILURE", "ESCALATED"] },
    "output": { "type": "object" },
    "error_details": {
      "type": "object",
      "properties": {
        "code": { "type": "string" },
        "message": { "type": "string" },
        "remediation_hint": { "type": "string" }
      },
      "required": ["code", "message"]
    }
  },
  "required": ["correlation_id", "executing_tier", "status"],
  "allOf": [
    {
      "if": {
        "properties": { "status": { "const": "SUCCESS" } }
      },
      "then": {
        "required": ["output"]
      }
    },
    {
      "if": {
        "properties": { "status": { "const": "FAILURE" } }
      },
      "then": {
        "required": ["error_details"]
      }
    }
  ]
}
```

## 5. Circuit Breaker, Retries, and Escalation Strategy

The system utilizes hard circuit breakers mapped to specific tiers to prevent resource exhaustion and circular escalation loops.

| Tier | Retry Limit | Timeout Threshold | Fallback / Escalation Strategy |
|---|---|---|---|
| **Tier 1** | 0 | 1s | Immediate FAILURE return. |
| **Tier 2** | 2 | 5s | Escalate to Tier 3. |
| **Tier 3** | 3 | 20s | Escalate to Tier 4. |
| **Tier 4** | 1 | 60s | Return system-level BLOCKED (Human-in-the-Loop). |

### Escalation Triggers (To Tier 4)
1. **Entropy Trigger**: High ambiguity or unresolved structural dependencies in requirements.
2. **Failure Trigger**: Exceeding the maximum retries (e.g. Tier 3 fails 3 times).
3. **Risk Trigger**: Blast radius encompasses critical security boundaries or multi-module structural changes.

### Infinite Loop Prevention (T3 <-> T4)
To prevent infinite escalation/delegation ping-pong between Tier 3 and Tier 4, global workflow bounds are enforced across the transaction context:
- `max_escalation_depth`: `3` maximum escalation cycles.
- `workflow_ttl_hops`: Decremented on every inter-tier transition (default: 10 hops).

If either threshold is reached, the workflow halts immediate retries and trips to `CIRCUIT_BREAKER_TRIPPED` / `BLOCKED`, requiring human operator intervention.

### Context Bounds Handling (Tier 4)
Tier 4 operates on the maximum available context window. When context bounds (token limits) are approached:
1. **Automated LRU Context Pruning:** Discard oldest or least relevant contextual blocks based on a Least Recently Used policy.
2. **Map-Reduce Summarization:** If pruning is insufficient, apply a Map-Reduce step to recursively compress the context.
3. **Context Budget Exceeded:** If context remains over limit, the FSM transitions to `CONTEXT_BUDGET_EXCEEDED` checkpoint, safely halting execution with a state dump.

## 6. Comprehensive Trade-off Matrix

| Metric / Tier | Tier 1 (Nano) | Tier 2 (Micro) | Tier 3 (Standard) | Tier 4 (Frontier) |
|---|---|---|---|---|
| **Cost** | Ultra-Low | Low | Moderate | High |
| **Latency** | < 1s | ~ 2-5s | 10-20s | 30s+ |
| **Accuracy / Reasoning** | Basic logic, syntax only | Bounded logic, reliable extract | High structural & spatial reasoning | Extreme context synthesis |
| **Context Window Usage** | Minimal | Small / Bounded | Large (Stateful DAGs) | Maximum (Global context) |

## 7. End-to-End Walkthrough Example

**Scenario:** User provides raw, messy Markdown notes requesting an e-commerce checkout flow update with new payment gateways.

1. **Intake & Tier 1 (Formalization)**
   - *Input:* "Make the checkout faster and synergize Stripe with PayPal. Must have zero friction."
   - *Tier 1 Execution:* Normalizes text, strips fluff ("synergize", "zero friction"). Extracts core requirement: "Integrate Stripe and PayPal in checkout flow."
   - *Output:* `TaskResult` with normalized JSON payload routed to Tier 2.

2. **Tier 2 (Technical Specification)**
   - *Input:* Normalized requirements from Tier 1.
   - *Tier 2 Execution:* Builds JSON Schema for payment APIs. Validates fields against standard contracts.
   - *Outcome:* Successfully compiles atomic schemas for Stripe and PayPal objects, but detects a multi-module architectural risk regarding shared cart state management. Triggers escalation to Tier 3.

3. **Tier 3 (Architecture & Stack Selection)**
   - *Input:* Escalated context with Tier 2 schemas.
   - *Tier 3 Execution:* Supervises the overall DAG. Re-evaluates CAP trade-offs for order consistency vs. availability. Designs service boundaries.
   - *Outcome:* Fails to resolve an edge case involving distributed transactions across external gateways after 3 retries (Circuit Breaker trips). Escalates to Tier 4 with `escalation_context`.

4. **Tier 4 (Gap Resolution & Synthesis)**
   - *Input:* Global context, failed Tier 3 dependency map, and initial requirement.
   - *Tier 4 Execution:* Deeply reasons through the distributed transaction contradiction. Synthesizes a compensating transaction (Saga pattern) specification that resolves the gap.
   - *Output:* Emits a successful `TaskResult` containing the verified strategic architecture, delegating final execution back down to Tier 3/Tier 2.
