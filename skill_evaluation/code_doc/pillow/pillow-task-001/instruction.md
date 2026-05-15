# Pillow add vs add_modulo on overflowed grayscale images

Implement a function `compare_add_modes(image_a_path, image_b_path)`.

Requirements:
- Use Pillow.
- Open both input images as single-channel grayscale images.
- Compute:
  - `ImageChops.add(image_a, image_b)`
  - `ImageChops.add_modulo(image_a, image_b)`
- Return a dictionary with exactly these keys:
  - `size`
  - `pixel_add`
  - `pixel_add_modulo`
- `size` must be `[width, height]`.
- `pixel_add` must be the center pixel value from the clipped addition result.
- `pixel_add_modulo` must be the center pixel value from the modulo addition result.
- Do not hardcode the final numeric answers.

Create the final submission as `agent_output.py`.
## Runtime Interface

- Inputs directory: /workspace/input
- Documentation context directory: /workspace/docs
- Skill assets directory: /workspace/skill
- Final submission file: /workspace/agent_output.py
- Tests run from /workspace/tests/test.sh with TEST_ROOT_DIR=/workspace.
