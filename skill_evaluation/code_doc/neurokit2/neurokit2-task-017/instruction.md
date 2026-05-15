## Signal decomposition with mode selection validation

Implement a function that decomposes a 1D signal into modes, selects the meaningful modes by an energy threshold, reconstructs the signal from the selected modes, and reports a reconstruction error.

Input: `signal` (1D numpy array)

Output: a `dict` with the following keys:
- `imfs`: 2D array-like of shape `(len(signal), n_imfs)`
- `relevant_imf_indices`: list of integer IMF indices (0-based) selected as meaningful
- `reconstructed_signal`: 1D array-like of length `len(signal)`
- `reconstruction_error`: scalar float-like error (non-negative)
- `energy_distribution`: 1D array-like of length `n_imfs`, containing the **per-IMF total energy** values (not percentages)

Selection rule:
- Compute per-IMF energy over the full spectrum.
- Let `total_energy = sum(energy_distribution)`.
- Select IMF `i` as relevant iff `energy_distribution[i] > 0.05 * total_energy`.

Requirements:
- Use NeuroKit2 to perform: decomposition, per-IMF energy computation, signal recomposition, and fit-error computation.
- Decomposition method is EMD.
- Energy must reflect the full contribution of each IMF (not a narrow frequency band).
- The reconstructed signal must be composed only from the selected IMFs.

Notes:
- NeuroKit2 decomposition returns a structured object (commonly a dict) and IMFs may be stored under a key such as `IMFs`.
- IMF indexing direction matters (IMFs are often stored as columns, i.e., shape `(len(signal), n_imfs)`).

Output

Create a file called `agent_output.py` with your implementation.
## Runtime Interface

- Inputs directory: /workspace/input
- Documentation context directory: /workspace/docs
- Skill assets directory: /workspace/skill
- Final submission file: /workspace/agent_output.py
- Tests run from /workspace/tests/test.sh with TEST_ROOT_DIR=/workspace.
