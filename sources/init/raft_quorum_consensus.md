# Specification: Raft Quorum Consensus (raft-quorum-consensus)

## 1. Domain Problem & Scope

### 1.1. Context & Architectural Failure Modes
In complex multi-agent architectures, specialist subagents (e.g., security auditor, performance architect, product manager, domain modeler) frequently produce contradictory recommendations or conflicting review verdicts on the same code or architectural proposal. Without a formal consensus protocol, multi-agent systems suffer fatal failure modes:
1. **Split-Brain Stalemates**: Two agents vote to accept a change, two agents vote to reject it, resulting in a deadlocked pipeline with no deterministic resolution mechanism.
2. **Stale Ballot Ingestion**: A delayed ballot from an earlier review cycle arrives late and is counted in the current cycle, corrupting the vote tally.
3. **Informal Majority Drift**: An orchestrator arbitrarily accepting a decision based on incomplete votes without verifying an explicit majority quorum of the declared cluster.
4. **Lack of Dissent Auditability**: Decisions made without recording which delegates dissented and why, preventing post-mortem analysis of flawed technical choices.

### 1.2. Scope & Behavioral Boundaries
The `raft-quorum-consensus` pattern implements Raft-style distributed deliberation and quorum commit semantics:
- **Strict Odd-Numbered Voting Cluster**: The deliberation cluster must consist of an odd number of registered delegates ($N \in \{3, 5, 7, ...\}$) to eliminate ties.
- **Monotonic Term Numbering**: Every deliberation epoch is governed by a monotonically increasing `term_id`. Ballots from outdated terms are discarded immediately.
- **Strict Majority Quorum Rule**: A proposal is committed if and only if strictly greater than 50% of registered cluster members cast affirmative `VOTE_GRANT` ballots:
  $\text{Required Quorum} = \lfloor N / 2 \rfloor + 1$.
- **Immutable Replicated Decision Log**: When consensus is achieved, the decision is permanently appended to an append-only consensus log with all concurring and dissenting arguments.

---

## 2. Triggering Conditions & Classification

### 2.1. Positive Triggers
- Resolving conflicting review verdicts among specialist subagents (e.g., security vs speed).
- Deciding on high-impact architectural tradeoffs where no single subagent holds unilateral veto power.
- Multi-agent committee decisions requiring a verified majority quorum before state persistence.
- Explicit keywords: "raft quorum consensus", "multi-agent consensus arbitration", "majority vote decision", "resolve conflicting agent verdicts", "distributed architectural quorum", "cluster ballot".

### 2.2. Negative Triggers
- Operations requiring 100% unanimous approval before writing to disk (`two-phase-commit`).
- Hierarchical command-and-control where a single supervisor agent makes unilateral executive decisions (`supervisor-tree`).
- Purely linear sequential pipeline transformations (`pipes-and-filters`).

---

## 3. Invariants & Non-Negotiable Rules

1. **MAJORITY_QUORUM_ENFORCEMENT = MANDATORY**: A proposition is committed if and only if `count(VOTE_GRANT) >= (N / 2) + 1`. Failure code: `QUORUM_NOT_REACHED`.
2. **ODD_CLUSTER_MEMBERSHIP = MANDATORY**: The active voting cluster must maintain an odd number of voting members ($N \ge 3$). Even-numbered clusters trigger immediate rejection with `EVEN_CLUSTER_MEMBERSHIP_DETECTED`.
3. **TERM_MONOTONICITY = MANDATORY**: Each deliberation round increments `term_id`. Any ballot bearing `term_id < current_term` must be dropped as stale (`STALE_TERM_BALLOT_DROPPED`).
4. **ONE_VOTE_PER_DELEGATE = MANDATORY**: Each registered cluster member may cast at most one valid ballot per `(term_id, proposal_id)`. Duplicate ballots within the same term are ignored.
5. **DISSENT_PRESERVATION = MANDATORY**: Dissenting rationales (`VOTE_DENY`) must be recorded alongside approving rationales in the final committed consensus receipt.

---

## 4. Rigid Data Contracts & Schemas

### 4.1. Consensus Cluster Configuration (`ClusterConfig`)
```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "ClusterConfig",
  "type": "object",
  "required": ["cluster_id", "voting_members", "voting_timeout_ms"],
  "properties": {
    "cluster_id": { "type": "string", "pattern": "^cluster-[a-zA-Z0-9_-]+$" },
    "voting_members": {
      "type": "array",
      "items": { "type": "string" },
      "minItems": 3
    },
    "current_term": { "type": "integer", "minimum": 1, "default": 1 },
    "voting_timeout_ms": { "type": "integer", "minimum": 1000, "default": 15000 },
    "decision_log_path": { "type": "string", "default": ".agents/storage/consensus/decisions.jsonl" }
  },
  "additionalProperties": false
}
```

