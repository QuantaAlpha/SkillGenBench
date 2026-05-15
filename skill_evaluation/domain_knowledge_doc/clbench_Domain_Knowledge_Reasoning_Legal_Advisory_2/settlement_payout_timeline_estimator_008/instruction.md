# settlement_payout_timeline_estimator_008

## Task Type

doc_logic_timeline_estimator

## Task

Implement `solve(input_data)` as a **Settlement Payout Timeline Estimator for Class Members** based on the provided court-opinion excerpt.

The estimator determines whether a class member’s cash payment can be distributed yet, and if so, estimates an earliest/latest payment window. It must also separately identify the attorney-fee “quick-pay” track (which can occur while appeals are pending) versus the class-member “bulk distribution” track (which is gated by certain appeals).

### Input (dict)
Required keys:
- `as_of_date` (string, `YYYY-MM-DD`): date the user is asking about.
- `appeals` (list[dict]): each appeal has:
  - `name` (string)
  - `scope` (string enum): one of `['class_or_settlement', 'fees_only', 'other']`
  - `status` (string enum): one of `['pending', 'resolved']`
  - `resolved_date` (string `YYYY-MM-DD` or null): required if `status=='resolved'`
- `member` (dict):
  - `claim_submitted` (bool)
  - `claim_approved` (bool)
  - `address_valid` (bool)
- `options` (dict):
  - `assume_appeal_resolution_date` (string `YYYY-MM-DD` or null): if bulk-gating appeals are still pending, this optional hypothetical date may be used to produce a hypothetical payment window.

### Output (dict)
Return a dict with **only** these keys:
- `phase` (string enum): one of
  - `BULK_WAIT_APPEALS` (bulk distribution blocked by qualifying appeals)
  - `BULK_READY` (qualifying appeals cleared; bulk distribution can proceed)
  - `MEMBER_BLOCKED` (appeals may be cleared or not, but member-level issues prevent payment)
- `earliest_date` (string `YYYY-MM-DD` or null)
- `latest_date` (string `YYYY-MM-DD` or null)
- `reason_codes` (list[string enum]) using only codes from this closed set:
  - `R_BULK_GATED_BY_APPEALS`
  - `R_PENDING_GATING_APPEAL`
  - `R_USE_ASSUMED_RESOLUTION`
  - `R_MEMBER_NO_CLAIM`
  - `R_MEMBER_NOT_APPROVED`
  - `R_MEMBER_BAD_ADDRESS`
  - `R_APPEALS_CLEARED`
  - `R_QUICKPAY_DIFFERS`

### Document-grounded rules to implement
You must hardcode (inside `solve`) the document-specific milestone dates and timing constants referenced by the excerpt (do not request them from input).

1) **Which appeals gate bulk distribution**: only appeals with `scope=='class_or_settlement'` are bulk-gating.
2) **Bulk distribution gating**: bulk payments to class members may occur only after all bulk-gating appeals are resolved (effective on or before `as_of_date`).
3) **Quick-pay distinction**: attorney fees may be paid on an expedited schedule shortly after district-court approval even while appeals are pending; the estimator must always include `R_QUICKPAY_DIFFERS` whenever it returns `BULK_READY` (to explain why lawyers may be paid earlier than class members).
4) **Member-level blockers**: regardless of appeal status, if any of these are false, the member is blocked:
   - `claim_submitted`
   - `claim_approved`
   - `address_valid`
   If blocked, return `phase='MEMBER_BLOCKED'` and null dates.
5) **Estimating the payment window**:
   - If bulk-gating appeals are unresolved as of `as_of_date`:
     - If `options.assume_appeal_resolution_date` is provided, compute earliest/latest by adding the document/tool’s hardcoded admin-processing offsets to that assumed date, and include `R_USE_ASSUMED_RESOLUTION`.
     - Otherwise return null dates.
   - If all bulk-gating appeals are resolved as of `as_of_date`, compute earliest/latest by adding the hardcoded admin-processing offsets to the latest resolved date among bulk-gating appeals.
   - If there are **no** bulk-gating appeals listed at all, treat the trigger date as the document’s hardcoded district-court final approval date.

### Determinism requirements
- Use calendar-day arithmetic (no business-day logic).
- Dates must be ISO strings.
- `reason_codes` must be in a stable order: list member-blocker codes first (in the order shown above), then appeal-related codes, then `R_APPEALS_CLEARED` (if applicable), then `R_QUICKPAY_DIFFERS` (if applicable).

This task is graded strictly on the structured outputs (enums + dates), not on freeform narrative.

## Runtime Interface

- Documentation context directory: /workspace/docs
- Skill assets directory: /workspace/skill
- Final submission file: /workspace/agent_output.py
- The submission must define solve(input_data).
- Tests will call solve(input_data) directly for each bundled test case.
- Tests run from /workspace/tests/test.sh with TEST_ROOT_DIR=/workspace.
