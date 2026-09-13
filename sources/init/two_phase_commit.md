# Specification: Two-Phase Commit Consensus Protocol (two-phase-commit)

## 1. Domain Problem & Scope

### 1.1. Context & Architectural Failure Modes
Autonomous agents modifying production codebases, multi-file modules, or interdependent configuration assets frequently apply changes iteratively without transactional guarantees. This introduces severe failure modes:
1. **Corrupted Incomplete Writes**: An agent modifies `models.py`, `routes.py`, and `client.ts`. The first two write successfully, but the third fails due to a disk error or syntax issue. The workspace is left in a broken, half-migrated state.
2. **Premature Persistence Before Quality Verification**: Writing files directly to disk before running linters, compilers, or test suites. If tests fail, reversing the edits requires messy manual recovery.
3. **Dirty Reads & Intermittent Breakage**: External tools, watchers, or other agents read partially written, invalid files while the agent is midway through a multi-file edit.
4. **Lack of Consensus Governance**: Changes applied without obtaining explicit sign-off from all mandatory automated reviewers (AST linter, typechecker, unit test runner, security scanner).

### 1.2. Scope & Behavioral Boundaries
The `two-phase-commit` pattern enforces strict transactional consensus and atomic persistence:
- **Phase 1 (Prepare / Vote)**: Proposed file mutations are isolated within a private virtual staging buffer (`.agents/staging/2pc/<txn_id>/`). Production disk files remain 100% untouched and pristine. The coordinator dispatches the staged diff concurrently to all registered validation delegates.
- **Unanimous Consensus Rule**: A transaction advances to commit if and only if **100% of validation delegates** return an explicit `VOTE_COMMIT` decision. A single `VOTE_ABORT` or timeout immediately halts the transaction.
- **Phase 2A (Commit)**: If unanimous consensus is achieved, staged files are flushed to disk in an atomic sequence with post-write SHA-256 verification.
- **Phase 2B (Abort)**: If consensus fails, all shadow buffers are obliterated. Production files remain in their exact pre-transaction baseline state with zero dirty writes.

---

## 2. Triggering Conditions & Classification

### 2.1. Positive Triggers
- Multi-file code generation and architectural refactoring where partial writes corrupt workspace integrity.
- Automated file modifications requiring multi-delegate consensus (linter, compiler, test suite) prior to persistence.
- High-integrity operations requiring guaranteed rollback to pristine baseline on any validation defect.
- Explicit keywords: "two phase commit", "2pc transaction", "atomic multi-file commit", "consensus validation before write", "fail-safe file commit", "prepare vote commit".

### 2.2. Negative Triggers
- Single-file exploratory writes or scratchpad edits where atomic guarantees are unneeded.
- Read-only workspace inspections, queries, or static code analysis where zero state mutation occurs.
- Freeform conversational edits where partial or incremental file modifications are explicitly permitted.

---

## 3. Invariants & Non-Negotiable Rules

1. **UNANIMOUS_CONSENSUS = MANDATORY**: All declared validation delegates must explicitly return `VOTE_COMMIT`. A single `VOTE_ABORT` or timeout triggers immediate abort with defect code `COMMIT_CONSENSUS_FAILED`.
2. **STAGING_ISOLATION = MANDATORY**: Proposed mutations must be staged in an isolated virtual buffer or temporary shadow directory. Production target files must remain completely untouched until Phase 2 commit.
3. **ATOMIC_WRITE = MANDATORY**: Phase 2 commit must flush staged modifications in an atomic, non-interruptible sequence with post-write checksum verification.
4. **ZERO_DIRTY_WRITES = MANDATORY**: If Phase 2 aborts, all temporary staging buffers are purged; zero uncommitted diffs or partial files remain on disk.
5. **PRECONDITION_VALIDATION = MANDATORY**: Before transaction initialization, the coordinator must verify: (1) valid mutation patch payload, (2) non-empty list of registered validation delegates, and (3) clean target workspace baseline. Failure halts with `PRECONDITION_FAILED`.

---

## 4. Rigid Data Contracts & Schemas

