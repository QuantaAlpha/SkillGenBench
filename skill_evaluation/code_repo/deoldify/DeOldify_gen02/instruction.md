# DeOldify_gen02

## Task Description

Using the DeOldify library, colorize the grayscale portrait image DeOldify_gen02_input.png to produce a natural-looking result with realistic skin tones that avoid blue color bias. The output must be saved as a PNG file named colorized_portrait.png with the same dimensions as the input image. The colorization should prioritize stable and natural rendering of any visible skin regions, ensuring warm and lifelike tones rather than cool or blue-tinted artifacts that can occur with improper model or parameter selection.

## Expected Output

A colorized RGB PNG image file named colorized_portrait.png with dimensions 640×480 pixels. The image must exhibit natural warm skin tones in any portrait regions without visible blue color cast or cool-toned artifacts. The file must be a valid PNG format with three color channels and preserve the spatial resolution of the input grayscale image.

## Runtime Interface

- Inputs: /workspace/input/DeOldify_gen02_input.png
- Output directory: /workspace/output
- Expected output file: /workspace/output/colorized_portrait.png
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
