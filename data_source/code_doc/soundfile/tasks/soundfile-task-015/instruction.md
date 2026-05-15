# Get format_info and subtype_info descriptions

Using the `soundfile` library, implement a function that opens a WAV file with PCM_24 subtype and returns both the machine-readable codes and the human-readable descriptions.

## Requirements

Create a file `agent_output.py` that defines:

```python
def inspect_wav_descriptions(path: str) -> dict:
    ...
```

The function must:
	1.	Open the audio file at path using soundfile.SoundFile
	2.	Access all four properties from the opened file object:
	•	format
	•	subtype
	•	format_info
	•	subtype_info
	3.	Return a dictionary with exactly these keys:
	•	"format_code"
	•	"subtype_code"
	•	"format_info"
	•	"subtype_info"

## Expected behavior

For a WAV file with PCM_24 subtype:
	•	"format_code" should be a short code such as "WAV"
	•	"subtype_code" should be a short code such as "PCM_24"
	•	"format_info" should be a human-readable description such as "WAV (Microsoft)"
	•	"subtype_info" should be a human-readable description such as "Signed 24 bit PCM"

## Additional constraints
	•	Do not hardcode the expected description strings.
	•	Read the properties from the opened SoundFile object.
	•	The returned "format_info" and "subtype_info" values must not be identical to "format_code" and "subtype_code" respectively.

Optional extension (not evaluated): create a second file with a different subtype (e.g., PCM_16) and compare how the description fields differ.
## Runtime Interface

- Inputs directory: /workspace/input
- Documentation context directory: /workspace/docs
- Skill assets directory: /workspace/skill
- Final submission file: /workspace/agent_output.py
- Tests run from /workspace/tests/test.sh with TEST_ROOT_DIR=/workspace.
