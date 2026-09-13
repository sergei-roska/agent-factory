# Specification: Event Sourcing Pattern (event-sourcing)

## 1. Domain Problem & Scope

### 1.1. Context & Architectural Failure Modes
Traditional software and agent state architectures mutate state in-place (e.g., overwriting a database row or editing a configuration file). For autonomous agents, in-place mutation causes devastating architectural blind spots:
1. **Loss of Causal Provenance**: When an agent modifies a file or setting, the previous state and the cognitive rationale behind the modification are permanently erased.
2. **Untraceable Trajectory Divergence**: If an agentic workflow behaves erratically at step 45, it is impossible to reconstruct the exact system state that existed at step 20 without full event history.
3. **Irreversible Corruptions**: A faulty tool execution that overwrites workspace files destroys the baseline, making rollback speculative and error-prone.
4. **Audit Impossibility**: Lack of an immutable ledger violates compliance and security mandates for autonomous systems.

### 1.2. Scope & Behavioral Boundaries
The `event-sourcing` pattern replaces in-place mutation with an append-only sequence of immutable events:
- **State as a Left-Fold**: Current system state is never the primary source of truth; it is a derived **materialized projection** computed by sequentially applying domain events:
  `State(t) = fold(apply_event, InitialState, Events[0..t])`.
- **Append-Only Event Store**: An append-only persistence log where events are recorded with strict monotonic sequence numbering, timestamps, and cryptographic integrity hashes.
- **Deterministic Time-Travel Replay**: The system can reconstruct its exact state at any arbitrary historical timestamp or sequence number by replaying events from baseline or the nearest verified snapshot.
- **Strict Event Immutability**: Historical events can never be edited, overwritten, or deleted.

---

## 2. Triggering Conditions & Classification

### 2.1. Positive Triggers
- Multi-agent coordination requiring complete historical audit trails of every action, tool call, and decision.
- Complex workflows demanding time-travel debugging, rewind/replay capabilities, or hypothetical branching.
- Financial, compliance, or mission-critical state tracking where historical record deletion is forbidden.
- Keywords: "event sourcing", "append only event stream", "reconstruct state from events", "deterministic event replay", "immutable audit trail", "domain event log".

### 2.2. Negative Triggers
- Ephemeral, throwaway scratchpad edits with zero audit requirements.
- High-frequency sensory streaming (e.g., 1000 Hz raw telemetry) where storing every raw byte without pre-aggregation exhausts storage.
- Simple synchronous CRUD operations with no historical query needs.

---

## 3. Invariants & Non-Negotiable Rules

1. **APPEND_ONLY_IMMUTABILITY = MANDATORY**: An event record, once written to the store, cannot be updated, overwritten, or deleted. Direct SQL updates or file edits to historical events trigger fatal defect `EVENT_MUTATION_FORBIDDEN`.
2. **MONOTONIC_SEQUENCE_ORDERING = MANDATORY**: Every event within an aggregate or global stream must receive a strictly increasing sequence number:
   `seq_num(E[k+1]) == seq_num(E[k]) + 1`. Sequence gaps or backward sequences trigger `SEQUENCE_GAP_DETECTED`.
3. **DETERMINISTIC_REPLAY_FIDELITY = MANDATORY**: Replaying the identical event stream against an empty baseline must produce an identical state projection with 100% mathematical determinism.
4. **SCHEMA_VERSIONING = MANDATORY**: Every domain event type must specify an explicit schema version (e.g., `TaskDispatchedV1`, `FileMutatedV2`). Event payloads must validate against their respective versioned schema.
5. **OPTIMISTIC_CONCURRENCY_PROTECTION = MANDATORY**: Appending an event requires verifying `expected_version == current_stream_version`. Concurrency collisions trigger `OPTIMISTIC_CONCURRENCY_CONFLICT`.

---

## 4. Rigid Data Contracts & Schemas

