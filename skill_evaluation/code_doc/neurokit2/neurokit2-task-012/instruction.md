# Fractal dimension comparison across multiple methods

Implement fractal dimension analysis using multiple methods and compare results. The function should:

1. Compute fractal dimension using at least 5 methods: Katz, Petrosian, Sevcik, Higuchi, and DFA
2. For each method, record the computed dimension
3. Compute coefficient of variation across methods
4. Identify outlier methods (result > 2 std from mean)
5. Return consensus dimension (mean of non-outlier methods) and method disagreement metrics
6. Handle edge cases where signals are too short for certain methods

Input: signal (numpy array)
Output: dict with 'dimensions_by_method', 'consensus_dimension', 'coefficient_of_variation', 'outlier_methods', 'method_disagreement_score'

Challenge: Different methods have different minimum signal length requirements and may fail on short signals.

Notes:
- Use sample standard deviation for coefficient of variation and outlier detection (`ddof=1`).
- Compute `coefficient_of_variation` as `std(ddof=1) / abs(mean)`; if `mean == 0`, return `0.0`.

## Output

Create a file called agent_output.py with your implementation.
## Runtime Interface

- Inputs directory: /workspace/input
- Documentation context directory: /workspace/docs
- Skill assets directory: /workspace/skill
- Final submission file: /workspace/agent_output.py
- Tests run from /workspace/tests/test.sh with TEST_ROOT_DIR=/workspace.
