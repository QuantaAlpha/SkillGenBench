# Pillow_gen03

## Task Description

Using the Pillow library, open `Pillow_gen03_input.png`, compute a pixel mask by converting the image to RGB and then to HSV, and selecting pixels whose HSV values fall within this inclusive range: Hue 0 to 20 (0-255 scale), Saturation 30 to 255, Value 30 to 255; then save the result as a single-channel PNG mask with the exact same width and height as the input, where every pixel is either 0 (outside the range) or 255 (inside the range), with no other intermediate values.

## Expected Output

One PNG file containing an 8-bit grayscale (mode "L") binary mask image at 100x100 pixels, where the only allowed pixel values are 0 and 255, produced via RGB->HSV conversion and the stated HSV range test.

## Runtime Interface

- Inputs: /workspace/input/Pillow_gen03_input.png
- Output directory: /workspace/output
- Expected output file: /workspace/output/hsv_range_mask.png
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