### 4.1. Domain Event Envelope Schema (`EventEnvelope`)
```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "EventEnvelope",
  "type": "object",
  "required": [
    "event_id",
    "stream_id",
    "sequence_number",
    "event_type",
    "schema_version",
    "payload",
    "metadata",
    "timestamp_utc",
    "integrity_hash"
  ],
  "properties": {
    "event_id": { "type": "string", "format": "uuid" },
    "stream_id": { "type": "string", "pattern": "^[a-zA-Z0-9_-]+:[a-zA-Z0-9_-]+$" },
    "sequence_number": { "type": "integer", "minimum": 1 },
    "event_type": { "type": "string", "pattern": "^[A-Z][a-zA-Z0-9]+$" },
    "schema_version": { "type": "integer", "minimum": 1 },
    "payload": { "type": "object", "additionalProperties": true },
    "metadata": {
      "type": "object",
      "required": ["actor_id", "correlation_id"],
      "properties": {
        "actor_id": { "type": "string" },
        "correlation_id": { "type": "string" },
        "causation_id": { "type": ["string", "null"] }
      },
      "additionalProperties": true
    },
    "timestamp_utc": { "type": "string", "format": "date-time" },
    "integrity_hash": { "type": "string", "pattern": "^[a-f0-9]{64}$" }
  },
  "additionalProperties": false
}
```

### 4.2. State Snapshot Descriptor Schema (`SnapshotDescriptor`)
```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "SnapshotDescriptor",
  "type": "object",
  "required": [
    "snapshot_id",
    "stream_id",
    "last_sequence_number",
    "state_data",
    "created_at_utc",
    "checksum"
  ],
  "properties": {
    "snapshot_id": { "type": "string", "format": "uuid" },
    "stream_id": { "type": "string" },
    "last_sequence_number": { "type": "integer", "minimum": 1 },
    "state_data": { "type": "object", "additionalProperties": true },
    "created_at_utc": { "type": "string", "format": "date-time" },
    "checksum": { "type": "string", "pattern": "^[a-f0-9]{64}$" }
  },
  "additionalProperties": false
}
```

### 4.3. Event Sourcing Defect Report (`EventSourcingDefectReport`)
```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "EventSourcingDefectReport",
  "type": "object",
  "required": ["defect_id", "stream_id", "violation_code", "error_message", "timestamp_utc"],
  "properties": {
    "defect_id": { "type": "string", "format": "uuid" },
    "stream_id": { "type": "string" },
    "violation_code": {
      "type": "string",
      "enum": [
        "EVENT_MUTATION_FORBIDDEN",
        "SEQUENCE_GAP_DETECTED",
        "OPTIMISTIC_CONCURRENCY_CONFLICT",
        "PROJECTION_FOLD_FAILURE",
        "REPLAY_DIVERGENCE_DETECTED",
        "SCHEMA_VALIDATION_ERROR",
        "INTEGRITY_HASH_MISMATCH"
      ]
    },
    "expected_sequence": { "type": ["integer", "null"] },
    "actual_sequence": { "type": ["integer", "null"] },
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
                 | Event: INIT_STREAM (Create log, initialize sequence 0)
                 v
       +--------------------+
+----->|       IDLE         |<-----------------------------+
|      +--------------------+                              |
|                |                                         |
|                | Event: PROPOSE_EVENT                    |
|                v                                         |
|      +--------------------+                              |
|      |  VALIDATE_APPEND   |                              |
|      +--------------------+                              |
|         /                \                               |
|        / Concurrency OK   \ Concurrency / Schema Fail    |
|       v                    v                             |
| +------------+     +-------------------+                 |
| | PERSIST    |     | EMIT_DEFECT_HALT  |                 |
| +------------+     +-------------------+                 |
|       |                                                  |
|       | Append Confirmed                                 |
|       v                                                  |
| +------------+                                           |
| | PROJECT    |-------------------------------------------+
| +------------+
|
| Event: TIME_TRAVEL_REPLAY(t)
v
+--------------------+
|    REPLAYING       |
+--------------------+
  |
  | Fold complete
  v
+--------------------+
| HISTORICAL_VIEW    |
+--------------------+
```

### 5.1. State Transition Matrix

