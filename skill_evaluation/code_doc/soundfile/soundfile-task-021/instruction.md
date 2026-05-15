# soundfile copy_metadata extraction

Implement a function `extract_metadata(path)`.

Requirements:
- Use the `soundfile` library.
- Open the provided WAV file with `soundfile.SoundFile`.
- Use `copy_metadata()` or an equivalent bulk metadata extraction step.
- Return a dictionary with exactly these keys:
  - `title`
  - `artist`
  - `software`
  - `comment`
  - `date`
  - `album`
- Each value must come from the audio file metadata.
- Do not hardcode the final strings.

Create the final submission as `agent_output.py`.
## Runtime Interface

- Inputs directory: /workspace/input
- Documentation context directory: /workspace/docs
- Skill assets directory: /workspace/skill
- Final submission file: /workspace/agent_output.py
- Tests run from /workspace/tests/test.sh with TEST_ROOT_DIR=/workspace.