### 4.1. Transaction Configuration Schema (`TransactionConfig`)
```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "TransactionConfig",
  "type": "object",
  "required": ["txn_id", "timeout_ms", "staging_dir", "validators"],
  "properties": {
    "txn_id": { "type": "string", "pattern": "^txn-[a-zA-Z0-9_-]+$" },
    "timeout_ms": { "type": "integer", "minimum": 1000, "default": 30000 },
    "staging_dir": { "type": "string", "default": ".agents/staging/2pc/" },
    "require_unanimous": { "type": "boolean", "default": true },
    "validators": {
      "type": "array",
      "items": {
        "type": "object",
        "required": ["validator_id", "name", "command"],
        "properties": {
          "validator_id": { "type": "string" },
          "name": { "type": "string" },
          "command": { "type": "string" },
          "timeout_ms": { "type": "integer", "minimum": 500, "default": 10000 }
        },
        "additionalProperties": false
      },
      "minItems": 1
    }
  },
  "additionalProperties": false
}
```

### 4.2. Proposed Mutation Schema (`ProposedMutation`)
```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "ProposedMutation",
  "type": "object",
  "required": ["file_path", "staged_content", "baseline_checksum"],
  "properties": {
    "file_path": { "type": "string" },
    "staged_content": { "type": "string" },
    "baseline_checksum": { "type": "string", "pattern": "^[a-f0-9]{64}$" },
    "diff_summary": { "type": ["string", "null"] }
  },
  "additionalProperties": false
}
```

### 4.3. Vote Envelope Schema (`VoteEnvelope`)
```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "VoteEnvelope",
  "type": "object",
  "required": [
    "validator_id",
    "vote",
    "execution_time_ms",
    "evidence_log"
  ],
  "properties": {
    "validator_id": { "type": "string" },
    "vote": { "type": "string", "enum": ["VOTE_COMMIT", "VOTE_ABORT"] },
    "execution_time_ms": { "type": "integer", "minimum": 0 },
    "evidence_log": { "type": "string" },
    "error_details": { "type": ["string", "null"] }
  },
  "additionalProperties": false
}
```

### 4.4. Two-Phase Commit Defect Report (`TwoPhaseCommitDefectReport`)
```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "TwoPhaseCommitDefectReport",
  "type": "object",
  "required": [
    "defect_id",
    "txn_id",
    "violation_code",
    "failed_validators",
    "error_message",
    "timestamp_utc"
  ],
  "properties": {
    "defect_id": { "type": "string", "format": "uuid" },
    "txn_id": { "type": "string" },
    "violation_code": {
      "type": "string",
      "enum": [
        "COMMIT_CONSENSUS_FAILED",
        "VALIDATOR_TIMEOUT",
        "STAGING_ISOLATION_BREACH",
        "ATOMIC_WRITE_FAILED",
        "PRECONDITION_FAILED",
        "VALIDATOR_UNAVAILABLE"
      ]
    },
    "failed_validators": { "type": "array", "items": { "type": "string" } },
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
       |        IDLE        |
       +--------------------+
                 |
                 | Event: REGISTER_TRANSACTION (Preconditions Verified)
                 v
       +--------------------+
       |       STAGED       |
       +--------------------+
                 |
                 | Event: DISPATCH_PREPARE (Concurrent Vote Requests)
                 v
       +--------------------+
+----->|       VOTING       |<-----------------------------+
|      +--------------------+                              |
|                |                                         |
|                | Event: ALL_VOTES_RECEIVED               |
|                v                                         |
|      +--------------------+                              |
|      |     EVALUATING     |                              |
|      +--------------------+                              |
|         /                \                               |
|        / 100% VOTE_COMMIT \ Any VOTE_ABORT or Timeout    |
|       v                    v                             |
| +------------+     +-------------------+                 |
| | COMMITTING |     |     ABORTING      |                 |
| +------------+     +-------------------+                 |
|       |                      |                           |
|       | Atomic write flush   | Purge shadow staging      |
|       v                      v                           |
| +------------+     +-------------------+                 |
| | COMMITTED  |     |      ABORTED      |                 |
| +------------+     +-------------------+                 |
```

### 5.1. State Transition Matrix

