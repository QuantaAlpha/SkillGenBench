# scikit-image Harris corner summary

Implement `agent_output.py` with a function:

```python
def detect_corner_summary(image_path: str) -> dict:
    ...
```

The function must:
- load the provided image,
- compute a Harris corner response,
- extract corner peaks,
- and return a dictionary with exactly these keys:
  - `response_shape`
  - `count`
  - `first_points`

Requirements:
- use `skimage.feature.corner_harris`,
- use `skimage.feature.corner_peaks`,
- convert the image to grayscale before computing the response,
- return `first_points` as a row-major sorted list of `[row, col]` pairs,
- do not hardcode the coordinates.
## Runtime Interface

- Inputs directory: /workspace/input
- Documentation context directory: /workspace/docs
- Skill assets directory: /workspace/skill
- Final submission file: /workspace/agent_output.py
- Tests run from /workspace/tests/test.sh with TEST_ROOT_DIR=/workspace.
