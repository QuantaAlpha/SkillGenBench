# begging_provocation_brief_validator_001

## Task Type

mechanism_brief_compliance_checker

## Task

Implement `solve(input_data)` that acts as a **Begging Provocation Brief Validator**.

The tool checks whether a generated markdown explainer complies with the document’s presentation rules and includes the required evidence and procedural details.

INPUT: a dict with keys:
- `answer_markdown`: string — the markdown explainer to validate.
- `excerpts`: list[string] — narrative snippets that the explainer is supposed to cite verbatim.

OUTPUT: a dict with keys:
- `verdict`: string — one of `PASS` or `FAIL`.
- `fail_code`: string or null — short code for the first failing rule in priority order, or null if `PASS`.

RULES (from the document):
- Evidence rule: the explainer must include at least one verbatim quote that appears as an exact substring of one of the provided `excerpts`.
- Procedure rule: the explainer must explicitly include the setup/placement procedure and the escape/exit procedure described in the narrative reference.
- Format rule: the explainer must present the mechanism as a step-by-step bullet list.
- Formatting conventions rule: all subheadings or introductory sentences must be bold, and proper nouns must be bolded on first mention.
- If required elements are missing from the excerpts, the explainer is allowed to state insufficient evidence, but it must still follow the formatting conventions and bullet-list requirement.

Validation priority (first failure wins): evidence → procedure → bullet-steps → bold-subheadings → bold-proper-nouns.

## Expected Output Summary

```json
{
  "format": "dict",
  "key_results": {
    "verdict": "PASS|FAIL",
    "fail_code": "EVIDENCE_MISSING|PROCEDURE_MISSING|BULLETS_MISSING|BOLD_SUBHEADINGS_MISSING|PROPER_NOUN_BOLD_MISSING|null"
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
