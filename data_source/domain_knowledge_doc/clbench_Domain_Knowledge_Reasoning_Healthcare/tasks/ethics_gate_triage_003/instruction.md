# ethics_gate_triage_003

## Task Type

compliance_classifier

## Task

Implement a deterministic function `solve(input_data)` that performs an **Ethics Gate Triage** for a podcast episode package using a **bespoke internal policy** (the policy is NOT provided in the prompt; you must hardcode its thresholds and triggers inside `solve`).

The classifier must:
1) Scan all artifacts for policy-triggering patterns.
2) Cross-check referenced assets against rights/consent documentation.
3) Apply the policy’s escalation ladder to decide whether publication is blocked.

### Input
`input_data` is a dict with keys:
- `episode_id`: str
- `time_to_publish_minutes`: int
- `artifacts`: dict with keys:
  - `script_blocks`: list of dicts
    - `block_id`: str
    - `text`: str
    - `embedded_media_refs`: list[str]
    - `embedded_claim_refs`: list[str]
  - `interview_questions`: list of dicts
    - `qid`: str
    - `text`: str
    - `target_person`: str
  - `research_items`: list of dicts
    - `rid`: str
    - `claim_summary`: str
    - `source_label`: str
    - `source_type`: str
    - `date_hint`: int | null
    - `url_present`: bool
    - `peer_reviewed_hint`: bool
    - `paywalled_hint`: bool
    - `notes`: str
  - `rights_notes`: list of dicts
    - `asset_id`: str
    - `asset_type`: str
    - `usage_context`: str
    - `duration_hint`: int | null
    - `license_status`: str
    - `contract_excerpt_present`: bool
  - `consent_records`: list of dicts
    - `subject_type`: str
    - `subject_id`: str
    - `fields`: dict
    - `signed`: bool
    - `dated`: bool
    - `scope_flags`: dict[str,bool]
  - `marketing_copy`: list of dicts
    - `mid`: str
    - `channel`: str
    - `text`: str
  - `allegations_packet`: list of dicts
    - `aid`: str
    - `target_entity`: str
    - `evidence_type`: str
    - `reliability_hint`: str
    - `litigation_hint`: bool
    - `retraction_hint`: bool

### Output
Return a shallow dict (max 2 levels) with keys:
- `status_rating`: one of `{ "No Issue", "Needs Revision", "High Risk" }`
- `publish_blocked`: bool
- `top_issue_codes`: list[str] (up to 5) from a CLOSED SET you define in code
- `blocker_issue_codes`: list[str] (subset of issue codes)
- `attribution_required_count`: int (count of distinct items that require specific attribution under the policy)

### Policy requirements (must be encoded inside `solve`)
Your policy must include **document-specific** triggers that cannot be inferred from generic ethics knowledge, including:
- A rights rule that distinguishes internal rough cuts vs public distribution for third-party commercial recordings.
- A paywalled-text rule that treats substantial excerpts differently from mere citation.
- An attribution-specificity rule that rejects vague sourcing (e.g., generalized “studies show” style language) and requires concrete source details.
- A defamation escalation rule that depends on evidence strength signals plus litigation/retraction flags.
- A consent/privacy rule that blocks release for certain sensitive disclosures when consent is incomplete.
- An unsafe-advice rule that blocks release for certain health-adjacent calls to action.
- An interview-question screening rule that flags invasive or discriminatory prompts.

### Determinism
`solve` must be deterministic for any valid input package.

### Notes
- This is triage: do not output long explanations.
- Do not rely on external services or files.
- All policy constants/thresholds must be hardcoded inside `solve`, not in the prompt or inputs.

## Runtime Interface

- Documentation context directory: /workspace/docs
- Skill assets directory: /workspace/skill
- Final submission file: /workspace/agent_output.py
- The submission must define solve(input_data).
- Tests will call solve(input_data) directly for each bundled test case.
- Tests run from /workspace/tests/test.sh with TEST_ROOT_DIR=/workspace.
