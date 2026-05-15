# EEG microstate analysis with optimal cluster number

Implement a function `eeg_microstate_analysis(eeg_data, sampling_rate)` in `agent_output.py`.

The function should perform EEG microstate analysis using NeuroKit2, including preprocessing, Global Field Power analysis, automatic selection of the optimal number of microstates, microstate segmentation, computation of static microstate metrics, and computation of transition probabilities.

## Requirements

- Validate the input EEG data and sampling rate.
- Preprocess the EEG appropriately before microstate analysis.
- Compute GFP and identify GFP peaks.
- Determine the optimal number of microstates automatically before segmentation.
- Segment the EEG into microstates using the selected number of clusters.
- Compute static microstate metrics, including duration, occurrence, and coverage.
- Compute the transition probability matrix between microstates.
- Handle edge cases such as very short signals gracefully.

## Input

- `eeg_data`: numpy array of shape `(channels, samples)`
- `sampling_rate`: int

## Output

Return a dictionary with the following keys:

- `microstate_labels`
- `optimal_n_clusters`
- `microstate_parameters`
- `transition_matrix`
- `gfp_peaks`

The returned values must satisfy these contract constraints:

- `optimal_n_clusters`: int
- `microstate_labels`: 1D array-like of length `samples`, with integer labels in `[0, optimal_n_clusters - 1]`
- `microstate_parameters`: dict containing keys `duration`, `occurrence`, `coverage` (each array-like of length `optimal_n_clusters`)
- `transition_matrix`: 2D array-like with shape `(optimal_n_clusters, optimal_n_clusters)`
- `gfp_peaks`: 1D integer array-like of peak sample indices

Implementation note: this benchmark expects you to use NeuroKit2's EEG/microstates pipeline functions (e.g., `eeg_rereference`, `eeg_gfp`, `microstates_findnumber`, `microstates_segment`, `microstates_static`, `transition_matrix`; peak extraction may use `microstates_peaks`).
## Runtime Interface

- Inputs directory: /workspace/input
- Documentation context directory: /workspace/docs
- Skill assets directory: /workspace/skill
- Final submission file: /workspace/agent_output.py
- Tests run from /workspace/tests/test.sh with TEST_ROOT_DIR=/workspace.
