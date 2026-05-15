# soundfile seek and overlap summary

Implement `agent_output.py` with a function:

```python
def summarize_seek_overlap(path: str) -> dict:
    ...
```

The function must:
- open the audio file with `soundfile.SoundFile`,
- read eight frames,
- move the cursor back by three frames relative to the current position,
- read five more frames,
- and return a dictionary with exactly these keys:
  - `pos_after_first`
  - `pos_after_seek`
  - `pos_after_second`
  - `first_last_frame`
  - `second_first_frame`
  - `second_shape`

Requirements:
- use `SoundFile.read`, `SoundFile.seek`, and `SoundFile.tell`,
- preserve channel structure,
- use runtime behavior rather than hardcoded numbers.
## Runtime Interface

- Inputs directory: /workspace/input
- Documentation context directory: /workspace/docs
- Skill assets directory: /workspace/skill
- Final submission file: /workspace/agent_output.py
- Tests run from /workspace/tests/test.sh with TEST_ROOT_DIR=/workspace.
