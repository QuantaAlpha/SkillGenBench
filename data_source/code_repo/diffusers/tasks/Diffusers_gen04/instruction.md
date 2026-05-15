# Diffusers_gen04

## Task Description

Using the Diffusers library, create a new PNG image by inpainting `Diffusers_gen04_input.jpg` so that a single rectangular region in the top-left quadrant is replaced with a clear blue sky that matches the scene, while everything outside that rectangle is preserved as closely as possible; use a binary mask image (white = region to replace, black = region to keep) and ensure the final output PNG has exactly the same pixel dimensions as the input image.

## Expected Output

One PNG file containing the inpainted result, with identical width and height to `Diffusers_gen04_input.jpg`. The edited (inpainted) content must be confined to the intended masked rectangle, and the rest of the image should remain visually unchanged relative to the input.

## Runtime Interface

- Inputs: /workspace/input/Diffusers_gen04_input.jpg
- Output directory: /workspace/output
- Expected output file: /workspace/output/inpainted.png
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
