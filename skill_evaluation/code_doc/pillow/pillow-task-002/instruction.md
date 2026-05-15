# Pillow APNG frame summary

Implement `agent_output.py` with a function:

```python
def summarize_apng_sequence(frame_paths: list[str], output_path: str) -> dict:
    ...
```

The function must:
- open the provided PNG frame files,
- save them as an APNG using Pillow,
- reopen the generated APNG,
- inspect each frame, and
- return a dictionary with exactly these keys:
  - `frame_count`
  - `size`
  - `center_pixels`

Requirements:
- use Pillow only,
- use `save_all=True` and `append_images=...`,
- explicitly set APNG frame behavior with `disposal` and `blend`,
- read back the saved APNG rather than inferring the answer from the input frames,
- return `center_pixels` as a list of RGBA pixel lists, one per frame.

Inputs are available in `/workspace/input`.
The generated APNG may be written to `/workspace/output`.
The final submission file must be `/workspace/agent_output.py`.
## Runtime Interface

- Inputs directory: /workspace/input
- Documentation context directory: /workspace/docs
- Skill assets directory: /workspace/skill
- Final submission file: /workspace/agent_output.py
- Tests run from /workspace/tests/test.sh with TEST_ROOT_DIR=/workspace.
