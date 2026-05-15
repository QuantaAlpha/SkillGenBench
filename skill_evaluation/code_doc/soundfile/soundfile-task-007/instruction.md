# Audio Format Compatibility Validation

This is a basic calibration task.

Use `soundfile.check_format()` to validate exactly five audio format/subtype combinations and return the results.

## Required scenarios

Validate these exact `(format, subtype)` pairs:

1. `('FLAC', 'VORBIS')`
2. `('WAV', 'PCM_24')`
3. `('OGG', 'VORBIS')`
4. `('FLAC', 'PCM_16')`
5. `('MP3', 'MPEG_LAYER_III')`

## Requirements

- Create a file named `agent_output.py`.
- Implement a function named `validate_audio_format_compatibility()`.
- The function must return a dictionary whose keys are exactly the five `(format, subtype)` tuples above and whose values are booleans.
- Use `soundfile.check_format()` to determine each boolean value.
- Do not perform any file I/O.
- Do not create any audio files.
- Do not hardcode the expected boolean results.

## Output

Create `agent_output.py` containing the required implementation.

Optional extension (not evaluated): return a short reason string for each invalid combination, grounded in `soundfile`/libsndfile capability.
## Runtime Interface

- Inputs directory: /workspace/input
- Documentation context directory: /workspace/docs
- Skill assets directory: /workspace/skill
- Final submission file: /workspace/agent_output.py
- Tests run from /workspace/tests/test.sh with TEST_ROOT_DIR=/workspace.
