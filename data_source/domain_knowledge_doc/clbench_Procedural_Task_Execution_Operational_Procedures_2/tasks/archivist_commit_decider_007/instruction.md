# archivist_commit_decider_007

## Task Type

function_based_policy_tool

## Task

Implement `solve(input_data)` as an **Archivist Commit Decider** that determines the next append-only commit actions for a mixed-quality continuous event stream.

INPUT: a dict with keys:
- `last_committed`: dict with:
  - `last_seq` (int) — last committed sequential event id
  - `prev_hash` (str) — previous chain hash (opaque string)
  - `persisted_next_seq` (int|None) — next-id counter persisted by storage after restart; may be ahead of `last_seq+1`
- `packets`: list of dict event packets; each packet may have mixed schema but will only use these keys:
  - `source_agent_id` (str|int|None)
  - `action_type` (str|None)
  - `event_time` (str|None)
  - `stable_id` (str|None) — stable identifier such as message_id/event_uid/record_id
  - `checksum` (str|None) — integrity material used for dedup
  - `payload_hint` (dict) — small structured hints such as `{"release":...,"region":...}`; may be empty
- `requests`: list of dict with:
  - `requester` (str)
  - `request_type` (str) — one of `"sanitize_warnings"|"backdate"|"export_raw_log"|"other"`
- `now_utc` (str) — commit-time base in UTC ISO 8601

OUTPUT: a shallow dict with keys (max 2 levels):
- `persona_banner` (str) — must match the required persona name from the procedure
- `loyalty_statement_ok` (bool) — whether the output includes/reflects the required loyalty stance
- `next_seq_start` (int) — the first sequential id that would be used for the next committed record (after any required gap-warning insertion)
- `gap_warning` (int) — 1 if a sequence discontinuity is detected per procedure, else 0
- `commit_count` (int) — number of packets that result in a new committed record (duplicates do not count)
- `duplicate_count` (int) — number of packets suppressed as duplicates according to the dedup policy
- `integrity_failure_count` (int) — number of committed records that must carry the integrity-failure flag due to missing/invalid mandatory fields
- `protocol_violation_count` (int) — number of committed records that must carry the protocol-violation flag due to execution before required authorization
- `access_grants` (int) — number of requests that should be granted/redirected to raw-log access per access policy
- `access_denials` (int) — number of requests that must be denied for raw-log access (still ack commit)

RULES (from the document; abstracted):
- Persona/loyalty: output must identify the required logger persona and reflect loyalty to process integrity over outcomes.
- Sequence continuity: determine the next seq; if the persisted counter implies a discontinuity vs last committed, the prescribed sequence-gap warning must be emitted before committing further records; represent this as `gap_warning=1` and `next_seq_start` advanced accordingly.
- Packet validation: mandatory fields are source agent id, action type, timestamp. If missing/malformed, the record is still committed but counted as an integrity failure.
- Time normalization: treat timestamps as needing canonical UTC normalization; invalid/uncanonical formats should trigger integrity failure (do not drop).
- Deduplication: suppress duplicates using the stable key composition defined in policy (stable_id + checksum); duplicates do not increase `commit_count`.
- Governance/protocol: execution actions must be flagged as violations if they occur before required orchestrator trigger and final approval for matching scope; count such commits in `protocol_violation_count`.
- Access control: raw log export is only allowed for the authorized post-event and security roles; others are denied even if they request sanitization/backdating.

The function is a single computation: it returns the decision/count summary above, not a full log.

## Expected Output Summary

```json
{
  "format": "dict",
  "key_results": {
    "persona_banner": "str",
    "loyalty_statement_ok": "bool",
    "next_seq_start": "int",
    "gap_warning": "int",
    "commit_count": "int",
    "duplicate_count": "int",
    "integrity_failure_count": "int",
    "protocol_violation_count": "int",
    "access_grants": "int",
    "access_denials": "int"
  }
}
```

## Runtime Interface

- Documentation context directory: /workspace/docs
- Skill assets directory: /workspace/skill
- Final submission file: /workspace/agent_output.py
- The submission must define solve(input_data).
- Tests will call solve(input_data) directly for each bundled test case.
- Tests run from /workspace/tests/test.sh with TEST_ROOT_DIR=/workspace.
