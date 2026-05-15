# Signal merging with quality-weighted combination

Implement `merge_signals_with_quality_weighting(signals, sampling_rate)` in `agent_output.py` using NeuroKit2.

## Task

Given multiple 1D signals, build a quality-aware merging pipeline that:

- assesses the relative quality of each signal,
- detects artifact-contaminated regions,
- reduces the influence of poor-quality signals and artifact regions,
- merges the signals using NeuroKit2's `signal_merge()`,
- returns the merged signal together with metadata describing how the merge was performed.

## Requirements

Your implementation must:

1. validate inputs and raise `ValueError` for invalid cases,
2. support unequal-length signals,
3. use NeuroKit2's `signal_merge()` in the actual merge path,
4. detect multiple artifact/failure modes rather than relying on a single heuristic,
5. use both signal-level and region-level quality weighting,
6. return enough metadata for the merge process to be auditable.

## Unequal-length strategy

When input signals have different lengths, do not silently truncate to the shortest.
Use the maximum length as the merge length.

One acceptable strategy:

- internally right-pad shorter signals by repeating their last valid sample up to `max_len`,
- treat the padded region as low-confidence by assigning local weight `0.1` for those padded samples.

Returned `artifact_masks` should still align to each original input signal length.

## Output

Return a dictionary containing:
- `merged_signal`
- `quality_weights`
- `artifact_masks`
- `merge_quality`
- `weighting_metadata`

### `weighting_metadata` schema (required)

`weighting_metadata` must be a dict that contains at least:

- `per_signal_metrics`: a list of length `len(signals)`. Each entry is a dict with these exact keys (all finite numeric):
  - `snr_score`
  - `stationarity_score`
  - `continuity_score`
  - `outlier_score`
  - `overall_quality`

  Use these definitions for each input signal `x` (1D float array):

  - Let `smooth(x, window=11)` be `np.convolve(x, np.ones(11)/11, mode='same')`.
  - `snr_score = var(smooth(x)) / (var(x - smooth(x)) + 1e-12)`
  - `stationarity_score = 1 / (1 + abs(mean(first_half) - mean(second_half)))`
  - `continuity_score = 1 / (1 + max(abs(diff(x))))`
  - `outlier_score = 1 / (1 + fraction(|zscore(x)| > 4.0))`
  - `overall_quality = snr_score * stationarity_score * continuity_score * outlier_score`

- `local_weight_maps`: a list of length `len(signals)`; each entry is a 1D float array local weight map aligned with that input signal.
  - `local_weight_maps[i][t]` must be `1.0` for clean samples and `0.1` for artifact samples.
  - Artifact definition (used for `artifact_masks[i]`): sample `t` is an artifact if `|zscore(x)[t]| > 4.0` OR if `|diff(x)[t]| > 6 * median(|diff(x)|)` (treat `diff` as aligned to the later sample).

Create the implementation in `agent_output.py`.
## Runtime Interface

- Inputs directory: /workspace/input
- Documentation context directory: /workspace/docs
- Skill assets directory: /workspace/skill
- Final submission file: /workspace/agent_output.py
- Tests run from /workspace/tests/test.sh with TEST_ROOT_DIR=/workspace.
