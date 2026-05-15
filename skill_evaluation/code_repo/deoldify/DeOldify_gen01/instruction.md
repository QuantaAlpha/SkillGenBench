# DeOldify_gen01

## Task Description

Using the DeOldify library, colorize the provided grayscale group portrait photograph showing multiple people. The output must be a full-color RGB image that balances processing efficiency with quality appropriate for portraits containing multiple human subjects. Save the colorized result as a PNG file. The colorization must handle all visible faces in the group without introducing artifacts or color bleeding between subjects.

## Expected Output

A colorized PNG image file with the same dimensions as the input (3900×2309 pixels), converted from grayscale to full RGB color. The image must preserve all structural details from the original photograph while adding natural-looking colors to clothing, skin tones, and background elements. The file must be in standard 8-bit RGB PNG format with three color channels.

## Runtime Interface

- Inputs: /workspace/input/DeOldify_gen01_input.jpg
- Output directory: /workspace/output
- Expected output file: /workspace/output/colorized_group.png
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
