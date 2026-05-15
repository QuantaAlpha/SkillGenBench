# Audio Segment Extraction with Functional Range Read

This is a basic calibration task.

Implement `agent_output.py` with a function:

```python
def read_audio_segment(filename):
    ...
```

## Task

Read and return a contiguous segment of audio from filename using the functional soundfile.read() API.

The segment must:
	•	start at frame index 1000
	•	end at frame index 1500 (exclusive)

So the returned audio data must contain exactly 500 frames.

## Requirements
	1.	Use the top-level soundfile.read() function, not soundfile.SoundFile methods.
	2.	The extraction path must use range-based reading supported by soundfile.read() rather than loading the full file and slicing afterward.
	3.	Return a tuple (data, samplerate).
	4.	The implementation must work correctly for both mono and multi-channel audio.
	5.	Do not perform unnecessary full-file reads inside read_audio_segment().

## Output

Create a file named agent_output.py containing the implementation.
## Runtime Interface

- Inputs directory: /workspace/input
- Documentation context directory: /workspace/docs
- Skill assets directory: /workspace/skill
- Final submission file: /workspace/agent_output.py
- Tests run from /workspace/tests/test.sh with TEST_ROOT_DIR=/workspace.
