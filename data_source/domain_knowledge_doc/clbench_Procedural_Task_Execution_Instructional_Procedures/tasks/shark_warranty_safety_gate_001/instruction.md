# shark_warranty_safety_gate_001

## Task Type

function_based_compliance_classifier

## Task

Implement a function `solve(input_data)` that acts as a **Warranty & Safety Gate** for a cordless Shark vacuum job.

INPUT: a dict with keys:
- `model_code`: string — the vacuum model identifier (e.g., a specific IZ model).
- `region`: string — where the product is purchased/used/operated.
- `job_sites`: array of dicts, each with:
  - `conditions`: array of strings — hazard tags describing the site (e.g., wet/damp, poorly lit, outdoor, enclosed fumes).
  - `debris_profile`: array of strings — debris tags describing what the user plans to pick up (e.g., liquids, sharp objects, large objects, large quantities of dust, smoking/burning, flammable/combustible, toxic).
  - `requested_actions`: array of strings — intended actions (e.g., use non-brand filters/accessories, use as power-tool dust collection, modify/repair, wash non-washable parts, cut brushroll material other than hair/fibers/string).
- `equipment`: dict with keys:
  - `charger_model`: string
  - `battery_pack`: string
  - `filters_brand`: string
  - `accessories_brand`: string
  - `repair_plan`: string — who will repair if needed.
- `environment`: dict with keys:
  - `operate_temp_c`: number
  - `store_temp_c`: number
  - `charge_temp_c`: number
- `maintenance_history`: dict with keys:
  - `premotor_last_clean_days`: integer
  - `hepa_last_clean_days`: integer

OUTPUT: a dict with keys (max 2 nesting levels):
- `warranty_status`: string enum in {`eligible_if_follow_plan`, `at_risk`, `not_eligible`}.
- `issues`: array of short string codes (each <= 30 chars) describing blocking or risk issues.
- `allowed_chargers`: array of strings — the only charger model identifiers allowed by the document.
- `required_battery_pack`: string — the only battery pack allowed for the given `model_code`.
- `temp_flags`: dict with boolean keys `op_ok`, `store_ok`, `charge_ok`.

RULES (from the reference document; do not invent new ones):
- Warranty eligibility is limited by region, commercial/tampering, misuse categories (prohibited pickups/areas), unauthorized parts/chargers/batteries, and unauthorized repair.
- Safety rules prohibit using the vacuum in certain areas and prohibit picking up certain materials; using it as a power-tool dust collection attachment is prohibited.
- Only specific charger model identifiers are allowed.
- Battery pack compatibility is model-specific.
- Temperature constraints exist for operating/storage/charging; violating them is an issue.
- Maintenance requirements include minimum cleaning frequencies for pre-motor and post-motor filters; being overdue is a warranty-risk issue (not necessarily an immediate void).

Classification logic requirement:
- If any rule that explicitly voids coverage or disallows use is triggered, set `warranty_status` to `not_eligible`.
- Else if only maintenance-overdue and/or temperature-out-of-range issues are present (with no explicit void), set `warranty_status` to `at_risk`.
- Else set `warranty_status` to `eligible_if_follow_plan`.

Note: The question intentionally does not list the document’s exact constants (charger IDs, temperature limits, model→battery mapping, maintenance intervals, fee amounts, etc.). Those must be hardcoded inside `solve()` based on the document.

## Expected Output Summary

```json
{
  "format": "dict",
  "key_results": {
    "warranty_status": "eligible_if_follow_plan|at_risk|not_eligible",
    "issues": "array[string]",
    "allowed_chargers": "array[string]",
    "required_battery_pack": "string",
    "temp_flags": "dict(op_ok,store_ok,charge_ok)"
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
