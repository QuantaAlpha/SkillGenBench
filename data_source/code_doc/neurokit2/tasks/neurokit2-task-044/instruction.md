# ECG segment detection with feature extraction

Implement ECG segmentation with beat morphology classification. The function should:

1. Detect R-peaks and delineate waves using ecg_delineate()
2. Segment each heartbeat into P-wave, QRS, T-wave
3. Extract features from each segment
4. Classify beats based on morphology
5. Detect abnormal beats (ectopic, PVC, etc.)
6. Return segmentations and classifications

Input: ecg_signal (numpy array), sampling_rate (int)

Output: dict with these exact keys:

- `beat_segmentations`
- `p_wave_features`
- `qrs_features`
- `t_wave_features`
- `beat_classifications`
- `abnormal_beat_indices`

Feature schema (per beat):

- Each entry of `p_wave_features` must be a dict containing `p_duration_s` (float seconds)
- Each entry of `qrs_features` must be a dict containing:
  - `qrs_duration_s` (float seconds)
  - `r_peak_amplitude` (float)
- Each entry of `t_wave_features` must be a dict containing `t_duration_s` (float seconds)

Classification + abnormal detection rubric (per beat):

- `beat_classifications` must be a per-beat label with value in: `normal`, `abnormal`, `unknown`
- If `qrs_duration_s` is missing or not finite: classification must be `unknown` and the beat must NOT be included in `abnormal_beat_indices`
- Else if `qrs_duration_s < 0.06` or `qrs_duration_s > 0.12`: classification must be `abnormal` and the beat index MUST be included in `abnormal_beat_indices`
- Else: classification must be `normal` and the beat index must NOT be included in `abnormal_beat_indices`

Challenge: Beat segmentation requires precise delineation of wave boundaries.

## Output

Create a file called agent_output.py with your implementation.
## Runtime Interface

- Inputs directory: /workspace/input
- Documentation context directory: /workspace/docs
- Skill assets directory: /workspace/skill
- Final submission file: /workspace/agent_output.py
- Tests run from /workspace/tests/test.sh with TEST_ROOT_DIR=/workspace.
