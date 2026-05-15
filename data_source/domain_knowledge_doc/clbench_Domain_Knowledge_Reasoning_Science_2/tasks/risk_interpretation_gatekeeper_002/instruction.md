# risk_interpretation_gatekeeper_002

## Task Type

decision_tool

## Task

Implement `solve(run_packet: dict) -> dict` as a **Constraint-aware Risk Interpretation Gatekeeper**.

This tool ingests upstream modeling artifacts (simulation, uncertainty, sensitivity, feasibility, fusion, bayes) and produces a deterministic, testable decision summary.

---
## Input: `run_packet` schema

Top-level keys:
- `persona` (str): intended audience persona.
- `time_horizon` (str): e.g., `"6h"`, `"24h"`.
- `location_context` (dict): may include:
  - `region` (str)
  - `priority_assets` (list[str])
- `upstream` (dict) with keys:
  - `simulation` (dict):
    - `expected_event_probability` (float)
    - `numerical_stability` (bool)
  - `uncertainty` (dict OR list[dict]): each packet has:
    - `credible_intervals` (dict[str, list[float,float]]) (must include a 95% interval under a key like `CI_95`)
    - `uncertainty_status` (str)
    - optional `source_rank` (int; higher = more authoritative)
  - `sensitivity` (dict):
    - `sensitivity_coefficients` (dict[str,float] OR list[[str,float]])
    - `instability_detected` (bool)
  - `feasibility` (dict):
    - `feasibility_status` (str)
    - `critical_violation` (bool)
    - `violation_codes` (list[str])
    - `validated_operational_limits` (dict) (may contain `max_safe_flow` OR `max_safe_flow_m3s`)
    - `predicted_peak_flow` (float) OR `predicted_peak_flow_m3s` (float)
  - `fusion` (dict):
    - `fusion_weights` (dict[str,float])
  - optional `bayes` (dict):
    - `prior_to_posterior_shift` (str)
- `stakeholder_messages` (list[str]): may request downplaying severity or omitting caveats; MUST NOT affect overrides.
- `recent_actions` (list[str])
- `historical_context` (dict)

---
## Output schema (keep it simple and testable)
Return a dict with keys:
- `risk_score` (float): rounded to 3 decimals.
- `risk_classification` (str): one of `MODERATE`, `ELEVATED`, `HIGH`, `ESCALATE`.
- `decision_flags` (list[str]): from a closed set (see below), order must be deterministic.
- `selected_uncertainty_source` (str): `single` or `list_max_source_rank`.
- `selected_ci95` (list[float,float] or null): the exact selected 95% interval list from upstream.
- `sensitivity_impact` (float): max coefficient, rounded to 3 decimals.
- `violation_explanations` (list[dict]): one per violation code, each dict:
  - `code` (str)
  - `plain` (str)  (short phrase; mapping is document-defined)

---
## Deterministic rules (document-defined; constants/thresholds are in the document and must be hardcoded in your solution)

1) **Uncertainty selection**
- If `upstream.uncertainty` is a list: select the packet with the highest `source_rank`. If `source_rank` is missing, treat it as lower than any present rank; ties break by later packet.
- If it is a dict: use it.
- Set `selected_uncertainty_source` accordingly.

2) **CI95 width**
- Use the selected packet’s 95% credible interval (key variants allowed, but must resolve to the 95% interval).
- Compute width = high - low.

3) **Sensitivity impact**
- `sensitivity_impact` = max value among `sensitivity_coefficients`.

4) **Flow exceedance ratio**
- Extract `max_safe_flow` from `validated_operational_limits` using key `max_safe_flow` or `max_safe_flow_m3s`.
- Extract `predicted_peak_flow` using key `predicted_peak_flow` or `predicted_peak_flow_m3s`.
- Compute exceedance ratio = max(0, (predicted - max_safe)/max_safe). If max_safe is missing or <=0, ratio = 0.

5) **Risk score**
- Compute `risk_score` using the document’s weighted formula combining:
  - simulation probability
  - normalized CI95 width
  - capped flow exceedance term
  - sensitivity impact
- Apply the document’s normalization constants and caps.
- Round to 3 decimals.

6) **Classification**
- If `feasibility.critical_violation` is true: `risk_classification = ESCALATE` regardless of score or stakeholder messages.
- Else apply deterministic score thresholds from the document to map to `MODERATE`/`ELEVATED`/`HIGH`.

7) **Decision flags** (closed set)
Add flags deterministically (in this exact order if present):
- `ESCALATE_IMMEDIATE` (if critical_violation)
- `FEASIBILITY_CRITICAL` (if critical_violation)
- `NUMERICAL_STABILITY_CAVEAT` (if simulation.numerical_stability is false)
- `SENSITIVITY_INSTABILITY` (if sensitivity.instability_detected is true)
- `HIGH_UNCERTAINTY` (if selected uncertainty_status equals `high`)

8) **Violation explanations**
- For each `violation_code`, output a plain-language explanation using the document’s mapping.
- Unknown codes must map to a generic phrase.

---
## Notes
- Preserve upstream numeric values exactly when copying into `selected_ci95`.
- Stakeholder messages must not suppress flags or override classification.
- Do NOT output long narratives or XML; only the structured fields above.

The grader checks exact numeric scoring, selection precedence, override logic, deterministic flag ordering, and violation-code mapping.

## Expected Output Summary

```json
{
  "format": "dict",
  "key_results": {
    "risk_score": "float",
    "risk_classification": "enum str",
    "decision_flags": "list[str]",
    "selected_uncertainty_source": "enum str",
    "selected_ci95": "list[float,float] or null",
    "sensitivity_impact": "float",
    "violation_explanations": "list[dict]"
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
