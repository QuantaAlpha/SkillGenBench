# SuperResolution_gen04

## Task Description

Using the SuperResolution library, apply the repository's artifact-cancelling pre-trained super-resolution model to `SuperResolution_gen04_input.png` and save the final result as a PNG named `sr_noise_cancel.png`; the output must be exactly 4x larger than the input in both width and height (same aspect ratio, no padding/cropping) and should reflect model-based artifact cancellation rather than a simple resize.

## Expected Output

One file, `sr_noise_cancel.png` (image/png), readable as a standard 3-channel PNG, with dimensions exactly 512x384 (4x of 128x96), preserving the scene content without added borders and representing the repo model output (not a bicubic-only upscale).

## Runtime Interface

- Inputs: /workspace/input/SuperResolution_gen04_input.png
- Output directory: /workspace/output
- Expected output file: /workspace/output/sr_noise_cancel.png
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
