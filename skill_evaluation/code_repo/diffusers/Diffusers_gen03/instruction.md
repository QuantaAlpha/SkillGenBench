# Diffusers_gen03

## Task Description

Using the Diffusers library, generate an image from the text prompt "a robot playing chess in a library" with dimensions 512x512 pixels, but use DPMSolverMultistepScheduler instead of the default scheduler to achieve faster inference. The output must be saved as a PNG file. The scheduler replacement must preserve the pipeline's original scheduler configuration while switching to the DPMSolver algorithm. Ensure the generated image is properly formatted as RGB and saved at the specified resolution.

## Expected Output

A single PNG image file with exact dimensions of 512x512 pixels, containing an RGB image generated from the specified prompt using DPMSolverMultistepScheduler. The file must be a valid PNG format that can be opened by standard image libraries, with three color channels and no alpha channel. The image should demonstrate successful text-to-image generation with the alternative scheduler applied.

## Runtime Interface

- Inputs: /workspace/input/Diffusers_gen03_input.jpg
- Output directory: /workspace/output
- Expected output file: /workspace/output/robot_chess.png
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
