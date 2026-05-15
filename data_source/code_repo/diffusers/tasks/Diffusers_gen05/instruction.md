# Diffusers_gen05

## Task Description

Using the Diffusers library, upscale `Diffusers_gen05_input.png` to exactly 4x its original width and height using a Stable Diffusion super-resolution (x4) pipeline with the correct low-noise conditioning configuration so the result is a diffusion-based upscaling (not simple interpolation). Save a single RGB PNG named `upscaled_4x.png` whose pixel dimensions are exactly 2048x2048, with no extra borders, cropping, padding, or secondary resizing after generation.

## Expected Output

One file `upscaled_4x.png` (PNG format), readable as an RGB image, with exact dimensions 2048x2048. The content must be produced by a diffusion super-resolution upscaler (with proper noise-level conditioning) rather than by conventional resampling.

## Runtime Interface

- Inputs: /workspace/input/Diffusers_gen05_input.png
- Output directory: /workspace/output
- Expected output file: /workspace/output/upscaled_4x.png
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
