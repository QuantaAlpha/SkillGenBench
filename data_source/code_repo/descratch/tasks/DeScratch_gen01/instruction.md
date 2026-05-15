# DeScratch_gen01

## Task Description

Using the DeScratch library, generate a scratch detection mask for `DeScratch_gen01_input.jpg` without performing any restoration, and write the result to a single file named `scratch_mask.png`. The output must be a lossless PNG, exactly the same width and height as the input image, and it must be a binary mask where scratched/damaged pixels are pure white (255) and all other pixels are pure black (0), with a single grayscale channel (no RGB mask).

## Expected Output

One file: `scratch_mask.png` (PNG). It must open as an image, be 800x600, be single-channel grayscale, and contain only two unique pixel values {0, 255}, where 255 corresponds to scratch regions.

## Runtime Interface

- Inputs: /workspace/input/DeScratch_gen01_input.jpg
- Output directory: /workspace/output
- Expected output file: /workspace/output/scratch_mask.png
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
