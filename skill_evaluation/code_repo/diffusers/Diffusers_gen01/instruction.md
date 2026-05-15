# Diffusers_gen01

## Task Description

Using the Diffusers library, upscale the provided input image to exactly 4x its original resolution using a stable diffusion super-resolution pipeline. The input image is 2048×1533 pixels, so the output must be 8192×6132 pixels. Save the upscaled result as a PNG file. The upscaling must use the diffusion-based super-resolution approach with proper noise level configuration to ensure high-quality enhancement of the detailed surface textures present in the source image.

## Expected Output

A single PNG image file with dimensions 8192×6132 pixels (exactly 4x the input dimensions of 2048×1533). The image must be generated using the stable diffusion super-resolution pipeline with appropriate noise level settings, preserving the detailed natural texture characteristics of the input while enhancing resolution through the diffusion process.

## Runtime Interface

- Inputs: /workspace/input/Diffusers_gen01_input.jpg
- Output directory: /workspace/output
- Expected output file: /workspace/output/upscaled_output.png
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
