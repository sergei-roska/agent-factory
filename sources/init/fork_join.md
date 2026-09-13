# Specification: Fork-Join & Barrier Synchronization (fork-join)

## 1. Domain Problem & Scope

### 1.1. Context & Architectural Failure Modes
When an orchestrator must execute a collection of independent tasks concurrently across multiple subagents or background worker processes, naive parallelism causes catastrophic synchronization defects:
1. **Non-Deterministic Arrival Order Scrambling**: Subagent A finishes in 2 seconds, Subagent B finishes in 10 seconds, and Subagent C finishes in 4 seconds. Naively appending outputs in arrival order scrambles the document chapters, code patches, or analysis tables non-deterministically.
2. **Infinite Orchestrator Hangs**: A single hanging worker or deadlocked network tool holds the orchestrator indefinitely in an open wait loop without timeout or cancellation primitives.
3. **Premature Barrier Release**: The orchestrator advances to the downstream synthesis phase before 100% of workers have completed, causing downstream agents to operate on partial, corrupted data.
4. **Uncoordinated Zombie Workers**: When a batch job fails or times out, orphaned background subagents continue running, consuming CPU, memory, and LLM token budgets in the background.

### 1.2. Scope & Behavioral Boundaries
The `fork-join` pattern establishes rigid barrier synchronization semantics:
- **Fork Phase**: Decomposes an input collection into `M` orthogonal tasks, mints indexed branch descriptors (`branch_1..branch_M`), and dispatches them concurrently.
- **Barrier Wait Phase**: The orchestrator blocks at an explicit **Synchronization Barrier**. A hardware or software countdown latch monitors all worker branches.
- **Timeout & Cancellation**: A bounded `barrier_timeout_ms` prevents infinite waiting. If timeout occurs, all in-flight workers are immediately cancelled.
- **Deterministic Join Phase**: Partial results are gathered and sorted strictly according to the initial input sequence (`1..M`), guaranteeing identical output ordering across runs.

---

## 2. Triggering Conditions & Classification

### 2.1. Positive Triggers
- Parallel batch file processing, independent unit test execution, or multi-chapter document synthesis.
- Spawning a squad of specialist subagents to evaluate independent aspects of a codebase concurrently.
- Operations requiring an explicit synchronization barrier before advancing to downstream stages.
- Explicit keywords: "fork join", "barrier synchronization", "parallel subagent execution", "spawn and await all", "concurrent branch aggregation".

### 2.2. Negative Triggers
- Strictly sequential pipelines where task N depends directly on intermediate outputs of task N-1 (`serial-item-processor` or `pipes-and-filters`).
- Long-lived persistent actors communicating via peer-to-peer message passing (`actor-model`).
- Single-threaded atomic file operations.

---

## 3. Invariants & Non-Negotiable Rules

1. **BARRIER_SYNCHRONIZATION_LOCK = MANDATORY**: The orchestrator must block at the barrier until 100% of branches have terminated (`SUCCESS`, `FAILED`, or `CANCELLED`). Advancing early triggers fatal defect `BARRIER_PREMATURE_RELEASE`.
2. **INDEX_PRESERVING_JOIN = MANDATORY**: The consolidated output must assemble branch outputs in strict ascending order of original branch index ($1, 2, ... M$). Arrival timing must never alter output topology.
3. **BOUNDED_BARRIER_TIMEOUT = MANDATORY**: A barrier must never wait indefinitely. When `barrier_timeout_ms` expires, in-flight workers must be reaped and marked `TIMED_OUT`.
4. **TASK_ORTHOGONALITY = MANDATORY**: Forked branches must be mutually independent with zero shared mutable state or cross-branch dependencies.
5. **DETERMINISTIC_ERROR_POLICY = MANDATORY**: The orchestrator must enforce an explicit policy on branch failure: `FAIL_ALL_ON_ANY_ERROR`, `COLLECT_PARTIAL_RESULTS`, or `QUORUM_THRESHOLD`.

---

## 4. Rigid Data Contracts & Schemas

