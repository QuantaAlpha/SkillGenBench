# Diffusers_gen07

## Task Description

Using the Diffusers library, upscale the provided input image to exactly 4x its original resolution using the stable diffusion super-resolution pipeline. The input image is 512x512 pixels, so the output must be 2048x2048 pixels. Save the upscaled result as a PNG file. The upscaling must use proper noise level configuration to ensure the diffusion-based super-resolution produces enhanced detail and texture rather than degraded quality.

## Expected Output

A single PNG image file with dimensions 2048x2048 pixels (exactly 4x the 512x512 input dimensions). The image must be in PNG format with RGB color channels. The upscaled image should exhibit enhanced detail and texture characteristic of diffusion-based super-resolution rather than simple interpolation artifacts or quality degradation.

## Runtime Interface

- Inputs: /workspace/input/Diffusers_gen07_input.png
- Output directory: /workspace/output
- Expected output file: /workspace/output/upscaled_output.png
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
