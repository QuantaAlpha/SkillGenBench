# TransparentBackground_gen04

## Task Description

Using the TransparentBackground library, process the landscape photograph TransparentBackground_gen04_input.jpg to remove the sky and background elements, producing a PNG image with transparent background where the longest dimension is scaled to 2048 pixels while preserving the original aspect ratio. Save the output as landscape_transparent.png. The output image must maintain the correct aspect ratio (original is 2048×1365, aspect ratio approximately 1.5005), with dimensions calculated by scaling both width and height proportionally so the longest side equals exactly 2048 pixels.

## Expected Output

A PNG image file named landscape_transparent.png with RGBA color mode (4 channels including alpha transparency). The image dimensions must be exactly 2048×1365 pixels, preserving the original 1.5005:1 aspect ratio from the input image. The background (sky and distant elements) should be replaced with transparent pixels (alpha=0), while foreground subjects (trees, mountain features) retain full opacity. The file must be a valid PNG with proper alpha channel encoding.

## Runtime Interface

- Inputs: /workspace/input/TransparentBackground_gen04_input.jpg
- Output directory: /workspace/output
- Expected output file: /workspace/output/landscape_transparent.png
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
