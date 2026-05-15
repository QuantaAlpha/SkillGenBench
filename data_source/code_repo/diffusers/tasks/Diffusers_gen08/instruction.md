# Diffusers_gen08

## Task Description

Using the Diffusers library, upscale `Diffusers_gen08_input.jpg` to exactly 4x its original resolution using a Stable Diffusion super-resolution (x4) pipeline, configuring the pipeline so the upscale is conservative (low added noise) and preserves the original composition (no cropping, no padding, no aspect ratio change). Save a single PNG named `upscaled_4x.png` that is exactly 7092x5760 pixels (4x the input width and height) in RGB color.

## Expected Output

One image file `upscaled_4x.png` in PNG format, readable by standard image decoders, RGB (no alpha required), with dimensions exactly 7092 (width) x 5760 (height), and visually corresponding to an upscaled version of the input without crop/pad artifacts.

## Runtime Interface

- Inputs: /workspace/input/Diffusers_gen08_input.jpg
- Output directory: /workspace/output
- Expected output file: /workspace/output/upscaled_4x.png
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