### 4.1. Fork-Join Configuration Schema (`ForkJoinConfig`)
```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "ForkJoinConfig",
  "type": "object",
  "required": ["batch_id", "barrier_timeout_ms", "error_policy", "aggregation_strategy"],
  "properties": {
    "batch_id": { "type": "string", "pattern": "^batch-[a-zA-Z0-9_-]+$" },
    "max_concurrency": { "type": "integer", "minimum": 1, "default": 8 },
    "barrier_timeout_ms": { "type": "integer", "minimum": 500, "default": 60000 },
    "error_policy": {
      "type": "string",
      "enum": ["FAIL_ALL_ON_ANY_ERROR", "COLLECT_PARTIAL_RESULTS", "QUORUM_THRESHOLD"]
    },
    "quorum_percentage": { "type": "number", "minimum": 0.0, "maximum": 1.0, "default": 1.0 },
    "aggregation_strategy": {
      "type": "string",
      "enum": ["ORDERED_LIST_CONCAT", "KEY_MERGE", "MONOIDAL_REDUCE"]
    }
  },
  "additionalProperties": false
}
```

### 4.2. Fork Branch Descriptor & Result Schema (`BranchExecutionResult`)
```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "BranchExecutionResult",
  "type": "object",
  "required": [
    "branch_index",
    "branch_id",
    "status",
    "execution_time_ms",
    "timestamp_completed_utc"
  ],
  "properties": {
    "branch_index": { "type": "integer", "minimum": 1 },
    "branch_id": { "type": "string" },
    "worker_id": { "type": "string" },
    "status": { "type": "string", "enum": ["SUCCESS", "FAILED", "TIMED_OUT", "CANCELLED"] },
    "output_payload": { "type": ["object", "string", "null"] },
    "error_message": { "type": ["string", "null"] },
    "execution_time_ms": { "type": "integer", "minimum": 0 },
    "timestamp_completed_utc": { "type": "string", "format": "date-time" }
  },
  "additionalProperties": false
}
```

### 4.3. Fork-Join Defect Report Schema (`ForkJoinDefectReport`)
```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "ForkJoinDefectReport",
  "type": "object",
  "required": ["defect_id", "batch_id", "violation_code", "error_message", "timestamp_utc"],
  "properties": {
    "defect_id": { "type": "string", "format": "uuid" },
    "batch_id": { "type": "string" },
    "violation_code": {
      "type": "string",
      "enum": [
        "BARRIER_TIMEOUT_EXPIRED",
        "BARRIER_PREMATURE_RELEASE",
        "BRANCH_EXECUTION_FAILURE",
        "NON_ORTHOGONAL_TASKS_DETECTED",
        "JOIN_REDUCTION_ERROR",
        "WORKER_CANCEL_FAILED"
      ]
    },
    "failed_branches": { "type": "array", "items": { "type": "integer" } },
    "error_message": { "type": "string" },
    "timestamp_utc": { "type": "string", "format": "date-time" }
  },
  "additionalProperties": false
}
```

---

## 5. Formal State Machine

```text
       +--------------------+
       |   UNINITIALIZED    |
       +--------------------+
                 |
                 | Event: INGEST_TASKS (Validate orthogonality, assign 1..M)
                 v
       +--------------------+
       |     FORKING        |
       +--------------------+
                 |
                 | Event: DISPATCH_ALL (Spawn M workers concurrently)
                 v
       +--------------------+
+----->|  BARRIER_WAITING   |<-----------------------------+
|      +--------------------+                              |
|                |                                         |
|                | Event: BRANCH_RESOLVED (Worker finishes)|
|                v                                         |
|      +--------------------+                              |
|      | COUNTDOWN_LATCH    |                              |
|      +--------------------+                              |
|                |                                         |
|                | Pending > 0 AND Elapsed < Timeout       |
|                +-----------------------------------------+
|
| All Resolved OR Timeout Expired
v
+--------------------+
|  EVAL_COMPLETION   |
+--------------------+
  /                 / Policy Satisfied \ Policy Failed (or Timeout Breach)
v                    v
+--------------------+  +--------------------+
|   JOINING_REDUCE   |  |   CANCEL_IN_FLIGHT |
+--------------------+  +--------------------+
  |                       |
  | Order 1..M reduction  | Harvest partials, mark fail
  v                       v
+--------------------+  +--------------------+
|     COMPLETED      |  |      FAILED        |
+--------------------+  +--------------------+
```

### 5.1. State Transition Matrix

