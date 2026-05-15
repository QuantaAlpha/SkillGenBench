# Pillow_gen02

## Task Description

Using the Pillow library, open the provided input image(s) and create a binary HSV color-range mask that selects pixels whose HSV values fall inside the following inclusive bounds (in Pillow's HSV 8-bit channel units): H in [40, 95], S in [80, 255], and V in [50, 255]. The output must be a single-channel PNG mask (mode "L") with the exact same width and height as the input; every pixel value must be exactly 0 or 255 (no other grayscale values). Save the result as a PNG at the requested filename.

## Expected Output

One PNG file containing a 1-channel (mode "L") binary mask, same dimensions as the input image, with pixel values restricted to exactly 0 and 255, representing whether each input pixel falls within the specified HSV bounds in Pillow's HSV scaling.

## Runtime Interface

- Inputs: /workspace/input/Pillow_gen02_input
- Output directory: /workspace/output
- Expected output file: /workspace/output/hsv_mask.png
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
