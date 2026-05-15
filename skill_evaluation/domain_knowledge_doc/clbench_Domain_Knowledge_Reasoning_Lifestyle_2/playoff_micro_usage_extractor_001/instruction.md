# playoff_micro_usage_extractor_001

## Task Type

function_based_extraction

## Task

Implement a function `solve(payload)` that acts as a **Playoff micro-usage extractor**.

INPUT: a dict `payload` with keys:
- `query_type` (string): selects which document procedure to apply.
- `dataset` (string): raw text blob containing interleaved sections/tables from the reference document.
- `constraints` (object): optional flags that modify eligibility:
  - `require_playoff_participation` (bool): if true, only include entities that meet the document’s playoff participation criterion.
  - `exclude_injured_roster_only` (bool): if true, exclude players that appear only as injured roster entries and have no playoff stat line.

OUTPUT: a dict with keys:
- `result` (object) with:
  - `players` (array): selected players in the document-defined order for the query type. Each player object has:
    - `name` (string)
    - `total_minutes` (number)
    - `minutes_components` (object): the two multiplicands used by the document’s minutes computation procedure
    - `tie_group` (string|null): non-null only if the document’s tie policy requires grouping
  - `notes` (array of strings): includes any tie acknowledgements required by the document.
- `message` (string): a natural-language response that MUST follow the document’s response-wrapper conventions:
  - required opening phrase
  - required fallback sentence if the query type is unavailable
  - required ending tagline if an answer is provided
  - typography rules: player names italicized; numeric stats bolded

RULES (must be derived from the provided document text in `dataset`):
- Determine eligibility using the document’s playoff participation criterion (as implied by the playoff statistics table) and any provided `constraints`.
- Compute each eligible player’s total minutes using the document’s specified aggregation method from the playoff statistics table (using exactly two fields and their combination).
- For the supported query type that requests the fewest-minute players, select the bottom-N players; if a tie occurs at the cutoff boundary, include all tied players and add a tie note.
- Order the selected players according to the document’s ordering guidance for this query type.
- If the document indicates the answer is unavailable for the given `query_type`, return empty `result.players`, empty `result.notes`, and produce the document-mandated fallback sentence in `message` while still respecting wrapper constraints.

Your implementation must rely only on information present in `dataset` and the document’s conventions; do not use external sports knowledge.

## Expected Output Summary

```json
{
  "format": "dict",
  "key_results": {
    "result.players": "array",
    "result.notes": "array",
    "message": "string"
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
