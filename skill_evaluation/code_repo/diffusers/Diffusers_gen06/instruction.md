# Diffusers_gen06

## Task Description

Using the Diffusers library, generate a 512x512 pixel image from the text prompt "a robot playing chess in a library" and save it as a PNG file. The generation must use DPMSolverMultistepScheduler instead of the default scheduler to enable faster inference. Ensure the output image is exactly 512 pixels wide and 512 pixels tall, saved in PNG format with standard RGB color channels.

## Expected Output

A single PNG image file with dimensions of exactly 512x512 pixels, containing a generated scene matching the prompt. The image must be in RGB color mode with 8 bits per channel, and the file must be a valid PNG that can be opened by standard image libraries. The generation must have been performed using DPMSolverMultistepScheduler rather than the pipeline's default scheduler.

## Runtime Interface

- Inputs: /workspace/input/Diffusers_gen06_input.jpg
- Output directory: /workspace/output
- Expected output file: /workspace/output/robot_chess.png
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