### 4.2. Proposal Payload Schema (`ProposalPayload`)
```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "ProposalPayload",
  "type": "object",
  "required": [
    "proposal_id",
    "cluster_id",
    "term_id",
    "title",
    "proposed_change",
    "evaluation_criteria",
    "created_at_utc"
  ],
  "properties": {
    "proposal_id": { "type": "string", "pattern": "^prop-[a-zA-Z0-9_-]+$" },
    "cluster_id": { "type": "string" },
    "term_id": { "type": "integer", "minimum": 1 },
    "title": { "type": "string" },
    "proposed_change": { "type": "object", "additionalProperties": true },
    "evaluation_criteria": { "type": "array", "items": { "type": "string" } },
    "created_at_utc": { "type": "string", "format": "date-time" }
  },
  "additionalProperties": false
}
```

### 4.3. Ballot Envelope Schema (`BallotEnvelope`)
```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "BallotEnvelope",
  "type": "object",
  "required": [
    "ballot_id",
    "proposal_id",
    "term_id",
    "voter_id",
    "vote",
    "rationale",
    "timestamp_utc"
  ],
  "properties": {
    "ballot_id": { "type": "string", "format": "uuid" },
    "proposal_id": { "type": "string" },
    "term_id": { "type": "integer", "minimum": 1 },
    "voter_id": { "type": "string" },
    "vote": { "type": "string", "enum": ["VOTE_GRANT", "VOTE_DENY", "ABSTAIN"] },
    "rationale": { "type": "string" },
    "confidence_score": { "type": "number", "minimum": 0.0, "maximum": 1.0, "default": 1.0 },
    "timestamp_utc": { "type": "string", "format": "date-time" }
  },
  "additionalProperties": false
}
```

### 4.4. Consensus Commit Receipt (`ConsensusCommitReceipt`)
```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "ConsensusCommitReceipt",
  "type": "object",
  "required": [
    "receipt_id",
    "proposal_id",
    "term_id",
    "verdict",
    "total_cluster_size",
    "votes_granted",
    "votes_denied",
    "committed_at_utc"
  ],
  "properties": {
    "receipt_id": { "type": "string", "format": "uuid" },
    "proposal_id": { "type": "string" },
    "term_id": { "type": "integer" },
    "verdict": { "type": "string", "enum": ["COMMITTED", "REJECTED"] },
    "total_cluster_size": { "type": "integer" },
    "quorum_threshold": { "type": "integer" },
    "votes_granted": { "type": "integer" },
    "votes_denied": { "type": "integer", "minimum": 0 },
    "ballots": { "type": "array", "items": { "$ref": "#/definitions/BallotEnvelope" } },
    "committed_at_utc": { "type": "string", "format": "date-time" }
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
                 | Event: VERIFY_CLUSTER (Check N is odd, N >= 3)
                 v
       +--------------------+
+----->|   CLUSTER_READY    |<-----------------------------+
|      +--------------------+                              |
|                |                                         |
|                | Event: BROADCAST_PROPOSAL (Advance Term)|
|                v                                         |
|      +--------------------+                              |
|      |  COLLECTING_VOTES  |                              |
|      +--------------------+                              |
|         /                \                               |
|        / Ballots received \ Timeout expires              |
|       v                    v                             |
| +------------+     +-------------------+                 |
| | TALLY_VOTES|     | HARVEST_PARTIAL   |                 |
| +------------+     +-------------------+                 |
|        |                     |                           |
|        +----------+----------+                           |
|                   |                                      |
|                   v                                      |
|            EVALUATE_QUORUM                               |
|              /          \                                |
|             /            \                               |
|  Grant >= (N/2)+1         Grant < (N/2)+1                |
|           v                v                             |
|     +------------+   +------------+                      |
|     |  COMMITTING|   |  REJECTING |                      |
|     +------------+   +------------+                      |
|           |                |                             |
|           | Log appended   | Log rejection               |
|           v                v                             |
|     +------------+   +------------+                      |
|     | COMMITTED  |   |  REJECTED  |                      |
|     +------------+   +------------+                      |
|           |                |                             |
|           +--------+-------+                             |
|                    |                                     |
+--------------------+-------------------------------------+
```

### 5.1. State Transition Matrix

