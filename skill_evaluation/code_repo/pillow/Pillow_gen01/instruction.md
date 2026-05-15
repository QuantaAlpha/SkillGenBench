# Pillow_gen01

## Task Description

Using the Pillow library, generate a binary segmentation mask from Pillow_gen01_input.jpg that selects all pixels whose HSV values fall within the range: Hue between 20 and 40 degrees, Saturation between 0.3 and 1.0, and Value between 0.4 and 1.0. Save the result as a single-channel PNG where selected pixels are white (255) and all other pixels are black (0). The output mask must have the same width and height as the input image and must be saved in mode 'L' format with no intermediate grayscale values.

## Expected Output

A single-channel PNG file in mode 'L' format with dimensions 1200×837 pixels, containing only binary values (0 for pixels outside the HSV range, 255 for pixels inside the range). The mask identifies regions in the input photo that fall within the specified yellow-orange color range in HSV space.

## Runtime Interface

- Inputs: /workspace/input/Pillow_gen01_input.jpg
- Output directory: /workspace/output
- Expected output file: /workspace/output/color_mask.png
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
