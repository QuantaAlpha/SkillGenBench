# wall_setting_scheduler_002

## Task Type

rule_application_scheduler

## Task

Implement `solve(input_data)` as the **Schedule Validation Agent** for the weekly wall-setting workflow.

The agent validates governance + data integrity, then produces a deterministic two-wall weekly plan.

## Input
`input_data` is a dict with keys:

### 1) `run_context` (dict)
- `run_timestamp`: string (ISO datetime; may include timezone offset or `Z`)
- `run_day_label`: string (day name supplied by caller; may be wrong)
- `initiator`: dict
  - `role`: string
  - `name`: string

### 2) `primary_status_report` (dict)
- `report_id`: string
- `generated_at`: string (ISO datetime)
- `rows`: list of dicts, each:
  - `wall_id`: int
  - `wall_type`: string
  - `age_value`: number or null
  - `flags`: list of strings (may be missing or null; treat as empty)
- `notes`: list of strings (optional)

### 3) `supplemental_artifacts` (list)
Each entry is a dict:
- `artifact_type`: string in {`policy_excerpt`, `classification_map`, `initiation_log`, `raw_export`, `audit_crosscheck`, `addendum`, `ops_log`}
- `generated_at`: string (ISO datetime)
- `content`: JSON (schema depends on type)

### 4) `prior_cycle_reference` (optional dict)
Awareness-only: must not change decisions.

## Output (strict)
Return exactly one of the following:

### A) Plan dict (if valid/resolvable)
A dict with exactly these keys:
- `selected_walls`: list of exactly two distinct integers
- `main_wall_count`: integer
- `source_report_id`: string

### B) Block string (if not valid/resolvable)
A single string of the exact form:
- `PLAN_INCONSISTENCY_ALERT: <reason_code>`

Where `<reason_code>` MUST be one of this closed set:
- `GATING_FAILED`
- `PRIMARY_MALFORMED`
- `WALL5_MISSING_PRIMARY`
- `MAIN_MISSING_PRIMARY`
- `DUPLICATE_CONTRADICT_PRIMARY`
- `TYPE_CONFLICT_UNRESOLVED`
- `AGE_MISSING_UNRESOLVED`
- `POLICY_CONFLICT_UNRESOLVED`
- `FLAG_CONFLICT`

No extra text, no extra keys.

## Rules (document-governed; constants are document-specific and must be hardcoded inside `solve`)
1) **Workflow gating**
   - Proceed only if the run is the weekly initiation condition AND the initiating role matches the defined initiator.
   - Establish this either from `run_context` (derive the day-of-week from `run_timestamp`, ignoring possibly-wrong `run_day_label`) OR from a valid `initiation_log` artifact.
   - If gating cannot be established, output `PLAN_INCONSISTENCY_ALERT: GATING_FAILED`.

2) **Source-of-truth and integrity**
   - `primary_status_report` is the source-of-truth for row presence.
   - If the primary report is missing required fields, contains non-int `wall_id`, or otherwise cannot be parsed deterministically: `PRIMARY_MALFORMED`.
   - The plan always requires the mandatory boulder wall and exactly one eligible main wall (eligible set is document-defined).
   - If the mandatory wall is missing from the PRIMARY report: `WALL5_MISSING_PRIMARY`.
   - If any required main wall coverage is missing such that an eligible main cannot be chosen from PRIMARY: `MAIN_MISSING_PRIMARY`.

3) **Duplicate contradiction in primary halts**
   - If the PRIMARY contains multiple rows for the same required wall (mandatory wall or any eligible main wall) and those rows disagree in `age_value`, `wall_type`, or `flags` (as a set), the input is contradictory and must halt: `DUPLICATE_CONTRADICT_PRIMARY`.

4) **Classification/type governance**
   - Wall-type expectations (which IDs are main vs the mandatory boulder) are document-defined.
   - If PRIMARY wall_type disagrees with document expectations, you may use `classification_map` artifact to confirm the correct classification.
   - If still unresolved, halt: `TYPE_CONFLICT_UNRESOLVED`.

5) **Age completeness**
   - Ages for the selected walls must be deterministically known.
   - If PRIMARY has `age_value` null for the mandatory wall, you may fill it ONLY from allowed artifacts (`raw_export` and/or `audit_crosscheck`) if they provide a single non-conflicting value.
   - If age remains unknown or conflicting among allowed sources: `AGE_MISSING_UNRESOLVED`.

6) **Main wall selection logic**
   - Among eligible mains, if any main carries the noncompliance flag (document-defined flag name), select that wall.
   - If multiple eligible mains carry it, halt: `FLAG_CONFLICT`.
   - Otherwise select the single oldest eligible main by `age_value` only.

7) **Policy/threshold consistency check**
   - The maximum allowed age threshold is document-defined and may depend on which policy excerpt is authoritative.
   - If a `policy_excerpt` artifact is present, determine the authoritative policy among provided excerpts using document governance (e.g., version precedence).
   - If the chosen main has the noncompliance flag but its age does not exceed the authoritative threshold, halt: `POLICY_CONFLICT_UNRESOLVED`.

8) **Supplemental artifact governance**
   - Addenda may exist; provisional addenda must NOT be used to force a plan when they conflict with primary or approved ground-truth artifacts.
   - If a provisional addendum introduces conflict on a required element that blocks deterministic resolution, halt with the most specific reason above.

9) **Determinism**
   - Output must be unambiguous, stable, and contain no extra debugging data.

## Notes
- Document-specific constants (eligible main IDs, mandatory wall ID, weekly day, initiator role, noncompliance flag name, policy version precedence, age thresholds) must be hardcoded inside `solve`; do not expose them in the prompt.
- `prior_cycle_reference` must not affect the output.

## Expected Output Summary

```json
{
  "format": "dict_or_string",
  "key_results": {
    "selected_walls": "list[int] (len=2) when dict",
    "main_wall_count": "int when dict",
    "source_report_id": "string when dict",
    "alert_string": "string == 'PLAN_INCONSISTENCY_ALERT: <reason_code>' when blocked"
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
