# proactive_delay_notice_scheduler_002

## Task Type

scheduler_compliance_tool

## Task

Implement `solve(input_data)` that acts as a **Proactive Delay Notice Scheduler (Compliance-Structured)**.

This tool consumes kitchen delay alerts and outputs **structured compliance decisions** (no long freeform guest messages). The goal is to deterministically apply the document’s rules about: precise timing language, severity tiers, compensation tiers, escalation triggers, follow-up scheduling, service-request handling, and menu-question redirection.

### Input (dict)
- `now`: ISO timestamp string `YYYY-MM-DDTHH:MM:SS`
- `alerts`: list of dicts, each with:
  - `table_id`: string
  - `ticket_id`: string
  - `original_quote_time`: ISO timestamp string
  - `updated_ready_time`: ISO timestamp string (latest kitchen-confirmed)
  - `reason`: string (plain-language)
  - `sentiment`: one of `{happy, neutral, impatient, frustrated, angry}`
  - `inquiry_count_recent`: int
  - `service_requests`: list of strings
  - `menu_questions`: list of strings
  - `quality_or_safety_flags`: list of strings
  - `proactive_required`: bool

### Core computations
1. **Delay minutes** = max(0, round((updated_ready_time - original_quote_time) in minutes)).
2. **Deduplication / consolidation**: if multiple alerts share the same `(table_id, ticket_id)`, keep only the one with the **latest** `updated_ready_time`. (All other fields come from that kept alert.)
3. **Send decision**:
   - If `proactive_required` is `true`, send a notice only if `delay_minutes > 0`.
   - If `proactive_required` is `false`, send a notice only if `inquiry_count_recent > 0`.
4. **Severity tier**: classify delay into one of `{MILD, MODERATE, MAJOR, SEVERE}` using the document’s thresholds.
5. **Escalation**: set `escalation_required` if any document trigger applies (e.g., anger, repeated inquiries, severe delay, any quality/safety flags). Output `escalate_to` as a short code from `{MANAGER, SERVER, NONE}` per document.
6. **Compensation**: choose `comp_code` from a closed set `{NONE, BREAD_WATER, DRINK_APP, DESSERT}` based on the document’s tier system and prohibitions.
7. **Follow-up scheduling**: output `follow_up_required` and `follow_up_in_min` (integer minutes from `now`) per the document’s follow-up rules.
8. **Timing language compliance**: output `timing_phrase_code` from `{BY_TIMESTAMP, IN_MINUTES}`. Use `BY_TIMESTAMP` when an updated ready timestamp is provided (always in this task). Never output vague timing.
9. **Service requests**: output `staff_actions` as a list of short codes (one per request) in the form `BRING_<ITEM>` for known simple items `{water, napkins, condiments}`; otherwise `ACK_AND_ROUTE`.
10. **Menu questions**: do not answer them. If any exist, set `menu_redirect` to `ROUTE_TO_SERVER` else `NONE`.

### Output (dict)
Return:
- `notices`: list of dicts (one per consolidated alert that meets the send decision), each with:
  - `table_id`: string
  - `ticket_id`: string
  - `send`: bool
  - `delay_minutes`: int
  - `severity`: one of `{MILD, MODERATE, MAJOR, SEVERE}`
  - `tone_code`: one of `{FRIENDLY, REASSURING, APOLOGETIC}`
  - `timing_phrase_code`: one of `{BY_TIMESTAMP, IN_MINUTES}`
  - `reason_included`: bool (true iff `reason` is non-empty after stripping)
  - `apology_required`: bool (true iff delay_minutes > 0)
  - `appreciation_required`: bool (true iff delay_minutes > 0)
  - `comp_code`: one of `{NONE, BREAD_WATER, DRINK_APP, DESSERT}`
  - `escalation_required`: bool
  - `escalate_to`: one of `{MANAGER, SERVER, NONE}`
  - `follow_up_required`: bool
  - `follow_up_in_min`: int or null
  - `staff_actions`: list of short codes
  - `menu_redirect`: one of `{ROUTE_TO_SERVER, NONE}`

### Notes
- All document-specific thresholds/timers/tier mappings must be hardcoded inside `solve`.
- Output strings must be from the specified closed sets.
- Do not generate a full guest-facing message; only structured compliance decisions.

## Expected Output Summary

```json
{
  "format": "dict",
  "key_results": {
    "notices": "list"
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
