# precision_consistency_checker_007

## Task Type

analysis_tool

## Task

Implement a function `solve(input_data)` that acts as a **Precision–Consistency Checker** for angular tracking residuals.

The checker has two goals:
1) **Size check**: Are residual magnitudes plausible under the user’s claim that measurements are reported to a fixed number of significant figures?
2) **Structure check**: Do residuals look non-random (too smooth, trending, or alternating) in a way that is unlikely to be explained by measurement error?

### Input
`input_data` is a dict with keys:
- `angles`: list of `[azimuth, polar]` float pairs.
- `residuals`: list of floats, aligned with `angles`. Residuals are already computed externally.
- `model`: dict (present but not required for computation), with keys:
  - `type`: string
  - `target`: string
  - `use_index_as_time`: bool

### Required behavior
- Validate that `angles` and `residuals` are lists and use only the first `n = min(len(angles), len(residuals))` samples.
- Convert the significant-figure claim (from the provided document context) into an **expected absolute error scale** using the typical magnitude of the measured angles.
  - Use a rounding-step model derived from significant figures.
  - Convert rounding step to a 1-sigma proxy assuming uniform rounding error.
- Compute:
  - `rms_residual` over finite residuals
  - `ratio = rms_residual / expected_abs_error`
- Produce a **size flag** from the ratio using document-specific thresholds.
- Produce a **structure flag** using two simple diagnostics:
  - lag-1 autocorrelation of residuals
  - maximum run length of residual sign (treat zeros as continuing the previous sign)
  Combine them using document-specific thresholds.
- Combine size and structure flags into an `overall_flag`.

### Output
Return a dict with keys (short, closed-set strings only):
- `n`: int, number of finite residuals used
- `expected_abs_error`: float
- `rms_residual`: float
- `ratio_rms_to_expected`: float
- `size_flag`: one of `{ "ok", "border", "bad" }`
- `structure_flag`: one of `{ "rand", "maybe", "struct" }`
- `overall_flag`: one of `{ "ok", "warn", "fail" }`

### Notes
- Do NOT return long explanatory text. No free-form notes field.
- All document-specific assumptions/thresholds must be hardcoded inside `solve()`.

## Expected Output Summary

```json
{
  "format": "dict",
  "key_results": {
    "size_flag": "string",
    "structure_flag": "string",
    "overall_flag": "string"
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
