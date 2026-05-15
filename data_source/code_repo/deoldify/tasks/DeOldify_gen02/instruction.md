# DeOldify_gen02

## Task Description

Using the DeOldify library, colorize the provided historical circus group photograph `DeOldify_gen02_input.jpg` with the Artistic colorization model using a render_factor of 32, and save the final result as a single PNG file named exactly `candidate_009_colorized.png` that preserves the original image resolution (1600x1103) and is a true RGB image (3 channels, no alpha channel).

## Expected Output

One file, `candidate_009_colorized.png`, in PNG format. It must open as an RGB (3-channel) image with pixel dimensions exactly 1600x1103 and should be a colorized version of the original grayscale/vintage group scene (i.e., not left grayscale and not color-tinted by a simple global filter).

## Runtime Interface

- Inputs: /workspace/input/DeOldify_gen02_input.jpg
- Output directory: /workspace/output
- Expected output file: /workspace/output/candidate_009_colorized.png
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
