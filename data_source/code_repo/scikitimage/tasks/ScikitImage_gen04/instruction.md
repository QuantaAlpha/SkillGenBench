# ScikitImage_gen04

## Task Description

Using the ScikitImage library, resize the provided grayscale image `ScikitImage_gen04_input.png` to exactly 256x256 pixels and save the result as a PNG named `resized_013.png`, ensuring the pixel intensity value range is not normalized or rescaled during resizing (i.e., the output should preserve the input's original intensity scale rather than being mapped into 0..1), and avoid introducing smoothing artifacts that create new intermediate gray levels beyond what is necessary for interpolation.

## Expected Output

One file `resized_013.png` in PNG format, readable as a single-channel (grayscale) image with exact dimensions 256x256, whose pixel intensities remain on the same numeric scale as the input image (no implicit normalization to 0..1), with no unexpected intensity-range drift.

## Runtime Interface

- Inputs: /workspace/input/ScikitImage_gen04_input.png
- Output directory: /workspace/output
- Expected output file: /workspace/output/resized_013.png
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