| Current State | Event Trigger | Guard Condition | Next State | Action / Side Effect |
|:---|:---|:---|:---|:---|
| `IDLE` | `REGISTER_TRANSACTION` | Valid patch AND non-empty validators | `STAGED` | Create shadow directory; write staged files; snapshot baseline. |
| `IDLE` | `REGISTER_TRANSACTION` | Empty validators OR invalid patch | `ABORTED` | Emit `PRECONDITION_FAILED` Defect Report; halt. |
| `STAGED` | `DISPATCH_PREPARE` | Staging buffer verified isolated | `VOTING` | Concurrently invoke all validation delegates against shadow files. |
| `VOTING` | `COLLECT_VOTES` | count(votes) == total_validators | `EVALUATING` | Tally voting decisions. |
| `VOTING` | `TIMEOUT_EXPIRED` | timer >= timeout_ms | `ABORTING` | Record `VALIDATOR_TIMEOUT` for missing delegates; purge staging. |
| `EVALUATING` | `EVAL_CONSENSUS` | count(VOTE_COMMIT) == total_validators | `COMMITTING` | Flush staged files to disk; verify checksums. |
| `EVALUATING` | `EVAL_CONSENSUS` | count(VOTE_ABORT) > 0 | `ABORTING` | Record `COMMIT_CONSENSUS_FAILED`; purge staging. |
| `COMMITTING` | `FLUSH_SUCCESS` | All disk writes confirmed with SHA-256 match | `COMMITTED` | Purge staging buffers; emit CommitReceipt. |
| `COMMITTING` | `FLUSH_FAILURE` | I/O error or checksum mismatch | `ABORTING` | Restore baseline backups; emit `ATOMIC_WRITE_FAILED`. |
| `ABORTING` | `PURGE_COMPLETE` | Shadow buffer deleted, baseline pristine | `ABORTED` | Emit DefectReport detailing rejections; halt. |

---

## 6. Deterministic Step-by-Step Execution Algorithm

### Step 1: Precondition Check & Transaction Registration
1. Verify mutation patch is non-empty and well-formed.
2. Verify registered validator list contains at least 1 active delegate.
3. Compute SHA-256 baseline checksum for each target file.
4. IF any precondition fails:
   - Emit Defect Report: `PRECONDITION_FAILED`. Halt immediately.
5. Mint transaction identifier `txn_id` (format: `txn-YYYY-SEQ`).
6. Emit log marker: `=== 2PC TRANSACTION INITIALIZED: [txn_id] ===`.

### Step 2: Shadow Staging Isolation
1. Create isolated shadow staging directory `.agents/staging/2pc/<txn_id>/`.
2. Write proposed file mutations into shadow directory, preserving relative path topology.
3. Assert target production workspace files remain unmodified:
   `ASSERT(current_checksum(target_file) == baseline_checksum)`.
4. IF staging isolation check fails:
   - Emit Defect Report: `STAGING_ISOLATION_BREACH`.
   - Purge staging directory and transition to `ABORTED`. Halt.
5. Transition state to `STAGED`.

### Step 3: Phase 1 (Prepare / Vote Dispatch)
1. Transition state to `VOTING`.
2. For each registered validator in `TransactionConfig.validators`:
   - Emit log marker: `[PHASE_1_PREPARE_DISPATCH] Validator: [validator_id] Command: [command]`.
   - Dispatch validation job concurrently, pointing delegate working directory to shadow buffer.
3. Initialize countdown timer: `timeout_ms`.
4. Await vote responses from all delegates.
5. IF timer expires before all votes are received:
   - For each pending validator, record `vote: VOTE_ABORT`, `error_details: VALIDATOR_TIMEOUT`.
   - Emit log marker: `[VALIDATOR_TIMEOUT] Validator did not respond within [timeout_ms]ms`.
   - Transition state to `ABORTING`. Proceed to Step 5B.

### Step 4: Vote Aggregation & Consensus Evaluation
1. Collect and parse `VoteEnvelope` from each delegate.
2. For each received vote:
   - Emit log marker: `[VOTE_RECEIVED] Validator: [validator_id] Vote: [vote] Duration: [ms]ms`.
3. Transition state to `EVALUATING`.
4. Compute vote totals:
   - `total_commit = count(vote == "VOTE_COMMIT")`
   - `total_abort = count(vote == "VOTE_ABORT")`
5. IF `total_commit == len(validators)` AND `total_abort == 0`:
   - Emit log marker: `[CONSENSUS_ACHIEVED] 100% Unanimous Commit Approval`.
   - Transition state to `COMMITTING`. Proceed to Step 5A.
6. ELSE:
   - Emit log marker: `[CONSENSUS_FAILED] Transaction rejected by [total_abort] validator(s)`.
   - Transition state to `ABORTING`. Proceed to Step 5B.

