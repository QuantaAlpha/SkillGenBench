# currency_budget_normalizer_001

## Task Type

finance_normalization_tool

## Task

Implement `solve(input_data)` that acts as a **Currency Conversion & Budget Normalization** tool for an aviation requirements validator.

INPUT (dict):
- `budget`: number | null — the customer-stated total budget amount (in the currency indicated by `payment_currency`).
- `payment_currency`: string | dict — either a single currency code, or a split-payment object mapping currency codes to proportions (floats).
- `provided_converted_to_usd`: number | null — an optional USD value supplied by an upstream system that must be validated for math consistency when conversion is applicable.

OUTPUT (dict):
- `status`: string — one of `CLEAR`, `SOFT_WARNING`, `HARD_FAIL`.
- `currency_conversion`: dict with keys:
  - `original_currency`: string | dict
  - `original_amount`: number | null
  - `converted_to_usd`: number
  - `exchange_rate_date`: string
- `hard_violations`: list of objects `{parameter, provided_value, required_range, violation_type}`.
- `soft_warnings`: list of objects `{parameter, warning_message, recommendation}`.

RULES (from the document):
- Normalize all budgets to USD using the fixed year-end exchange-rate table and the specified conversion formula.
- Only a limited set of currencies is accepted; any other currency must trigger a hard failure.
- For split payments, validate that proportions sum to 1.0 within the document tolerance; otherwise hard fail.
- Store both the original currency/amount and the converted USD value for auditability.
- Perform a pre-output logical validation: if a converted USD value is provided, verify it matches the conversion math; inconsistencies must be treated as a hard failure.
- Determine final status based on whether any hard violations exist; otherwise clear (this tool does not generate soft warnings unless explicitly required by the document logic).

## Expected Output Summary

```json
{
  "format": "dict",
  "key_results": {
    "status": "CLEAR|SOFT_WARNING|HARD_FAIL",
    "currency_conversion": "object",
    "hard_violations": "array",
    "soft_warnings": "array"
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
