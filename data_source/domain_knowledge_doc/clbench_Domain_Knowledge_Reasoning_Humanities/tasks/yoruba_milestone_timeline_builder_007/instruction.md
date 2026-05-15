# yoruba_milestone_timeline_builder_007

## Task Type

doc_logic_event_ordering

## Task

Implement `solve(input_data)` as a **Yoruba Modern-History Milestone Extractor**.

You are given short narrative sentences (possibly shuffled, incomplete, duplicated, and with unrelated noise). Your job is to detect which canonical milestones are mentioned and output them in the document-defined historical order.

INPUT (dict)
- `sentences`: list[str] — narrative sentences.
- `include_unknown`: bool —
  - If `true`: include any detected milestone even if it has no explicit year.
  - If `false`: include milestones only if the timeline is *anchored* by an explicit year milestone present in the input; when anchored, include all detected milestones that occur **at or before** that explicit-year milestone in the document’s order.

OUTPUT (dict)
- `timeline`: list[str] — ordered list of canonical milestone ids (strings only), sorted by the document’s fixed order (not by input order).
- `year_by_id`: dict[str,int] — only include entries for milestones that have an explicit year in the document and are present in `timeline`.
- `missing`: list[str] — canonical milestone ids not detected in the input.
- `constraints_ok`: bool — whether the produced `timeline` respects the document constraints.

CANONICAL MILESTONE IDS (fixed set)
- `sokoto_invasion`
- `ilorin_fall`
- `oyo_ile_destroyed`
- `retreat_to_present_oyo`
- `yoruba_defense_ibadan_ijebu`
- `civil_war`
- `lagos_intervention`
- `protectorate_1893`

DOCUMENT RULES (must be encoded in the solver)
- The document’s modern-history section defines a single fixed relative order over the canonical milestones.
- There is exactly one milestone with an explicit year in the document; do not invent any other years.
- Constraint rules:
  - `retreat_to_present_oyo` must occur after `oyo_ile_destroyed`.
  - `protectorate_1893` must occur after `civil_war` and after `lagos_intervention`.
- Detection is cue-based: treat minor spelling/diacritic differences as equivalent.
- If multiple sentences mention the same milestone, it still appears only once in `timeline`.
- Duplicated sentences must not create duplicates in `timeline`.

NOTES
- The input may contain unrelated sentences; ignore them.
- Keep all output strings short and from the closed set above.
- Ordering must follow the document’s order even if the input sentences are shuffled.

## Expected Output Summary

```json
{
  "format": "dict",
  "key_results": {
    "timeline": "list[str] canonical ids in order",
    "year_by_id": "dict of explicit-year milestones present",
    "missing": "list[str] missing canonical ids",
    "constraints_ok": "boolean"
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
