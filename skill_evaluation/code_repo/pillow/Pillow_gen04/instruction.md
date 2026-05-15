# Pillow_gen04

## Task Description

Using the Pillow library, downscale the input image to a target width of 512 pixels while maintaining the original aspect ratio and applying high-quality resampling. Save the result as a PNG file. The output must be exactly 512 pixels wide with the height proportionally scaled, and the resampling must produce clean, artifact-free edges suitable for web display. Ensure the output format is PNG with no compression artifacts.

## Expected Output

A PNG image file with exact dimensions of 512×512 pixels (maintaining the 1:1 aspect ratio of the input), using high-quality resampling that preserves edge clarity and color fidelity. The file must be in PNG format with RGB color mode, and the pixel values must reflect the application of Pillow's standard high-quality downscaling algorithm.

## Runtime Interface

- Inputs: /workspace/input/Pillow_gen04_input.jpg
- Output directory: /workspace/output
- Expected output file: /workspace/output/downscaled.png
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
