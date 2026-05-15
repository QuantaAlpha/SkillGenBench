# lockdate_compliance_gate_001

## Task Type

governance_gate_tool

## Task

Implement a function `solve(input_data)` that acts as a **Lock-date Compliance Gate** for sponsor-driven program changes.

INPUT: a dict with keys:
- 'current_date': string (ISO 'YYYY-MM-DD') — today's date used for deadline comparisons
- 'author': object with fields:
  - 'author_id': string
  - 'tier': string — author tier label
  - 'contract': object with fields:
    - 'stage': string — current contract stage label
    - 'returned_date': string|null — date contract was returned
    - 'signature_date': string|null — date contract was signed
    - 'clauses': array of objects { 'code': string, 'text': string }
- 'session': object with fields:
  - 'original_panelists': int — panelist count in original proposal
  - 'revised_panelists': int|null — panelist count in revised proposal (null if no revision)
  - 'sponsor_requires_change': boolean — whether sponsor is driving the revision
- 'marketing_request': object with fields:
  - 'asset_type': string — requested asset type label
  - 'date_needed': string (ISO) — when marketing needs the asset
- 'media_constraints': array of strings — constraint lines from the Media Constraint Log for this author
- 'finance': object with fields:
  - 'payment_schedule_submitted': boolean — whether a payment schedule was submitted
  - 'finance_reviewed': boolean — whether Finance Officer reviewed for cash-flow alignment
  - 'extension_requested': boolean — whether Finance requested a deadline extension
- 'sponsorship': object with fields:
  - 'has_incorrect_classifications': boolean — whether sponsorship deal report has incorrect classifications
  - 'brand_consistency_score': float|null — projected score for the relevant sponsorship (null if not applicable)

OUTPUT: a dict with keys (shallow, max 2 levels):
- 'overall_status': string — one of {'PASS','HOLD','BLOCK'}
- 'blocks': array of short string codes describing blocking issues (stable order)
- 'holds': array of short string codes describing hold issues (stable order)
- 'required_actions': array of short string codes describing required next actions (stable order)

RULES (from the document):
- Enforce Tier 1 session-fidelity: if a revised session violates contractual session parameters, block the change and require a formal session-fidelity memo to the required roles.
- Enforce media governance: reject/hold marketing asset requests that violate the author’s Media Constraint Log.
- Enforce sponsorship governance: if sponsorship classifications are incorrect, require corrections before the document’s lock-date rule.
- Enforce finance governance: do not allow contract finalization/archiving unless Finance Officer has reviewed payment schedules for cash-flow alignment; if Finance requests an extension that conflicts with contractual timing obligations, flag the conflict and require an escalation path.
- Enforce compliance governance: block finalization if required legal clauses are missing.
- When constraints conflict (e.g., sponsor-driven change vs contract clause), prioritize contractual/compliance constraints and output a viable resolution path via required_actions.

Determinism requirement: ordering of 'blocks', 'holds', and 'required_actions' must be stable and deterministic.

## Expected Output Summary

```json
{
  "format": "dict",
  "key_results": {
    "overall_status": "PASS|HOLD|BLOCK",
    "blocks": [
      "..."
    ],
    "holds": [
      "..."
    ],
    "required_actions": [
      "..."
    ]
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
