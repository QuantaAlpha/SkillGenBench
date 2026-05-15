# ScikitImage_gen04

## Task Description

Using the ScikitImage library, convert the input image ScikitImage_gen04_input.png to a clean binary foreground mask by applying automatic thresholding. The output must be saved as mask.png in single-channel 8-bit PNG format, where background pixels are exactly 0 and foreground pixels are exactly 255. The output image must preserve the exact width and height of the input image.

## Expected Output

A single-channel 8-bit PNG file named mask.png with dimensions 24×24 pixels. Each pixel must contain either the value 0 (background) or 255 (foreground), determined by automatic thresholding of the input image. The file must be readable as a standard grayscale PNG with dtype uint8.

## Runtime Interface

- Inputs: /workspace/input/ScikitImage_gen04_input.png
- Output directory: /workspace/output
- Expected output file: /workspace/output/mask.png
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
