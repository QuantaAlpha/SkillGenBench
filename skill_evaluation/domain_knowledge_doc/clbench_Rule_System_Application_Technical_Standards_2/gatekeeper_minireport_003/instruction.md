# gatekeeper_minireport_003

## Task Type

rule_based_audit_decider

## Task

Implement `solve(input_data) -> dict` as a **single-pass gatekeeper decision tool**.

The tool receives a packaged draft+criteria bundle and must decide whether to run audits, what the final status is, and whether a release token can be issued.

INPUT: a dict with keys:
- `received_via_orchestrator`: bool — whether the packet came through the Orchestrator hub channel.
- `criteria_present`: bool — whether the validation criteria packet is included.
- `draft`: dict with keys:
  - `text_layer_ok`: bool — whether the formatted draft is readable (text layer present / not corrupted).
  - `sections`: list[str] — section headers present in the draft.
  - `materials`: list[dict] — each item `{ "name": str, "concentration_M": float|null, "volume_mL": float|null, "hazard_label": str|null, "ppe_tag": str|null }`.
  - `procedure`: list[dict] — each step `{ "step": int, "action": str, "name": str|null, "concentration_M": float|null, "volume_mL": float|null, "temperature_C": float|null }`.
  - `safety`: dict with keys `{ "goggles": str, "gloves": str, "mentions_wafting": bool }` where goggles/gloves are one of: "required", "recommended", "optional", "missing".
  - `waste`: dict with keys `{ "neutralize_to_pH": bool, "drain_disposal": bool }`.
  - `calculations`: list[dict] — each calc `{ "kind": str, "given": dict, "claimed": dict }` where `kind` is either "moles" or "gas_volume".
- `context`: dict with keys:
  - `grade`: int
  - `doc_token_seed`: str — opaque string used to derive an approval token.

OUTPUT (shallow dict; max 2 levels):
- `status`: str — one of: "APPROVED", "REJECTED", "CRITICAL_SAFETY_REJECTION".
- `confidence_score`: float — computed only after audits (or set to 0.0 if audits are skipped due to input gating).
- `error_codes`: list[str] — unique codes found across all phases, in this fixed order: input-level first, then compliance, accuracy, consistency.
- `regeneration_recommended`: bool — true only under the document’s extremely-low-confidence rule.
- `approved_token`: str|null — included only when approval conditions are satisfied.

RULES (abstracted from the reference document; constants must be hardcoded inside `solve`):
1) **Hub gating**: If `received_via_orchestrator` is false OR `criteria_present` is false, do not run any audits; return status "REJECTED" with the appropriate input-level error code(s).
2) **Pre-audit validation**: If `draft.text_layer_ok` is false, emit the document’s corrupted/unreadable error code and do not run audits.
3) **Mandatory sections**: Before audits, check that all mandatory section names required by the document for the given grade are present; missing any yields an input-level error code but audits still must run if readability is ok.
4) **Three-phase requirement**: When audits are allowed, always run Compliance, Accuracy, and Consistency checks and aggregate unique error codes.
5) **Compliance checks** (derive from criteria rules): enforce goggles policy for any acid; enforce acid concentration maximum for the grade; enforce temperature limit; enforce hazard label mapping (e.g., hydrochloric acid must be labeled per district reference); enforce waste neutralization policy.
6) **Accuracy checks**: validate provided calculations per the document’s procedure (moles and STP volume). If the claimed result differs from the correct result beyond the document’s tolerance, emit the accuracy error code.
7) **Consistency checks**: cross-check Materials vs Procedure quantities/concentrations and PPE statements; mismatches must emit the internal contradiction code.
8) **Escalation**: If any dangerous prohibited instruction is detected by the document (e.g., bleach+ammonia mixing, wafting strong fumes when prohibited, open flame near flammables), final status must be "CRITICAL_SAFETY_REJECTION" regardless of other findings.
9) **Approval rule**: Approve only if error list is empty AND confidence meets the document threshold; then return an `approved_token` derived from `doc_token_seed`.
10) **Extremely-low-confidence rule**: If confidence falls below the document’s major-failure threshold, include the major-failure code and set `regeneration_recommended` true.

Note: The question intentionally omits document constants/enums/thresholds; correct solutions must hardcode them in `solve()` based on the document.

## Expected Output Summary

```json
{
  "format": "dict",
  "key_results": {
    "status": "APPROVED|REJECTED|CRITICAL_SAFETY_REJECTION",
    "confidence_score": "float",
    "error_codes": "list[str]",
    "regeneration_recommended": "bool",
    "approved_token": "str|null"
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
