# Diffusers_gen01

## Task Description

Using the Diffusers library, upscale the provided photo `Diffusers_gen01_input.jpg` by exactly 4x using the stable-diffusion super-resolution pipeline (not a traditional interpolation-only resize), with the pipeline configured so the super-resolution noise level is correctly set for this workflow; save the result as a PNG named `sr_4x.png` that preserves the input aspect ratio and has exactly 4x the input pixel dimensions.

## Expected Output

One image file `sr_4x.png` in PNG format, readable by standard image decoders, with width exactly 8192 and height exactly 5460 (4x the input 2048x1365), and visually consistent with diffusion-based super-resolution (not merely a simple resized copy).

## Runtime Interface

- Inputs: /workspace/input/Diffusers_gen01_input.jpg
- Output directory: /workspace/output
- Expected output file: /workspace/output/sr_4x.png
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