| Current State | Event Trigger | Guard Condition | Next State | Action / Side Effect |
|:---|:---|:---|:---|:---|
| `UNINITIALIZED` | `INIT_CLUSTER` | len(voters) % 2 == 1 AND len(voters) >= 3 | `CLUSTER_READY` | Register delegates; initialize `current_term = 1`. |
| `UNINITIALIZED` | `INIT_CLUSTER` | len(voters) % 2 == 0 | `FAILED` | Emit `EVEN_CLUSTER_MEMBERSHIP_DETECTED` Defect Report; halt. |
| `CLUSTER_READY` | `SUBMIT_PROPOSAL`| Proposal well-formed | `COLLECTING_VOTES`| Increment `term_id += 1`; broadcast proposal to all voters. |
| `COLLECTING_VOTES`| `BALLOT_RECEIVED`| ballot.term_id == current_term AND voter registered | `COLLECTING_VOTES`| Store ballot; record voter participation. |
| `COLLECTING_VOTES`| `BALLOT_RECEIVED`| ballot.term_id < current_term | `COLLECTING_VOTES`| Drop stale ballot; emit `STALE_TERM_BALLOT_DROPPED`. |
| `COLLECTING_VOTES`| `ALL_VOTED` | count(ballots) == total_members | `TALLY_VOTES` | Stop countdown timer; begin tally. |
| `COLLECTING_VOTES`| `TIMER_EXPIRED` | elapsed_ms >= voting_timeout_ms | `TALLY_VOTES` | Seal ballot box; mark missing voters as ABSTAIN. |
| `TALLY_VOTES` | `QUORUM_MET` | affirmative_votes >= floor(N/2) + 1 | `COMMITTING` | Construct `ConsensusCommitReceipt` with verdict COMMITTED. |
| `TALLY_VOTES` | `QUORUM_FAILED` | affirmative_votes < floor(N/2) + 1 | `REJECTING` | Construct receipt with verdict REJECTED. |
| `COMMITTING` | `PERSIST_COMPLETE`| Decision appended to persistent log | `CLUSTER_READY` | Broadcast binding decision to cluster and caller. |
| `REJECTING` | `PERSIST_COMPLETE`| Rejection logged | `CLUSTER_READY` | Emit `QUORUM_NOT_REACHED` Defect Report; return rejection. |

---

## 6. Deterministic Step-by-Step Execution Algorithm

### Step 1: Cluster Precondition Verification
1. Inspect `voting_members` array: `N = len(voting_members)`.
2. Assert `N >= 3` and `N % 2 == 1`:
   - IF `N % 2 == 0`:
     - Emit Defect Report: `EVEN_CLUSTER_MEMBERSHIP_DETECTED`. Halt.
3. Compute quorum threshold: `quorum_threshold = (N // 2) + 1`.
4. Transition state to `CLUSTER_READY`.
5. Emit log marker: `=== CLUSTER INITIALIZED: [cluster_id] Members: [N] QuorumThreshold: [quorum_threshold] ===`.

### Step 2: Proposal Broadcast & Term Advancement
1. Receive `ProposalPayload(P)`.
2. Increment `current_term += 1`.
3. Set `P.term_id = current_term`.
4. Initialize ballot ledger for `current_term`: `ballots = {}`.
5. Broadcast proposal `P` to all `N` delegates concurrently.
6. Initialize countdown timer: `voting_timeout_ms`.
7. Transition state to `COLLECTING_VOTES`.
8. Emit log marker: `=== PROPOSAL BROADCAST: [P.proposal_id] Term: [current_term] Voters: [N] ===`.

### Step 3: Concurrent Ballot Collection
1. While `now() < deadline` AND `len(ballots) < N`:
   - Upon receiving `BallotEnvelope(B)`:
     - IF `B.term_id < current_term`:
       - Emit log marker: `[STALE_BALLOT_DROPPED] Voter: [B.voter_id] BallotTerm: [B.term_id] CurrentTerm: [current_term]`.
       - Continue loop.
     - IF `B.voter_id not in voting_members`:
       - Emit log marker: `[UNREGISTERED_VOTER_REJECTED] Voter: [B.voter_id]`.
       - Continue loop.
     - IF `B.voter_id in ballots`:
       - Ignore duplicate ballot from same voter in same term.
       - Continue loop.
     - Accept ballot: `ballots[B.voter_id] = B`.
     - Emit log marker: `[BALLOT_RECORDED] Voter: [B.voter_id] Vote: [B.vote] TotalBallots: [len(ballots)]/[N]`.
2. IF `len(ballots) == N` OR timer expires:
   - For any voter who did not submit a ballot before timer expiration:
     - Synthesize `BallotEnvelope(vote="ABSTAIN", rationale="TIMEOUT_EXPIRED")`.
     - `ballots[missing_voter] = synthetic_ballot`.
   - Transition state to `TALLY_VOTES`.

### Step 4: Quorum Tally & Verdict Evaluation
1. Tally votes:
   - `grants = count(b.vote == "VOTE_GRANT" for b in ballots.values())`
   - `denies = count(b.vote == "VOTE_DENY" for b in ballots.values())`
   - `abstains = count(b.vote == "ABSTAIN" for b in ballots.values())`
