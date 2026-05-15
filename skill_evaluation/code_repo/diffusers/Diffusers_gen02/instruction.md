# Diffusers_gen02

## Task Description

Using the Diffusers library, upscale the provided input image to exactly 4x its original resolution using a stable diffusion super-resolution pipeline. The input image is 512x512 pixels, so the output must be 2048x2048 pixels. Configure the diffusion process with appropriate noise level settings to ensure proper super-resolution quality. Save the final upscaled result as a PNG file with the exact dimensions of 2048x2048 pixels, preserving the RGB color mode of the original image.

## Expected Output

A single PNG image file at exactly 2048x2048 pixels (4x the 512x512 input dimensions), in RGB color mode. The image must be generated through a stable diffusion super-resolution pipeline rather than conventional interpolation methods, demonstrating the characteristic detail enhancement and texture synthesis properties of diffusion-based upscaling. The file must be a valid PNG format that can be opened by standard image libraries.

## Runtime Interface

- Inputs: /workspace/input/Diffusers_gen02_input.png
- Output directory: /workspace/output
- Expected output file: /workspace/output/upscaled_output.png
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
