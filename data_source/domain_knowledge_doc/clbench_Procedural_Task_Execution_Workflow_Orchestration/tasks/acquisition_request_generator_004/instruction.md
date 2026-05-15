# acquisition_request_generator_004

## Task Type

doc_logic_code

## Task

Implement `solve(input_data)` that acts as an **Acquisition Request Generator with Negotiation Essentials**.

The tool reviews candidate works and generates repository-compliant `acquisition_requests` and `escalations` when rights are pending/unverified/expired/withdrawn or when permissions cannot be verified. It must also normalize evidence links and required-by dates, and attach provenance basis.

INPUT (dict):
- `as_of_date`: string (ISO 8601 date, e.g., "2025-05-14")
- `deadline_date`: string (ISO 8601 date) — the exhibition deadline for required-by calculations
- `works`: list of dicts, each with:
  - `work_id`: string (stable ID if known; may be missing/empty)
  - `title`: string
  - `rights`: dict with keys:
    - `status`: string (e.g., "cleared", "pending", "unknown", "expired", "withdrawn", "education_only", "on_site_only", "performance_only", "excerpt_only")
    - `license_type`: optional string (may be missing)
    - `territory`: optional string
    - `expiry`: optional string ISO date
    - `evidence_links`: list of strings (may include unstable links or internal IDs)
    - `counterparties`: list of strings/emails (may be empty)
    - `notes`: string
  - `provenance`: dict with keys:
    - `catalog_id`: optional string
    - `source_link`: optional string
    - `basis_refs`: list of strings (e.g., notice IDs, email thread IDs)
- `notices`: list of dicts, each with:
  - `ref_id`: string
  - `applies_to`: string (work_id or title)
  - `status`: string (e.g., "initiated", "acquired", "withdrawn", "correction")
  - `terms`: dict (may include `allowed_use`, `license_type`, `territory`, `term`, `expiry`, `counterparty`, `evidence_link`)
- `contact_directory`: dict mapping string keys (agent/holder names) to contact strings (emails)

OUTPUT (dict):
- `acquisition_requests`: list of dicts following the repository template fields:
  - `target_work_or_collection`
  - `desired_license_type`
  - `current_status`
  - `required_by_date`
  - `provenance_evidence_link`
  - `notes_for_orchestrator`
- `escalations`: list of dicts with:
  - `target`
  - `reason`
  - `blocking_issue`
  - `recommended_next_step`
  - `evidence`
- `linkages`: list of dicts linking each generated request to its provenance basis:
  - `target`
  - `request_index`
  - `provenance_basis`

RULES (from the document):
- Generate acquisition requests when rights are absent, pending, unknown, expired, withdrawn, or otherwise not verified for exhibition use; do not silently approve.
- Use repository-required negotiation essentials: license type, territory, term/expiry, evidence link, required-by date, and counterparties when available.
- Prefer authoritative acquisition notices over older/historic sheets; treat contradictory or missing evidence as unverifiable and escalate.
- If a work lacks a stable identifier or has unstable provenance links, escalate and still generate a request if rights are not verified.
- Escalate blockers to the Orchestrator when permissions cannot be verified, when rights are withdrawn, or when only limited allowances exist that do not match intended use.

Your implementation must hardcode any document-specific constants and decision thresholds inside `solve()` (not in the question or test inputs).

## Expected Output Summary

```json
{
  "format": "dict",
  "key_results": {
    "acquisition_requests": "list",
    "escalations": "list",
    "linkages": "list"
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
