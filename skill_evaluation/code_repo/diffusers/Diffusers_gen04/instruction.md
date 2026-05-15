# Diffusers_gen04

## Task Description

Using the Diffusers library, upscale the provided mountain camping photograph to exactly 4 times its original resolution in both dimensions. The output must be a PNG file that preserves the photographic quality and detail of the original scene. The upscaling must use a stable diffusion-based super-resolution approach with proper noise configuration to ensure high-quality results rather than simple interpolation artifacts.

## Expected Output

A PNG image file with dimensions exactly 4 times the input image dimensions (8192×5460 pixels from the 2048×1365 input). The file must be in PNG format, maintain photographic quality without obvious interpolation artifacts, and demonstrate the characteristic smooth detail enhancement of diffusion-based super-resolution rather than blocky or blurry upscaling.

## Runtime Interface

- Inputs: /workspace/input/Diffusers_gen04_input.jpg
- Output directory: /workspace/output
- Expected output file: /workspace/output/upscaled_mountain.png
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