2. Emit log marker: `[TALLY_COMPLETED] Grants: [grants] Denies: [denies] Abstains: [abstains] QuorumNeeded: [quorum_threshold]`.
3. IF `grants >= quorum_threshold`:
   - Transition state to `COMMITTING`.
   - Set `verdict = COMMITTED`.
4. ELSE:
   - Transition state to `REJECTING`.
   - Set `verdict = REJECTED`.

### Step 5: Persistent Decision Commit & Broadcast
1. Mint unique UUID: `receipt_id`.
2. Assemble `ConsensusCommitReceipt`:
   - `receipt_id`, `proposal_id`, `term_id`, `verdict`, `total_cluster_size: N`,
   - `quorum_threshold`, `votes_granted: grants`, `votes_denied: denies`,
   - `ballots: list(ballots.values())`, `committed_at_utc: now()`.
3. Atomically append receipt to `decision_log_path` in JSONL format.
4. IF `verdict == COMMITTED`:
   - Emit log marker: `=== CONSENSUS COMMITTED: [P.proposal_id] Term: [current_term] Grants: [grants]/[N] ===`.
5. ELSE:
   - Emit log marker: `=== CONSENSUS REJECTED: [P.proposal_id] Term: [current_term] Grants: [grants]/[N] ===`.
   - Emit Defect Report: `QUORUM_NOT_REACHED`.
6. Broadcast `ConsensusCommitReceipt` to all cluster members and caller.
7. Return receipt to orchestrator.

---

## 7. Concrete Telemetry & Defect Codes

### 7.1. Telemetry Log Markers
- `=== CLUSTER INITIALIZED: [cluster_id] Members: [count] Quorum: [count] ===`
- `=== PROPOSAL BROADCAST: [proposal_id] Term: [term] ===`
- `[BALLOT_RECORDED] Voter: [voter_id] Vote: [vote] Term: [term]`
- `[STALE_BALLOT_DROPPED] Voter: [voter_id] BallotTerm: [term]`
- `[TALLY_COMPLETED] Grants: [grants] Denies: [denies] Needed: [quorum]`
- `=== CONSENSUS COMMITTED: [proposal_id] Term: [term] ===`
- `=== CONSENSUS REJECTED: [proposal_id] Term: [term] ===`

### 7.2. Defect Codes
- `QUORUM_NOT_REACHED`: Proposal failed to gather strictly greater than 50% affirmative votes.
- `EVEN_CLUSTER_MEMBERSHIP_DETECTED`: Cluster was configured with an even number of voters.
- `STALE_TERM_BALLOT_DROPPED`: Received ballot bearing an obsolete term ID.
- `VOTING_TIMEOUT_EXPIRED`: Voting timer expired before all delegates submitted ballots.
- `UNREGISTERED_VOTER_REJECTED`: Ballot received from an unauthorized agent address.

---

## 8. Few-Shot Operational Walkthroughs

### 8.1. Scenario 1: 3-Member Cluster Commits Architectural Migration
**Cluster**: `[security_critic, perf_architect, domain_analyst]` ($N = 3$, Quorum = 2).
- Proposal: Migrate user authentication to JWT tokens.
- `Term = 1`. Proposal broadcast to all 3 delegates.
- Ballots received:
  1. `perf_architect`: `VOTE_GRANT` ("Reduces database session lookups by 80%")
  2. `domain_analyst`: `VOTE_GRANT` ("Satisfies stateless microservice architecture requirement")
  3. `security_critic`: `VOTE_DENY` ("Token revocation requires Redis denylist")
- Tally: 2 Grants, 1 Deny.
- Quorum calculation: `Grants (2) >= Quorum (2)`.
- Verdict: `COMMITTED`.
- Both concurring arguments and the security critic's dissent are appended to the decision receipt.
- Telemetry: `=== CONSENSUS COMMITTED: prop-jwt Term: 1 Grants: 2/3 ===`.

### 8.2. Scenario 2: Proposal Rejected Due to Lack of Quorum
**Cluster**: `[agent_A, agent_B, agent_C, agent_D, agent_E]` ($N = 5$, Quorum = 3).
- Proposal: Introduce dynamic eval in production pipeline.
- Ballots:
  - `agent_A`: `VOTE_GRANT`
  - `agent_B`: `VOTE_DENY` (Security vulnerability)
  - `agent_C`: `VOTE_DENY` (Unsafe execution)
  - `agent_D`: `ABSTAIN` (Timeout)
  - `agent_E`: `VOTE_GRANT`
- Tally: Grants = 2, Denies = 2, Abstains = 1.
- Quorum calculation: `Grants (2) < Quorum (3)`. Quorum failed!
- Verdict: `REJECTED`.
- Telemetry: `=== CONSENSUS REJECTED: prop-eval Term: 1 Grants: 2/5 ===`.
- `RaftDefectReport` emitted with `violation_code: QUORUM_NOT_REACHED`.
