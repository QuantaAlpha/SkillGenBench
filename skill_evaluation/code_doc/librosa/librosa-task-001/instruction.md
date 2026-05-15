# librosa stack_memory future-context summary

Implement `agent_output.py` with a function:

```python
def summarize_future_stack(path: str) -> dict:
    ...
```

The function must:
- load the provided NumPy feature matrix,
- call `librosa.feature.stack_memory` with `n_steps=3` and `delay=-1`,
- and return a dictionary with exactly these keys:
  - `input_shape`
  - `stacked_shape`
  - `row0_head`
  - `future_block_head`

`row0_head` should be the first six values of the first stacked row.
`future_block_head` should be the first six values from the first row of the next stacked block.
Use runtime computation rather than hardcoded values.
## Runtime Interface

- Inputs directory: /workspace/input
- Documentation context directory: /workspace/docs
- Skill assets directory: /workspace/skill
- Final submission file: /workspace/agent_output.py
- Tests run from /workspace/tests/test.sh with TEST_ROOT_DIR=/workspace.
