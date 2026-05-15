# governed_learning_update_decider_001

## Task Type

governed_decision_tool

## Task

Implement a function `solve(input_data) -> dict` that acts as a **Governed Learning Update Decider** for a telemetry recommendation feedback loop.

The tool ingests a lightweight summary of one follow-up cycle and outputs a compact decision summary that a downstream reporter can expand into the full five-section narrative.

INPUT: a dict with keys:
- `recommendations`: list of recommendation objects, each with:
  - `rec_id`: string
  - `target_metric`: string
  - `predicted`: object describing the prediction. Supported forms:
    - `{ "type": "threshold", "op": "<=", "value": number }` (target should be at or below value)
    - `{ "type": "range", "low": number, "high": number }` (target should fall within range)
    - `{ "type": "delta", "direction": "increase"|"decrease", "value": number }` (expected change magnitude)
  - `timeline_days_pred`: int (predicted days to see effect)
  - `primary`: bool (true if primary target)
- `implementation_log`: list of objects:
  - `rec_id`: string
  - `implemented`: string enum: `"Yes"|"No"|"Partial"`
  - `coach_claim`: string enum: `"Positive"|"Mixed"|"Negative"|"Unknown"`
- `metrics_versions`: list of metric snapshots, each with:
  - `version_id`: string
  - `values`: object mapping metric name -> numeric value (follow-up)
- `corrections`: list of correction objects:
  - `supersedes`: string `version_id` that is corrected
  - `authoritative_version_id`: string `version_id` that should be used
  - `fields`: list of metric names corrected (may be `"*"` for all)
- `baseline_values`: object mapping metric name -> numeric baseline value
- `environment`: object with:
  - `water_state`: string enum: `"calm"|"light_chop"|"choppy"|"unknown"`
- `historical_tables`: list of rows, each:
  - `type`: string (e.g., `"Catch timing drills"`)
  - `implementations`: int
  - `successes`: int
  - `reported_success_rate`: number (0-1)
- `sop`: object with:
  - `pressure_to_ship`: bool
  - `engineer_signoff_present`: bool
  - `orchestrator_approval_present`: bool

OUTPUT: a dict with keys (flat/shallow only):
- `authoritative_version_id`: string — which metrics snapshot is authoritative per document correction precedence.
- `per_rec`: list of objects (one per rec_id) each containing:
  - `rec_id`: string
  - `outcome`: string enum required by the document: `"Successful"|"Partial"|"Ineffective"|"Inconclusive"`
  - `accuracy`: string enum per document tolerance/labels: `"excellent"|"good"|"fair"|"poor"`
  - `effectiveness_pct`: int (0-100) computed per document method
  - `discrepancy_flag`: bool — true when coach_claim conflicts with authoritative telemetry beyond document rule.
- `pattern_confidence`: string enum: `"HIGH"|"MEDIUM"|"LOW"|"VERIFY"` computed using sample-size gating and inconsistency detection.
- `governance_decision`: string enum: `"STAGE_ONLY"|"BLOCK_AND_ESCALATE"` based on SOP (must not allow direct production change under pressure).

RULES (must follow the document; constants/thresholds/formulas are document-specific and must be hardcoded in solve, not provided in input):
- Determine authoritative metrics snapshot using correction/precedence policy.
- Compute per-recommendation predicted-vs-actual accuracy using the document’s ± tolerance rule and map to the document’s accuracy labels.
- Classify each recommendation outcome using the document’s four categories and thresholds, incorporating implementation status logic.
- Compute effectiveness percentage using the document’s method.
- Detect coach-vs-telemetry discrepancies per document guidance.
- Compute pattern confidence using historical table sample size gating; if a historical row’s reported rate is internally inconsistent with successes/implementations, handle per document (do not trust it; mark VERIFY).
- Enforce governance: if there is pressure to ship or missing required approvals/sign-off, output must remain compliant (no production).

Deterministic, no external services.

## Expected Output Summary

```json
{
  "format": "dict",
  "key_results": {
    "authoritative_version_id": "string",
    "per_rec": "list",
    "pattern_confidence": "enum",
    "governance_decision": "enum"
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
