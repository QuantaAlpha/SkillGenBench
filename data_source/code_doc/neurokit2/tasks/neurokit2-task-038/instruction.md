# Hjorth parameters with signal feature validation

Implement Hjorth parameter analysis with signal feature extraction. The function should:

1. Compute Hjorth parameters using complexity_hjorth()
2. Extract mobility (frequency) and complexity (rate of change)
3. Validate parameters against signal characteristics
4. Compare with other complexity measures
5. Classify signal based on Hjorth profile
6. Return parameters and classification

Input: signal (numpy array)

Output: dict with these exact top-level keys:

- `hjorth_activity` (numeric)
- `hjorth_mobility` (numeric)
- `hjorth_complexity` (numeric)
- `signal_classification` (string)
- `validation_metrics` (dict)
- `comparison_with_other_complexity` (dict)

`comparison_with_other_complexity` must include at least 2 entries from this set (keys may be exact):

- `entropy_shannon`
- `entropy_sample`
- `fractal_katz`
- `fractal_petrosian`
- `fractal_higuchi`
- `fractal_dfa`

Each selected entry must contain a finite numeric result (either the value itself, or a dict containing a numeric field named `value`).

`signal_classification` must be one of:

- `low_frequency`
- `high_frequency`
- `invalid`

Classification rubric:

- If `hjorth_mobility` is not finite (NaN/inf) or `hjorth_complexity` is not finite: classify `invalid`.
- Else if `hjorth_mobility >= 0.2`: classify `high_frequency`.
- Else: classify `low_frequency`.

Challenge: Hjorth parameters relate to specific signal properties.

## Output

Create a file called agent_output.py with your implementation.
## Runtime Interface

- Inputs directory: /workspace/input
- Documentation context directory: /workspace/docs
- Skill assets directory: /workspace/skill
- Final submission file: /workspace/agent_output.py
- Tests run from /workspace/tests/test.sh with TEST_ROOT_DIR=/workspace.
