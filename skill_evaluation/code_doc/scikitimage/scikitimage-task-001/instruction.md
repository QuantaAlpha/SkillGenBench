# scikit-image match_template padding behavior

Implement a function `match_template_padding_summary(search_path, template_path)`.

Requirements:
- Use `skimage.feature.match_template`.
- Load the search image and the template image as grayscale arrays.
- Run template matching twice:
  - once with `pad_input=False`
  - once with `pad_input=True`
- Return a dictionary with exactly these keys:
  - `shape_no_pad`
  - `shape_pad`
  - `peak_no_pad`
  - `peak_pad`
- `shape_*` values must be 2-element lists.
- `peak_*` values must be 2-element lists containing the row and column of the maximum response.
- Do not hardcode the final coordinates.

Create the final submission as `agent_output.py`.
## Runtime Interface

- Inputs directory: /workspace/input
- Documentation context directory: /workspace/docs
- Skill assets directory: /workspace/skill
- Final submission file: /workspace/agent_output.py
- Tests run from /workspace/tests/test.sh with TEST_ROOT_DIR=/workspace.