### Step 5A: Phase 2A (Atomic Commit & Verification)
1. For each file in `ProposedMutation`:
   - Atomically copy/rename staged file from shadow directory to target production path.
   - Verify post-write file integrity by recalculating SHA-256 checksum.
2. IF any file write fails or checksum mismatch occurs:
   - Emit Defect Report: `ATOMIC_WRITE_FAILED`.
   - Revert modified files to recorded baseline backups.
   - Transition state to `ABORTING`. Proceed to Step 5B.
3. Purge shadow staging directory `.agents/staging/2pc/<txn_id>/`.
4. Transition state to `COMMITTED`.
5. Emit log marker: `=== 2PC TRANSACTION COMMITTED: [txn_id] ===`.
6. Return success result to caller.

### Step 5B: Phase 2B (Transaction Abort & Buffer Purge)
1. Recursively delete shadow staging directory `.agents/staging/2pc/<txn_id>/`.
2. Verify all target workspace production files match original baseline checksums:
   `ASSERT(current_checksum(target_file) == baseline_checksum)`.
3. Transition state to `ABORTED`.
4. Construct and emit `TwoPhaseCommitDefectReport` detailing failed validators and objections.
5. Emit log marker: `=== 2PC TRANSACTION ABORTED: [txn_id] ===`.
6. Return failure report to caller.

---

## 7. Concrete Telemetry & Defect Codes

### 7.1. Telemetry Log Markers
- `=== 2PC TRANSACTION INITIALIZED: [txn_id] ===`
- `[STAGING_VERIFIED] ShadowBuffer: [path] BaselineVerified: TRUE`
- `[PHASE_1_PREPARE_DISPATCH] Validator: [validator_id]`
- `[VOTE_RECEIVED] Validator: [validator_id] Vote: [vote] DurationMs: [ms]`
- `[CONSENSUS_ACHIEVED] 100% Unanimous Commit Approval`
- `[CONSENSUS_FAILED] RejectedBy: [count]`
- `=== 2PC TRANSACTION COMMITTED: [txn_id] ===`
- `=== 2PC TRANSACTION ABORTED: [txn_id] ===`

### 7.2. Defect Codes
- `COMMIT_CONSENSUS_FAILED`: One or more validation delegates rejected the proposed changes.
- `VALIDATOR_TIMEOUT`: A delegate failed to emit a vote within configured timeout bounds.
- `STAGING_ISOLATION_BREACH`: Target production files were modified prior to Phase 2 commit.
- `ATOMIC_WRITE_FAILED`: Filesystem I/O error or checksum mismatch occurred during Phase 2 flush.
- `PRECONDITION_FAILED`: Invalid patch, missing validators, or dirty baseline detected at start.
- `VALIDATOR_UNAVAILABLE`: Configured validation tool or executable could not be found or executed.

---

## 8. Few-Shot Operational Walkthroughs

### 8.1. Scenario 1: Unanimous Commit on Refactor
**Validators**: `ast_check`, `linter`, `unit_tests`.
1. Transaction `txn-101` registered. Staged in `.agents/staging/2pc/txn-101/`.
2. Phase 1 dispatch: All 3 validators evaluate staged files.
3. Votes received:
   - `ast_check`: VOTE_COMMIT
   - `linter`: VOTE_COMMIT
   - `unit_tests`: VOTE_COMMIT
4. Consensus: 3 of 3 VOTE_COMMIT (100%).
5. Phase 2 Commit: Files flushed to production disk; post-write SHA-256 verified; staging directory deleted.
6. Telemetry: `=== 2PC TRANSACTION COMMITTED: txn-101 ===`.

### 8.2. Scenario 2: Security Linter Rejection Aborts Cleanly
**Validators**: `syntax_check`, `security_scanner`.
1. Staged in shadow buffer. Target production disk untouched.
2. Votes received:
   - `syntax_check`: VOTE_COMMIT
   - `security_scanner`: VOTE_ABORT ("SQL injection vulnerability detected on line 42")
3. Consensus fails (1 Commit, 1 Abort).
4. Phase 2 Abort: Shadow buffer deleted. Production files confirmed identical to baseline.
5. Telemetry: `=== 2PC TRANSACTION ABORTED: txn-102 ===`.
6. DefectReport emitted with `violation_code: COMMIT_CONSENSUS_FAILED`. Zero dirty writes on disk.