| Current State | Event Trigger | Guard Condition | Next State | Action / Side Effect |
|:---|:---|:---|:---|:---|
| `UNINITIALIZED` | `INGEST_TASKS` | Tasks count >= 1 AND orthogonal | `FORKING` | Assign `branch_index = 1..M`; initialize latch = M. |
| `FORKING` | `DISPATCH_ALL` | Worker pool ready | `BARRIER_WAITING` | Concurrently spawn M branch tasks; start barrier timer. |
| `BARRIER_WAITING` | `BRANCH_COMPLETED` | remaining_branches > 0 | `BARRIER_WAITING` | Store result at `results[branch_index]`; decrement latch. |
| `BARRIER_WAITING` | `ALL_COMPLETED` | remaining_branches == 0 | `EVAL_COMPLETION` | Stop barrier timer; evaluate batch success policy. |
| `BARRIER_WAITING` | `TIMEOUT_EXPIRED` | elapsed_time >= barrier_timeout_ms | `CANCEL_IN_FLIGHT` | Send cancel signal to remaining workers; mark `TIMED_OUT`. |
| `CANCEL_IN_FLIGHT`| `REAP_COMPLETE` | All workers acknowledged or killed | `EVAL_COMPLETION` | Gather final status matrix; emit `BARRIER_TIMEOUT_EXPIRED`. |
| `EVAL_COMPLETION` | `POLICY_MET` | Success rate satisfies error_policy | `JOINING_REDUCE` | Sort results by `branch_index` (1..M); execute aggregation. |
| `EVAL_COMPLETION` | `POLICY_BREACH` | Error policy violated | `FAILED` | Emit `BRANCH_EXECUTION_FAILURE` Defect Report; halt. |
| `JOINING_REDUCE` | `REDUCE_DONE` | Composite output schema valid | `COMPLETED` | Emit final consolidated artifact and branch execution table. |

---

## 6. Deterministic Step-by-Step Execution Algorithm

### Step 1: Ingestion & Fork Preparation
1. Ingest input task list `T = [t_1, t_2, ... t_M]`.
2. Verify task orthogonality:
   - Ensure distinct target files, parameters, or isolated subagent contexts.
   - Assert zero shared mutable variables.
3. Assign deterministic branch metadata:
   - For `i = 1 to M`: `task[i].branch_index = i`, `task[i].branch_id = "branch-" + str(i)`.
4. Initialize synchronization latch: `latch = M`, `results = array_of_size(M)`.
5. Transition state to `FORKING`.
6. Emit log marker: `=== FORK-JOIN DISPATCH INITIALIZED: Batch: [batch_id] Branches: [M] ===`.

### Step 2: Concurrent Fork Dispatch
1. For each `task[i]` in parallel (up to `max_concurrency`):
   - Spawn subagent or background execution worker.
   - Record worker process/task handle.
   - Emit log marker: `[BRANCH_DISPATCHED] BranchIndex: [i] TaskId: [task.id]`.
2. Record `start_time = now()`.
3. Transition state to `BARRIER_WAITING`.

### Step 3: Synchronization Barrier Loop
1. Orchestrator enters blocking wait on synchronization latch.
2. As each worker completes:
   - Capture `output_payload`, `error_message`, and `status`.
   - Store record: `results[branch_index] = BranchExecutionResult(...)`.
   - Decrement `latch -= 1`.
   - Emit log marker: `[BRANCH_RESOLVED] BranchIndex: [i] Status: [status] Remaining: [latch]`.
3. Monitor elapsed time:
   - IF `now() - start_time >= barrier_timeout_ms`:
     - Transition state to `CANCEL_IN_FLIGHT`.
     - For all branches where `results[branch_index]` is missing:
       - Issue cancel/kill signal to worker.
       - Store: `results[branch_index] = BranchExecutionResult(status="TIMED_OUT")`.
     - Break barrier loop.
4. When `latch == 0` or timeout occurred:
   - Transition state to `EVAL_COMPLETION`.

### Step 4: Completion Policy Evaluation
1. Count statuses:
   - `success_count = count(results, status="SUCCESS")`
   - `failure_count = count(results, status in ["FAILED", "TIMED_OUT", "CANCELLED"])`
