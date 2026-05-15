# Signal detrending with method comparison

Create a detrending analysis function that compares multiple detrending approaches to identify which works best for a given signal. You have access to NeuroKit2 for signal processing.

Your implementation should:
1. Apply at least 3 different detrending methods to the input signal
2. Quantitatively compare the methods to determine which performs best
3. Compute power metrics to show how much trend each method removed
4. Return all detrended signals along with comparison metrics in a dictionary

Input: signal (numpy array)

Output: a dictionary that includes:

- detrended signals, either as a nested dict under `detrended_signals` (recommended) or as flat keys named `detrended_<method>`
- `best_method`: the method name (string) that corresponds to the minimum value in `method_comparison`
- `power_removal_by_method`: dict mapping method name -> numeric value
- `method_comparison`: dict mapping method name -> numeric value

Challenge: Different methods work better for different trend types. You need to evaluate them systematically.

## Output

Create a file called agent_output.py with your implementation.
## Runtime Interface

- Inputs directory: /workspace/input
- Documentation context directory: /workspace/docs
- Skill assets directory: /workspace/skill
- Final submission file: /workspace/agent_output.py
- Tests run from /workspace/tests/test.sh with TEST_ROOT_DIR=/workspace.
