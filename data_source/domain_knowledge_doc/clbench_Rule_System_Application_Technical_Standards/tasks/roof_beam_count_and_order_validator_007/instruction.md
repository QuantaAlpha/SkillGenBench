# roof_beam_count_and_order_validator_007

## Task Type

validation_tool

## Task

Implement `solve(input_data)` that acts as a **Model-Aware Roof Beam Count Validator** for CLOUDLAB grow tent kits.

INPUT: a dict with keys:
- 'model': str — the kit model code (e.g., a CBA-series or CBD-series model code).
- 'observed_inventory': dict — counts the user has on hand for roof beams, with possible keys 'E', 'F', 'G' (ints; missing keys mean 0).
- 'install_sequence': list[str] — the order the user plans to install roof support beams, using letters like 'E','F','G'.

OUTPUT: a dict with keys:
- 'expected_inventory': dict — the expected per-model roof beam counts for the model (only keys relevant to that model).
- 'inventory_ok': bool — whether observed counts match expected counts exactly for all relevant beam letters.
- 'sequence_ok': bool — whether the planned installation order matches the manual’s required order for that model family.
- 'issues': list[dict] — each issue has:
  - 'type': str in {'unknown_model','count_mismatch','missing_beam','extra_beam','sequence_error','d_series_note'}
  - 'beam': str or null — which beam letter the issue refers to when applicable
  - 'message': str — concise human-readable warning
  - 'refs': list[str] — page references from the manual relevant to the rule being enforced

RULES (from the document):
- Use the per-model frame pole inventory tables to determine the correct counts of roof beams by letter for the given model.
- Enforce the roof beam installation order for non-D models and for D-series models as specified in the setup procedure.
- For D-series models, apply the special note about the E roof bar count difference between specific D models.
- If the model is not recognized, return an 'unknown_model' issue and set both ok flags to false.
- Treat missing keys in 'observed_inventory' as 0; treat any provided beam letter not relevant to the model as an extra-beam issue.

(Do not require any document constants in the input; all model mappings and rules must be hardcoded inside the solution.)

## Expected Output Summary

```json
{
  "format": "dict",
  "key_results": {
    "expected_inventory": "dict",
    "inventory_ok": "bool",
    "sequence_ok": "bool",
    "issues": "list"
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
