# Diffusers_gen08

## Task Description

Using the Diffusers library, upscale the provided vintage landscape photograph to exactly 4 times its original resolution in both dimensions using a stable diffusion super-resolution approach. The input image is 1773×1440 pixels and must be upscaled to 7092×5760 pixels. Save the result as a PNG file with the filename "upscaled_landscape.png". The upscaling must use a diffusion-based super-resolution method that preserves fine details and textures characteristic of the aged photographic style, not simple interpolation-based upscaling.

## Expected Output

A PNG image file named "upscaled_landscape.png" with exact dimensions of 7092×5760 pixels (4x the input dimensions of 1773×1440). The image must be in RGB color mode and saved in PNG format. The upscaled result should show enhanced detail preservation characteristic of diffusion-based super-resolution rather than blurred interpolation artifacts.

## Runtime Interface

- Inputs: /workspace/input/Diffusers_gen08_input.jpg
- Output directory: /workspace/output
- Expected output file: /workspace/output/upscaled_landscape.png
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
