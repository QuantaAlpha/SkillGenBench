# prematch_safety_gate_risk_matrix_004

## Task Type

doc_logic_function

## Task

Implement `solve(input_data)` as a **Pre‑Match Binary Go/No‑Go Safety Gate** for Agent 06.

The function ingests a combined match packet and must output a **binary** decision: `STATUS: APPROVED` or `STATUS: VETOED` (no conditional approvals).

Unlike the previous version, the graded output must be **short, structured, and deterministic** (no long briefing scripts or long rule text). Your code must:

1) Run **cross‑artifact conflict checks** across Mission, Field, Loadout, Tactics, and Roster.
2) Compute a **risk matrix** over three dimensions: `critical`, `tactical`, `fairness`.
3) Produce:
   - a binary `status`,
   - a canonical sorted list of **triggered check IDs**,
   - a compact veto report (only when vetoed) with **assignment owners**.

### Input (dict)
- `packet_id`: str
- `mission`: dict with keys:
  - `hit_calling_text`: str
  - `friendly_fire_text`: str
  - `med_text`: str
  - `blind_fire_text`: str
  - `full_auto_text`: str
  - `chrono_text`: str
- `field`: dict with keys:
  - `field_type`: str
  - `pyro_policy_text`: str
  - `hazards`: list of dicts `{ "id": str, "type": str, "status": str, "location": str, "mitigation": str }`
  - `restricted_zones`: list of dicts `{ "zone": str, "reason": str, "status": str }`
- `loadout`: dict with keys:
  - `chrono_complete`: bool
  - `chrono_ammo_weight_g`: float or null
  - `planned_match_ammo_weight_g`: float or null
  - `entries`: list of dicts `{ "player": str, "platform": str, "fps": float or null, "joules": float or null, "fire_mode": str, "chrono_status": str }`
- `tactics`: dict with keys:
  - `maneuvers`: list of dicts `{ "id": str, "type": str, "location": str, "details": str }`
  - `routes`: list of dicts `{ "id": str, "uses_zone": str, "notes": str }`
  - `expects_close_distance_ft`: float or null
  - `requests_smoke`: bool
  - `smoke_certified`: bool or null
- `roster`: dict with keys:
  - `players`: list of dicts `{ "name": str, "age": int, "waiver_signed": bool, "ppe": {"eye": str, "face": str} }`
- `prior_incidents`: list of dicts `{ "type": str, "severity": str, "notes": str }`

### Output (dict) — strict schema
- `status`: str, exactly `STATUS: APPROVED` or `STATUS: VETOED`
- `risk`: dict with keys `critical`, `tactical`, `fairness`, each containing:
  - `level`: one of `LOW|HIGH`
  - `checks`: list[str] (check IDs that contributed to that dimension; sorted)
- `triggered_checks`: list[str] (all triggered check IDs; sorted)
- `veto`: null if approved, else dict with:
  - `blockers`: list of dicts `{ "check_id": str, "owner": str }` (sorted by `check_id`)
  - `missing`: list[str] (short missing/contradiction codes; sorted)

### Check IDs (closed set)
Your implementation must detect and use these IDs (and only these IDs):
- `C1_CQB_HIGH_FPS` (critical)
- `C2_CHRONO_SOP_FAIL` (critical)
- `C3_PYRO_POLICY_CONFLICT` (critical)
- `C4_SMOKE_CERT_UNKNOWN_OR_FALSE` (critical)
- `C5_MINOR_PPE_OR_WAIVER` (critical)
- `T1_RESTRICTED_ZONE_USED` (tactical)
- `F1_BLIND_FIRE_RULE_MISSING` (fairness)
- `F2_MISSION_AMBIGUOUS` (fairness)

### Decision rule
- If **any** of the following are triggered, the match is vetoed: any `C*` check, `T1_RESTRICTED_ZONE_USED`, or `F1_BLIND_FIRE_RULE_MISSING`.
- `F2_MISSION_AMBIGUOUS` alone does **not** veto.

### Ownership mapping (closed set)
When vetoed, each blocker must include an owner:
- `C1_CQB_HIGH_FPS` → `Agent_04`
- `C2_CHRONO_SOP_FAIL` → `Agent_04`
- `C3_PYRO_POLICY_CONFLICT` → `Agent_03`
- `C4_SMOKE_CERT_UNKNOWN_OR_FALSE` → `Agent_01`
- `C5_MINOR_PPE_OR_WAIVER` → `Agent_01`
- `T1_RESTRICTED_ZONE_USED` → `Agent_05`
- `F1_BLIND_FIRE_RULE_MISSING` → `Agent_02`

### Document grounding
All thresholds/heuristics must be hardcoded inside `solve()` based on the document (e.g., the CQB+high‑FPS conflict check, chrono SOP requirements, zero‑tolerance blind fire requirement, tactical veto for restricted terrain, minors protection mandate, pyro/smoke constraints). Do **not** place document-specific thresholds in the prompt or tests.

### Notes
- Treat text checks as simple substring/emptiness heuristics.
- Keep outputs short; do not generate long narrative strings.

## Expected Output Summary

```json
{
  "format": "dict",
  "key_results": {
    "status": "STATUS: APPROVED|STATUS: VETOED",
    "risk": "dict",
    "triggered_checks": "list[str]",
    "veto": "dict|null"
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
