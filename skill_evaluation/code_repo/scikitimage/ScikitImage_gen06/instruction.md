# ScikitImage_gen06

## Task Description

Using the ScikitImage library, convert the input grayscale image to a clean binary foreground mask by applying automatic Otsu thresholding and save the result as an 8-bit PNG file. The output mask must be single-channel with exactly two intensity values: background pixels set to 0 and foreground pixels set to 255. The output image must preserve the exact dimensions of the input image and be saved in PNG format with 8-bit depth.

## Expected Output

A single-channel 8-bit PNG image file with dimensions 200×200 pixels, containing only two intensity values: 0 for background and 255 for foreground. The mask should separate the foreground structure from the background using Otsu's automatic threshold, with pixels above the computed threshold mapped to 255 and pixels at or below the threshold mapped to 0.

## Runtime Interface

- Inputs: /workspace/input/ScikitImage_gen06_input.png
- Output directory: /workspace/output
- Expected output file: /workspace/output/mask.png
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
