# DeOldify_gen05

## Task Description

Using the DeOldify library, colorize the provided black-and-white photo `DeOldify_gen05_input.jpg` (a boy with a donkey) into a natural-looking color portrait with minimized blue/cyan bias in skin and other neutral tones; save exactly one output image as an RGB PNG named `colorized.png` at the same resolution as the input (no cropping or padding), ensuring the result is truly color (not grayscale) and visually plausible for a 1920s outdoor scene.

## Expected Output

One file `colorized.png`, a readable RGB PNG image with the same width and height as `DeOldify_gen05_input.jpg`, containing a colorized version of the photo (not grayscale), with particularly reduced blue/cyan tint in skin/neutral regions compared to naive colorization.

## Runtime Interface

- Inputs: /workspace/input/DeOldify_gen05_input.jpg
- Output directory: /workspace/output
- Expected output file: /workspace/output/colorized.png
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
