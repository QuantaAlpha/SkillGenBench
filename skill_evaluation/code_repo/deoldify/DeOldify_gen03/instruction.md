# DeOldify_gen03

## Task Description

Using the DeOldify library, colorize the grayscale photograph DeOldify_gen03_input.jpg to produce a natural-looking color image with realistic skin tones. The output must be saved as colorized_portrait.png in PNG format without any overlays or watermarks. Ensure the colorization minimizes blue color bias in skin tones by using appropriate rendering settings for portrait photography. The output image should maintain the original resolution and aspect ratio of the input photograph.

## Expected Output

A PNG image file named colorized_portrait.png containing the colorized version of the input grayscale photograph. The image must have no watermark overlay, must preserve the original 3058×2408 pixel dimensions, and must exhibit natural warm skin tones without excessive blue color bias. The file should be a standard RGB PNG with three color channels.

## Runtime Interface

- Inputs: /workspace/input/DeOldify_gen03_input.jpg
- Output directory: /workspace/output
- Expected output file: /workspace/output/colorized_portrait.png
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
