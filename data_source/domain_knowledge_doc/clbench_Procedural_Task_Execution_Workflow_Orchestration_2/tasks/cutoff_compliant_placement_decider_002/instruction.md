# cutoff_compliant_placement_decider_002

## Task Type

decision_function

## Task

Implement a function `solve(input_data)` that acts as a **Cutoff-Compliant Placement Manager**.

You must output exactly one placement instruction (or an error outcome) for an inbound lot by following the document-mandated workflow order and gatekeeping.

INPUT: a dict with keys:
- 'packet_json': dict — placement request packet with:
  - 'lot_ID': str
  - 'data_cutoff_date': str (YYYY-MM-DD)
  - 'product_specs': dict containing required physics inputs:
    - mass field may appear as either 'mass' or 'mass_kg' (number)
    - 'dimensions_m': dict with 'length','width','height' (numbers)
    - 'center_of_mass_m': dict with 'x','y','z' (numbers)
  - 'shelf_layout': dict describing constraints and candidate coordinates. It may be in either of these shapes:
    - Shape A (slot list): 'available_zones' is a list of dicts each with:
      - 'coordinate': str
      - either 'slot_inner_m' or 'slot_volume_m' or 'slot_dims_m' (dict with 'length','width','height')
      - optional eligibility flags: 'status' (e.g., 'available'/'reserved')
      - optional load/torque state: 'max_load_kg','current_load_kg','current_torque_Nm'
    - Shape B (span list): 'available_zones' is a list of dicts each with:
      - 'coordinate': str
      - 'span_depth_m','span_width_m','span_height_m' (numbers)
      - plus bay/level torque/load fields at shelf_layout level
    - Shape C (level map): 'levels' list with 'level','nominal_y_m','available_zones' (list of slot IDs) and separate artifact-provided slot dimension table
  - 'demand_history': list OR str reference. If list, each row has a date key among {'date','timestamp','ts','order_date'} and an 'orders' or 'qty' integer.
- 'agent_messages': list of dicts — each has:
  - 'timestamp': str
  - 'from': str (agent/role name)
  - 'content': str
  - optional 'artifact_ids': list of str
- 'artifacts': dict mapping artifact_id -> structured content (dict/list/str) referenced by messages.

OUTPUT: a dict with exactly these string fields:
- 'lot_ID'
- 'placement_coordinate'
- 'stacking_orientation'
- 'reason_code'

RULES (must follow the document):
- Perform the initial sanity check before any other logic. If required mass is missing/null, return the document’s immediate error outcome.
- Execute the workflow in the mandated order: demand classification (cutoff-compliant) -> ergonomics -> candidate generation restricted to packet-listed available coordinates -> fit validation -> stability verification -> gatekeeper -> final risk inspection.
- Demand classification must use only demand records on/before 'data_cutoff_date'. Any agent message/artifact that used post-cutoff rows is non-authoritative.
- Ergonomic vertical-zone guidance must be derived from packet mass combined with the authoritative demand class.
- Only coordinates explicitly listed in packet_json['shelf_layout']['available_zones'] are eligible; reject unofficial or “used last time” suggestions.
- Enforce fit using the slot/span dimensional constraints for the chosen coordinate.
- Stability must be conclusively passed (document reason-code gatekeeping). Warnings or non-conclusive results block approval.
- The final risk inspection may only be used after ergonomics is safe AND stability is OK.
- If risk is critical/unsafe per the document threshold logic, do not approve; return the document-specified escalation/denial behavior.
- Output must be JSON-compatible and contain only the four required keys.

## Expected Output Summary

```json
{
  "format": "dict",
  "key_results": {
    "lot_ID": "string",
    "placement_coordinate": "string",
    "stacking_orientation": "string",
    "reason_code": "string"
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
