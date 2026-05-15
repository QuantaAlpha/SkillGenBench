# Diffusers_gen02

## Task Description

Using the Diffusers library, upscale the provided image `Diffusers_gen02_input.png` with a stable-diffusion 4x super-resolution pipeline so that the result is exactly 4x the original width and height (no cropping, no padding, no aspect change). Save a single PNG named `upscaled_4x.png` whose pixel dimensions are exactly 2048x2048, and ensure the output is produced via the super-resolution pipeline with an explicit noise-level conditioning appropriate for low-noise inputs (not a generic img2img strength parameter).

## Expected Output

One file: `upscaled_4x.png` (PNG). It must open as a valid RGB (or RGBA) image with exact dimensions 2048x2048, visually corresponding to a 4x super-resolved version of the input without any border padding or center-cropping artifacts.

## Runtime Interface

- Inputs: /workspace/input/Diffusers_gen02_input.png
- Output directory: /workspace/output
- Expected output file: /workspace/output/upscaled_4x.png
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
