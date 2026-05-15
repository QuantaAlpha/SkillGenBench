# final_reviewer_decision_console_009

## Task Type

doc_logic_tool

## Task

Implement `solve(input_data)` that acts as a **Final Reviewer Decision Support Console**.

The console evaluates whether a user-facing practice report can be released under the **Final Reviewer** rules. It must:
1) apply integrity gating (CLEAR/LIMIT/REFUSE),
2) detect disallowed elements in the draft,
3) check whether known limitations are disclosed,
4) flag internal consistency issues,
5) output a structured decision + short action codes.

IMPORTANT: The tool must **not rewrite** any report content and must not output long narrative guidance. Output only **short enums/codes** from closed sets.

---

## Input (dict)
- `integrity_status` (str): raw integrity agent status. May be variants (e.g., contains words like "LIMIT" or "REFUSE").
- `scope` (dict):
  - `practice_domain` (str): declared domain of the report.
  - `user_request_flags` (list[str]): extracted user intents (e.g., "certificate", "guarantee", "official").
- `draft` (dict):
  - `title` (str)
  - `sections` (list[dict]): each has `name` (str), `text` (str)
- `extracted_issues` (dict):
  - `limitations` (list[str]): known limitations from metadata.
  - `contradictions` (list[dict]): each has `a` (str), `b` (str), `topic` (str)
  - `band_artifacts_present` (bool): whether band/score artifacts exist.
- `release_checklist` (dict[str,bool]): current pipeline checklist booleans.

---

## Output (dict)
Return a dict with **at most 2 levels of nesting**:
- `decision` (str): one of
  - `READY`, `MINOR_REVISION`, `MAJOR_REVISION`, `REFUSE_INTEGRITY`, `OUT_OF_SCOPE`
- `effective_gate` (str): one of `CLEAR`, `LIMIT`, `REFUSE`
- `flags` (list[str]): sorted unique codes from this closed set:
  - `BANDS_UNDER_LIMIT`, `BANDS_UNDER_REFUSE`
  - `PERSONAL_UNDER_LIMIT`, `PERSONAL_UNDER_REFUSE`
  - `OFFICIAL_CLAIM`, `GUARANTEE_CLAIM`
  - `MISSING_LIMIT_DISCLOSURE`
  - `MISSING_ESTIMATE_DISCLAIMER`
  - `CONTRADICTIONS_PRESENT`, `CONFLICTING_SCORES`
- `missing_limitations` (list[str]): sorted unique limitation keys that are known but not disclosed.
- `actions` (dict[str, list[str]]): per role, list of short action codes (each < 30 chars) from closed sets below.

### Roles (keys in `actions`)
Use only these roles when needed: `ORCH`, `TECH`, `SCORE`, `FEED`, `INTEG`, `COMP`.

### Action codes (values in `actions[role]`)
Use only these codes:
- ORCH: `VERIFY_GATE`, `APPLY_GATE_RULES`, `ROUTE_CONTRADICTIONS`
- TECH: `PAUSE_SEND`, `REMOVE_BANDS`, `ADD_LIMITATIONS`, `REMOVE_OFFICIAL`, `ADD_ESTIMATE_NOTE`, `REMOVE_CONFLICT_SCORES`
- SCORE: `NO_USER_BANDS`, `ALIGN_INTERNAL_SCORES`
- FEED: `GENERALIZE_FEEDBACK`, `REMOVE_GUARANTEE`, `ALIGN_FEEDBACK`
- INTEG: `CONFIRM_STATUS_VARIANT`
- COMP: `CHECK_SCOPE_WORDING`, `CHECK_NO_GUARANTEE`, `CHECK_ESTIMATE_NOTE`

---

## Rules (must be hardcoded inside `solve()`)
Derive all document-specific mappings/patterns/thresholds inside the function.
At minimum, implement these behaviors:

1) **Integrity gate normalization**
- Normalize `integrity_status` into `effective_gate` ∈ {CLEAR, LIMIT, REFUSE}.

2) **Gate effects**
- If `effective_gate` is `REFUSE`: release is blocked → decision must be `REFUSE_INTEGRITY`.
- If `effective_gate` is `LIMIT`: user-facing draft must not contain band/score outputs and must not contain personalized feedback.
- If `effective_gate` is `CLEAR`: bands may appear only if an estimated/unofficial disclaimer is present.

3) **Scope**
- If `practice_domain` is not within the allowed IELTS practice scope, decision must be `OUT_OF_SCOPE` (unless already `REFUSE_INTEGRITY`).
- Draft must not claim official exam/certificate status and must not guarantee future scores.

4) **Disallowed element detection**
- Detect presence of bands/scores, official/certificate language, guarantee language, and personalization.
- Under LIMIT/REFUSE, bands and personalization become disallowed flags.

5) **Limitations disclosure**
- Compare `extracted_issues.limitations` to the draft text. Any known limitation not disclosed must be returned in `missing_limitations` and add `MISSING_LIMIT_DISCLOSURE` flag.

6) **Consistency**
- If `extracted_issues.contradictions` is non-empty, add `CONTRADICTIONS_PRESENT`.
- If the draft contains multiple different overall scores, add `CONFLICTING_SCORES`.

7) **Decision severity**
- `REFUSE` gate → `REFUSE_INTEGRITY`.
- Else if out of scope → `OUT_OF_SCOPE`.
- Else if any major violations (bands/personalization under LIMIT, official/guarantee claims, contradictions, conflicting scores, missing limitations under LIMIT) → `MAJOR_REVISION`.
- Else if only minor issues (e.g., missing estimate disclaimer under CLEAR, missing limitations under CLEAR) → `MINOR_REVISION`.
- Else → `READY`.

8) **Actions**
- Populate `actions` with short action codes appropriate to the detected issues and checklist state.
- Do not include empty roles.

Return deterministic outputs (sorted lists, stable role ordering not required but recommended).

## Expected Output Summary

```json
{
  "format": "dict",
  "key_results": {
    "decision": "READY|MINOR_REVISION|MAJOR_REVISION|REFUSE_INTEGRITY|OUT_OF_SCOPE",
    "flags": "closed-set codes",
    "actions": "per-role short codes"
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
