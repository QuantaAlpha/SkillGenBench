# Pillow_gen04

## Task Description

Using the Pillow library, open `Pillow_gen04_input.png`, treat it as an intensity image, and produce a binary mask PNG named `mask.png` that selects pixels whose intensity corresponds to a “red-like” hue after first converting the image to RGB and then to HSV (do not threshold in RGB). The output must be a single-channel (mode `L`) PNG with the exact same width and height as the input, and it must contain only two possible pixel values: 0 for background and 255 for selected pixels (no other values anywhere).

## Expected Output

A file `mask.png` in PNG format that opens cleanly, is mode `L`, is 100x100 pixels, and contains only 0 and 255 pixel values, representing the thresholded selection produced by RGB->HSV conversion and HSV-based thresholding.

## Runtime Interface

- Inputs: /workspace/input/Pillow_gen04_input.png
- Output directory: /workspace/output
- Expected output file: /workspace/output/mask.png
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
