# Diffusers_gen07

## Task Description

Using the Diffusers library, upscale `Diffusers_gen07_input.jpg` by exactly 4x using the stable diffusion super-resolution pipeline, configuring the pipeline with an explicit noise level suitable for upscaling, and save the result as a PNG named `upscaled_4x.png` with the exact 4x dimensions of the input (no cropping, no padding, no aspect-ratio change).

## Expected Output

One image file `upscaled_4x.png` in PNG format, with width exactly 8192 and height exactly 6132 (4x the 2048x1533 input), and the content must be a true diffusion-based super-resolution result (not a simple bicubic/Lanczos resize).

## Runtime Interface

- Inputs: /workspace/input/Diffusers_gen07_input.jpg
- Output directory: /workspace/output
- Expected output file: /workspace/output/upscaled_4x.png
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