2. Evaluate `error_policy`:
   - **FAIL_ALL_ON_ANY_ERROR**:
     - IF `failure_count > 0`:
       - Emit Defect Report: `BRANCH_EXECUTION_FAILURE`.
       - Transition state to `FAILED`. Halt.
   - **QUORUM_THRESHOLD**:
     - IF `(success_count / M) < quorum_percentage`:
       - Emit Defect Report: `QUORUM_NOT_MET`.
       - Transition state to `FAILED`. Halt.
   - **COLLECT_PARTIAL_RESULTS**:
     - Allow progression to Step 5 with available successful outputs.
3. Transition state to `JOINING_REDUCE`.

### Step 5: Deterministic Join & Output Reduction
1. Iterate through `results` strictly in ascending order of `branch_index` (1, 2, ... M).
2. Apply `aggregation_strategy`:
   - **ORDERED_LIST_CONCAT**: Append payload into flat array: `[r_1.payload, r_2.payload, ... r_M.payload]`.
   - **KEY_MERGE**: Merge dictionaries using key prefixing: `{r_1.key: r_1.val, ...}`.
   - **MONOIDAL_REDUCE**: Sequentially fold child payloads with declared binary operator: `reduce(combine_func, payloads)`.
3. Generate final consolidated artifact.
4. Calculate composite SHA-256 hash.
5. Transition state to `COMPLETED`.
6. Emit log marker: `=== FORK-JOIN BATCH COMPLETED: Batch: [batch_id] Merged: [M] Checksum: [sha256] ===`.
7. Return consolidated output and branch execution telemetry table.

---

## 7. Concrete Telemetry & Defect Codes

### 7.1. Telemetry Log Markers
- `=== FORK-JOIN DISPATCH INITIALIZED: Batch: [batch_id] Branches: [count] ===`
- `[BRANCH_DISPATCHED] BranchIndex: [idx] WorkerId: [worker_id]`
- `[BRANCH_RESOLVED] BranchIndex: [idx] Status: [status] DurationMs: [ms]`
- `[BARRIER_TIMEOUT] Batch: [batch_id] StragglersCancelled: [count]`
- `[JOIN_AGGREGATION_START] Strategy: [strategy] OutputCount: [count]`
- `=== FORK-JOIN BATCH COMPLETED: Batch: [batch_id] Checksum: [sha256] ===`

### 7.2. Defect Codes
- `BARRIER_TIMEOUT_EXPIRED`: Barrier wait exceeded `barrier_timeout_ms` before all branches completed.
- `BARRIER_PREMATURE_RELEASE`: Orchestrator continued to join phase while latch > 0.
- `BRANCH_EXECUTION_FAILURE`: A branch failed under `FAIL_ALL_ON_ANY_ERROR` policy.
- `NON_ORTHOGONAL_TASKS_DETECTED`: Tasks share colliding target paths or shared mutable references.
- `JOIN_REDUCTION_ERROR`: Error during ordered aggregation of branch payloads.
- `WORKER_CANCEL_FAILED`: Inability to kill or reap a timed-out worker process.

---

## 8. Few-Shot Operational Walkthroughs

### 8.1. Scenario 1: Parallel Linter Across 3 Packages
**Input Tasks**: `[lint(pkg_A), lint(pkg_B), lint(pkg_C)]`
- `branch_1`: `lint(pkg_A)`
- `branch_2`: `lint(pkg_B)`
- `branch_3`: `lint(pkg_C)`
- Dispatch: All 3 spawned in parallel. Latch = 3.
- Resolves:
  - Branch 2 finishes in 120ms (Status: SUCCESS). Latch = 2.
  - Branch 1 finishes in 350ms (Status: SUCCESS). Latch = 1.
  - Branch 3 finishes in 410ms (Status: SUCCESS). Latch = 0.
- Join: Orchestrator gathers outputs in index order: `[Result_1, Result_2, Result_3]`.
- Output: Table emitted with rows strictly in order 1, 2, 3 (preserving input package order, not completion order).

### 8.2. Scenario 2: Straggler Worker Timed Out and Cancelled
- 4 workers dispatched with `barrier_timeout_ms = 5000`.
- Branches 1, 2, 4 finish in < 2000ms.
- Branch 3 hangs in a network deadlock.
- Timer reaches 5000ms.
- Orchestrator cancels Branch 3; records `status = TIMED_OUT`.
- Defect Report emitted: `BARRIER_TIMEOUT_EXPIRED`.
- Remaining partial results reported safely with explicit diagnostic flags.
