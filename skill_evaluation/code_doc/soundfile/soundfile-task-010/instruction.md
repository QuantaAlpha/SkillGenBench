# Truncate file at current position

Use `soundfile.SoundFile` to modify an existing WAV file in place.

## Task
Open a WAV file in read/write mode, move the read/write pointer to frame 500, and truncate the file **at the current position** by calling `truncate()` **without passing an explicit frame count**.

After truncation:
- the file must contain exactly 500 frames,
- the current read/write position must be 500,
- and the truncation must still be visible after closing and reopening the file.

## Requirements
- Create a file named `agent_output.py`.
- Implement a function:

```python
def truncate_at_current_position(path: str) -> dict:
    ...
```

- The function must return a dict with these exact keys:
  - `frames_after_truncate`: total frame count observed immediately after truncation
  - `position_after_truncate`: current position (in frames) observed immediately after truncation
  - `frames_after_reopen`: total frame count observed after closing and reopening the file

Implementation note: the benchmark checks that you open in read/write mode, call `seek(500)`, then call `truncate()` with no arguments.
## Runtime Interface

- Inputs directory: /workspace/input
- Documentation context directory: /workspace/docs
- Skill assets directory: /workspace/skill
- Final submission file: /workspace/agent_output.py
- Tests run from /workspace/tests/test.sh with TEST_ROOT_DIR=/workspace.
