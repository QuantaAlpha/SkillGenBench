# DeOldify_gen03

## Task Description

Using the DeOldify library, colorize the provided historical black-and-white portrait photo so that skin tones look natural and specifically avoid blue/cyan bias, while keeping the image framing unchanged; save the final result as a PNG file named exactly `colorized_candidate_008.png` in RGB mode (3 channels, no alpha) and with the same pixel dimensions as the input image.

## Expected Output

One image file, `colorized_candidate_008.png`, that opens as a valid PNG in RGB (3-channel) format, matches the input resolution exactly, and is visibly colorized (not grayscale) with face/skin regions rendered in warm, natural tones rather than a cool blue/cyan cast.

## Runtime Interface

- Inputs: /workspace/input/DeOldify_gen03_input.jpg
- Output directory: /workspace/output
- Expected output file: /workspace/output/colorized_candidate_008.png
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
