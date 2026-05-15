# aesthetic_judgment_validator_001

## Task Type

classification_tool

## Task

Implement `solve(input_data)` that acts as an **Aesthetic-Judgment Validator with Deduction Objection Flags**.

INPUT: a dict with keys:
- `cases`: list of dicts, each with:
  - `case_id`: string — unique id.
  - `report`: string — short narrative describing the subject’s response.
  - `context`: optional dict with any of these keys (values are booleans unless noted):
    - `desire_present`: whether desire/interest in possessing/using the object is present.
    - `claims_universal_agreement`: whether the subject says others *ought* to agree.
    - `concept_or_rule_invoked`: whether the subject appeals to concepts/rules/proofs/definitions.
    - `purpose_or_end_invoked`: whether the subject appeals to a determinate end/purpose.
    - `free_play_mentioned`: whether the subject mentions harmony/free play of imagination & understanding.
    - `sensus_communis_mentioned`: whether the subject mentions “common sense”/shared sense.

OUTPUT: a dict with key:
- `results`: list of dicts, one per case, each with keys:
  - `case_id`: string
  - `judgment_type`: one of `TASTE_BEAUTIFUL`, `AGREEABLE`, `GOOD`, `COGNITIVE`, `MIXED_OR_CONFLICTED`
  - `moments`: dict with keys `m1`,`m2`,`m3`,`m4` each in `PRESENT`,`ABSENT`,`INDET`
  - `free_play`: `YES`,`NO`,`INDET`
  - `universality`: `CLAIMED`,`NONE`
  - `necessity`: `EXEMPLARY`,`NONE`,`OTHER`
  - `proofability`: `NOT_PROVABLE`,`PROVABLE`,`INDET`
  - `purposiveness`: `FORMAL_WITHOUT_END`,`WITH_DETERMINATE_END`,`NONE_OR_INDET`
  - `deduction_entitlement`: `SUPPORTED`,`UNSUPPORTED`,`INDET`
  - `objection_flag`: `EVERYTHING_IS_BEAUTIFUL_DILEMMA_RISK` or `NONE`

RULES (from the document):
- Use the four-moment criteria to decide whether the report fits a judgment of taste (beauty): disinterested pleasure; universal validity not based on concepts; purposiveness without a purpose (merely formal purposiveness); and exemplary/normative necessity grounded in common sense.
- Distinguish from: (i) agreeable (interest/desire; no universal demand), (ii) good (concepts/rules and determinate ends/purposes), (iii) cognitive judgments (concept-governed perception).
- Proofability follows: if universality is claimed but not based on concepts, it is not provable; if concept/rule/proof is invoked as basis, treat as provable.
- Free play is YES only if the report indicates harmony/free play of imagination and understanding without governance by determinate concepts.
- Deduction entitlement is SUPPORTED only when the case matches the Deduction rationale: free play as subjective condition of cognition in general, used to justify a demand for universal agreement.
- Dilemma flag is raised only when the case’s justification effectively commits to the first horn: free play is treated as present in all cognition such that it would imply (counterintuitively) that everything is beautiful; otherwise NONE.

All document-specific constants/keywords used to detect cues must be hardcoded inside `solve()` (not in the input).

## Expected Output Summary

```json
{
  "format": "dict",
  "key_results": {
    "results": "list"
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