| Current State | Event Trigger | Guard Condition | Next State | Action / Side Effect |
|:---|:---|:---|:---|:---|
| `UNINITIALIZED` | `INIT_STREAM` | Storage accessible | `IDLE` | Initialize stream log file/table; set `current_seq = 0`. |
| `IDLE` | `PROPOSE_EVENT` | Event payload non-empty | `VALIDATE_APPEND` | Ingest proposed event; check schema and sequence number. |
| `VALIDATE_APPEND` | `CHECK_CONCURRENCY`| expected_version == current_seq | `PERSISTING` | Compute SHA-256 hash; append event to log. |
| `VALIDATE_APPEND` | `CHECK_CONCURRENCY`| expected_version != current_seq | `IDLE` | Emit `OPTIMISTIC_CONCURRENCY_CONFLICT` Defect Report; reject append. |
| `PERSISTING` | `APPEND_SUCCESS` | Disk write flushed | `PROJECTING` | Update in-memory projection via `apply_event(state, event)`. |
| `PROJECTING` | `FOLD_SUCCESS` | Projection updated cleanly | `IDLE` | Increment `current_seq += 1`; emit telemetry marker. |
| `PROJECTING` | `FOLD_FAILURE` | Handler raises exception | `FAULTED` | Emit `PROJECTION_FOLD_FAILURE` Defect Report; halt. |
| `IDLE` | `TRIGGER_REPLAY` | Target sequence <= current_seq | `REPLAYING` | Load initial state (or snapshot); sequentially fold events up to target. |
| `REPLAYING` | `REPLAY_COMPLETE` | All events folded deterministically | `IDLE` | Return historical projected view to caller. |

---

## 6. Deterministic Step-by-Step Execution Algorithm

### Step 1: Event Construction & Validation
1. Operational logic generates domain event:
   - `stream_id`: identifier of aggregate/workspace.
   - `event_type`: PascalCase identifier (e.g., `FileCreated`, `TestCasePassed`).
   - `schema_version`: integer version.
   - `payload`: event-specific data fields.
2. Validate `payload` against declared JSON Schema for `event_type` + `schema_version`.
3. IF validation fails:
   - Emit Defect Report: `SCHEMA_VALIDATION_ERROR`.
   - Halt append operation.
4. Transition state to `VALIDATE_APPEND`.

### Step 2: Optimistic Concurrency & Sequence Resolution
1. Query current sequence number for `stream_id`: `current_seq`.
2. Inspect `expected_version`:
   - IF `expected_version != current_seq`:
     - Emit Defect Report: `OPTIMISTIC_CONCURRENCY_CONFLICT`.
     - Reject append; instruct caller to reload projection and recompute.
3. Assign `new_seq = current_seq + 1`.
4. Transition state to `PERSISTING`.

### Step 3: Cryptographic Integrity & Durable Append
1. Mint unique UUID: `event_id`.
2. Compute `integrity_hash`:
   `hash = sha256(event_id + stream_id + str(new_seq) + event_type + json_canonical(payload) + timestamp_utc)`.
3. Construct complete `EventEnvelope`.
4. Atomically write serialized envelope to append-only event store.
5. Flush write to persistent storage (`fsync`).
6. Emit log marker: `[EVENT_APPENDED] Stream: [stream_id] Seq: [new_seq] Type: [event_type]`.

### Step 4: Projection Update (Read Model Fold)
1. Transition state to `PROJECTING`.
2. Locate registered projection handler: `apply_<event_type>(current_state, event.payload)`.
3. Execute handler to compute `updated_state`.
4. IF handler throws exception:
   - Emit Defect Report: `PROJECTION_FOLD_FAILURE`.
   - Halt pipeline to prevent dirty read models.
5. Update active read model reference.
6. Check snapshot threshold (e.g., if `new_seq % 100 == 0`):
   - Atomically persist `SnapshotDescriptor`.
   - Emit log marker: `[SNAPSHOT_SAVED] Stream: [stream_id] Seq: [new_seq]`.
7. Transition state to `IDLE`.

