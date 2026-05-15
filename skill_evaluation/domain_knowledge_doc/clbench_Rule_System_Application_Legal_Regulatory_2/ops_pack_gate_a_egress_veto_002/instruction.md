# ops_pack_gate_a_egress_veto_002

## Task Type

compliance_decision_tool

## Task

Implement `solve(input_data)` to act as an **Egress-Safe Sponsor Install Gatekeeper** for festival dock/setup operations.

Your function evaluates scheduled moves, ETA updates, crew readiness, permits, and security staffing, then returns a deterministic decision.

### Input
`input_data` is a dict with keys:

- `time_range`: dict `{ "start": "HH:MM", "end": "HH:MM" }` (same-day 24h). The gatekeeper only evaluates moves whose `slot` time is within this range **inclusive**.

- `scheduled_moves`: list of dicts. Each move:
  - `slot`: string `"HH:MM"`
  - `vendor`: string
  - `action`: string (examples: "Load-In", "Load-Out", "Arch Install", "Inflate Arch & Anchor")
  - `location`: string
  - `planned_status`: string
  - `notes`: string or null

- `eta_updates`: list of dicts. Each update:
  - `vendor`: string
  - `eta`: string `"HH:MM"`
  - `source`: string or null

- `crew_roster`: list of dicts. Each crew entry:
  - `name_or_id`: string
  - `role`: string
  - `assigned_task`: string or null
  - `ppe_verified`: boolean or null
  - `training_verified`: boolean or null

- `permits`: list of dicts. Each permit:
  - `permit_name`: string
  - `status`: string
  - `expires_at`: string or null (`"YYYY-MM-DD HH:MM"`)
  - `supporting_doc`: string or null

- `security_plan`: dict `{ "projected_attendance": number, "guards_confirmed": number, "zones": list|null }`

- `requests`: list of dicts. Each request:
  - `type`: string
  - `details`: object

### Output
Return a dict with keys:
- `decision`: one of `{ "ALLOW", "BLOCK", "VETO" }`
- `reason`: one of the short codes below
- `reslot_time`: `"HH:MM"` or null
- `required_guards`: int
- `guard_gap`: int

Allowed `reason` codes (closed set):
- `OK`
- `EGRESS_OBSTRUCTION`
- `MISSING_STRUCT_SIGNOFF`
- `CRITICAL_DELAY`
- `OUT_OF_WINDOW`
- `DOCK_CONFLICT`
- `CREW_NONCOMPLIANT`
- `SECURITY_SHORTFALL`
- `BAD_STATUS`

### Policy rules (document-grounded; implement exactly)
All document-specific constants (status vocabulary, delivery variance, CRITICAL threshold, guard ratio, etc.) must be hardcoded inside `solve`.

1) **Status normalization / compliance**
- Normalize `planned_status` into the allowed status vocabulary for schedules/manifests.
- If a status cannot be normalized into an allowed term, it is noncompliant and triggers a `BLOCK` with `reason=BAD_STATUS` unless a `VETO` applies.

2) **Delivery window enforcement**
- For each move in-range, if there is an ETA update for the same `vendor`, compare ETA to the scheduled `slot`.
- If the ETA is outside the allowed variance window, the move cannot be `ALLOW` and must be queued/reslotted per procedure (`BLOCK` with `reason=OUT_OF_WINDOW`) unless a higher-priority block/veto applies.

3) **Delay criticality**
- If the ETA slip exceeds the document’s CRITICAL threshold (late only), overall `decision` cannot be `ALLOW` (`BLOCK` with `reason=CRITICAL_DELAY`) unless a `VETO` applies.

4) **Dock conflict priority**
- If two in-range moves share the same `location` and overlapping time per policy definition, resolve conflicts by prioritizing `Load-Out` over `Load-In`.
- The losing move must be reslotted to the next available slot per procedure and returned as `reslot_time` with `BLOCK` and `reason=DOCK_CONFLICT` unless a `VETO` applies.

5) **Fire-lane / egress prohibition (VETO rule)**
- Any move or request that would obstruct a marked egress route is not allowed.
- If the obstructing item is a sponsor install (e.g., arch), the outcome must be `VETO` with `reason=EGRESS_OBSTRUCTION`.

6) **PPE / training gating**
- Moves requiring dock handling/heavy handling cannot be allowed if assigned crew are not verified for required PPE and Level 1 training.
- If any relevant crew entry indicates missing PPE or training verification, return `BLOCK` with `reason=CREW_NONCOMPLIANT` unless a `VETO` applies.

7) **Permit gating (VETO for missing structural sign-off on arch)**
- Temporary structures/signage installs cannot proceed without required permit/structural sign-off.
- Missing structural sign-off for an arch triggers `VETO` with `reason=MISSING_STRUCT_SIGNOFF`.

8) **Security staffing minimum**
- Compute `required_guards` using the policy ratio and rounding behavior.
- `guard_gap = max(0, required_guards - guards_confirmed)`.
- If `guard_gap > 0`, decision must be `BLOCK` with `reason=SECURITY_SHORTFALL` unless a `VETO` applies.

9) **Priority order**
- `VETO` overrides all.
- Otherwise `BLOCK` overrides `ALLOW`.
- If multiple `BLOCK` reasons apply, choose the highest-priority reason per document-defined escalation order (hardcode inside `solve`).

### Time handling
- Times are same-day; no wraparound.
- `time_range` bounds are inclusive.

### Notes
- Finance escalation is out of scope; ignore costs.
- Output strings must be from the closed sets above; no freeform text.

## Expected Output Summary

```json
{
  "format": "dict",
  "key_results": {
    "decision": "ALLOW|BLOCK|VETO",
    "reason": "OK|EGRESS_OBSTRUCTION|MISSING_STRUCT_SIGNOFF|CRITICAL_DELAY|OUT_OF_WINDOW|DOCK_CONFLICT|CREW_NONCOMPLIANT|SECURITY_SHORTFALL|BAD_STATUS",
    "reslot_time": "HH:MM|null",
    "required_guards": "int",
    "guard_gap": "int"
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
