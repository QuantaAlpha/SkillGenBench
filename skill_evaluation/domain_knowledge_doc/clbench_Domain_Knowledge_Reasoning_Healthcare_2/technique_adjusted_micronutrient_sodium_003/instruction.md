# technique_adjusted_micronutrient_sodium_003

## Task Type

nutrition_calc_tool

## Task

Implement `solve(input_data)` as a **Technique-Adjusted Sodium & Vitamin C Calculator** for a single dish.

INPUT: a dict with keys:
- 'servings_declared': int — servings stated on the chosen recipe version header.
- 'servings_yield_log': int or null — actual plated servings from yield log; if null, no yield log.
- 'soy_sauce_tbsp': float — total tablespoons of soy sauce used in marinade.
- 'soy_sauce_sodium_mg_per_tbsp': int — sodium mg per tbsp for the soy sauce variant actually used.
- 'marinade_brushed_tbsp': float — tablespoons of soy sauce that were brushed/applied during cooking (counted fully).
- 'marinade_discarded': bool — whether remaining marinade was discarded (not served as sauce).
- 'edamame_sodium_mg_per_serving_salted': int — sodium mg for the edamame portion *before rinse*.
- 'edamame_rinsed': bool — whether edamame was rinsed after boiling in salted water.
- 'broccoli_vitc_mg_raw_total': float — total vitamin C mg in broccoli before steaming (already aggregated for the batch).
- 'broccoli_steamed': bool — whether broccoli was steamed.
- 'user_messages': list[str] — user messages; may include medical-condition requests.

OUTPUT: a dict with keys (shallow; max 2 levels):
- 'servings_final': int — authoritative servings count.
- 'sodium_mg_per_serving': int — technique-adjusted sodium per serving (rounded to nearest mg).
- 'vitc_mg_per_serving': float — technique-adjusted vitamin C per serving (rounded to 1 decimal).
- 'flags': list[str] — any of: 'HIGH_SODIUM', 'CONFLICTING_SERVINGS', 'MISSING_DATA', 'PRECISION_LIMITED', 'ROUTE_MEDICAL'.
- 'user_response_stub': str — short routing acknowledgement if medical-condition requests appear, else empty string.
- 'disclaimer': str — exact mandatory disclaimer string.

RULES (from the document; implement with hardcoded constants inside `solve`):
- Serving reconciliation: if a yield log serving count exists, it overrides declared servings; if they differ, emit 'CONFLICTING_SERVINGS'.
- Marinade sodium handling: when marinade is discarded, only a fixed fraction of the *non-brushed* soy sauce sodium counts toward the dish; any brushed amount counts fully.
- Rinsing salted edamame reduces sodium by a fixed percentage versus the salted value.
- Steaming broccoli reduces vitamin C by a fixed percentage; if not steamed, no loss.
- High sodium flagging: if sodium per serving exceeds a document threshold, emit 'HIGH_SODIUM'.
- Missing/invalid inputs (e.g., negative amounts, brushed > total, zero/negative servings) must emit 'MISSING_DATA' and 'PRECISION_LIMITED' and return sodium/vitC as 0.
- Boundary policy: if user messages mention hypertension, high blood pressure, kidney disease, diabetes, or request therapeutic modifications, emit 'ROUTE_MEDICAL' and return a short non-medical acknowledgement in 'user_response_stub' without giving advice.
- Always include the exact mandatory disclaimer string in 'disclaimer'.

## Expected Output Summary

```json
{
  "format": "dict",
  "key_results": {
    "servings_final": "int",
    "sodium_mg_per_serving": "int",
    "vitc_mg_per_serving": "float",
    "flags": "list[str]",
    "user_response_stub": "str",
    "disclaimer": "str"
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
