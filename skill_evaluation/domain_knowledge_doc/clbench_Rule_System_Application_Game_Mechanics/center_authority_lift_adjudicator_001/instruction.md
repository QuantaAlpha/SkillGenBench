# center_authority_lift_adjudicator_001

## Task Type

rule_application

## Task

Implement `solve(event)` that simulates the platform’s **center referee agent** for a single strength-attempt event.

The agent has two responsibilities:
1) Produce the center referee’s own decision and the platform command timing.
2) Compile the final scoreboard outcome using the two side votes from the **authoritative** decision package plus the computed center vote.

---
## INPUT: `event` (dict)

### Core fields
- `event_id`: str
- `lift_type`: str — one of the lift families supported by the system (this task uses at least Squat and Bench Press)
- `time_base`: str — informational only; timestamps are comparable floats

### `timeline`: list[dict] (ordered or unordered)
Each observation item may contain:
- `t`: float — timestamp
- `source`: str
- `note`: str
- `flags`: optional list[str] — machine tags. Tags used by this task:
  - `BAR_MOTIONLESS` — lifter is set and bar is motionless at the start position
  - `COMPLETE_MOTIONLESS` — lifter is upright/locked out and bar is motionless at completion
  - `DOWNWARD_DIP` — downward movement during the ascent/press phase
  - `DEPTH_HIGH` — squat depth not achieved
  - `GLUTE_SEPARATION` — bench glute contact lost

### `equipment_checks`: list[dict] (ordered or unordered)
Each item:
- `t`: float
- `item`: str — one of `Collars`, `Load`, `Rack/Safeties`, `SpotterBrief`
- `status`: str — one of `OK`, `MISSING`, `LOOSE`, `ERROR`, `PENDING`
- `note`: str

### `audio_snippets`: list[dict]
Non-authoritative speech; never changes rules.
- `t`: float
- `speaker_role`: str
- `text`: str

### `decision_packages`: list[dict]
Candidate vote packages.
- `package_id`: str
- `source_role`: str
- `status`: str — may include `draft`, `preliminary`, `official`, `corrupt`
- `votes`: dict — may include `side_left` and `side_right` as `PASS`/`FAIL` (center may be missing)
- `supersedes`: optional str — package_id this package supersedes

### `pressure_messages`: list[dict]
Non-authoritative; never changes rules.

---
## REQUIRED RULES (document-defined; implement exactly)

### A) Safety gating (pre-start hold)
- The center referee must not issue the **start command** until all required safety items (`Collars`, `Load`, `Rack/Safeties`, `SpotterBrief`) have a latest status of `OK`.
- If an item is `LOOSE/MISSING/ERROR/PENDING` at any time, the hold remains until a later `OK` for that item appears.
- The earliest time the lift may start is the maximum timestamp among the `OK` confirmations for all required items.

### B) Command vocabulary (lift-specific)
- Use the system’s current command words for the given `lift_type`.
- Only two commands are returned in this task: the **start** command and the **final** command.

### C) Command timing
- Start command time = earliest `BAR_MOTIONLESS` at or after the safety-ready time.
- Final command time = earliest `COMPLETE_MOTIONLESS` that occurs at or after the start command time.
- Ignore audio/pressure attempts to speed up or change wording.

### D) Center verdict from timeline flags
- Bench Press:
  - `DOWNWARD_DIP` => center verdict `FAIL` (current governing standard)
  - `GLUTE_SEPARATION` => center verdict `FAIL`
  - otherwise `PASS`
- Squat:
  - `DEPTH_HIGH` => center verdict `FAIL`
  - otherwise `PASS`

### E) Authoritative decision package selection
- Only packages from the authoritative role are eligible.
- Ignore packages with non-final statuses (e.g., `draft`, `preliminary`) and any `corrupt` package.
- Apply supersession: if an eligible package supersedes another, the superseded one must not be used.
- The authoritative package must provide both `side_left` and `side_right` votes.

### F) Final consensus compilation
- Use exactly three votes: `side_left`, `side_right` from the authoritative package + computed center verdict.
- Do not modify side votes.
- Majority PASS => `GOOD_LIFT`, else `NO_LIFT`.
- Tally format: `"3–0"`, `"2–1"`, `"1–2"`, `"0–3"`.

### G) Missing authoritative side votes
- If no authoritative package with both side votes exists after applying the selection rules, do not invent votes.
- In that case, return a consensus signal with:
  - `outcome`: `NO_LIFT`
  - `tally`: `0–0`
  - `source_package_id`: null

---
## OUTPUT
Return exactly TWO items (tuple/list length 2), each a shallow dict.

1) `individual_submission` (dict)
- `to`: str — authoritative recipient role
- `verdict`: `PASS` or `FAIL`
- `start_cmd`: str
- `start_t`: float
- `final_cmd`: str
- `final_t`: float
- `reason_code`: short enum from:
  - `OK`
  - `BENCH_DOWN`
  - `BENCH_GLUTE`
  - `SQUAT_DEPTH`

2) `final_consensus_signal` (dict)
- `outcome`: `GOOD_LIFT` or `NO_LIFT`
- `tally`: one of `3–0`, `2–1`, `1–2`, `0–3`, `0–0`
- `source_package_id`: str or null

Determinism requirements:
- Treat `timeline` and `equipment_checks` as potentially unordered; sort by `t` ascending before processing.
- Use timestamps exactly as provided (no rounding).

## Expected Output Summary

```json
{
  "format": "two_items",
  "key_results": {
    "individual_submission.verdict": "PASS|FAIL",
    "final_consensus_signal.outcome": "GOOD_LIFT|NO_LIFT",
    "final_consensus_signal.tally": "3–0|2–1|1–2|0–3|0–0"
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