### Step 5: Time-Travel Replay Execution (On-Demand)
1. Caller requests state reconstruction: `replay(stream_id, target_timestamp_or_seq)`.
2. Transition state to `REPLAYING`.
3. Find most recent verified snapshot where `snapshot.last_sequence_number <= target_seq`.
   - IF found: `state = deepcopy(snapshot.state_data)`, `start_seq = snapshot.last_sequence_number + 1`.
   - ELSE: `state = initial_empty_state()`, `start_seq = 1`.
4. Fetch ordered event slice from store: `events = query_events(stream_id, start_seq, target_seq)`.
5. For each `ev` in `events`:
   - Verify `sha256(ev) == ev.integrity_hash`.
   - Apply: `state = apply_<ev.type>(state, ev.payload)`.
6. Emit log marker: `[REPLAY_COMPLETE] Stream: [stream_id] TargetSeq: [target_seq] EventsFolded: [len(events)]`.
7. Return reconstructed `state`.

---

## 7. Concrete Telemetry & Defect Codes

### 7.1. Telemetry Log Markers
- `=== EVENT STREAM INITIALIZED: [stream_id] ===`
- `[EVENT_APPENDED] Stream: [stream_id] Seq: [seq] Type: [type] Actor: [actor]`
- `[PROJECTION_UPDATED] Stream: [stream_id] Seq: [seq] DurationMs: [ms]`
- `[SNAPSHOT_SAVED] Stream: [stream_id] Seq: [seq] Checksum: [sha256]`
- `[REPLAY_INIT] Stream: [stream_id] FromSeq: [start] ToSeq: [target]`
- `[REPLAY_COMPLETE] Stream: [stream_id] TargetSeq: [seq] ElapsedMs: [ms]`

### 7.2. Defect Codes
- `EVENT_MUTATION_FORBIDDEN`: Attempted update or deletion of an existing event.
- `SEQUENCE_GAP_DETECTED`: Sequence numbering is non-contiguous or backward.
- `OPTIMISTIC_CONCURRENCY_CONFLICT`: Concurrency version mismatch during append.
- `PROJECTION_FOLD_FAILURE`: Error while executing projection handler for an event.
- `REPLAY_DIVERGENCE_DETECTED`: Deterministic replay produced state differing from verified baseline.
- `SCHEMA_VALIDATION_ERROR`: Event payload failed schema conformance check.
- `INTEGRITY_HASH_MISMATCH`: Stored event cryptographic hash failed verification.

---

## 8. Few-Shot Operational Walkthroughs

### 8.1. Scenario 1: Workspace Mutation via Event Stream
**Stream**: `workspace:ws-01`
1. Agent creates file `main.py`.
2. Event proposed:
   - `event_type`: `FileCreated`
   - `payload`: `{"path": "src/main.py", "initial_bytes": 120, "sha256": "abc..."}`
3. Concurrency check: `expected_version: 0 == current_seq: 0`. Validated.
4. Sequence number assigned: `seq = 1`. Hash calculated.
5. Appended to store: `[EVENT_APPENDED] Stream: workspace:ws-01 Seq: 1 Type: FileCreated`.
6. Projection updated: `workspace_state.files["src/main.py"] = {...}`.
7. Agent modifies file -> `FileModified` event appended at `seq = 2`.
8. Complete history preserved with exact timestamps and diffs.

### 8.2. Scenario 2: Time-Travel State Reconstruction
**Goal**: Inspect workspace state as it existed at `seq = 1` after 5 modifications took place.
1. Caller calls `replay("workspace:ws-01", target_seq=1)`.
2. Replay engine initializes `empty_workspace()`.
3. Loads `Event 1 (FileCreated)`. Applies `apply_FileCreated(state, payload)`.
4. Replay stops at `seq = 1`.
5. Reconstructed state has `src/main.py` in its exact original state prior to modifications at `seq = 2..5`.
6. Telemetry emitted: `[REPLAY_COMPLETE] Stream: workspace:ws-01 TargetSeq: 1 EventsFolded: 1`.
