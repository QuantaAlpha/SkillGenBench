# Diffusers_gen05

## Task Description

Using the Diffusers library, upscale the provided countryside landscape image to exactly 4 times its original resolution using a stable diffusion super-resolution pipeline. The input image is 2560×1440 pixels, so the output must be exactly 10240×5760 pixels. Save the result as a PNG file with full color depth preservation. The upscaling must use the latent diffusion approach with proper noise configuration to ensure high-quality detail enhancement rather than simple interpolation. The output image should maintain the pastoral scene's fine details including vegetation textures, sky gradients, and distant landscape features with enhanced clarity.

## Expected Output

A single PNG image file at exactly 10240×5760 pixels (4x the input dimensions of 2560×1440), saved with 8-bit RGB color depth. The file must be a valid PNG format that can be opened by standard image libraries. The upscaled image should show enhanced detail compared to the input while preserving the original composition and color characteristics of the countryside landscape scene.

## Runtime Interface

- Inputs: /workspace/input/Diffusers_gen05_input.jpg
- Output directory: /workspace/output
- Expected output file: /workspace/output/upscaled_countryside.png
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
