# venue_uncertainty_clarifier_007

## Task Type

decision_assistant

## Task

Implement `solve(input_data)` as a **Venue/Jurisdiction Gatekeeper** for a divorce-workflow orchestrator.

The function must decide whether it is safe to proceed with **venue-dependent** workflow steps (e.g., drafting a court caption, giving filing/service steps) or whether the system must **block** those steps and ask a **minimal set of clarifying question IDs**.

This task is document-dependent: the orchestrator must follow the document’s reliability/workflow principles (intent/stage gating, multi-step prerequisites, conservative failure handling). However, to make evaluation objective, you must output **only codes/IDs** from closed sets (no long free-form questions).

### Input schema (dict)
- `user_statement` (str): free-form text.
- `intake_fields` (dict): may include
  - `user_state` (str|None), `user_county` (str|None), `user_city` (str|None)
  - `spouse_state` (str|None), `spouse_county` (str|None), `spouse_city` (str|None)
  - `user_residency_months` (int|None)
  - `last_move_date` (str ISO `YYYY-MM-DD`|None)
  - `prior_filing` (bool|None)
  - `prior_filing_location` (str|None)
- `artifacts` (list[dict]): each has `type` (str) and `text` (str)
- `requested_actions` (list[str]): action codes requested by downstream agents

### Output schema (dict)
Return a dict with ONLY these keys:
- `decision` (str enum): `PROCEED` | `BLOCK`
- `safe_actions` (list[str]): subset of requested_actions allowed now
- `blocked_actions` (list[str]): subset of requested_actions that must wait
- `question_ids` (list[str]): ordered, minimal set from the closed set below
- `conflict_codes` (list[str]): from the closed set below

### Closed sets
**Question IDs** (output only these IDs):
- `Q_USER_LOCATION` (confirm user city/county/state + move date)
- `Q_USER_RESIDENCY` (confirm months in current state/county)
- `Q_SPOUSE_LOCATION` (confirm spouse city/county/state + move date)
- `Q_INTENDED_FILING_VENUE` (which state/county they plan to file in)
- `Q_PRIOR_FILING_DETAILS` (whether anything filed; where; case/confirmation)

**Conflict codes** (output only these codes):
- `C_NO_STATE`
- `C_MULTI_STATE`
- `C_NO_COUNTY`
- `C_MULTI_COUNTY`
- `C_SHORT_RESIDENCY`
- `C_RECENT_MOVE_DATE_PRESENT`
- `C_PRIOR_FILING`

### Required behavior (document-driven, but implemented as hardcoded policy inside solve)
1. **Classify actions** into venue-dependent vs venue-agnostic.
   - Venue-dependent must include at least: `draft_caption`, `suggest_filing_steps`, `service_guidance`.
   - Venue-agnostic must include at least: `document_gathering`, `financial_disclosure_guidance`, `mediation_intake`, `parenting_plan_intake`.
2. **Extract location cues** from structured fields AND from unstructured text in `user_statement` and `artifacts[*].text`.
   - You may implement a small deterministic extractor (regex/keyword mapping) sufficient for the provided tests.
3. **Detect conflicts** using the closed-set conflict codes.
4. **Decision rule** (conservative gating):
   - If any venue-dependent action is requested AND any *blocking* conflict exists, return `decision=BLOCK`.
   - Otherwise return `decision=PROCEED`.
   - Blocking conflicts must include: `C_NO_STATE`, `C_MULTI_STATE`, `C_MULTI_COUNTY`, `C_PRIOR_FILING`.
   - Non-blocking conflicts may include: `C_NO_COUNTY`, `C_SHORT_RESIDENCY`, `C_RECENT_MOVE_DATE_PRESENT` (but you may still ask questions if blocked for other reasons).
5. **Minimal questions**:
   - If blocked, output the minimal ordered set of `question_ids` needed to resolve the blocking conflicts present.
   - Do not output question text.
   - Deduplicate while preserving order.

### Notes
- Do not guess a venue/county when evidence conflicts.
- Keep outputs strictly within the enums/IDs above.
- Hardcode any thresholds (e.g., what counts as short residency) inside `solve()`.

## Expected Output Summary

```json
{
  "format": "dict",
  "key_results": {
    "decision": "str",
    "safe_actions": "list[str]",
    "blocked_actions": "list[str]",
    "question_ids": "list[str]",
    "conflict_codes": "list[str]"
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
