# soundfile float-to-int32 read behavior

Implement `agent_output.py` with a function:

```python
def read_float_as_int32(path: str) -> dict:
    ...
```

The function must:
- read the provided audio file with `soundfile.read`,
- explicitly request `dtype='int32'`,
- and return a dictionary with exactly these keys:
  - `shape`
  - `samplerate`
  - `first_values`
  - `min`
  - `max`

`first_values` must be the first eight flattened sample values after the integer conversion.
Do not hardcode any expected numbers.
## Runtime Interface

- Inputs directory: /workspace/input
- Documentation context directory: /workspace/docs
- Skill assets directory: /workspace/skill
- Final submission file: /workspace/agent_output.py
- Tests run from /workspace/tests/test.sh with TEST_ROOT_DIR=/workspace.
