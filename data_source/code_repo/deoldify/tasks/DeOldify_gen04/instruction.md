# DeOldify_gen04

## Task Description

Using the DeOldify library, colorize the provided grayscale image `DeOldify_gen04_input.png` with the artistic colorization model, ensuring the render_factor is set to 32, and write the final result as a single PNG image named exactly `colorized.png` that is true-color RGB (3 channels, no alpha) and keeps the same pixel dimensions as the input.

## Expected Output

One file, `colorized.png`, in PNG format, readable as an RGB image (mode RGB / 3 channels, no alpha), with width 640 and height 480, containing a DeOldify artistic-model colorization of the input.

## Runtime Interface

- Inputs: /workspace/input/DeOldify_gen04_input.png
- Output directory: /workspace/output
- Expected output file: /workspace/output/colorized.png
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
